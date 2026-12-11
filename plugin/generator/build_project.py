#!/usr/bin/env python
r"""build_project.py - the deterministic project generator (the deterministic work of the init skill as code; one source of truth).

usage:  python -P -B build_project.py ANSWERS.json --out <U> [--plugin-root DIR] [--git {none,init,commit}] [--dry-run]
        python -P -B build_project.py --out <U> --fill-reading READING.json [--dry-run]      (no ANSWERS: see below)

ANSWERS.json is the answers/brief schema of plugin\tests\samples\*.json (minimal-brief.json shows the minimum; `root` is
taken from --out, `date` defaults to today, `trunk` is detected when git is used and none is named). The generator
  * validates the answers against the contract vocabularies (exit 2 with a precise message, nothing written),
  * derives every value the builder has no user channel for (contract 2.4 R1-R16, incl. the `Please confirm` bullet),
  * renders every template (kitgen.py) into <U>, copies tools\ byte-exact (hashes from MANIFEST.json go to
    PIPELINE.state.md), writes the state files and the attach-test evidence file,
  * with --git init|commit: git init of repo\, state\, tools\ (trunk detected, LOCAL settings only, core.autocrlf=false,
    .gitattributes `* -text`), the initial commits ONLY when the answers hold the `initial-commit` preauth row (or --git
    commit forces it) and `git worktree add` for the worktree lanes afterwards,
  * runs the mechanical self-checks (doctor, where, board audit/mine, tripwire --check, a wrong --expect-sha refused, an
    outside-root path refused, inbox drop/list/plan/done on a probe) and writes their REAL results into
    state\evidence\attach-test-<date>.md (PENDING until each ran; a failing check is written as FAIL and the exit is 1),
  * prints the Handoffs summary: what the user still has to do.
--fill-reading READING.json works on an ALREADY BUILT project (--out) and takes no ANSWERS.json: it fills the optional
`builder document-only reading` section of state\evidence\attach-test-<date>.md (init step 7) from {"Q1": {"answer":
"yes", "where": "section 1"}, ... "Q11": ...}, rewriting only the marked section through the shipped safe_write.py (a
compare-and-swap logged in state\WRITE_LOG.jsonl; an equivalent in-process compare-and-swap when safe_write.py is not
installed), then re-checks the section. Exit 0 filled and checked | 1 the re-check or the write failed | 2 bad input.
It never touches git global/system config, ~\.claude, environment variables, settings outside <U> or scheduled tasks, and
refuses to write outside <U> (the one exception, creating missing PARENT folders of <U>, needs the `create-parent-folder`
preauth row in the answers). --git defaults to `init`. --plugin-root supplies templates\ and templates\tools\ (kit.json is
always the generator's own generator\data\kit.json).
Exit: 0 built and every self-check passed | 1 a self-check or a git step failed | 2 bad input (nothing written) |
      3 <U> already holds a workflow-kit project or kit files: use /workflow-kit:audit.
Python >= 3.11, standard library only.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kitgen  # noqa: E402

KIT = kitgen.KIT
COMMIT_MSG = "Initial commit (workflow-kit scaffold)"
KIT_TOP = ("CLAUDE.md", ".claude", "repo", "state", "tools")


class Bad(Exception):
    def __init__(self, msg, code=2):
        Exception.__init__(self, msg)
        self.code = code


def inside(U, path):
    """True when `path` resolves inside (or equal to) the umbrella."""
    p, u = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(U))
    return p == u or p.startswith(u + os.sep)


class Writer:
    """Every write of the generator goes through here; a path outside <U> is a bug and aborts."""

    def __init__(self, U):
        self.U = U
        self.written = []

    def path(self, rel):
        p = os.path.join(self.U, *rel.split("/"))
        if not inside(self.U, p):
            raise Bad("internal: refusing to write outside the umbrella: %s" % p, 1)
        return p

    def mkdir(self, rel):
        os.makedirs(self.path(rel), exist_ok=True)

    def put(self, rel, text):
        p = self.path(rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p):
            raise Bad("internal: refusing to overwrite %s" % p, 1)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        self.written.append(rel)

    def copy(self, src, rel):
        p = self.path(rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p):
            raise Bad("internal: refusing to overwrite %s" % p, 1)
        shutil.copyfile(src, p)
        self.written.append(rel)


def clean_env():
    e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_WHO", "KIT_PROJECT_ROOT", "PYTHONSAFEPATH")}
    e.update({"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "GIT_TERMINAL_PROMPT": "0"})
    return e


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, env=clean_env(), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout + p.stderr).strip()


def git(path, *args):
    """git with the safe.directory exception on the command line only (nothing is configured)."""
    return run(["git", "-c", "safe.directory=*", "-C", path] + list(args))


def git_ok(path, *args):
    code, out = git(path, *args)
    if code != 0:
        raise Bad("git %s failed in %s: %s" % (" ".join(args), path, out[:300]), 1)
    return out


def py(U, tool, *args, cwd=None):
    return run([sys.executable, "-P", "-B", os.path.join(U, "tools", tool)] + list(args), cwd=cwd)


def default_branch():
    """What `git init` would name the trunk here (read-only; init.defaultBranch, else git's own default)."""
    code, out = run(["git", "config", "--get", "init.defaultBranch"])
    return out.strip() if code == 0 and out.strip() else "master"


def layout(key, a):
    """Map a rendered-file key of kitgen.render to its target paths (relative to <U>, forward slashes)."""
    if key in ("CLAUDE.md", "PIPELINE.state.md"):
        return [key] if key == "CLAUDE.md" else ["state/PIPELINE.state.md"]
    if key in ("COORDINATION.md", "PROCESS_DIARY.md"):
        return ["repo/" + key]
    if key == "project-README.md":
        return ["repo/README.md"]
    if key == "settings.local.json":
        return [".claude/settings.local.json"]
    if key.startswith("state/"):
        return [key]
    if key.startswith("roles/"):
        return [".claude/" + key]
    if key.startswith("agents/"):
        return [".claude/" + key]
    if key.startswith("repo-docs/"):
        name = key[len("repo-docs/"):]
        if name == ".gitattributes":
            return ["repo/.gitattributes", "state/.gitattributes", "tools/.gitattributes"]
        m = {".gitignore (repo\\)": "repo/.gitignore", ".gitignore (state\\) allowlist": "state/.gitignore",
             ".gitignore (tools\\) allowlist": "tools/.gitignore"}
        return [m[name]] if name in m else ["repo/" + name]
    raise Bad("internal: no target for rendered file %r" % key, 1)


def one_newline(text):
    return text if text == "" else text.rstrip("\n") + "\n"


# ------------------------------------------------------------------ --fill-reading (init step 7)
READ_BEGIN = "<!-- optional: builder document-only reading (begin) -->"
READ_END = "<!-- optional: builder document-only reading (end) -->"
QKEYS = ["Q%d" % i for i in range(1, 12)]
WHERE_RE = re.compile(r"section \d+(, \d+)*")


def reading_cells(raw):
    """Validate READING.json (already parsed) and return {Qn: (cell2, cell3)}; raises Bad (exit 2) listing every problem."""
    if not isinstance(raw, dict):
        raise Bad('READING.json must hold one JSON object {"Q1": {"answer": ..., "where": ...}, ... "Q11": ...}')
    errs = []
    for k in raw:
        if k not in QKEYS:
            errs.append("unknown key %r (allowed: Q1..Q11)" % (k,))
    for k in QKEYS:
        if k not in raw:
            errs.append("%s is missing (all of Q1..Q11 are required)" % k)
    cells = {}
    for k in QKEYS:
        v = raw.get(k)
        if v is None:
            continue
        if not isinstance(v, dict) or set(v) - {"answer", "where"} or "answer" not in v:
            errs.append('%s must be {"answer": ..., "where": ...}' % k)
            continue
        ans, where = v.get("answer"), v.get("where")
        if (not isinstance(ans, str) or re.search(r"[\r\n\t\x00|]", ans) or len(ans) > 300
                or not (ans == "yes" or (ans.startswith("no: ") and ans[4:].strip()))):
            errs.append("%s.answer %r must be `yes` or `no: <what is missing>` (single line, no `|`)" % (k, ans))
            continue
        if ans == "yes":
            if not isinstance(where, str) or not WHERE_RE.fullmatch(where):
                errs.append("%s.where %r must look like `section 3` or `section 3, 5`" % (k, where))
                continue
            cells[k] = ("yes (%s)" % where, where)
        else:
            if where is not None and (not isinstance(where, str) or not (WHERE_RE.fullmatch(where) or where == "-")):
                errs.append("%s.where %r must be `section N[, M]` or `-`" % (k, where))
                continue
            cells[k] = (ans, where or "-")
    if errs:
        raise Bad("READING.json: %d problem(s):\n  - %s" % (len(errs), "\n  - ".join(errs)))
    return cells


def apply_reading(text, cells):
    """Rewrite ONLY the rows between the two marker comments; everything else stays byte-identical. Raises Bad (exit 2)."""
    if text.count(READ_BEGIN) != 1 or text.count(READ_END) != 1 or text.index(READ_BEGIN) > text.index(READ_END):
        raise Bad("the attach-test file has no intact `builder document-only reading` section (both marker comments, once "
                  "each); nothing was written")
    i = text.index(READ_BEGIN) + len(READ_BEGIN)
    j = text.index(READ_END)
    seg = text[i:j]
    if "Reader: builder, document-only" not in seg:
        raise Bad("the reading section lost its `Reader: builder, document-only` line; nothing was written")
    seen = []

    def row(m):
        seen.append(m.group(1))
        c2, c3 = cells["Q" + m.group(1)]
        return "| Q%s | %s | %s |" % (m.group(1), c2, c3)
    new = re.sub(r"^\| Q(\d+) \| .*? \| .*? \|[ \t]*$", row, seg, flags=re.M)
    if seen != [str(n) for n in range(1, 12)]:
        raise Bad("the reading section does not hold exactly the rows Q1..Q11; nothing was written")
    return text[:i] + new + text[j:]


def check_reading(text):
    """The cheap attach-test re-check (the document-only part of build_check): markers, rows Q1..Q11, cell formats."""
    errs = []
    if text.count(READ_BEGIN) != 1 or text.count(READ_END) != 1:
        return ["marker comments missing or doubled"]
    seg = text.split(READ_BEGIN, 1)[1].split(READ_END, 1)[0]
    if "Reader: builder, document-only" not in seg:
        errs.append("`Reader: builder, document-only` line missing")
    rows = re.findall(r"^\| Q(\d+) \| (.*?) \|", seg, flags=re.M)
    if [r[0] for r in rows] != [str(i) for i in range(1, 12)]:
        errs.append("rows Q1..Q11 not all present")
    for q, cell in rows:
        if not (cell == "NOT RUN" or re.match(r"yes \(section \d+(, \d+)*\)$|no: .+", cell)):
            errs.append("Q%s cell %r" % (q, cell))
    if "{{" in text:
        errs.append("leftover {{ in the file")
    if len(re.findall(r"^\| \d+ \| .* \| (?:PASS|FAIL|PENDING) \|$", text, flags=re.M)) != 11:
        errs.append("the chat-half table of questions 1..11 is damaged")
    if "- project.py doctor: exit 0, " not in text:
        errs.append("the mechanical bullets are damaged")
    return errs


def cas_replace(U, path, new_text, expect_sha, who="builder"):
    """Write `new_text` to `path` only if its sha256 still equals `expect_sha`. Through the shipped tools\\safe_write.py when
    installed (backup + WRITE_LOG), else the same compare-and-swap here (temp file + os.replace + read-back).
    Returns an error string or None."""
    import hashlib
    import tempfile
    if os.path.isfile(os.path.join(U, "tools", "safe_write.py")):
        fd, tmp = tempfile.mkstemp(suffix=".txt")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(new_text)
            code, out = py(U, "safe_write.py", "replace", path, "--from", tmp, "--expect-sha", expect_sha, "--who", who,
                           "--note", "init step 7: document-only reading")
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass
        return None if code == 0 else "safe_write.py replace exit %d: %s" % (code, out[-300:])
    with open(path, "rb") as fh:
        if hashlib.sha256(fh.read()).hexdigest() != expect_sha:
            return "the file changed since it was read (compare-and-swap refused)"
    tmp = path + ".tmp-fill-reading"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new_text)
    os.replace(tmp, path)
    with open(path, encoding="utf-8", newline="") as fh:
        return None if fh.read() == new_text else "read-back differs from what was written"


def fill_reading(args):
    import hashlib
    U = os.path.abspath(args.out)
    if args.answers:
        raise Bad("--fill-reading works on an already built project and takes no ANSWERS.json")
    if not os.path.isfile(os.path.join(U, "CLAUDE.md")):
        raise Bad("%s holds no CLAUDE.md: --fill-reading needs a built project (nothing was written)" % U)
    try:
        with open(args.fill_reading, encoding="utf-8-sig") as fh:
            raw = json.load(fh)
    except OSError as e:
        raise Bad("cannot read %s: %s" % (args.fill_reading, e))
    except ValueError as e:
        raise Bad("%s is not valid JSON: %s" % (args.fill_reading, e))
    cells = reading_cells(raw)
    evd = os.path.join(U, "state", "evidence")
    names = sorted(f for f in os.listdir(evd) if re.fullmatch(r"attach-test-\d{4}-\d{2}-\d{2}\.md", f)) if os.path.isdir(evd) else []
    if not names:
        raise Bad("no state\\evidence\\attach-test-<date>.md in %s (nothing was written)" % U)
    path = os.path.join(evd, names[-1])
    with open(path, "rb") as fh:
        before = fh.read()
    text = before.decode("utf-8")
    pre = check_reading(text)
    if pre:
        raise Bad("the attach-test file is damaged before the change (%s); nothing was written" % "; ".join(pre))
    new = apply_reading(text, cells)
    post = check_reading(new)
    if post:
        raise Bad("internal: the filled section fails its re-check (%s); nothing was written" % "; ".join(post), 1)
    n_no = sum(1 for c in cells.values() if c[0].startswith("no"))
    if args.dry_run:
        print("dry run: would fill %d rows of %s (%d `no:` gaps); nothing written" % (len(cells), path, n_no))
        return 0
    err = cas_replace(U, path, new, hashlib.sha256(before).hexdigest())
    if err:
        print("build_project: could not write the reading: %s" % err, file=sys.stderr)
        return 1
    with open(path, encoding="utf-8", newline="") as fh:
        again = check_reading(fh.read())
    if again:
        print("build_project: re-check of %s FAILED: %s" % (path, "; ".join(again)), file=sys.stderr)
        return 1
    print("filled the document-only reading in %s: %d rows, %d `no:` gap(s); re-check PASS" % (path, len(cells), n_no))
    for q in QKEYS:
        if cells[q][0].startswith("no"):
            print("  GAP %s: %s" % (q, cells[q][0]))
    return 0


# ------------------------------------------------------------------ preflight (nothing is written here)
def preflight(args):
    try:
        with open(args.answers, encoding="utf-8") as fh:
            a0 = json.load(fh)
    except OSError as e:
        raise Bad("cannot read %s: %s" % (args.answers, e))
    except ValueError as e:
        raise Bad("%s is not valid JSON: %s" % (args.answers, e))
    errs = kitgen.validate(a0)
    if errs:
        raise Bad("%s: %d problem(s):\n  - %s" % (args.answers, len(errs), "\n  - ".join(errs)))
    notes = []
    U = os.path.abspath(args.out)
    if os.path.splitdrive(U)[1] in ("\\", "/", ""):
        raise Bad("--out must be a folder, not a drive root: %s" % U)
    if a0.get("root") and os.path.normcase(os.path.abspath(a0["root"])) != os.path.normcase(U):
        notes.append("answers root %s ignored: --out %s is the umbrella" % (a0["root"], U))
    a0["root"] = U
    if not a0.get("date"):
        a0["date"] = datetime.date.today().isoformat()
        notes.append("date not given: today (%s)" % a0["date"])
    # existing project / kit files (idempotence rule of the init skill)
    if os.path.exists(U):
        if not os.path.isdir(U):
            raise Bad("--out %s exists and is not a folder" % U)
        if os.path.isfile(os.path.join(U, "state", "PIPELINE.state.md")):
            raise Bad("%s is already a workflow-kit project (state\\PIPELINE.state.md exists): use /workflow-kit:audit, "
                      "/workflow-kit:upgrade or /workflow-kit:add-module; nothing was written." % U, 3)
        have = [n for n in os.listdir(U) if n in KIT_TOP or n.startswith("wt-")]
        if have:
            raise Bad("%s already holds kit files (%s): refusing to write over them; use /workflow-kit:audit or pick an "
                      "empty folder; nothing was written." % (U, ", ".join(sorted(have))), 3)
    # missing parents: the one write outside <U>, only with the create-parent-folder preauth row (contract 1.3)
    parents, p = [], os.path.dirname(U)
    while p and not os.path.exists(p) and os.path.dirname(p) != p:
        parents.append(p)
        p = os.path.dirname(p)
    parents.reverse()
    if parents and not any(r.get("row") == "create-parent-folder" for r in a0.get("preauth", [])):
        raise Bad("%s has missing parent folder(s) (%s) and the answers hold no `create-parent-folder` preauth row: "
                  "refusing to write outside the umbrella; nothing was written." % (U, ", ".join(parents)))
    a0["parents_created"] = parents
    # git / python availability
    if sys.version_info < (3, 11):
        raise Bad("Python >= 3.11 is required (this is %s)" % sys.version.split()[0])
    if args.git != "none" and not shutil.which("git"):
        raise Bad("--git %s needs git on PATH (use --git none)" % args.git)
    # --git commit forces the initial-commit row (decided by the user's flag)
    pre = a0.setdefault("preauth", [])
    if args.git == "commit" and not any(r.get("row") == "initial-commit" for r in pre):
        pre.append({"row": "initial-commit", "by": "user"})
        notes.append("--git commit: preauth row initial-commit recorded (by user)")
    has_commit_row = any(r.get("row") == "initial-commit" for r in pre)
    a0["_commit_made"] = args.git == "commit" or (args.git == "init" and has_commit_row)
    trunk_named = bool(a0.get("trunk"))
    if not trunk_named:
        a0["trunk"] = default_branch()
        notes.append("trunk not named: %s (%s)" % (a0["trunk"], "detected after git init" if args.git != "none"
                                                    else "git's default; --git none"))
    tdir = os.path.join(os.path.abspath(args.plugin_root), "templates")
    if not os.path.isfile(os.path.join(tdir, "tools", "MANIFEST.json")):
        raise Bad("--plugin-root %s holds no templates\\tools\\MANIFEST.json" % args.plugin_root)
    files, a = kitgen.render(a0, tdir)  # may still raise on a bad template set
    if a["profile_mismatch"]:
        raise Bad("answers profile differs from the profile computed from the levels (R4: %s)" % a["profile"])
    return a0, a, files, tdir, U, notes, trunk_named


# ------------------------------------------------------------------ build
def build(args, a0, files, a, tdir, U, trunk_named):
    w = Writer(U)
    dirs = [".claude/agents", ".claude/roles", "repo", "state/evidence", "state/.snapshots", "tools"]
    if kitgen.board_on(a):  # the drop-box exists only with the board (mc-coordination lite or full)
        dirs.append("state/inbox/processed")
    for d in dirs:
        w.mkdir(d)
    use_git = args.git != "none"
    ident = any(p["row"] in ("git-local-identity", "initial-commit") for p in a["preauth"])
    if use_git:
        for sub in ("repo", "state", "tools"):
            code, out = run(["git", "-c", "safe.directory=*", "init", "-q", w.path(sub)])
            if code != 0:
                raise Bad("git init %s failed: %s" % (sub, out[:300]), 1)
        if trunk_named:
            git_ok(w.path("repo"), "symbolic-ref", "HEAD", "refs/heads/%s" % a0["trunk"])
        else:
            detected = git_ok(w.path("repo"), "symbolic-ref", "--short", "HEAD").strip()
            a0["trunk"] = detected
        for sub in ("repo", "state", "tools"):
            git_ok(w.path(sub), "config", "--local", "core.autocrlf", "false")
            if ident:
                git_ok(w.path(sub), "config", "--local", "user.name", "%s-devops" % a["slug"])
                git_ok(w.path(sub), "config", "--local", "user.email", "%s-devops@localhost" % a["slug"])
    files, a = kitgen.render(a0, tdir, mech="pending")
    for key, text in files.items():
        for rel in layout(key, a):
            w.put(rel, one_newline(text) if key.startswith("repo-docs/") else text)
    for ln in a["lanes"]:
        if ln["kind"] == "builder":
            w.put("repo/%s.gitkeep" % ln["subtree"].replace("\\", "/"), "")
    srcdir = os.path.join(tdir, "tools")
    for f in kitgen.tool_files(a) + ["MANIFEST.json"]:
        w.copy(os.path.join(srcdir, f), "tools/" + f)
    commits = []
    wts = [l["name"] for l in a["lanes"] if l["mode"] == "worktree"]
    if use_git and a["commit_made"]:
        stds = any(l["kind"] == "standards" for l in a["lanes"])
        repo_files = ["README.md", "COORDINATION.md", "PROCESS_DIARY.md", "TESTED.md", "CONTRIBUTING.md", "CHANGELOG.md",
                      "VERSION", ".gitignore", ".gitattributes"] + (["STANDARDS.md"] if stds else []) + \
                     [l["subtree"] + ".gitkeep" for l in a["lanes"] if l["kind"] == "builder"]
        msg = COMMIT_MSG + (("\n\n" + a["commit_trailer"]) if a.get("commit_trailer") else "")
        sets = [("repo", repo_files),
                ("state", [".gitignore", ".gitattributes"] + (["BOARD_ARCHIVE.md"] if kitgen.board_on(a) else [])),
                ("tools", [f for f in kitgen.tool_files(a)] + ["MANIFEST.json", ".gitignore", ".gitattributes"])]
        for sub, paths in sets:
            git_ok(w.path(sub), "add", "--", *paths)
            git_ok(w.path(sub), "commit", "-q", "-m", msg)
            commits.append(sub)
        for lane in wts:  # worktrees are siblings of repo\, only for worktree lanes
            git_ok(w.path("repo"), "worktree", "add", "-q", os.path.join(U, "wt-" + lane), "-b", lane)
    return w, files, a, commits, wts


# ------------------------------------------------------------------ the mechanical self-checks
def self_checks(U, a, wts):
    """Run the contract 2.6 checks for real. Returns (results, bullets): results = [(label, ok, detail)], bullets = the
    MECHANICAL_RESULTS lines (the fixed text of a passed check, `- FAIL <label>: <detail>` for a failed one)."""
    tools = kitgen.tool_files(a)
    items = kitgen.mech_items(a, wts)
    integ = a["integrator"]
    ev = os.path.join(U, "state", "evidence")
    probe = os.path.join(ev, "probe.txt")
    cleanup = []
    out_results = {}

    def lane_of(path):
        code, out = py(U, "project.py", "where", "--lane-of", path, "--json")
        try:
            return code, json.loads(out).get("lane")
        except ValueError:
            return code, None

    def chk_doctor():
        code, out = py(U, "project.py", "doctor")
        n = len([t for t in tools if t.endswith(".py")])
        ok_lines = len(re.findall(r"^\s+ok\s+\S+\.py\s*$", out, flags=re.M))
        if code == 0 and "all tool hashes match" in out and ok_lines == n:
            return True, ""
        return False, "exit %d, %d of %d tools ok: %s" % (code, ok_lines, n, out[-300:])

    def chk_where():
        code, out = py(U, "project.py", "where")
        miss = [l["name"] for l in a["lanes"]
                if not re.search(r"^\s+%s\s+%s\s" % (re.escape(l["name"]), re.escape(l["mode"])), out, flags=re.M)]
        c1, l1 = lane_of(U)
        c2, l2 = lane_of(os.path.join(U, "repo"))
        if code == 0 and not miss and (c1, l1, c2, l2) == (0, "visitor", 0, "visitor"):
            return True, ""
        return False, "exit %d, lanes not printed %s, lane-of %s/%s" % (code, miss, l1, l2)

    def chk_wt(lane):
        d = os.path.join(U, "wt-" + lane)
        if not os.path.isdir(d):
            return False, "worktree %s was not created" % d
        c, l = lane_of(d)
        return (c == 0 and l == lane), "lane-of %s answered %r" % (d, l)

    def chk_wt_none():
        return True, ""

    def chk_board_audit():
        code, out = py(U, "board.py", "audit")
        return code == 0, "exit %d: %s" % (code, out[-300:])

    def chk_board_mine():
        code, out = py(U, "board.py", "mine", integ)
        return code == 0, "exit %d: %s" % (code, out[-300:])

    def chk_tripwire():
        code, out = py(U, "tripwire.py", "--check")
        return code == 0 and not os.path.exists(os.path.join(U, "state", "ALERT.txt")), "exit %d: %s" % (code, out[-300:])

    def chk_safe_write():
        with open(probe, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("probe\n")
        cleanup.append(probe)
        code, out = py(U, "safe_write.py", "replace", probe, "--from", os.path.join(U, "CLAUDE.md"), "--expect-sha", "deadbeef",
                       "--who", "builder")
        with open(probe, encoding="utf-8") as fh:
            unchanged = fh.read() == "probe\n"
        return code == 3 and unchanged, "exit %d (want 3), probe unchanged=%s: %s" % (code, unchanged, out[-200:])

    def chk_root():
        parent = os.path.dirname(U)
        sub = os.path.join(U, "repo")
        want = os.path.normcase(U)
        res = []
        for cwd, extra in ((sub, []), (parent, [U])):
            code, out = py(U, "project.py", "where", *extra, cwd=cwd)
            m = re.search(r"^root: (.*)$", out, flags=re.M)
            res.append(code == 0 and bool(m) and os.path.normcase(os.path.normpath(m.group(1).strip())) == want)
        if "safe_write.py" not in tools:  # nothing installed that could refuse an outside path (see mech_items)
            return all(res), "root from subfolder/other cwd: %s" % (res,)
        outside = os.path.join(parent, "workflow-kit-outside-probe.txt")  # never created: the tool must refuse before use
        code, out = py(U, "safe_write.py", "sha", outside, cwd=parent)
        ok = all(res) and code == 2 and not os.path.exists(outside)
        return ok, "root from subfolder/other cwd: %s; outside path exit %d (want 2): %s" % (res, code, out[-200:])

    def chk_inbox():
        c1, o1 = py(U, "inbox.py", "drop", "--from", "visitor", "--kind", "note", "--text", "generator self-check probe")
        m = re.search(r"dropped (.+)$", o1.strip().splitlines()[-1] if o1.strip() else "")
        if c1 != 0 or not m:
            return False, "drop exit %d: %s" % (c1, o1[-200:])
        dropped = m.group(1).strip()
        c2, o2 = py(U, "inbox.py", "list")
        c3, o3 = py(U, "inbox.py", "plan", "--json")
        c4, o4 = py(U, "inbox.py", "done", dropped)
        moved = os.path.join(U, "state", "inbox", "processed", os.path.basename(dropped))
        if os.path.isfile(moved):
            cleanup.append(moved)
        ok = (c2, c3, c4) == (0, 0, 0) and os.path.isfile(moved) and not os.path.exists(dropped) and "1 pending" in o2
        return ok, "list %d / plan %d / done %d, moved=%s: %s" % (c2, c3, c4, os.path.isfile(moved), (o2 + o3 + o4)[-200:])

    runners = {"doctor": chk_doctor, "where": chk_where, "wt-none": chk_wt_none, "board-audit": chk_board_audit,
               "board-mine": chk_board_mine, "tripwire": chk_tripwire, "safe-write": chk_safe_write, "root": chk_root,
               "inbox": chk_inbox}
    results, bullets = [], []
    try:
        for key, label, text, installed in items:
            if not installed:
                if key.startswith("wt:"):  # worktree lane without a commit: the fixed "not run" bullet, not a failure
                    bullets.append(text)
                    results.append((label, True, "not run: no initial commit"))
                else:
                    bullets.append(text)  # "<tool>.py: not installed, skipped."
                    results.append((label, True, "skipped (not installed)"))
                continue
            fn = (lambda l=key[3:]: chk_wt(l)) if key.startswith("wt:") else runners[key]
            try:
                ok, detail = fn()
            except Exception as e:  # a crash in a check is a failed check
                ok, detail = False, "%s: %s" % (type(e).__name__, e)
            results.append((label, ok, detail))
            bullets.append(text if ok else "- FAIL %s: %s" % (label, detail.replace("\n", " | ")[:300]))
    finally:
        for p in cleanup:  # the generator's own probe files; nothing else is ever removed
            try:
                if inside(U, p) and os.path.isfile(p):
                    os.remove(p)
            except OSError:
                pass
    return results, bullets


# ------------------------------------------------------------------ report
def handoffs_summary(U, a, args, results, commits, wts):
    out = ["", "Handoffs (what you still have to do):"]
    st = a["sched_state"]
    if st == "unregistered-commands-printed":
        tn = '"%s-BoardWatch"' % a["slug"]
        out += ["  - Register the scheduled task yourself (nothing is watching until you do):",
                '      schtasks /Create /SC MINUTE /MO 5 /TN %s /TR "python -P %s\\tools\\tripwire.py --quiet"' % (tn, U),
                "      check: schtasks /Query /TN %s    remove: schtasks /Delete /TN %s /F" % (tn, tn)]
    out.append("  - Chat half of the attach test is PENDING: start fresh chats in modes A-D and fill the cells of "
               "%s" % os.path.join(U, "state", "evidence", "attach-test-%s.md" % a["date"]))
    if a["_confirm"]:
        out.append("  - Please confirm (%s): " % a["_confirm_label"] + "; ".join(a["_confirm"]) + ".")
    if not a["commit_made"]:
        out.append("  - No initial commit was made%s: the exact commands are under Handoffs in state\\PIPELINE.state.md "
                   "(the integrator runs them; worktrees come after the commit)." %
                   ("" if args.git != "none" else " and no git repositories were created (--git none)"))
    elif commits:
        out.append("  - Initial commits made in: %s; worktrees: %s." % (", ".join(commits), ", ".join("wt-" + w for w in wts) or "none"))
    pipe = open(os.path.join(U, "state", "PIPELINE.state.md"), encoding="utf-8").read()
    for line in re.findall(r"^- (.*)$", pipe.split("## Handoffs", 1)[1].split("## History", 1)[0], flags=re.M):
        if line.startswith(("Please confirm", "Initial commit not made")) or line == "none":
            continue  # these two are summarised above
        out.append("  - " + line)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="build_project.py", description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("answers", nargs="?", help="ANSWERS.json (the answers/brief schema of plugin\\tests\\samples); required "
                    "unless --fill-reading")
    ap.add_argument("--out", required=True, help="the umbrella folder <U> to create")
    ap.add_argument("--plugin-root", default=os.path.dirname(HERE),
                    help="folder holding templates\\ (default: the generator's parent folder)")
    ap.add_argument("--git", choices=("none", "init", "commit"), default="init",
                    help="none: no git at all | init (default): repos + settings, commit only with the initial-commit preauth "
                         "row | commit: force the initial commits and worktrees")
    ap.add_argument("--dry-run", action="store_true", help="validate and render in memory, print the plan, write nothing")
    ap.add_argument("--fill-reading", metavar="READING.json", help="fill the optional document-only reading section of an "
                    "already built project's attach-test file (init step 7); takes no ANSWERS.json")
    args = ap.parse_args(argv)
    if args.fill_reading:
        try:
            return fill_reading(args)
        except Bad as e:
            print("build_project: %s" % e, file=sys.stderr)
            return e.code
    if not args.answers:
        ap.error("ANSWERS.json is required (only --fill-reading works without it)")
    try:
        a0, a, files, tdir, U, notes, trunk_named = preflight(args)
    except Bad as e:
        print("build_project: %s" % e, file=sys.stderr)
        return e.code
    for n in notes:
        print("note: " + n)
    if args.dry_run:
        print("dry run: %d rendered files for %s (nothing written):" % (len(files), U))
        for key in sorted(files):
            for rel in layout(key, a):
                print("  " + rel)
        print("  tools/: " + ", ".join(kitgen.tool_files(a) + ["MANIFEST.json"]))
        print("  worktrees: " + (", ".join("wt-" + l["name"] for l in a["lanes"] if l["mode"] == "worktree") or "none"))
        return 0
    try:
        for p in a0["parents_created"]:
            os.mkdir(p)
        os.makedirs(U, exist_ok=True)
        w, files, a, commits, wts = build(args, a0, files, a, tdir, U, trunk_named)
        results, bullets = self_checks(U, a, wts)
        final, _a = kitgen.render(a0, tdir, mech=bullets)
        key = "state/evidence/attach-test-%s.md" % a["date"]
        path = w.path(key)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:  # the one sanctioned rewrite: PENDING -> real results
            fh.write(final[key])
    except Bad as e:
        print("build_project: %s" % e, file=sys.stderr)
        print("build_project: the build stopped part-way; %s may hold a partial project (delete it and re-run)." % U, file=sys.stderr)
        return e.code
    bad = [r for r in results if not r[1]]
    print("built %s: %d files, %d tools, lanes: %s" % (U, len(w.written), len(kitgen.tool_files(a)) + 1,
                                                        ", ".join("%s(%s)" % (l["name"], l["mode"]) for l in a["lanes"])))
    print("self-checks:")
    for label, ok, detail in results:
        print("  %-4s %s%s" % ("PASS" if ok else "FAIL", label, ("  [" + detail + "]") if (not ok or "skipped" in detail or "not run" in detail) else ""))
    for line in handoffs_summary(U, a, args, results, commits, wts):
        print(line)
    if bad:
        print("\nbuild_project: %d self-check(s) FAILED (written into the attach-test file); fix the cause before using the project."
              % len(bad), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
