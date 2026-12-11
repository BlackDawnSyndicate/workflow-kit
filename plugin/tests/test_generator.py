"""Tests for plugin/generator/build_project.py.  Run:  python -P -B test_generator.py   (stdlib only; builds throwaway
projects in a temp dir; the git cases are skipped cleanly when git is missing).

Covers: every sample builds with --git commit and passes build_check (all checks); determinism (the same input built twice at
the same path gives byte-identical trees; the git trees have the same tree hash); refusal to write outside <U>; bad answers
exit 2 and write nothing; an existing project exits 3; no __pycache__ anywhere; nothing outside the temp dir (and no change
to the plugin folder or the global git config); the five findings in the rendered text; render_check's negative checks."""
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings

warnings.simplefilter("ignore", ResourceWarning)
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.normpath(os.path.join(HERE, ".."))
GEN = os.path.join(PLUGIN, "generator", "build_project.py")
BUILD_CHECK = os.path.join(HERE, "build_check.py")
SAMPLES = os.path.join(HERE, "samples")
HAVE_GIT = shutil.which("git") is not None
sys.path.insert(0, os.path.join(PLUGIN, "generator"))
sys.path.insert(0, HERE)
import kitgen  # noqa: E402
import render_check  # noqa: E402


def sample(name):
    with open(os.path.join(SAMPLES, name), encoding="utf-8") as fh:
        return json.load(fh)


ALL_SAMPLES = sorted(f for f in os.listdir(SAMPLES) if f.endswith(".json"))


def env():
    e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_WHO", "KIT_PROJECT_ROOT", "PYTHONSAFEPATH")}
    e["PYTHONIOENCODING"] = "utf-8"
    return e


def gen(answers_path, out, *extra, cwd=None):
    cp = subprocess.run([sys.executable, "-P", "-B", GEN, answers_path, "--out", out] + list(extra), cwd=cwd, env=env(),
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return cp.returncode, cp.stdout, cp.stderr


def build_check(root):
    cp = subprocess.run([sys.executable, "-P", "-B", BUILD_CHECK, root, "--json"], env=env(), capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    try:
        return cp.returncode, json.loads(cp.stdout)
    except ValueError:
        return cp.returncode, [{"check": "json", "status": "FAIL", "detail": cp.stdout + cp.stderr}]


def tree_hash(root, skip_git=True):
    """{relative path: sha256 or None for a directory} of everything under root."""
    out = {}
    for d, dirs, files in os.walk(root):
        if skip_git:
            dirs[:] = [x for x in dirs if x != ".git"]
        rel = os.path.relpath(d, root)
        out[rel] = None
        for f in files:
            if skip_git and f == ".git":  # the file a worktree holds
                continue
            with open(os.path.join(d, f), "rb") as fh:
                out[os.path.normpath(os.path.join(rel, f))] = hashlib.sha256(fh.read()).hexdigest()
    return out


def global_git_config():
    if not HAVE_GIT:
        return ""
    cp = subprocess.run(["git", "config", "--global", "--list"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return cp.stdout


def rm(path):
    """rmtree that also removes read-only git objects (Windows)."""
    def onerr(fn, p, exc):
        os.chmod(p, 0o700)
        fn(p)
    if os.path.exists(path):
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=lambda fn, p, e: onerr(fn, p, e))
        else:
            shutil.rmtree(path, onerror=lambda fn, p, e: onerr(fn, p, e))


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="kit_gen_test_"))
        self.cwd = os.path.join(self.tmp, "cwd")
        os.makedirs(self.cwd)
        self.plugin_before = tree_hash(PLUGIN, skip_git=False)
        self.gitcfg_before = global_git_config()

    def tearDown(self):
        self.assertEqual(self.plugin_before, tree_hash(PLUGIN, skip_git=False), "the plugin folder changed during the test")
        self.assertEqual(self.gitcfg_before, global_git_config(), "the global git config changed")
        self.assertEqual([], [d for d, _, _ in os.walk(PLUGIN) if os.path.basename(d) == "__pycache__"], "__pycache__ in plugin")
        self.assertEqual([], [d for d, _, _ in os.walk(self.tmp) if os.path.basename(d) == "__pycache__"], "__pycache__ in tmp")
        self.assertLessEqual(set(os.listdir(self.tmp)), {"cwd"} | set(self.created_top),
                             "something was written next to the umbrella(s) in the temp dir")
        rm(self.tmp)

    created_top = ()

    def write_answers(self, data, name="answers.json"):
        p = os.path.join(self.tmp, name)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh)
        self.created_top = tuple(set(self.created_top) | {name})
        return p

    def umbrella(self, name="proj"):
        self.created_top = tuple(set(self.created_top) | {name})
        return os.path.join(self.tmp, name)

    def sample_path(self, name):
        return os.path.join(SAMPLES, name)


@unittest.skipUnless(HAVE_GIT, "git not installed")
class TestSamplesBuild(Base):
    def test_every_sample_builds_and_passes_build_check(self):
        for name in ALL_SAMPLES:
            with self.subTest(sample=name):
                U = self.umbrella("p_" + name[:-5])
                code, out, err = gen(self.sample_path(name), U, "--git", "commit", cwd=self.cwd)
                self.assertEqual(code, 0, out + err)
                rc, res = build_check(U)
                bad = [r for r in res if r["status"] == "FAIL"]
                self.assertEqual(bad, [], "build_check failures for %s" % name)
                self.assertEqual(rc, 0)
                # every generated text file: LF only, exactly one trailing newline (the empty WRITE_LOG excepted)
                for d, dirs, files in os.walk(U):
                    dirs[:] = [x for x in dirs if x not in (".git",)]
                    for f in files:
                        if f == ".git":
                            continue
                        p = os.path.join(d, f)
                        with open(p, "rb") as fh:
                            raw = fh.read()
                        self.assertNotIn(b"\r", raw, p)
                        if raw and p.endswith((".md", ".txt", ".regex", ".json")) and "tools" + os.sep not in p:
                            self.assertTrue(raw.endswith(b"\n") and not raw.endswith(b"\n\n"), "%s: want one trailing newline" % p)
                rm(U)
                self.created_top = tuple(x for x in self.created_top if x != os.path.basename(U))

    def test_attach_test_holds_real_results(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("many-lane-degraded-registered.json"), U, "--git", "commit", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        att = read(os.path.join(U, "state", "evidence", "attach-test-2026-10-13.md"))
        self.assertNotIn("PENDING (not yet run)", att)
        self.assertNotIn("- FAIL ", att)
        for lane in ("api", "web", "mobile"):
            self.assertIn("--lane-of %s\\wt-%s: %s." % (U, lane, lane), att)
        self.assertIn("tripwire.py --check: exit 0, no ALERT.", att)
        self.assertEqual(len(re.findall(r"^\| (\d+) \| .* \| PENDING \| PENDING \| PENDING \| PENDING \|$", att, flags=re.M)), 11)
        self.assertEqual(os.listdir(os.path.join(U, "state", "inbox", "processed")), [], "probe drop must be cleaned up")
        self.assertFalse(os.path.exists(os.path.join(U, "state", "evidence", "probe.txt")))
        self.assertEqual(read(os.path.join(U, "state", "WRITE_LOG.jsonl")), "", "a refused write must not be logged")
        # git: three repos, one initial commit each, local settings only, worktrees for the three worktree lanes
        for sub in ("repo", "state", "tools"):
            p = os.path.join(U, sub)
            cp = subprocess.run(["git", "-C", p, "log", "--format=%B"], capture_output=True, text=True, encoding="utf-8")
            self.assertIn("Initial commit (workflow-kit scaffold)", cp.stdout)
            self.assertIn("Co-Authored-By: Harbor Bot <bot@harbor.example>", cp.stdout)
            self.assertEqual(subprocess.run(["git", "-C", p, "config", "--local", "--get", "core.autocrlf"], capture_output=True,
                                            text=True).stdout.strip(), "false")
            self.assertEqual(subprocess.run(["git", "-C", p, "config", "--local", "--get", "user.name"], capture_output=True,
                                            text=True).stdout.strip(), "harbor-devops")
            self.assertEqual(subprocess.run(["git", "-C", p, "status", "--short"], capture_output=True, text=True).stdout.strip(), "")
        wt = subprocess.run(["git", "-C", os.path.join(U, "repo"), "worktree", "list", "--porcelain"], capture_output=True,
                            text=True).stdout
        self.assertEqual(len(re.findall(r"^worktree ", wt, flags=re.M)), 4)
        self.assertTrue(read(os.path.join(U, ".claude", "settings.local.json")).startswith('{"hooks": {"SessionStart"'))
        self.assertTrue(os.path.isfile(os.path.join(U, "repo", "STANDARDS.md")))
        self.assertTrue(os.path.isfile(os.path.join(U, "repo", "services", "api", ".gitkeep")))

    def test_no_preauth_sample_commits_nothing(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("minimal-no-preauth.json"), U, cwd=self.cwd)  # default --git init
        self.assertEqual(code, 0, out + err)
        self.assertIn("No initial commit was made", out)
        self.assertFalse(os.path.exists(os.path.join(U, "wt-web")), "no worktree without an initial commit")
        for sub in ("repo", "state", "tools"):
            cp = subprocess.run(["git", "-C", os.path.join(U, sub), "rev-parse", "--verify", "HEAD"], capture_output=True, text=True)
            self.assertNotEqual(cp.returncode, 0, sub + " must have no commit")
            self.assertEqual(subprocess.run(["git", "-C", os.path.join(U, sub), "config", "--local", "--get", "user.name"],
                                            capture_output=True, text=True).stdout.strip(), "", "no identity without a commit row")
        pipe = read(os.path.join(U, "state", "PIPELINE.state.md"))
        self.assertIn("- Initial commit not made (not authorized).", pipe)
        self.assertIn("worktree add %s\\wt-web -b web" % U, pipe)
        self.assertIn("preauth: []", pipe)
        att = read(os.path.join(U, "state", "evidence", "attach-test-2026-10-13.md"))
        self.assertIn("wt-web: not run (worktree not created: no initial commit).", att)
        self.assertIn("no commit yet", read(os.path.join(U, "repo", "PROCESS_DIARY.md")))
        trunk = subprocess.run(["git", "-C", os.path.join(U, "repo"), "symbolic-ref", "--short", "HEAD"], capture_output=True,
                               text=True).stdout.strip()
        self.assertIn("trunk: " + trunk, pipe)
        rc, res = build_check(U)
        self.assertEqual([r for r in res if r["status"] == "FAIL"], [])

    def test_git_none_builds_without_git(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("minimal-brief.json"), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        self.assertFalse(os.path.exists(os.path.join(U, "repo", ".git")))
        self.assertIn("--git none", out)
        self.assertIn("- Initial commit not made", read(os.path.join(U, "state", "PIPELINE.state.md")))


@unittest.skipUnless(HAVE_GIT, "git not installed")
class TestDeterminism(Base):
    def test_same_input_same_tree(self):
        for name in ("many-lane-degraded-registered.json", "declined-isolation-single-repo.json", "minimal-no-preauth.json"):
            with self.subTest(sample=name):
                U = self.umbrella("det")
                trees = []
                for _ in range(2):
                    code, out, err = gen(self.sample_path(name), U, "--git", "commit", cwd=self.cwd)
                    self.assertEqual(code, 0, out + err)
                    git_trees = {}
                    for sub in ("repo", "state", "tools"):
                        git_trees[sub] = subprocess.run(["git", "-C", os.path.join(U, sub), "rev-parse", "HEAD^{tree}"],
                                                        capture_output=True, text=True).stdout.strip()
                    trees.append((tree_hash(U), git_trees))
                    rm(U)  # worktrees go with it; the second build starts from nothing, at the same path
                self.assertEqual(trees[0][0], trees[1][0], "the two builds differ")
                self.assertEqual(trees[0][1], trees[1][1], "the committed trees differ")
                self.created_top = tuple(x for x in self.created_top if x != "det")

    def test_render_is_pure(self):
        tdir = os.path.join(PLUGIN, "templates")
        for name in ALL_SAMPLES:
            a = sample(name)
            a.setdefault("trunk", "master")
            f1, _ = kitgen.render(copy.deepcopy(a), tdir)
            f2, _ = kitgen.render(copy.deepcopy(a), tdir)
            self.assertEqual(f1, f2, name)


class TestRefusals(Base):
    def test_missing_parent_without_row_is_refused(self):
        U = os.path.join(self.tmp, "no", "such", "parent")
        code, out, err = gen(self.sample_path("minimal-brief.json"), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 2, out + err)
        self.assertIn("create-parent-folder", err)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "no")), "no parent folder may be created")

    def test_missing_parent_with_row_creates_only_the_parents(self):
        a = sample("minimal-brief.json")
        a["preauth"] = [{"row": "create-parent-folder", "by": "user via brief"}]
        U = os.path.join(self.tmp, "no", "such", "parent")
        self.created_top = ("no",)
        code, out, err = gen(self.write_answers(a), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        pipe = read(os.path.join(U, "state", "PIPELINE.state.md"))
        self.assertIn("create-parent-folder", pipe)
        self.assertIn("yes (created: %s, %s)" % (os.path.join(self.tmp, "no"), os.path.join(self.tmp, "no", "such")), pipe)

    def test_writer_refuses_paths_outside_the_umbrella(self):
        sys.path.insert(0, os.path.join(PLUGIN, "generator"))
        import build_project
        w = build_project.Writer(os.path.join(self.tmp, "u"))
        for rel in ("../x.txt", "a/../../x.txt", "state/../../x.txt"):
            with self.assertRaises(build_project.Bad):
                w.path(rel)
        self.assertTrue(build_project.inside(w.U, os.path.join(w.U, "state")))
        self.assertFalse(build_project.inside(w.U, w.U + "-sibling"))

    def test_subtree_traversal_is_a_bad_answer(self):
        a = sample("minimal-brief.json")
        a["lanes"][2]["subtree"] = "..\\..\\evil"
        U = self.umbrella()
        code, out, err = gen(self.write_answers(a), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 2, out + err)
        self.assertIn("subtree", err)
        self.assertFalse(os.path.exists(U))

    def test_existing_project_exit_3(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("solo-one-lane.json"), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        before = tree_hash(U)
        code, out, err = gen(self.sample_path("solo-one-lane.json"), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 3, out + err)
        self.assertIn("audit", err)
        self.assertEqual(before, tree_hash(U), "an existing project must not be touched")

    def test_folder_with_kit_files_exit_3_but_unrelated_files_are_fine(self):
        U = self.umbrella()
        os.makedirs(os.path.join(U, "repo"))
        with open(os.path.join(U, "repo", "mine.txt"), "w") as fh:
            fh.write("x")
        code, out, err = gen(self.sample_path("solo-one-lane.json"), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 3, out + err)
        self.assertEqual(os.listdir(os.path.join(U, "repo")), ["mine.txt"])
        rm(U)
        os.makedirs(U)
        with open(os.path.join(U, "notes.txt"), "w") as fh:
            fh.write("keep me")
        code, out, err = gen(self.sample_path("solo-one-lane.json"), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(read(os.path.join(U, "notes.txt")), "keep me")

    def test_dry_run_writes_nothing(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("many-lane-degraded-registered.json"), U, "--dry-run", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        self.assertIn("nothing written", out)
        self.assertFalse(os.path.exists(U))


class TestBadAnswers(Base):
    def bad(self, mutate, needle):
        a = sample("minimal-brief.json")
        mutate(a)
        U = self.umbrella()
        code, out, err = gen(self.write_answers(a), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 2, out + err)
        self.assertIn(needle, err)
        self.assertFalse(os.path.exists(U), "bad input must write nothing")

    def test_cases(self):
        cases = [
            (lambda a: a.update(bogus=1), "unknown key 'bogus'"),
            (lambda a: a["levels"].update({"mc-isolation": "huge"}), "levels.mc-isolation"),
            (lambda a: a["levels"].pop("vr-verification"), "levels.vr-verification"),
            (lambda a: a["lanes"].pop(0), "exactly one integrator lane"),
            (lambda a: a["lanes"][1].update(mode="sideways"), "mode 'sideways'"),
            (lambda a: a["lanes"].append({"name": "web", "mode": "root"}), "appears twice"),
            (lambda a: a.update(answers={"stakes": "enormous (asked)"}), "answers.stakes"),
            (lambda a: a.update(answers={"stakes": "high"}), "must read"),
            (lambda a: a.update(answers={"mood": "good (asked)"}), "unknown key 'mood'"),
            (lambda a: a.update(preauth=[{"row": "format-disk", "by": "user"}]), "format-disk"),
            (lambda a: a.update(scheduler={"authorized": "maybe"}), "scheduler.authorized"),
            (lambda a: a["levels"].update({"mc-isolation": "n/a"}), "need mc-isolation lite or full"),
            (lambda a: a.update(declined=["mc-coordination"]), "declined lists mc-coordination"),
            (lambda a: a.update(profile="solo"), "profile differs"),
            (lambda a: a.update(date="13/10/2026"), "date"),
            (lambda a: a.update(integrate_installed=True), "integrate.py"),
            (lambda a: a.update(slug="Bad Slug"), "slug"),
            (lambda a: a["lanes"][1].update(kind="devops"), "reserved for the lane named devops"),
            (lambda a: a.update(trunk="a b"), "trunk"),
        ]
        for mutate, needle in cases:
            with self.subTest(needle=needle):
                self.bad(mutate, needle)
                rm(self.umbrella())

    def test_invalid_json_and_missing_file(self):
        p = os.path.join(self.tmp, "broken.json")
        with open(p, "w") as fh:
            fh.write("{not json")
        self.created_top = ("broken.json",)
        U = self.umbrella()
        code, out, err = gen(p, U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", err)
        code, out, err = gen(os.path.join(self.tmp, "absent.json"), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 2)
        self.assertFalse(os.path.exists(U))


class TestFindings(Base):
    """The five findings, asserted on the rendered text (no git needed)."""

    def render(self, name, **over):
        a = sample(name)
        a.setdefault("trunk", "master")
        a.update(over)
        return kitgen.render(a, os.path.join(PLUGIN, "templates"))

    def test_1_declined_isolation_has_no_isolation_text(self):
        files, a = self.render("declined-isolation-single-repo.json")
        allt = {k: files[k] for k in ("CLAUDE.md", "COORDINATION.md", "roles/devops.md")}
        for k, t in allt.items():
            self.assertNotIn("(degraded)", t, k)
            self.assertNotIn("hats coordinate through", t, k)
            self.assertNotIn("WORKTREE CREATION RULE", t, k)
            self.assertNotIn("Merge main", t.replace("'merge main'", ""), k)
        self.assertIn("declined", files["COORDINATION.md"])
        self.assertIn("Level: n/a", files["COORDINATION.md"])
        self.assertIn("mc-isolation: n/a", files["PIPELINE.state.md"])
        self.assertIn("| mc-isolation | ", files["PIPELINE.state.md"].split("## Declined", 1)[1])

    def test_1_single_repo_has_no_degraded_or_trunk_coordination(self):
        files, a = self.render("single-repo-no-worktrees.json")
        for k in ("CLAUDE.md", "COORDINATION.md", "roles/devops.md", "roles/app.md"):
            self.assertNotIn("hats coordinate through", files[k], k)
        self.assertIn("no worktree lanes", files["CLAUDE.md"])
        self.assertNotIn("Adopt = merge the trunk into YOUR branch", files["roles/app.md"])
        self.assertIn("No worktree lanes: there is nothing to integrate", files["roles/devops.md"])

    def test_1_worktree_lanes_keep_the_isolation_text(self):
        files, a = self.render("many-lane-degraded-registered.json")
        self.assertIn("WORKTREE CREATION RULE", files["COORDINATION.md"])
        self.assertIn("integrate tool not installed (degraded)", files["COORDINATION.md"])
        self.assertIn("Adopt = merge the trunk into YOUR branch", files["roles/api.md"])
        self.assertNotIn("Adopt = merge the trunk", files["roles/docs.md"])  # root builder

    def test_2_section_8_says_nothing_watches(self):
        for name, want in (("declined-isolation-single-repo.json", "nothing is watching"), ("solo-one-lane.json", "nothing is watching")):
            files, a = self.render(name)
            sec = files["CLAUDE.md"].split("## 8.", 1)[1].split("\n## ", 1)[0]
            self.assertIn(want, sec, name)
        files, a = self.render("many-lane-degraded-registered.json")
        sec = files["CLAUDE.md"].split("## 8.", 1)[1].split("\n## ", 1)[0]
        self.assertIn("registered by the user", sec)
        self.assertIn("scheduled task harbor-BoardWatch registered by the user.", files["COORDINATION.md"])

    def test_3_standards_section_without_a_standards_lane(self):
        files, a = self.render("solo-one-lane.json")
        sec = files["CLAUDE.md"].split("## 6.", 1)[1].split("\n## ", 1)[0]
        self.assertNotIn("add-module", sec)
        self.assertNotIn("workflow-kit", sec)
        self.assertIn("any root lane or the user may add", sec)

    def test_4_state_outside_git_and_parallel_chats(self):
        def ans(name):
            files, a = self.render(name)
            return dict(re.findall(r"(\w+): (\w+ \([a-z]+\))", files["PIPELINE.state.md"].split("answers: ", 1)[1].split("\n", 1)[0])), files
        s, _ = ans("declined-isolation-single-repo.json")  # board installed, one writing lane
        self.assertEqual(s["state_outside_git"], "yes (inferred)")
        self.assertEqual(s["parallel_chats"], "no (inferred)")
        s, files = ans("solo-one-lane.json")  # no board, no protection
        self.assertEqual(s["state_outside_git"], "no (inferred)")
        self.assertIn("one chat works at a time", files["PROCESS_DIARY.md"])
        self.assertNotIn("shared state lives outside git", files["PROCESS_DIARY.md"])
        s, files = ans("minimal-no-preauth.json")  # lite isolation with a worktree lane
        self.assertEqual(s["parallel_chats"], "yes (inferred)")
        self.assertNotIn("one chat works at a time", files["PROCESS_DIARY.md"])
        a = sample("declined-isolation-single-repo.json")  # full coordination alone does NOT imply parallel_chats
        self.assertFalse(kitgen.parallel_implied(kitgen.derive(dict(a, trunk="master"))))
        a["levels"]["mc-isolation"] = "full"
        self.assertTrue(kitgen.parallel_implied(kitgen.derive(dict(a, trunk="master"))))
        b = sample("minimal-brief.json")  # read-only lanes do not count as writing lanes
        b["lanes"] = [l for l in b["lanes"] if l["mode"] != "worktree" and l["name"] != "docs"]
        b["levels"]["mc-isolation"] = "lite"
        self.assertFalse(kitgen.parallel_implied(kitgen.derive(dict(b, trunk="master"))))

    def test_5_misc_wordings(self):
        files, a = self.render("declined-isolation-single-repo.json")
        att = files["state/evidence/attach-test-2026-10-13.md"]
        self.assertIn("wt-<lane>: not applicable (no worktree lanes).", att)
        self.assertIn("Cell format: `yes (section N)` or `yes (section N, M)`", att)
        pipe = files["PIPELINE.state.md"]
        self.assertIn("level_by_module: {mc-isolation: n/a, mc-coordination: full, vr-verification: lite, vr-state-protection: full}", pipe)
        self.assertIn("Commit it the same turn.", files["PROCESS_DIARY.md"])  # preauth initial-commit present
        self.assertNotIn("no commit yet", files["PROCESS_DIARY.md"])
        files2, _ = self.render("minimal-no-preauth.json")
        self.assertIn("no commit yet", files2["PROCESS_DIARY.md"])

    def test_registered_scheduler(self):
        files, a = self.render("many-lane-degraded-registered.json")
        pipe = files["PIPELINE.state.md"]
        self.assertIn("state: registered", pipe)
        self.assertIn("scheduler-commands-printed", pipe)
        self.assertIn("vr-verification: full (degraded: release-warden agent; testtube agent)", pipe)
        self.assertIn("mc-isolation: full (degraded: integrate.py; merge-runner agent)", pipe)
        self.assertIn("yes (registered by the user;", pipe)

    def test_render_check_negative_checks_still_fire(self):
        tdir = os.path.join(PLUGIN, "templates")
        a = sample("declined-isolation-single-repo.json")
        a.setdefault("trunk", "master")
        files, da = render_check.render(a, tdir)
        n, nh, errs = render_check.check(da, files)
        self.assertEqual(errs, [])
        mutations = [
            ("CLAUDE.md", lambda t: t.replace("nothing is watching", "all is well"), "nothing is watching"),
            ("CLAUDE.md", lambda t: t + "\nleftover {{PLACEHOLDER}}\n", "unresolved"),
            ("COORDINATION.md", lambda t: t.replace("## Isolation (mc-isolation)", "## Isolation (mc-isolation)\n(degraded)"), "degraded"),
            ("CLAUDE.md", lambda t: t.replace("any root lane or the user may add", "run /workflow-kit:add-module to add"), "add-module"),
            ("PROCESS_DIARY.md", lambda t: t + "\nthe repo has no commit yet\n", "no commit yet"),
            ("state/watched.txt", lambda t: t.replace("BOARD.md", "NOPE.md"), "watched.txt"),
            ("roles/visitor.md", lambda t: t.replace("## Lane identity", "## Something else"), "Lane identity"),
            ("state/evidence/attach-test-2026-10-13.md", lambda t: t.replace("- board.py audit: exit 0.", "- board.py audit: fine."),
             "MECHANICAL_RESULTS"),
        ]
        for key, fn, needle in mutations:
            with self.subTest(mutation=needle):
                bad = dict(files)
                bad[key] = fn(files[key])
                self.assertNotEqual(bad[key], files[key])
                _, _, errs = render_check.check(da, bad)
                self.assertTrue(any(needle in e for e in errs), (needle, errs))


class TestFindingsLiveRun1(Base):
    """Findings of the first live run of /workflow-kit:init: handoff wording, mc-isolation without worktrees, settings
    commands."""

    def render(self, name, **over):
        a = sample(name)
        a.setdefault("trunk", "master")
        a.update(over)
        return kitgen.render(a, os.path.join(PLUGIN, "templates"))

    def handoff(self, files):
        return files["PIPELINE.state.md"].split("## Handoffs", 1)[1].split("## History", 1)[0]

    # ---- finding 2: the wording of the please-confirm bullet
    def test_confirm_wording_by_basis(self):
        base = sample("minimal-brief.json")
        for over, want in (
                ({}, "derived without a user channel"),
                ({"profile_basis": "inferred"}, "derived without a user channel"),
                ({"profile_basis": "brief", "answers": {"stakes": "low (brief)"}}, "derived without a user channel"),
                ({"profile_basis": "asked"}, "derived from your answers"),
                ({"answers": {"stakes": "high (asked)"}}, "derived from your answers")):
            with self.subTest(over=over):
                a = copy.deepcopy(base)
                a.setdefault("trunk", "master")
                a.update(over)
                files, da = kitgen.render(a, os.path.join(PLUGIN, "templates"))
                self.assertTrue(da["_confirm"])
                h = self.handoff(files)
                self.assertIn("- Please confirm (%s): " % want, h)
                other = "derived from your answers" if "without" in want else "derived without a user channel"
                self.assertNotIn(other, h)
                n, nh, errs = render_check.check(da, files)
                self.assertEqual(errs, [])

    # ---- finding 3: mc-isolation degraded only with a worktree lane
    def test_isolation_full_without_worktrees_is_not_degraded(self):
        files, da = self.render("isolation-full-no-worktrees.json")
        pipe = files["PIPELINE.state.md"]
        self.assertRegex(pipe, r"level_by_module: .*mc-isolation: full(?! \(degraded)")
        self.assertNotIn("integrate.py", pipe)
        self.assertNotIn("mc-isolation degraded", pipe)
        self.assertNotIn("integrates by hand", pipe)
        self.assertNotIn("integrates by hand", files["CLAUDE.md"])
        self.assertNotIn("degraded", files["COORDINATION.md"])
        n, nh, errs = render_check.check(da, files)
        self.assertEqual(errs, [])

    def test_isolation_full_with_worktrees_keeps_the_degraded_bullet(self):
        files, da = self.render("many-lane-degraded-registered.json")
        self.assertIn("- mc-isolation degraded (integrate.py; merge-runner agent not shipped): ", self.handoff(files))
        self.assertIn("mc-isolation: full (degraded: integrate.py; merge-runner agent)", files["PIPELINE.state.md"])

    def test_degraded_check_follows_the_worktree_lanes(self):
        files, da = self.render("isolation-full-no-worktrees.json")
        bad = dict(files)
        bad["PIPELINE.state.md"] = files["PIPELINE.state.md"].replace(
            "mc-isolation: full", "mc-isolation: full (degraded: integrate.py; merge-runner agent)", 1)
        self.assertNotEqual(bad["PIPELINE.state.md"], files["PIPELINE.state.md"])
        _, _, errs = render_check.check(da, bad)
        self.assertTrue(any("degraded" in e for e in errs), errs)

    # ---- finding 4: every settings command is `python -P -B`
    def test_settings_hook_uses_p_b(self):
        a = sample("minimal-brief.json")
        a.setdefault("trunk", "master")
        a["preauth"] = [{"row": "session-start-hook", "by": "user"}]
        files, da = kitgen.render(a, os.path.join(PLUGIN, "templates"))
        cfg = json.loads(files["settings.local.json"])
        cmds = [h["command"] for g in cfg["hooks"]["SessionStart"] for h in g["hooks"]]
        self.assertEqual(len(cmds), 1)
        self.assertTrue(cmds[0].startswith("python -P -B "), cmds[0])
        self.assertTrue(cmds[0].endswith("\\tools\\project.py where"))

    @unittest.skipUnless(HAVE_GIT, "git not installed")
    def test_build_check_flags_a_settings_command_without_b(self):
        a = sample("minimal-brief.json")
        a["preauth"] = [{"row": "session-start-hook", "by": "user"}]
        U = self.umbrella()
        code, out, err = gen(self.write_answers(a), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        rc, res = build_check(U)
        self.assertEqual([r["status"] for r in res if r["check"] == "settings-commands"], ["PASS"])
        sp = os.path.join(U, ".claude", "settings.local.json")
        with open(sp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(read(sp).replace("python -P -B ", "python -P "))
        rc, res = build_check(U)
        self.assertEqual([r["status"] for r in res if r["check"] == "settings-commands"], ["FAIL"])

    def _wordings(self, U):
        rc, res = build_check(U)
        return [r["status"] for r in res if r["check"] == "wordings"]

    @unittest.skipUnless(HAVE_GIT, "git not installed")
    def test_wordings_attach_test_doctor_count_is_a_build_time_record(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("minimal-brief.json"), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self._wordings(U), ["PASS"])  # fresh build: exact count
        pipe = os.path.join(U, "state", "PIPELINE.state.md")
        ev = os.path.join(U, "state", "evidence")
        att = os.path.join(ev, sorted(f for f in os.listdir(ev) if f.startswith("attach-test-"))[0])
        orig_pipe, orig_att = read(pipe), read(att)
        n = len(re.findall(r"^  - \{file: ", orig_pipe, flags=re.M))
        self.assertIn("exit 0, %d tool hashes match." % n, orig_att)
        # tools added after the build: the historical bullet still passes
        extra = "  - {file: extra_tool.py, version: 0.1.0, sha256: %s}\n" % ("0" * 64)
        last = list(re.finditer(r"^  - \{file: .*\n", orig_pipe, flags=re.M))[-1]
        with open(pipe, "w", encoding="utf-8", newline="") as fh:
            fh.write(orig_pipe[:last.end()] + extra + orig_pipe[last.end():])
        self.assertEqual(self._wordings(U), ["PASS"])
        # a bullet claiming MORE hashes than the current tool lines fails
        with open(att, "w", encoding="utf-8", newline="") as fh:
            fh.write(orig_att.replace("exit 0, %d tool hashes match." % n, "exit 0, %d tool hashes match." % (n + 5)))
        self.assertEqual(self._wordings(U), ["FAIL"])
        # zero fails, and a missing bullet fails
        with open(att, "w", encoding="utf-8", newline="") as fh:
            fh.write(orig_att.replace("exit 0, %d tool hashes match." % n, "exit 0, 0 tool hashes match."))
        self.assertEqual(self._wordings(U), ["FAIL"])
        with open(att, "w", encoding="utf-8", newline="") as fh:
            fh.write(orig_att.replace("- project.py doctor: exit 0, %d tool hashes match." % n, "- project.py doctor: not run."))
        self.assertEqual(self._wordings(U), ["FAIL"])


@unittest.skipUnless(HAVE_GIT, "git not installed")
class TestFillReading(Base):
    """--fill-reading (init step 7): the generator fills the optional document-only reading section itself."""
    SECTION_B = "<!-- optional: builder document-only reading (begin) -->"
    SECTION_E = "<!-- optional: builder document-only reading (end) -->"

    def fill(self, U, reading, *extra, raw=None):
        p = os.path.join(self.tmp, "reading.json")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(raw if raw is not None else json.dumps(reading))
        self.created_top = tuple(set(self.created_top) | {"reading.json"})
        cp = subprocess.run([sys.executable, "-P", "-B", GEN, "--out", U, "--fill-reading", p] + list(extra), cwd=self.cwd,
                            env=env(), capture_output=True, text=True, encoding="utf-8", errors="replace")
        return cp.returncode, cp.stdout, cp.stderr

    @staticmethod
    def good():
        return {"Q%d" % i: {"answer": "yes", "where": ("section %d" % i) if i % 2 else ("section %d, 10" % i)}
                for i in range(1, 12)}

    def build(self, sample_name):
        U = self.umbrella()
        code, out, err = gen(self.sample_path(sample_name), U, cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        return U, os.path.join(U, "state", "evidence", "attach-test-2026-10-13.md")

    def outside(self, text):
        return text.split(self.SECTION_B, 1)[0], text.split(self.SECTION_E, 1)[1]

    def test_fills_only_the_marked_section_with_and_without_safe_write(self):
        for name, has_sw in (("single-repo-no-worktrees.json", True), ("solo-one-lane.json", False)):  # safe_write.py needs a board or full state protection
            with self.subTest(sample=name):
                U, att = self.build(name)
                self.assertEqual(os.path.isfile(os.path.join(U, "tools", "safe_write.py")), has_sw)
                before = read(att)
                code, out, err = self.fill(U, self.good())
                self.assertEqual(code, 0, out + err)
                after = read(att)
                self.assertNotEqual(before, after)
                self.assertEqual(self.outside(before), self.outside(after), "text outside the marked section changed")
                self.assertIn("| Q1 | yes (section 1) | section 1 |", after)
                self.assertIn("| Q2 | yes (section 2, 10) | section 2, 10 |", after)
                self.assertIsNone(re.search(r"^\| Q\d+ \| NOT RUN", after, flags=re.M))
                self.assertIn("Reader: builder, document-only", after)
                self.assertEqual(len(re.findall(r"^\| \d+ \| .* \| PENDING \| PENDING \| PENDING \| PENDING \|$", after,
                                                flags=re.M)), 11)
                self.assertEqual(os.listdir(os.path.join(U, "state", "evidence")), [os.path.basename(att)])
                log = read(os.path.join(U, "state", "WRITE_LOG.jsonl")) if has_sw else ""
                self.assertEqual(bool(log.strip()), has_sw, "safe_write logs the change when it is installed")
                rc, res = build_check(U)
                self.assertEqual([r for r in res if r["status"] == "FAIL"], [])
                self.created_top = tuple(x for x in self.created_top if x != os.path.basename(U))
                rm(U)

    def test_no_gap_is_recorded_and_reported(self):
        U, att = self.build("minimal-no-preauth.json")
        r = self.good()
        r["Q6"] = {"answer": "no: the subagent table is not in CLAUDE.md"}
        code, out, err = self.fill(U, r)
        self.assertEqual(code, 0, out + err)
        self.assertIn("| Q6 | no: the subagent table is not in CLAUDE.md | - |", read(att))
        self.assertIn("GAP Q6", out)
        rc, res = build_check(U)
        self.assertEqual([r2 for r2 in res if r2["status"] == "FAIL"], [])

    def test_dry_run_writes_nothing(self):
        U, att = self.build("minimal-no-preauth.json")
        before = read(att)
        code, out, err = self.fill(U, self.good(), "--dry-run")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(before, read(att))

    def test_bad_reading_exits_2_and_changes_nothing(self):
        U, att = self.build("minimal-no-preauth.json")
        before = read(att)
        cases = []
        r = self.good()
        del r["Q4"]
        cases.append(("missing Q4", r))
        r = self.good()
        r["Q12"] = {"answer": "yes", "where": "section 1"}
        cases.append(("unknown Q12", r))
        for label, field, value in (("bad where", "where", "sec 1"), ("bad where comma", "where", "section 1,2"),
                                    ("pipe in cell", "answer", "yes | no"), ("not yes/no", "answer", "maybe"),
                                    ("empty gap", "answer", "no:"), ("extra field", "extra", 1)):
            r = self.good()
            r["Q1"][field] = value
            cases.append((label, r))
        r = self.good()
        r["Q1"] = {"answer": "yes"}
        cases.append(("yes without where", r))
        r = self.good()
        r["Q1"] = {"answer": "no: a\nb"}
        cases.append(("multi-line", r))
        for label, r in cases:
            with self.subTest(case=label):
                code, out, err = self.fill(U, r)
                self.assertEqual(code, 2, out + err)
                self.assertEqual(before, read(att))
        code, out, err = self.fill(U, None, raw="{not json")
        self.assertEqual(code, 2)
        self.assertEqual(before, read(att))

    def test_refuses_without_claude_md_or_without_the_section(self):
        U, att = self.build("minimal-no-preauth.json")
        before = read(att)
        t = before.replace(self.SECTION_E, "")
        with open(att, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(t)
        code, out, err = self.fill(U, self.good())
        self.assertEqual(code, 2, out + err)
        self.assertEqual(t, read(att))
        with open(att, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(before)
        os.remove(os.path.join(U, "CLAUDE.md"))
        code, out, err = self.fill(U, self.good())
        self.assertEqual(code, 2, out + err)
        self.assertIn("CLAUDE.md", err)
        self.assertEqual(before, read(att))

    def test_answers_is_required_except_with_fill_reading(self):
        U = self.umbrella()
        cp = subprocess.run([sys.executable, "-P", "-B", GEN, "--out", U], cwd=self.cwd, env=env(), capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
        self.assertEqual(cp.returncode, 2, cp.stdout + cp.stderr)
        self.assertFalse(os.path.exists(U))
        U2, att = self.build("minimal-no-preauth.json")
        code, out, err = self.fill(U2, self.good(), self.sample_path("minimal-brief.json"))
        self.assertEqual(code, 2, out + err)

    def test_a_changed_file_is_refused_by_the_compare_and_swap(self):
        sys.path.insert(0, os.path.join(PLUGIN, "generator"))
        import build_project as bp
        for name in ("single-repo-no-worktrees.json", "minimal-no-preauth.json"):
            with self.subTest(sample=name):
                U, att = self.build(name)
                with open(att, "rb") as fh:
                    sha_old = hashlib.sha256(fh.read()).hexdigest()
                with open(att, "a", encoding="utf-8", newline="\n") as fh:
                    fh.write("\nsomeone else edited this\n")
                err = bp.cas_replace(U, att, "x\n", sha_old)
                self.assertTrue(err, "a stale sha must be refused")
                self.assertTrue(read(att).endswith("someone else edited this\n"))
                self.created_top = tuple(x for x in self.created_top if x != os.path.basename(U))
                rm(U)


class TestToolsReferenced(Base):
    """The field bug: documents named tools (tripwire.py, safe_write.py, board_add.py, inbox.py) the project never installed, and
    a board nobody could write. Tool sets follow the levels; the text follows the installed tools."""
    TDIR = os.path.join(PLUGIN, "templates")
    NEW = ("small-team-lite-board.json", "solo-no-board.json", "coordination-lite-protection-lite.json")
    BOARD_TOOLS = ["board.py", "board_add.py", "board_apply.py", "inbox.py", "safe_write.py"]
    PROT_TOOLS = ["safe_write.py", "run_once.py", "scratch_audit.py", "tripwire.py", "guard.py"]

    def render(self, name, **over):
        a = sample(name)
        a.setdefault("trunk", "master")
        a.update(over)
        return kitgen.render(a, self.TDIR)

    def test_kit_json_tool_list_is_the_manifest(self):
        with open(os.path.join(self.TDIR, "tools", "MANIFEST.json"), encoding="utf-8") as fh:
            man = sorted(t["file"] for t in json.load(fh)["tools"])
        self.assertEqual(sorted(kitgen.KIT["tools"]["all"]), man)
        self.assertEqual(len(man), 11)
        used = set(kitgen.KIT["tools"]["core"]) | {f for lv in kitgen.KIT["tools"]["by_module"].values()
                                                   for fs in lv.values() for f in fs}
        self.assertLessEqual(used, set(man))

    def test_tool_sets_follow_the_levels(self):
        def tools(coord, prot):
            a = kitgen.derive(dict(sample("minimal-brief.json"), trunk="master"))
            a["levels"] = dict(a["levels"], **{"mc-coordination": coord, "vr-state-protection": prot})
            return set(kitgen.tool_files(a))
        core = {"projectroot.py", "project.py"}
        for coord in ("lite", "full"):  # lite and full coordination install the same tools: a board nobody can write is not a board
            self.assertEqual(tools(coord, "n/a"), core | set(self.BOARD_TOOLS), coord)
            self.assertEqual(tools(coord, "lite"), core | set(self.BOARD_TOOLS), coord)
            self.assertEqual(tools(coord, "full"), core | set(self.BOARD_TOOLS) | set(self.PROT_TOOLS), coord)
        self.assertEqual(tools("n/a", "n/a"), core)
        self.assertEqual(tools("n/a", "lite"), core)
        self.assertEqual(tools("n/a", "full"), core | set(self.PROT_TOOLS))

    def test_only_full_coordination_has_the_board_writer_agent(self):
        for name, agent in (("small-team-lite-board.json", False), ("solo-no-board.json", False),
                            ("single-repo-no-worktrees.json", True)):
            files, a = self.render(name)
            self.assertEqual("agents/board-writer.md" in files, agent, name)
            sec4 = files["CLAUDE.md"].split("## 4.", 1)[1].split("## 5.", 1)[0]
            self.assertEqual("board-writer" in sec4, agent, name)

    def test_every_sample_names_only_installed_tools(self):
        for name in ALL_SAMPLES:
            with self.subTest(sample=name):
                files, a = self.render(name)
                self.assertEqual(render_check.check_tools_referenced(a, files), [])
                have = set(kitgen.tool_files(a))
                for fn, txt in files.items():
                    for tool, exempt in render_check.tool_mentions(txt):
                        self.assertTrue(tool in have or exempt, "%s names %s" % (fn, tool))

    def test_every_coordination_and_protection_combination_renders_clean(self):
        for coord in ("n/a", "lite", "full"):
            for prot in ("n/a", "lite", "full"):
                with self.subTest(coordination=coord, protection=prot):
                    a = sample("minimal-brief.json")
                    a["levels"].update({"mc-coordination": coord, "vr-state-protection": prot})
                    a.pop("profile", None)
                    a["declined"] = [m for m in ("mc-coordination", "vr-state-protection") if a["levels"][m] == "n/a"] + ["qk-standards"]
                    a["scheduler"] = {"authorized": "yes"}  # exercises the unavailable-without-tripwire handoff too
                    files, da = self.render("minimal-brief.json", **{k: a[k] for k in ("levels", "declined", "scheduler")})
                    n, nh, errs = render_check.check(da, files)
                    self.assertEqual(errs, [])
                    self.assertEqual("state/BOARD.md" in files, coord != "n/a")

    def test_new_samples_are_the_levels_they_claim(self):
        lite = {"mc-isolation": "lite", "mc-coordination": "lite", "vr-verification": "lite"}
        self.assertEqual({n: sample(n)["levels"] for n in self.NEW}, {
            "small-team-lite-board.json": dict(lite, **{"vr-state-protection": "n/a"}),
            "solo-no-board.json": {"mc-isolation": "n/a", "mc-coordination": "n/a", "vr-verification": "lite",
                                   "vr-state-protection": "n/a"},
            "coordination-lite-protection-lite.json": dict(lite, **{"vr-state-protection": "lite"})})
        files, a = self.render("small-team-lite-board.json")
        self.assertEqual(a["profile"], "small-team")
        self.assertFalse(any(l["kind"] == "standards" for l in a["lanes"]))
        self.assertEqual([l["name"] for l in a["lanes"] if l["mode"] == "worktree"], ["app"])

    def test_no_tripwire_wording_by_hand(self):
        for name in ("small-team-lite-board.json", "coordination-lite-protection-lite.json"):
            files, a = self.render(name)
            cm = files["CLAUDE.md"]
            sec = lambda n, m: cm.split("## %d." % n, 1)[1].split("## %d." % m, 1)[0]
            self.assertIn("look for `state\\ALERT.txt` by hand", sec(9, 10), name)
            self.assertIn("no tripwire is installed", sec(8, 9), name)
            self.assertIn("nothing is watching", sec(8, 9), name)
            for fn in ("COORDINATION.md", "roles/devops.md", "roles/visitor.md", "state/watched.txt", "state/live_paths.regex"):
                for tool in ("tripwire.py", "guard.py", "run_once.py", "scratch_audit.py"):
                    self.assertNotIn(tool, files[fn], (name, fn, tool))
            self.assertIn("`safe_write.py` / `board_apply.py` / `board_add.py`", cm)  # the board write path exists at lite
            self.assertIn("inbox.py drop", cm)

    def test_no_board_means_no_board_text_or_files(self):
        files, a = self.render("solo-no-board.json")
        self.assertNotIn("state/BOARD.md", files)
        self.assertNotIn("state/BOARD_ARCHIVE.md", files)
        self.assertNotIn("agents/board-writer.md", files)
        cm = files["CLAUDE.md"]
        self.assertIn("Request board: not installed", cm)
        self.assertIn("Inbox: none installed", cm)
        self.assertIn("No state-write tool is installed", cm)
        self.assertNotIn("BOARD.md", cm)
        for fn, txt in files.items():
            for tool, exempt in render_check.tool_mentions(txt):
                if tool not in ("project.py", "projectroot.py"):
                    self.assertTrue(exempt, (fn, tool))  # only `<tool>.py: not installed` lines (the attach-test bullets)
        self.assertIn("Not installed", files["COORDINATION.md"])
        self.assertEqual(files["state/watched.txt"].count("BOARD.md"), 0)
        self.assertNotIn("BOARD", files["PIPELINE.state.md"].split("tools:", 1)[1].split("components:", 1)[0])

    def test_negative_checks_fire_and_the_phrase_exempts(self):
        files, a = self.render("small-team-lite-board.json")
        self.assertEqual(render_check.check_tools_referenced(a, files), [])
        bad = dict(files, **{"CLAUDE.md": files["CLAUDE.md"] + "\nrun `python -P x\\tools\\tripwire.py --check` first\n"})
        errs = render_check.check_tools_referenced(a, bad)
        self.assertTrue(any("tripwire.py" in e for e in errs), errs)
        for phrase in ("tripwire.py (not installed)", "tripwire.py: not installed"):
            ok = dict(files, **{"CLAUDE.md": files["CLAUDE.md"] + "\nthe %s here\n" % phrase})
            self.assertEqual(render_check.check_tools_referenced(a, ok), [], phrase)
        near = dict(files, **{"CLAUDE.md": files["CLAUDE.md"] + "\ntripwire.py is not installed\n"})  # not the defined phrase
        self.assertNotEqual(render_check.check_tools_referenced(a, near), [])
        glued = dict(files, **{"CLAUDE.md": files["CLAUDE.md"] + "\nmy_board.py and guard.pyc\n"})  # other names are not kit tools
        self.assertEqual(render_check.check_tools_referenced(a, glued), [])
        files2, a2 = self.render("solo-no-board.json")
        stray = dict(files2, **{"state/BOARD.md": "x"})
        self.assertTrue(any("BOARD.md" in e for e in render_check.check_tools_referenced(a2, stray)))

    @unittest.skipUnless(HAVE_GIT, "git not installed")
    def test_build_check_tools_referenced_on_a_built_project(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("small-team-lite-board.json"), U, "--git", "init", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        rc, res = build_check(U)
        self.assertEqual([r["status"] for r in res if r["check"] == "tools-referenced"], ["PASS"])
        self.assertEqual([r for r in res if r["status"] == "FAIL"], [])
        self.assertEqual(sorted(f for f in os.listdir(os.path.join(U, "tools")) if f.endswith((".py", ".json"))),
                         sorted(self.BOARD_TOOLS + ["MANIFEST.json", "project.py", "projectroot.py"]))
        for rel, add in (("state/evidence/x.md", "see tripwire.py --check\n"), ("repo/COORDINATION.md", "run guard.py now\n")):
            p = os.path.join(U, *rel.split("/"))
            before = read(p) if os.path.exists(p) else ""
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(before + add)
            rc, res = build_check(U)
            fails = [r for r in res if r["status"] == "FAIL" and r["check"] == "tools-referenced"]
            self.assertEqual(len(fails), 1, rel)
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(before + add.replace(".py", ".py (not installed)", 1))
            rc, res = build_check(U)
            self.assertEqual([r["status"] for r in res if r["check"] == "tools-referenced"], ["PASS"], rel)


class TestBoardReader(Base):
    """Any request/text board comes with the board reader (tools\\board.py)."""
    TDIR = os.path.join(PLUGIN, "templates")

    def render(self, name, **over):
        a = sample(name)
        a.setdefault("trunk", "master")
        a.update(over)
        return kitgen.render(a, self.TDIR)

    def test_render_check_flags_a_board_without_the_reader(self):
        for name in ("small-team-lite-board.json", "three-lane-standards.json", "coordination-lite-protection-lite.json"):
            files, a = self.render(name)
            self.assertEqual([e for e in render_check.check_tools_referenced(a, files) if "board reader" in e], [], name)
        files, a = self.render("small-team-lite-board.json")
        # a text board named differently, or recognised by its header, still needs board.py
        extra = dict(files, **{"state/TESTBOARD.md": "| ID | Name |\n|---|---|\n"})
        hdr = dict(files, **{"state/notes.md": "| ID | Name | From |\n|---|---|---|\n"})
        saved = render_check.tool_files
        try:
            render_check.tool_files = lambda a_: [t for t in saved(a_) if t != "board.py"]
            for case in (extra, hdr):
                self.assertTrue(any("board reader" in e for e in render_check.check_tools_referenced(a, case)))
        finally:
            render_check.tool_files = saved
        # archives are not boards
        arch = dict(files, **{"state/OLD_ARCHIVE.md": "| ID | Name |\n"})
        self.assertEqual([e for e in render_check.check_tools_referenced(a, arch) if "board reader" in e], [])

    @unittest.skipUnless(HAVE_GIT, "git not installed")
    def test_build_check_flags_a_built_board_without_the_reader(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("small-team-lite-board.json"), U, "--git", "init", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        rc, res = build_check(U)
        self.assertEqual([r["status"] for r in res if r["check"] == "board-reader"], ["PASS"])
        bp = os.path.join(U, "tools", "board.py")
        hold = bp + ".held"
        os.replace(bp, hold)
        try:
            rc, res = build_check(U)
            self.assertEqual([r["status"] for r in res if r["check"] == "board-reader"], ["FAIL"])
        finally:
            os.replace(hold, bp)
        # a stray text board recognised by its header also needs the reader; archives do not count
        with open(os.path.join(U, "state", "NOTES.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("| ID | Name |\n|---|---|\n")
        os.replace(bp, hold)
        try:
            rc, res = build_check(U)
            self.assertEqual([r["status"] for r in res if r["check"] == "board-reader"], ["FAIL"])
        finally:
            os.replace(hold, bp)

    @unittest.skipUnless(HAVE_GIT, "git not installed")
    def test_no_coordination_means_no_board_and_no_requirement(self):
        U = self.umbrella()
        code, out, err = gen(self.sample_path("solo-no-board.json"), U, "--git", "init", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        self.assertFalse(os.path.exists(os.path.join(U, "tools", "board.py")))
        rc, res = build_check(U)
        self.assertEqual([r["status"] for r in res if r["check"] == "board-reader"], ["PASS"])


@unittest.skipUnless(HAVE_GIT, "git not installed")
class TestRenderDiff(Base):
    """generator/render_diff.py: the upgrade report for an existing project; it never writes into the project."""
    RD = os.path.join(PLUGIN, "generator", "render_diff.py")

    def rd(self, U, *extra):
        cp = subprocess.run([sys.executable, "-P", "-B", self.RD, U] + list(extra), cwd=self.cwd, env=env(), capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
        return cp.returncode, cp.stdout, cp.stderr

    def built(self, name):
        U = self.umbrella()
        code, out, err = gen(self.sample_path(name), U, "--git", "none", cwd=self.cwd)
        self.assertEqual(code, 0, out + err)
        return U

    @staticmethod
    def statuses(out):
        return {m.group(2): m.group(1) for m in re.finditer(
            r"^(identical|differs|only-in-new|only-in-project|skipped)\s+(\S+)", out, flags=re.M)}

    def test_fresh_projects_are_identical_and_nothing_is_written(self):
        for name in ("small-team-lite-board.json", "solo-no-board.json", "many-lane-degraded-registered.json",
                     "coordination-lite-protection-lite.json"):
            with self.subTest(sample=name):
                U = self.built(name)
                before = tree_hash(U)
                code, out, err = self.rd(U)
                self.assertEqual(code, 0, out + err)
                self.assertEqual(before, tree_hash(U), "the report must not touch the project")
                st = self.statuses(out)
                self.assertEqual({k: v for k, v in st.items() if v not in ("identical", "skipped")}, {}, out)
                self.assertEqual(st["CLAUDE.md"], "identical")
                self.assertIn("unedited locally", re.search(r"^identical\s+CLAUDE.md.*$", out, flags=re.M).group(0))
                self.assertEqual(st["state/PIPELINE.state.md"], "skipped")
                self.assertIn("tools/project.py", st)
                rm(U)
                self.created_top = tuple(x for x in self.created_top if x != os.path.basename(U))

    def test_a_locally_edited_claude_md_is_reported(self):
        U = self.built("small-team-lite-board.json")
        with open(os.path.join(U, "CLAUDE.md"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("- my own local rule\n")
        before = tree_hash(U)
        code, out, err = self.rd(U)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(before, tree_hash(U))
        line = re.search(r"^differs\s+CLAUDE.md.*$", out, flags=re.M).group(0)
        self.assertIn("LOCALLY EDITED", line)
        self.assertIn("--- project/CLAUDE.md", out)
        self.assertRegex(out, r"(?m)^    -- my own local rule$")  # diff line "-" + project text "- my own local rule"
        st = self.statuses(out)
        self.assertEqual(st["CLAUDE.md"], "differs")
        self.assertEqual(st["repo/COORDINATION.md"], "identical")

    def test_an_old_project_missing_the_new_tools_reports_them(self):
        U = self.built("small-team-lite-board.json")
        for f in ("board_add.py", "board_apply.py", "inbox.py", "safe_write.py"):  # what the pre-fix generator installed at lite
            os.remove(os.path.join(U, "tools", f))
        code, out, err = self.rd(U)
        self.assertEqual(code, 0, out + err)
        st = self.statuses(out)
        for f in ("board_add.py", "board_apply.py", "inbox.py", "safe_write.py"):
            self.assertEqual(st["tools/" + f], "only-in-new", f)
        self.assertEqual(st["tools/board.py"], "identical")

    def test_an_edited_tool_and_a_stray_charter_are_reported(self):
        U = self.built("small-team-lite-board.json")
        with open(os.path.join(U, "tools", "board.py"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("# local edit\n")
        with open(os.path.join(U, ".claude", "roles", "stale.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("x\n")
        code, out, err = self.rd(U)
        self.assertEqual(code, 0, out + err)
        st = self.statuses(out)
        self.assertEqual(st["tools/board.py"], "differs")
        self.assertIn("LOCALLY EDITED", re.search(r"^differs\s+tools/board.py.*$", out, flags=re.M).group(0))
        self.assertEqual(st[".claude/roles/stale.md"], "only-in-project")

    def test_unreadable_state_exits_2(self):
        U = self.umbrella()
        os.makedirs(U)
        code, out, err = self.rd(U)
        self.assertEqual(code, 2, out + err)
        self.assertIn("PIPELINE.state.md", err)
        U2 = self.built("solo-no-board.json")
        p = os.path.join(U2, "state", "PIPELINE.state.md")
        broken = read(p).replace("lanes: ", "lanez: ", 1)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(broken)
        code, out, err = self.rd(U2)
        self.assertEqual(code, 2, out + err)
        self.assertIn("lanes", err)


if __name__ == "__main__":
    unittest.main(verbosity=1, warnings="ignore")
