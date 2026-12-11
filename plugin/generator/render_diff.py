#!/usr/bin/env python
r"""render_diff.py - upgrade report for an EXISTING built project (stdlib only, Python >= 3.11).

usage:  python -P -B render_diff.py PROJECT_FOLDER [--plugin-root DIR] [--lines N | --full] [--keep]

It reads PROJECT_FOLDER\state\PIPELINE.state.md (levels, lanes, answers, preauth, scheduler, trailer, declined, tool and charter
hashes: the schema the generator writes), rebuilds the answers the project was built from, re-renders the project with the
CURRENT generator (kitgen.py + templates\ of --plugin-root) into a temporary folder, and prints for every file the project and
the fresh render both know about:
  identical      the project file equals what the current generator writes
  differs        a unified diff follows (trimmed to --lines, default 40; --full = no trim)
  only-in-new    the current generator writes it, the project has no such file (e.g. a newly shipped tool)
  only-in-project  the project has a managed file (charter, agent, tool, board file) the current generator no longer writes
  skipped        project-owned data that grows or is edited by design (PROCESS_DIARY, TESTED, CHANGELOG, VERSION, STANDARDS,
                 BOARD*, WRITE_LOG, PIPELINE.state.md itself, state\evidence\*): never compared
and, for a file whose sha256 PIPELINE.state.md records (CLAUDE.md `claude_md_sha256`, each charter `charter_sha`, each tool
`sha256`), whether the project file still matches that record (`unedited locally`) or not (`LOCALLY EDITED`: a plain
overwrite would lose your edit; merge by hand). Files with no recorded sha say `no sha recorded`.
Nothing is ever written into PROJECT_FOLDER; the temporary render folder is deleted unless --keep (then its path is printed).
Exit 0 always for the report (differences are the point); exit 2 when the project state cannot be read or rebuilt.
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_project  # noqa: E402  (layout(): rendered-file key -> project paths)
import kitgen  # noqa: E402

KIT = kitgen.KIT
BS = chr(92)
# project-owned files: never compared (paths relative to the project root, forward slashes)
SKIP_EXACT = {"state/PIPELINE.state.md", "state/BOARD.md", "state/BOARD_ARCHIVE.md", "state/WRITE_LOG.jsonl",
              "repo/PROCESS_DIARY.md", "repo/TESTED.md", "repo/CHANGELOG.md", "repo/VERSION", "repo/STANDARDS.md"}


class Unreadable(Exception):
    pass


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def sha_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha_file(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ------------------------------------------------------------------ state -> answers
def header(pipe, key):
    m = re.search(r"^%s: (.*)$" % re.escape(key), pipe, flags=re.M)
    if not m:
        raise Unreadable("PIPELINE.state.md has no `%s:` header line" % key)
    return m.group(1).strip()


def read_state(U):
    """-> (answers dict for kitgen, recorded {relative path: sha256}, notes). Raises Unreadable."""
    p = os.path.join(U, "state", "PIPELINE.state.md")
    if not os.path.isfile(p):
        raise Unreadable("no state\\PIPELINE.state.md in %s" % U)
    try:
        pipe = read(p)
    except (OSError, UnicodeDecodeError) as e:
        raise Unreadable("cannot read %s: %s" % (p, e))
    notes = []
    levels = dict(re.findall(r"([\w-]+): (lite|full|n/a)", header(pipe, "level_by_module")))
    levels = {m: levels[m] for m in KIT["modules"] if m in levels}
    if sorted(levels) != sorted(KIT["modules"]):
        raise Unreadable("level_by_module does not list all of %s" % KIT["modules"])
    try:
        lanes_hdr = json.loads(header(pipe, "lanes"))
        roles_hdr = json.loads(header(pipe, "roles"))
        agents_hdr = json.loads(header(pipe, "agents"))
    except ValueError as e:
        raise Unreadable("lanes/roles/agents header is not single-line JSON: %s" % e)
    lanes = []
    for ln in lanes_hdr:
        name, mode, role = ln["lane"], ln["mode"], ln.get("role", "")
        kind = KIT["lane_kind_by_name"].get(name) or ("readonly" if mode == "read-only" else "builder")
        d = {"name": name, "mode": mode, "kind": kind}
        if kind == "builder":
            m = re.match(r"builder of `(.+)`", role)
            if not m:
                raise Unreadable("lane %s: cannot read the subtree from its role %r" % (name, role))
            d["subtree"] = m.group(1)
        elif kind == "readonly":
            d["role"] = role
        lanes.append(d)
    ans = {k: v for k, v in re.findall(r"(\w+): (\w+ \((?:asked|brief|inferred)\))", header(pipe, "answers"))}
    sch = header(pipe, "scheduler")
    authorized = (re.search(r"authorized: ([\w-]+)", sch) or [None, "lite-alt"])[1]
    state = (re.search(r"state: ([\w-]+)", sch) or [None, "none"])[1]
    scheduler = {"authorized": authorized}
    if authorized == "yes" and state != "none":
        scheduler["state"] = state
    preauth = [{"row": r, "by": b} for r, b in re.findall(r"\{row: ([\w-]+), by: ([^,}]+), date:", header(pipe, "preauth"))]
    trailer = header(pipe, "commit_trailer")
    a0 = {"project_name": header(pipe, "project"), "slug": header(pipe, "slug"), "root": header(pipe, "root"),
          "trunk": header(pipe, "trunk"), "date": header(pipe, "built_on"), "profile": header(pipe, "profile"),
          "profile_basis": header(pipe, "profile_basis"), "levels": levels, "lanes": lanes, "answers": ans,
          "scheduler": scheduler, "preauth": preauth, "integrate_installed": False}
    if trailer != "none":
        try:
            a0["commit_trailer"] = json.loads(trailer)
        except ValueError:
            raise Unreadable("commit_trailer header is neither `none` nor a JSON string: %s" % trailer)
    declined = [m for m in re.findall(r"^\| ([\w-]+) \| \d{4}-\d{2}-\d{2} \|", pipe.split("## Declined", 1)[1].split("\n## ", 1)[0],
                                      flags=re.M) if m in KIT["decline_order"]] if "## Declined" in pipe else []
    a0["declined"] = declined
    created = re.search(r"yes \(created: ([^)]*)\)", pipe)
    a0["parents_created"] = [x.strip() for x in created.group(1).split(", ")] if created else []
    a0["_commit_made"] = "Initial commit not made" not in pipe
    # values the header does not hold: purpose, build reason, live environment (read from the docs that carry them)
    for path, rx, key in (("CLAUDE.md", r"^Purpose: (.*)$", "purpose"), (("repo", "PROCESS_DIARY.md"), r"^WHY: (.*)$", "build_reason"),
                          (("repo", "COORDINATION.md"), r"^LIVE_ENV: (.*?)\. Shared files outside git:", "live_env")):
        f = os.path.join(U, *([path] if isinstance(path, str) else path))
        m = re.search(rx, read(f), flags=re.M) if os.path.isfile(f) else None
        if m and m.group(1).strip():
            a0[key] = m.group(1).strip()
        else:
            notes.append("%s not found in %s: the generator default is used (expect a diff there)" % (key, path))
    if a0.get("live_env") == "none" and not ans.get("live_environment", "none").startswith("none"):
        notes.append("live_environment is yes but no live_env text was found")
    errs = kitgen.validate(a0)
    if errs:
        raise Unreadable("the answers rebuilt from PIPELINE.state.md are not valid: " + "; ".join(errs[:5]))
    recorded = {}
    if "claude_md_sha256" in pipe:
        recorded["CLAUDE.md"] = header(pipe, "claude_md_sha256")
    for e in roles_hdr:
        recorded[".claude/roles/%s.md" % e["lane"]] = e["charter_sha"]
    for e in agents_hdr:
        recorded[".claude/agents/%s.md" % e["name"]] = e["charter_sha"]
    for f, sh in re.findall(r"^  - \{file: ([\w.]+), version: [^,]+, sha256: ([0-9a-f]{64})\}", pipe, flags=re.M):
        recorded["tools/" + f] = sh
    return a0, recorded, notes


# ------------------------------------------------------------------ render into a temp folder
def render_to(tmp, a0, tdir):
    files, a = kitgen.render(a0, tdir)
    for key, text in files.items():
        for rel in build_project.layout(key, a):
            p = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(build_project.one_newline(text) if key.startswith("repo-docs/") else text)
    for ln in a["lanes"]:
        if ln["kind"] == "builder":
            p = os.path.join(tmp, "repo", *ln["subtree"].strip(BS).split(BS), ".gitkeep")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w").close()
    for f in kitgen.tool_files(a) + ["MANIFEST.json"]:
        p = os.path.join(tmp, "tools", f)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        shutil.copyfile(os.path.join(tdir, "tools", f), p)
    return a


def managed_files(root):
    """Relative paths (forward slashes) of every file under `root` the generator manages."""
    out = set()
    for sub in (".claude/roles", ".claude/agents", "tools", "state"):
        d = os.path.join(root, *sub.split("/"))
        for base, dirs, fs in os.walk(d):
            dirs[:] = [x for x in dirs if x not in (".git", "__pycache__", "evidence", ".snapshots", "inbox", "processed")]
            for f in fs:
                rel = os.path.relpath(os.path.join(base, f), root).replace(os.sep, "/")
                if rel.startswith("state/") and rel.count("/") > 1:
                    continue
                if f in (".git", ".gitkeep") or f.endswith(".pyc"):
                    continue
                out.add(rel)
    for rel in ("CLAUDE.md", ".claude/settings.local.json", "repo/COORDINATION.md", "repo/README.md", "repo/CONTRIBUTING.md",
                "repo/.gitignore", "repo/.gitattributes", "repo/PROCESS_DIARY.md", "repo/TESTED.md", "repo/CHANGELOG.md",
                "repo/VERSION", "repo/STANDARDS.md"):
        if os.path.isfile(os.path.join(root, *rel.split("/"))):
            out.add(rel)
    return out


def trimmed_diff(old, new, name, limit):
    lines = list(difflib.unified_diff(old.splitlines(), new.splitlines(), "project/" + name, "current-generator/" + name, lineterm="", n=1))
    if limit and len(lines) > limit:
        return lines[:limit] + ["... (%d more diff lines; --full shows all)" % (len(lines) - limit)]
    return lines


def report(U, tmp, recorded, limit):
    """Print the per-file report; returns {status: count}."""
    new, old = managed_files(tmp), managed_files(U)
    counts = {}

    def say(status, rel, extra=""):
        counts[status] = counts.get(status, 0) + 1
        print("%-16s %s%s" % (status, rel, ("  " + extra) if extra else ""))

    def edited(rel):
        want = recorded.get(rel)
        if want is None:
            return "no sha recorded"
        p = os.path.join(U, *rel.split("/"))
        if not os.path.isfile(p):
            return "recorded in PIPELINE.state.md but missing"
        return "unedited locally (sha matches PIPELINE.state.md)" if sha_file(p) == want else \
            "LOCALLY EDITED (sha differs from PIPELINE.state.md)"
    for rel in sorted(new | old):
        if rel in SKIP_EXACT:
            if rel in new and rel not in old:
                say("only-in-new", rel, "(project-owned data, but the current generator would create it)")
            elif rel in old and rel not in new:
                say("only-in-project", rel, "(project-owned data; the current generator does not create it at these levels)")
            else:
                say("skipped", rel, "(project-owned data, not compared)")
            continue
        if rel in new and rel not in old:
            say("only-in-new", rel)
        elif rel in old and rel not in new:
            say("only-in-project", rel, edited(rel))
        else:
            a_txt = read(os.path.join(U, *rel.split("/"))) if not rel.endswith(".py") else None
            same = sha_file(os.path.join(U, *rel.split("/"))) == sha_file(os.path.join(tmp, *rel.split("/")))
            if same:
                say("identical", rel, edited(rel))
            else:
                say("differs", rel, edited(rel))
                if a_txt is not None:
                    for line in trimmed_diff(a_txt, read(os.path.join(tmp, *rel.split("/"))), rel, limit):
                        print("    " + line)
                else:
                    print("    (tool file: project sha256 %s.. vs current %s..)"
                          % (sha_file(os.path.join(U, *rel.split("/")))[:12], sha_file(os.path.join(tmp, *rel.split("/")))[:12]))
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(prog="render_diff.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("project", help="an existing built project folder (<U>)")
    ap.add_argument("--plugin-root", default=os.path.dirname(HERE), help="folder holding templates\\ (default: this plugin)")
    ap.add_argument("--lines", type=int, default=40, help="max diff lines per file (default 40)")
    ap.add_argument("--full", action="store_true", help="print whole diffs")
    ap.add_argument("--keep", action="store_true", help="keep the temporary render folder and print its path")
    args = ap.parse_args(argv)
    U = os.path.abspath(args.project)
    try:
        a0, recorded, notes = read_state(U)
    except Unreadable as e:
        print("render_diff: cannot read the project state: %s" % e, file=sys.stderr)
        return 2
    tdir = os.path.join(os.path.abspath(args.plugin_root), "templates")
    if not os.path.isfile(os.path.join(tdir, "tools", "MANIFEST.json")):
        print("render_diff: --plugin-root %s holds no templates\\tools\\MANIFEST.json" % args.plugin_root, file=sys.stderr)
        return 2
    tmp = tempfile.mkdtemp(prefix="kit_render_diff_")
    try:
        try:
            a = render_to(tmp, a0, tdir)
        except (SystemExit, KeyError, ValueError, OSError) as e:
            print("render_diff: the current generator cannot render these answers: %s" % e, file=sys.stderr)
            return 2
        print("render_diff: %s" % U)
        print("rebuilt answers: profile %s, levels %s; lanes %s" % (
            a["profile"], ", ".join("%s=%s" % (m.replace("mc-", "").replace("vr-", ""), a["levels"][m]) for m in KIT["modules"]),
            ", ".join("%s(%s)" % (l["name"], l["mode"]) for l in a["lanes"])))
        same = lambda p: os.path.normcase(os.path.realpath(p))
        if same(a0["root"]) != same(U):
            print("note: PIPELINE.state.md says root %s, the folder is %s (rendered with the recorded root, as the documents hold it)"
                  % (a0["root"], U))
        for n in notes:
            print("note: " + n)
        print()
        counts = report(U, tmp, recorded, 0 if args.full else args.lines)
        print()
        print("summary: " + ", ".join("%d %s" % (v, k) for k, v in sorted(counts.items())))
        if args.keep:
            print("render kept at %s" % tmp)
    finally:
        if not args.keep:
            shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
