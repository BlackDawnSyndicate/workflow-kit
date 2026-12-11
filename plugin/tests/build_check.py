#!/usr/bin/env python
r"""build_check.py - deterministic post-build checks for a project built by /workflow-kit:init (init step 6).

Usage: python -P build_check.py PROJECT_FOLDER [--json]
Read-only: runs the project's own tools with `python -P -B` (no bytecode written), git read commands with
`-c safe.directory=*` (command-line only, nothing configured). Writes nothing. Stdlib only. Run it from the kit
(this file is not copied into projects).

Checks (each PASS / FAIL, details on failure):
  doctor            project.py doctor exits 0 (every tool matches PIPELINE.state.md)
  board-audit       board.py audit exits 0 (skipped when board.py is not installed)
  tripwire-check    tripwire.py --check exits 0, i.e. no state\\ALERT.txt (skipped when not installed)
  claude-md         CLAUDE.md <= 120 lines and exactly ten headings '## N. Title', N = 1..10
  placeholders      no leftover {{PLACEHOLDER}} in CLAUDE.md, COORDINATION.md, roles, agents, PIPELINE.state.md, repo docs
  no-plugin-deps    nothing under the project mentions CLAUDE_PLUGIN_ROOT, KIT_PROJECT_ROOT, a plugin\\ or kit path
  line-endings      no CR bytes in project docs, charters or tools
  git-settings      repo, state, tools: core.autocrlf == false (local) and .gitattributes holds '* -text'
  worktrees         `git worktree list` in repo\\ matches exactly the `worktree`-mode lanes of PIPELINE.state.md
                    (none while repo\\ has no commit: the no-commit handoff)
  lanes-charters    lanes: / roles: / CLAUDE.md lane table / .claude\roles\*.md are the same set; read-only lane `visitor` exists
  charter-hashes    every roles:/agents: charter_sha and claude_md_sha256 equals the sha256 of the file on disk (valid right after a build)
  vocab             commit_trailer present; answers = the five canonical keys/values; preauth rows canonical (contract 6.1)
  degraded          level_by_module marks degraded exactly what contract 7.1 lists as missing
  scheduler-text    COORDINATION protection summary agrees with scheduler.state
  attach-test       state\evidence\attach-test-<date>.md: 11 questions, modes A-D, PASS/FAIL/PENDING cells, no leftover {{
  derivation        contract 2.4: profile = computed from level_by_module (R4); System-wide table = the eight R14 rows;
                    `create-parent-folder` preauth row <=> parent-folder row says yes (1.3)
  lane-identity     contract 2.5: rule in CLAUDE.md / COORDINATION.md / builder+read-only charters / attach-test file;
                    `project.py where` prints the lane table, `--lane-of` answers visitor / the wt-<lane>
  kit-only-docs     no project file (evidence included) names a kit-only document: BUILT-PROJECT-CONTRACT, INSTALL-SCOPES,
                    START-HERE, PILOT-FINDINGS, CATALOG.md (a built project does not contain them)
  findings          isolation wording vs mc-isolation / worktree lanes, CLAUDE.md sections 6 and 8 vs the standards lane and the
                    scheduler state, the diary's commit line vs the repo, level_by_module lists all four modules
  wordings          contract 2.4 R10/R13/R5-R11 and 2.6: parallel_chats not `no (inferred)` when mc-isolation is full or
                    several writing lanes exist; MODULE_ROWS in the fixed module order; scheduler.state <=> the
                    scheduler-commands-printed row; state\live_paths.regex / watched.txt parse with the project's own
                    projectroot.py; attach-test mechanical bullets start with the doctor line (N = tool lines) and the optional
                    document-only reading section is complete when present
  settings-commands every command in .claude\settings.local.json (when present) is valid JSON and runs python as `python -P -B`
  tools-referenced  every `<name>.py` token naming a kit tool (the `tools.all` list of kit.json) in ANY project file outside tools\
                    (md, json, txt, regex, settings, evidence included) names a tool that exists in the project's tools\ folder,
                    unless it is followed directly by ` (not installed)` or `: not installed` (kit.json `not_installed_suffix`)
Exit 0 = all non-skipped checks passed, 1 = at least one failed, 2 = not a project.
"""
import json
import os
import re
import subprocess
import sys

PLACEHOLDER = re.compile(r"\{\{[A-Za-z_]*\}\}")
DEP_PATTERNS = [r"CLAUDE_PLUGIN_ROOT", r"KIT_PROJECT_ROOT", r"workflow-kit[\\/]+plugin", r"plugin[\\/]+templates",
                r"\.kit[\\/]"]
TEXT_EXT = (".md", ".py", ".txt", ".json", ".regex", ".jsonl", ".gitignore", ".gitattributes")


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout + p.stderr).strip()


def py(root, tool, *args):
    return run([sys.executable, "-P", "-B", os.path.join(root, "tools", tool)] + list(args))


def git(path, *args):
    return run(["git", "-c", "safe.directory=*", "-C", path] + list(args))


def read(path):
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        return fh.read()


def project_files(root, skip_dirs=(".git", "__pycache__", "evidence", ".snapshots", "processed", "repo", "wt")):
    """Docs/charters/tools of the project (not the work subtrees, not git internals, not worktrees)."""
    out = []
    for name in ("CLAUDE.md",):
        out.append(os.path.join(root, name))
    for sub in (".claude", "tools", "state"):
        for d, dirs, fs in os.walk(os.path.join(root, sub)):
            dirs[:] = [x for x in dirs if x not in skip_dirs]
            for f in fs:
                if f.endswith(TEXT_EXT) and f != "WRITE_LOG.jsonl":
                    out.append(os.path.join(d, f))
    for f in ("README.md", "COORDINATION.md", "PROCESS_DIARY.md", "TESTED.md", "CONTRIBUTING.md", "CHANGELOG.md",
              "VERSION", "STANDARDS.md", ".gitignore", ".gitattributes"):
        p = os.path.join(root, "repo", f)
        if os.path.isfile(p):
            out.append(p)
    return [p for p in out if os.path.isfile(p)]


def parse_lanes(root):
    txt = read(os.path.join(root, "state", "PIPELINE.state.md"))
    m = re.search(r"^lanes:\s*(\[.*\])\s*$", txt, flags=re.M)
    return json.loads(m.group(1)) if m else None


# The shared tables (vocabularies, degraded levels, presets, scope labels) are read from the ONE data file of the generator;
# build_check shares nothing else with the generator code, so it stays an independent verifier of a built project.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator", "data", "kit.json"), encoding="utf-8") as _fh:
    KIT = json.load(_fh)
ANSWER_KEYS = KIT["answer_keys"]
ANSWER_VALUES = {k: tuple(v) for k, v in KIT["answer_values"].items()}
PREAUTH_ROWS = tuple(KIT["preauth_rows"])
DEGRADED = {(d["module"], d["level"]): d["missing"] for d in KIT["degraded"]}
ONLY_WT = {(d["module"], d["level"]) for d in KIT["degraded"] if d.get("only_if") == "worktree-lane"}
INTEGRATE_FIX = {(d["module"], d["level"]): d["missing_if_integrate_installed"] for d in KIT["degraded"]
                 if "missing_if_integrate_installed" in d}


def hdr(root, key):
    m = re.search(r"^%s: (.*)$" % key, read(os.path.join(root, "state", "PIPELINE.state.md")), flags=re.M)
    return m.group(1).strip() if m else None


def sha_file(path):
    import hashlib
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def check_lanes_charters(root):
    errs = []
    try:
        lanes, roles = json.loads(hdr(root, "lanes")), json.loads(hdr(root, "roles"))
        agents = json.loads(hdr(root, "agents") or "[]")
    except (TypeError, ValueError) as e:
        return ["lanes/roles/agents header missing or not single-line JSON: %s" % e]
    names = sorted(l["lane"] for l in lanes)
    if names != sorted(r["lane"] for r in roles):
        errs.append("roles: names differ from lanes: names")
    rdir = os.path.join(root, ".claude", "roles")
    have = sorted(f[:-3] for f in os.listdir(rdir) if f.endswith(".md")) if os.path.isdir(rdir) else []
    if have != names:
        errs.append("files in .claude/roles %s differ from lanes %s" % (have, names))
    if not any(l["lane"] == "visitor" and l["mode"] == "read-only" for l in lanes):
        errs.append("no read-only lane `visitor` in lanes: (contract 2.1: always required)")
    elif not os.path.isfile(os.path.join(rdir, "visitor.md")):
        errs.append(".claude/roles/visitor.md missing")
    rows = re.findall(r"^\| `([^`]+)` \|.*roles.*\|$", read(os.path.join(root, "CLAUDE.md")), flags=re.M)
    if sorted(rows) != names:
        errs.append("CLAUDE.md lane table rows %s differ from lanes %s" % (sorted(rows), names))
    adir = os.path.join(root, ".claude", "agents")
    ahave = sorted(f[:-3] for f in os.listdir(adir) if f.endswith(".md")) if os.path.isdir(adir) else []
    if ahave != sorted(a["name"] for a in agents):
        errs.append("files in .claude/agents %s differ from agents: %s" % (ahave, sorted(a["name"] for a in agents)))
    return errs


def check_hashes(root):
    errs = []
    for key, field in (("roles", "lane"), ("agents", "name")):
        for e in json.loads(hdr(root, key) or "[]"):
            p = os.path.join(root, ".claude", key, e[field] + ".md")
            if not os.path.isfile(p):
                errs.append("%s missing" % os.path.relpath(p, root))
            elif sha_file(p) != e["charter_sha"]:
                errs.append("%s sha256 differs from the %s: header" % (os.path.relpath(p, root), key))
    cm = hdr(root, "claude_md_sha256")
    if cm and sha_file(os.path.join(root, "CLAUDE.md")) != cm:
        errs.append("CLAUDE.md sha256 differs from claude_md_sha256")
    return errs


def check_vocab(root):
    errs = []
    ct = hdr(root, "commit_trailer")
    if ct is None or not re.fullmatch(r'none|".+"', ct):
        errs.append("commit_trailer header missing or not `none` / a double-quoted string: %r" % ct)
    pairs = re.findall(r"(\w+): (\w+) \((asked|brief|inferred)\)", hdr(root, "answers") or "")
    if [k for k, _, _ in pairs] != ANSWER_KEYS:
        errs.append("answers keys %s != %s" % ([k for k, _, _ in pairs], ANSWER_KEYS))
    for k, v, _ in pairs:
        if k in ANSWER_VALUES and v not in ANSWER_VALUES[k]:
            errs.append("answers.%s=%s not in %s" % (k, v, ANSWER_VALUES[k]))
    for r in re.findall(r"row: ([\w-]+)", hdr(root, "preauth") or ""):
        if r not in PREAUTH_ROWS:
            errs.append("preauth row %r not canonical %s" % (r, PREAUTH_ROWS))
    return errs


def check_degraded(root):
    errs = []
    has_wt = any(l["mode"] == "worktree" for l in (parse_lanes(root) or []))
    integ = os.path.isfile(os.path.join(root, "tools", "integrate.py"))
    for mod, lvl, deg in re.findall(r"([\w-]+): (lite|full|n/a)( \(degraded: [^)]*\))?", hdr(root, "level_by_module") or ""):
        want = DEGRADED.get((mod, lvl))
        if (mod, lvl) in ONLY_WT and not has_wt:
            want = None  # contract 7.1: no worktree lane, nothing to integrate, nothing missing
        elif integ and (mod, lvl) in INTEGRATE_FIX:
            want = INTEGRATE_FIX[(mod, lvl)]
        got = deg[len(" (degraded: "):-1] if deg else None
        if want != got:
            errs.append("%s %s: recorded degraded=%r, contract 7.1 says %r" % (mod, lvl, got, want))
    return errs


def check_settings_commands(root):
    """Every command the generator writes into settings runs python as `python -P -B` (our rule)."""
    p = os.path.join(root, ".claude", "settings.local.json")
    if not os.path.isfile(p):
        return []
    try:
        cfg = json.loads(read(p))
    except ValueError as e:
        return ["settings.local.json is not valid JSON: %s" % e]
    cmds = []

    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("command"), str):
                cmds.append(o["command"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(cfg)
    return ["settings command %r does not use `python -P -B`" % c for c in cmds
            if re.search(r"\bpython\b", c) and "python -P -B " not in c]


def check_scheduler_text(root):
    m = re.search(r"state: ([\w-]+)", hdr(root, "scheduler") or "")
    coord = os.path.join(root, "repo", "COORDINATION.md")
    if not m or not os.path.isfile(coord):
        return ["scheduler header or repo/COORDINATION.md missing"]
    txt = read(coord)
    if m.group(1) != "none" and "no scheduled task" in txt:
        return ["COORDINATION says 'no scheduled task' but scheduler.state=%s" % m.group(1)]
    if m.group(1) == "unregistered-commands-printed" and "authorised but not registered" not in txt:
        return ["scheduler.state=unregistered-commands-printed but COORDINATION lacks the 'authorised but not registered' wording"]
    return []


def check_attach_test(root):
    ev = os.path.join(root, "state", "evidence")
    files = sorted(f for f in os.listdir(ev) if re.fullmatch(r"attach-test-\d{4}-\d{2}-\d{2}\.md", f)) \
        if os.path.isdir(ev) else []
    if not files:
        return ["no state/evidence/attach-test-<date>.md"]
    txt = read(os.path.join(ev, files[-1]))
    errs = ["%s: leftover %s" % (files[-1], m.group(0)) for m in PLACEHOLDER.finditer(txt)]
    rows = re.findall(r"^\| (\d+) \|(.*)$", txt, flags=re.M)
    if [r[0] for r in rows] != [str(i) for i in range(1, 12)]:
        errs.append("attach-test table does not have questions 1..11")
    for n, rest in rows:
        cells = [c.strip() for c in rest.strip().strip("|").split("|")][1:]
        if len(cells) != 4 or any(c not in ("PASS", "FAIL", "PENDING") for c in cells):
            errs.append("question %s: cells must be 4 x PASS|FAIL|PENDING, got %r" % (n, cells))
    for mode in ("Mode A", "Mode B", "Mode C", "Mode D"):
        if mode not in txt:
            errs.append("missing %s" % mode)
    return errs


# contract 2.4 R4 / R14 (tables from the shared kit.json)
MODULES = KIT["modules"]
PRESETS = [(p["name"], [tuple(s) for s in p["levels"]]) for p in KIT["presets"]]
SCOPE_LABELS = KIT["scope_labels"]


def check_derivation(root):
    """Contract 2.4: profile computed from the levels; the eight SCOPE_ROWS; create-parent-folder row <=> parent row."""
    errs = []
    lv = {m: (v or "n/a").split(" ")[0] for m, v in re.findall(r"([\w-]+): ((?:lite|full|n/a)(?: \(degraded: [^)]*\))?)",
                                                              hdr(root, "level_by_module") or "") if m in MODULES}
    if sorted(lv) != sorted(MODULES):
        errs.append("level_by_module lacks one of %s" % MODULES)
    else:
        want = "custom"
        for name, sets in PRESETS:
            if all(lv[m] in s for m, s in zip(MODULES, sets)):
                want = name
                break
        if hdr(root, "profile") != want:
            errs.append("profile is %r but the levels compute to %r (R4)" % (hdr(root, "profile"), want))
    txt = read(os.path.join(root, "state", "PIPELINE.state.md"))
    sec = txt.split("## System-wide", 1)[1].split("\n\n")[0] if "## System-wide" in txt else ""
    rows = [l for l in sec.split("\n") if l.startswith("| ")][1:]
    slug = hdr(root, "slug") or ""
    want_labels = [x.format(slug=slug, root=hdr(root, "root") or root) for x in SCOPE_LABELS]
    got = [l.split(" | ")[0][2:] for l in rows]
    if got != want_labels:
        errs.append("System-wide table is not the eight R14 rows in order (got %d rows: %s)" % (len(got), got))
    else:
        pre = re.findall(r"row: ([\w-]+)", hdr(root, "preauth") or "")
        if ("create-parent-folder" in pre) != rows[6].split(" | ")[1].startswith("yes"):
            errs.append("create-parent-folder preauth row and the parent-folder SCOPE row disagree (1.3)")
    return errs


KIT_ONLY = re.compile(KIT["kit_only_pattern"])
MODULE_ORDER = MODULES
# a kit tool named in a document: `<name>.py` not glued to a longer word, with the one `not installed` exemption (kit.json)
TOOL_TOKEN = re.compile(r"(?<![\w.-])(%s)\.py(?!\w)(%s)?" % ("|".join(re.escape(n[:-3]) for n in KIT["tools"]["all"]),
                                                       KIT["not_installed_suffix"]))


def check_tools_referenced(root):
    """A document may only name a kit tool that is installed in tools (or say `<tool>.py (not installed)`)."""
    have = set(os.listdir(os.path.join(root, "tools")))
    paths = list(project_files(root))
    evd = os.path.join(root, "state", "evidence")
    if os.path.isdir(evd):
        paths += [os.path.join(evd, f) for f in os.listdir(evd) if f.endswith(TEXT_EXT)]
    errs = []
    for p in paths:
        rel = os.path.relpath(p, root)
        if rel.split(os.sep)[0] == "tools":
            continue  # the tools themselves (and MANIFEST.json) may name each other
        for m in TOOL_TOKEN.finditer(read(p)):
            if not m.group(2) and m.group(1) + ".py" not in have:
                errs.append("%s names %s.py, which is not installed in tools\\" % (rel, m.group(1)))
    return sorted(set(errs))


BOARD_HEADER = re.compile(r"^\|\s*ID\s*\|", re.M)


def check_board_reader(root):
    """Any request board or text board present (by name `*BOARD*.md` or by a `| ID |` table header, archives
    excluded) must come with the board reader: tools\\board.py. A board nobody can read is not a board."""
    sd = os.path.join(root, "state")
    boards = []
    if os.path.isdir(sd):
        for f in sorted(os.listdir(sd)):
            p = os.path.join(sd, f)
            if not (os.path.isfile(p) and f.lower().endswith(".md")) or "ARCHIVE" in f.upper():
                continue
            if "BOARD" in f.upper() or BOARD_HEADER.search(read(p)):
                boards.append(f)
    if boards and not os.path.isfile(os.path.join(root, "tools", "board.py")):
        return ["state\\%s present but tools\\board.py (the board reader) is not installed" % ", ".join(boards)]
    return []


def check_kit_only_docs(root):
    errs = []
    paths = list(project_files(root))
    evd = os.path.join(root, "state", "evidence")
    if os.path.isdir(evd):
        paths += [os.path.join(evd, f) for f in os.listdir(evd) if f.endswith(".md")]
    for p in paths:
        for m in KIT_ONLY.finditer(read(p)):
            errs.append("%s names the kit-only document %s" % (os.path.relpath(p, root), m.group(0)))
    return errs


def check_wordings(root):
    """Contract 2.4 (R5, R10, R11, R13) and 2.6 as far as the finished project can show them."""
    errs = []
    txt = read(os.path.join(root, "state", "PIPELINE.state.md"))
    lv = {m: v.split(" ")[0] for m, v in re.findall(r"([\w-]+): ((?:lite|full|n/a)(?: \(degraded: [^)]*\))?)", hdr(root, "level_by_module") or "")}
    lanes = parse_lanes(root) or []
    ans = dict(re.findall(r"(\w+): (\w+ \([a-z]+\))", hdr(root, "answers") or ""))
    writing = [l for l in lanes if l["lane"] != "visitor" and l["mode"] in ("root", "worktree")]
    implied = lv.get("mc-isolation") == "full" or (lv.get("mc-isolation") == "lite" and any(l["mode"] == "worktree" for l in lanes)) \
        or len(writing) > 1
    if implied and ans.get("parallel_chats") == "no (inferred)":
        errs.append("parallel_chats is `no (inferred)` although mc-isolation is full or several writing lanes exist (R10)")
    if (lv.get("mc-coordination") in ("lite", "full") or lv.get("vr-state-protection") == "full") \
            and ans.get("state_outside_git") == "no (inferred)":
        errs.append("state_outside_git is `no (inferred)` although the board lives in state/ outside git or state protection is full (R10)")
    if ans.get("parallel_chats", "").startswith("yes") and "one chat works at a time" in txt + read(os.path.join(root, "CLAUDE.md")):
        errs.append("a file says 'one chat works at a time' but parallel_chats is yes")
    # R13: the Installed modules table follows the fixed module order, qk-standards last
    sec = txt.split("## Installed modules", 1)[1].split("\n\n")[0] if "## Installed modules" in txt else ""
    mods = [l.split(" | ")[0][2:] for l in sec.split("\n") if l.startswith("| ")][1:]
    mods = [m for m in mods if m != "Module" and not m.startswith("-")]
    want = [m for m in MODULE_ORDER if m in mods] + [m for m in mods if m not in MODULE_ORDER]
    if mods != want or ("qk-standards" in mods and mods[-1] != "qk-standards"):
        errs.append("Installed modules rows %s are not in the fixed order %s (R13)" % (mods, MODULE_ORDER + ["qk-standards"]))
    # R5/R11: scheduler.state <=> scheduler-commands-printed row
    st = re.search(r"state: ([\w-]+)", hdr(root, "scheduler") or "")
    pre = re.findall(r"row: ([\w-]+)", hdr(root, "preauth") or "")
    if st and (st.group(1) != "none") != ("scheduler-commands-printed" in pre):
        errs.append("scheduler.state=%s but the scheduler-commands-printed preauth row is %s" % (st.group(1), "present" if "scheduler-commands-printed" in pre else "absent"))
    # 2.6: state files parse with the project's own projectroot.py
    import importlib.util
    pp = os.path.join(root, "tools", "projectroot.py")
    for fn in ("live_paths.regex", "watched.txt"):
        f = os.path.join(root, "state", fn)
        if not os.path.isfile(f):
            errs.append("state/%s missing" % fn)
        elif not read(f).startswith("# "):
            errs.append("state/%s does not open with a comment line (contract 2.6)" % fn)
    if os.path.isfile(pp):
        spec = importlib.util.spec_from_file_location("proj_projectroot", pp)
        mod = importlib.util.module_from_spec(spec)
        old = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec.loader.exec_module(mod)
            mod.load_regex(root)
            for name, prefix, archive in mod.read_watched(root):
                if not os.path.isfile(os.path.join(root, "state", name)):
                    errs.append("state/watched.txt names %s which does not exist" % name)
        except Exception as e:
            errs.append("state files do not load with tools/projectroot.py: %s: %s" % (type(e).__name__, e))
        finally:
            sys.dont_write_bytecode = old
    # attach-test: first mechanical bullet and the optional document-only reading section
    evd = os.path.join(root, "state", "evidence")
    att = sorted(f for f in os.listdir(evd) if re.fullmatch(r"attach-test-\d{4}-\d{2}-\d{2}\.md", f)) if os.path.isdir(evd) else []
    if att:
        t = read(os.path.join(evd, att[-1]))
        n_tools = len(re.findall(r"^  - \{file: ", txt, flags=re.M))
        # the evidence is a BUILD-TIME record: N is the count when the project was built; tools added later do not invalidate it
        # (tools are only ever added; a removal is caught by `doctor` itself), so N must be a positive int <= the current tool lines
        dm = re.search(r"^- project\.py doctor: exit 0, (\d+) tool hashes match\.$", t, flags=re.M)
        if not dm:
            errs.append("attach-test lacks '- project.py doctor: exit 0, <N> tool hashes match.'")
        elif not 1 <= int(dm.group(1)) <= n_tools:
            errs.append("attach-test records %s tool hashes but PIPELINE.state.md has %d tool lines (want 1 <= N <= %d)"
                        % (dm.group(1), n_tools, n_tools))
        b, e = "<!-- optional: builder document-only reading (begin) -->", "<!-- optional: builder document-only reading (end) -->"
        if (b in t) != (e in t):
            errs.append("attach-test: the document-only reading section has only one of its two marker lines")
        elif b in t:
            seg = t.split(b, 1)[1].split(e, 1)[0]
            rows = re.findall(r"^\| Q(\d+) \| (.*?) \|", seg, flags=re.M)
            if [r[0] for r in rows] != [str(i) for i in range(1, 12)]:
                errs.append("attach-test document-only reading section does not hold rows Q1..Q11")
            for q, cell in rows:
                if not (cell == "NOT RUN" or re.match(r"yes \(section \d+(, \d+)*\)$|no: .+", cell)):
                    errs.append("document-only reading Q%s cell %r (want `yes (section N)`, `no: <gap>` or NOT RUN)" % (q, cell))
    return errs


def check_lane_identity(root):
    """Contract 2.5: the rule is in CLAUDE.md, COORDINATION.md and the builder/read-only charters; the tool answers it."""
    errs = []
    cm = read(os.path.join(root, "CLAUDE.md"))
    if "ONLY when the user names it" not in cm or "wt-<lane>" not in cm or "--lane-of" not in cm:
        errs.append("CLAUDE.md lacks the lane identity rule (user names it / wt-<lane> launch folder / else visitor)")
    cf = os.path.join(root, "repo", "COORDINATION.md")
    if not os.path.isfile(cf) or "LANE IDENTITY RULE" not in read(cf):
        errs.append("repo/COORDINATION.md lacks LANE IDENTITY RULE")
    lanes = parse_lanes(root) or []
    for l in lanes:
        if l["mode"] == "root" and l["role"] in ("integrator/publisher", "owner of STANDARDS.md"):
            continue
        p = os.path.join(root, ".claude", "roles", l["lane"] + ".md")
        if os.path.isfile(p):
            t = read(p)
            if "## Lane identity" not in t:
                errs.append("charter %s lacks '## Lane identity'" % l["lane"])
            elif l["lane"] != "visitor" and l["mode"] == "read-only" and \
                    "visitor" in re.sub(r"## Lane identity\n.*?(?=\n## |\Z)", "", t, flags=re.S):
                errs.append("charter %s describes the lane `visitor`" % l["lane"])
    evd = os.path.join(root, "state", "evidence")
    att = sorted(f for f in os.listdir(evd) if f.startswith("attach-test-")) if os.path.isdir(evd) else []
    if att and read(os.path.join(evd, att[-1])).count("Expected answer to question 2") != 3:
        errs.append("attach-test file lacks the per-mode expected answer to question 2 (modes A, B, C)")
    code, out = py(root, "project.py", "where", "--lane-of", root, "--json")
    if code != 0 or '"lane": "visitor"' not in out:
        errs.append("project.py where --lane-of <U> did not answer visitor (tool too old?): %s" % out[:120])
    for l in lanes:
        d = os.path.join(root, "wt-" + l["lane"])
        if l["mode"] == "worktree" and os.path.isdir(d):
            code, out = py(root, "project.py", "where", "--lane-of", d, "--json")
            if code != 0 or '"lane": "%s"' % l["lane"] not in out:
                errs.append("project.py where --lane-of wt-%s did not answer %s: %s" % (l["lane"], l["lane"], out[:120]))
    code, out = py(root, "project.py", "where")
    for l in lanes:
        if not re.search(r"^\s+%s\s+%s\s" % (re.escape(l["lane"]), re.escape(l["mode"])), out, flags=re.M):
            errs.append("project.py where does not print the lane-table row for %s" % l["lane"])
    return errs


def check_findings(root):
    """Text must agree with the recorded answers: isolation wording vs mc-isolation/worktree lanes (2.2), section 8 vs the
    scheduler state, section 6 vs the standards lane, the diary's commit line vs the repo, level_by_module lists all modules."""
    errs = []
    cm = read(os.path.join(root, "CLAUDE.md"))
    coord = read(os.path.join(root, "repo", "COORDINATION.md")) if os.path.isfile(os.path.join(root, "repo", "COORDINATION.md")) else ""
    dev = os.path.join(root, ".claude", "roles", "devops.md")
    devt = read(dev) if os.path.isfile(dev) else ""
    lv = dict(re.findall(r"([\w-]+): (lite|full|n/a)", hdr(root, "level_by_module") or ""))
    lanes = parse_lanes(root) or []
    for m in MODULES:
        if m not in lv:
            errs.append("level_by_module does not list %s (a declined module is listed as n/a)" % m)
    no_wt = not any(l["mode"] == "worktree" for l in lanes)
    for name, txt in (("CLAUDE.md", cm), ("COORDINATION.md", coord), ("roles/devops.md", devt)):
        if lv.get("mc-isolation") == "n/a" and ("(degraded)" in txt or "WORKTREE CREATION RULE" in txt):
            errs.append("%s has degraded-integrate / worktree-creation text although mc-isolation is n/a" % name)
        if no_wt and "hats coordinate through" in txt:
            errs.append("%s says chats coordinate through the trunk although there is no worktree lane" % name)
    m = re.search(r"state: ([\w-]+)", hdr(root, "scheduler") or "")
    if "\n## 8." in cm and m and m.group(1) != "registered":
        if "nothing is watching" not in cm.split("\n## 8.", 1)[1].split("\n## ", 1)[0]:
            errs.append("CLAUDE.md section 8 does not say nothing is watching (scheduler.state=%s)" % m.group(1))
    if not any(l["lane"] == "standards" for l in lanes) and "\n## 6." in cm:
        if "add-module" in cm.split("\n## 6.", 1)[1].split("\n## ", 1)[0]:
            errs.append("CLAUDE.md section 6 points at the builder-side add-module although there is no standards lane")
    diary = os.path.join(root, "repo", "PROCESS_DIARY.md")
    code, out = git(os.path.join(root, "repo"), "rev-parse", "--verify", "HEAD")
    if os.path.isfile(diary) and code == 0 and "no commit yet" in read(diary):
        errs.append("PROCESS_DIARY.md says the repo has no commit yet although HEAD exists")
    return errs


def run_checks(root):
    res = []  # (name, status, detail)

    def add(name, ok, detail="", skip=False):
        res.append((name, "SKIP" if skip else ("PASS" if ok else "FAIL"), detail))

    tools = os.path.join(root, "tools")
    code, out = py(root, "project.py", "doctor")
    add("doctor", code == 0, out if code else "", skip=False)

    if os.path.isfile(os.path.join(tools, "board.py")):
        code, out = py(root, "board.py", "audit")
        add("board-audit", code == 0, out if code else "")
    else:
        add("board-audit", True, "board.py not installed", skip=True)
    if os.path.isfile(os.path.join(tools, "tripwire.py")):
        code, out = py(root, "tripwire.py", "--check")
        add("tripwire-check", code == 0, out if code else "")
    else:
        add("tripwire-check", True, "tripwire.py not installed", skip=True)

    cm = read(os.path.join(root, "CLAUDE.md"))
    n = len(cm.rstrip("\n").split("\n"))
    heads = re.findall(r"^## (.*)$", cm, flags=re.M)
    nums = [re.match(r"(\d+)\. \S", h) for h in heads]
    errs = []
    if n > 120:
        errs.append("%d lines (> 120)" % n)
    if len(heads) != 10 or any(m is None for m in nums) or [int(m.group(1)) for m in nums] != list(range(1, 11)):
        errs.append("headings not exactly '## N. Title' for N=1..10: %r" % heads)
    add("claude-md", not errs, "; ".join(errs))

    files = project_files(root)
    bad = []
    for p in files:
        if os.path.basename(p) == "WRITE_LOG.jsonl" or p.startswith(tools) and p.endswith(".py"):
            continue
        for m in PLACEHOLDER.finditer(read(p)):
            bad.append("%s: %s" % (os.path.relpath(p, root), m.group(0)))
    add("placeholders", not bad, "; ".join(bad[:10]))

    bad = []
    for p in files:
        if os.path.relpath(p, root).startswith("state" + os.sep + "evidence"):
            continue
        txt = read(p)
        for pat in DEP_PATTERNS:
            if re.search(pat, txt):
                bad.append("%s matches %s" % (os.path.relpath(p, root), pat))
    add("no-plugin-deps", not bad, "; ".join(bad[:10]))

    bad = [os.path.relpath(p, root) for p in files if b"\r" in open(p, "rb").read()]
    add("line-endings", not bad, "CR bytes in: " + ", ".join(bad[:10]) if bad else "")

    bad = []
    for sub in ("repo", "state", "tools"):
        path = os.path.join(root, sub)
        code, out = git(path, "config", "--local", "--get", "core.autocrlf")
        if out.strip().lower() != "false":
            bad.append("%s: core.autocrlf=%s (local), need false" % (sub, out.strip() or "unset"))
        ga = os.path.join(path, ".gitattributes")
        if not os.path.isfile(ga) or "* -text" not in [x.strip() for x in read(ga).splitlines()]:
            bad.append("%s: .gitattributes missing or lacks '* -text'" % sub)
    add("git-settings", not bad, "; ".join(bad))

    lanes = parse_lanes(root)
    if lanes is None:
        add("worktrees", False, "no parseable lanes: line in PIPELINE.state.md")
    else:
        want = sorted(os.path.normcase(os.path.join(root, "wt-" + l["lane"])) for l in lanes if l["mode"] == "worktree")
        if git(os.path.join(root, "repo"), "rev-parse", "--verify", "HEAD")[0] != 0:
            want = []  # no initial commit yet (no-commit handoff): no worktree can exist
        code, out = git(os.path.join(root, "repo"), "worktree", "list", "--porcelain")
        have = []
        for line in out.splitlines():
            if line.startswith("worktree "):
                have.append(os.path.normcase(os.path.normpath(line[9:].strip())))
        main = os.path.normcase(os.path.normpath(os.path.join(root, "repo")))
        have = sorted(h for h in have if h != main)
        want = [os.path.normpath(w) for w in want]
        detail = ""
        if have != want:
            detail = "expected %s, found %s" % (want, have)
        add("worktrees", have == want, detail)
    for name, fn in (("lanes-charters", check_lanes_charters), ("charter-hashes", check_hashes), ("vocab", check_vocab),
                     ("degraded", check_degraded), ("scheduler-text", check_scheduler_text),
                     ("settings-commands", check_settings_commands), ("tools-referenced", check_tools_referenced),
                     ("board-reader", check_board_reader),
                     ("attach-test", check_attach_test), ("derivation", check_derivation),
                     ("lane-identity", check_lane_identity), ("kit-only-docs", check_kit_only_docs),
                     ("findings", check_findings),
                     ("wordings", check_wordings)):
        try:
            e = fn(root)
        except Exception as ex:  # a garbled header is a failure, not a crash
            e = ["%s: %s" % (type(ex).__name__, ex)]
        add(name, not e, "; ".join(e[:6]))
    return res


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(2)
    root = os.path.abspath(args[0])
    if not os.path.isfile(os.path.join(root, "state", "PIPELINE.state.md")):
        print("not a workflow-kit project (no state\\PIPELINE.state.md): " + root)
        sys.exit(2)
    res = run_checks(root)
    if "--json" in sys.argv:
        print(json.dumps([{"check": n, "status": s, "detail": d} for n, s, d in res], indent=2))
    else:
        for n, s, d in res:
            print("%-5s %-15s %s" % (s, n, d.replace("\n", " | ")[:400]))
    sys.exit(1 if any(s == "FAIL" for _, s, _ in res) else 0)


if __name__ == "__main__":
    main()
