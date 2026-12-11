#!/usr/bin/env python
r"""render_check.py - thin test harness over the generator's render function (plugin\generator\kitgen.py).

The rendering itself (placeholder substitution, contract 2.2 generated blocks, the derivation table R1-R16 of contract
2.4) lives in kitgen.py, the same code build_project.py runs; the shared tables live in generator\data\kit.json. This file
only renders each sample answers file in memory and checks the result.
Usage: python -P render_check.py ANSWERS.json [ANSWERS2.json ...] [--out DIR] [--templates DIR]
Required input keys: root, trunk, date, levels (4 modules), lanes (name + mode, optional kind/subtree/role),
integrate_installed. Optional (derived when absent): project_name, slug, purpose, profile, profile_basis, build_reason,
live_env, answers, scheduler, preauth, parents_created, declined, commit_trailer.
Fails (exit 1) when: any template file contains a CR byte (templates are LF only); a role charter line has an
odd number of backticks (nested or unbalanced code span); any `{{` placeholder remains in any rendered file; CLAUDE.md > 120 lines;
CLAUDE.md lacks exactly ten `## N. Title` headings numbered 1..10 contiguous; the lane table row
count differs from the lane count; a Worktree cell names a worktree for a non-worktree lane; the lane identity rule (2.5) is
missing from CLAUDE.md / COORDINATION.md / the builder and read-only charters; a non-visitor read-only charter describes
itself as `visitor`; a given profile differs from the computed one; the SCOPE_ROWS are not the eight R14 rows; the
create-parent-folder preauth row disagrees with parents_created; a preauth row is outside the 6.1 vocabulary;
any rendered file or shipped tool names a kit-only document (BUILT-PROJECT-CONTRACT, INSTALL-SCOPES, START-HERE,
PILOT-FINDINGS, CATALOG.md); parallel_chats or state_outside_git disagrees with R10; scheduler.state and the
scheduler-commands-printed row disagree; MODULE_ROWS are not in the fixed R13 order; the MECHANICAL_RESULTS bullets differ
from contract 2.6; the optional document-only reading section of the attach-test file is missing or malformed;
state\live_paths.regex or state\watched.txt does not parse with the shipped projectroot.py; isolation text contradicts the
levels (a "degraded" integrate note or worktree/trunk-coordination rules with mc-isolation declined or no worktree lane);
section 8 of CLAUDE.md does not say nothing is watching while the task is unregistered; section 6 points a project without a
standards lane at the builder-side add-module; the PROCESS_DIARY says "no commit yet" although a commit exists; any rendered
file names a kit tool (kit.json `tools.all`) that tool_files() does not install, unless it is followed directly by
` (not installed)` or `: not installed` (kit.json `not_installed_suffix`); the board files exist iff mc-coordination is not n/a.
Exit 0 = all passed. Stdlib only.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # importing the generator must leave no __pycache__ behind
sys.path.insert(0, os.path.join(HERE, "..", "generator"))
import kitgen  # noqa: E402  (the generator's render function; sys.dont_write_bytecode is the caller's business)
from kitgen import (KIT, MODULES, derive, mechanical, parallel_implied, render, sha, state_outside_implied,  # noqa: E402,F401
                    subst, tool_files)

ANSWER_KEYS = KIT["answer_keys"]
ANSWER_VALUES = {k: tuple(v) for k, v in KIT["answer_values"].items()}
PREAUTH_ROWS = tuple(KIT["preauth_rows"])
SCOPE_LABELS = KIT["scope_labels"]


def degraded_for(mod, lvl, integ_ok, has_wt=True):
    row = next((d for d in KIT["degraded"] if d["module"] == mod and d["level"] == lvl), None)
    if not row:
        return None
    if row.get("only_if") == "worktree-lane" and not has_wt:
        return None  # contract 7.1: no worktree lane, nothing to integrate, nothing missing
    return row["missing_if_integrate_installed"] if integ_ok and "missing_if_integrate_installed" in row else row["missing"]


def check_templates(tdir):
    errs = []
    for d, _, fs in os.walk(tdir):
        for f in fs:
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                raw = fh.read()
            if b"\r" in raw:
                errs.append("template %s has %d CR bytes (must be LF only)" % (os.path.relpath(p, tdir), raw.count(b"\r")))
    return errs


def check(a, files):
    errs = []
    for fn, txt in files.items():
        if fn.startswith("roles/"):
            for i, line in enumerate(txt.split("\n"), 1):
                if line.count("`") % 2:
                    errs.append("%s line %d: odd number of backticks (nested code span?)" % (fn, i))
    for fn, txt in files.items():
        for m in re.finditer(r"\{\{[A-Za-z_]*\}\}", txt):
            errs.append("%s: unresolved %s" % (fn, m.group(0)))
    c = files["CLAUDE.md"]
    n = len(c.rstrip("\n").split("\n"))
    if n > 120:
        errs.append("CLAUDE.md has %d lines (> 120)" % n)
    heads = re.findall(r"^## (.*)$", c, flags=re.M)
    nums = [re.match(r"(\d+)\. \S", h) for h in heads]
    if len(heads) != 10 or any(m is None for m in nums) or [int(m.group(1)) for m in nums] != list(range(1, 11)):
        errs.append("CLAUDE.md headings are not exactly '## N. Title' for N=1..10: %r" % heads)
    lane_rows = [l for l in c.split("\n") if l.startswith("| `") and "\\roles\\" in l]
    if len(lane_rows) != len(a["lanes"]):
        errs.append("lane table has %d rows for %d lanes" % (len(lane_rows), len(a["lanes"])))
    for l in lane_rows:
        cells = [x.strip() for x in l.strip("|").split("|")]
        ln = next((x for x in a["lanes"] if "`%s`" % x["name"] == cells[0]), None)
        if ln is None or (ln["mode"] == "worktree") != (cells[4] != "none"):
            errs.append("worktree cell wrong for row %s" % cells[0])
    errs += check_header(a, files)
    errs += check_derivation(a, files)
    for c in re.findall(r'"command": "([^"]*)"', files.get("settings.local.json", "")):
        if "python" in c and "python -P -B " not in c:
            errs.append("settings.local.json command %r does not use `python -P -B`" % c)
    errs += check_wordings(a, files)
    errs += check_findings(a, files)
    errs += check_kit_only_refs(files)
    errs += check_tools_referenced(a, files)
    return n, len(heads), errs


# a kit tool named in a document: `<name>.py` not glued to a longer word, with the one `not installed` exemption (kit.json)
TOOL_TOKEN = re.compile(r"(?<![\w.-])(%s)\.py(?!\w)(%s)?" % ("|".join(re.escape(n[:-3]) for n in KIT["tools"]["all"]),
                                                       KIT["not_installed_suffix"]))


def tool_mentions(txt):
    """[(tool file, exempt)] for every kit tool token in `txt`; exempt = followed by the `not installed` phrase."""
    return [(m.group(1) + ".py", bool(m.group(2))) for m in TOOL_TOKEN.finditer(txt)]


def check_tools_referenced(a, files):
    """Every kit tool a rendered file names must be installed (tool_files) or marked `not installed`; and no board file
    exists without the board."""
    errs = []
    have = set(tool_files(a)) | {"MANIFEST.json"}
    for fn, txt in files.items():
        for tool, exempt in tool_mentions(txt):
            if tool not in have and not exempt:
                errs.append("%s names %s, which is not installed at these levels" % (fn, tool))
    for fn in ("state/BOARD.md", "state/BOARD_ARCHIVE.md"):
        if (fn in files) != (a["levels"]["mc-coordination"] != "n/a"):
            errs.append("%s must exist exactly when mc-coordination is not n/a" % fn)
    # any request/text board rendered (name `*BOARD*.md` or a `| ID |` header, archives excluded) needs the reader
    boards = [fn for fn, txt in files.items()
              if fn.startswith("state/") and fn.lower().endswith(".md") and "ARCHIVE" not in fn.upper()
              and ("BOARD" in fn.upper() or re.search(r"^\|\s*ID\s*\|", txt, re.M))]
    if boards and "board.py" not in have:
        errs.append("%s rendered but board.py (the board reader) is not installed at these levels" % ", ".join(boards))
    return sorted(set(errs))


# Documents that exist only in the kit: a built project must never name them (it does not contain them).
KIT_ONLY = re.compile(KIT["kit_only_pattern"])


def check_kit_only_refs(files):
    errs = []
    for fn, txt in files.items():
        for m in KIT_ONLY.finditer(txt):
            errs.append("%s references the kit-only document %s" % (fn, m.group(0)))
    tdir = os.path.join(HERE, "..", "templates", "tools")
    for f in sorted(os.listdir(tdir)):
        if f.endswith(".py") or f.endswith(".json"):
            with open(os.path.join(tdir, f), encoding="utf-8") as fh:
                for m in KIT_ONLY.finditer(fh.read()):
                    errs.append("tools/%s references the kit-only document %s" % (f, m.group(0)))
    return errs


def check_wordings(a, files):
    """Contract 2.4 R10/R13/R15 and 2.6: the fixed wordings, the state files as the tools parse them, the module order."""
    import importlib.util
    import tempfile
    errs = []
    # R10: parallel_chats derived from the structure unless asked/brief; BUILD_REASON must agree
    ans = dict(re.findall(r"(\w+): (\w+ \([a-z]+\))", files["PIPELINE.state.md"].split("answers: ", 1)[1].split("\n", 1)[0]))
    if ans.get("parallel_chats", "").endswith("(inferred)") and (ans["parallel_chats"].startswith("yes")) != parallel_implied(a):
        errs.append("parallel_chats %s disagrees with the R10 rule" % ans["parallel_chats"])
    if "one chat works at a time" in files["PIPELINE.state.md"] + files["CLAUDE.md"] and ans.get("parallel_chats", "").startswith("yes"):
        errs.append("BUILD_REASON says 'one chat works at a time' but parallel_chats is yes")
    if parallel_implied(a) and ans.get("parallel_chats", "").endswith("(inferred)") and ans["parallel_chats"].startswith("no"):
        errs.append("parallel_chats inferred no although mc-isolation is full or several writing lanes exist")
    if ans.get("state_outside_git", "").endswith("(inferred)") and (ans["state_outside_git"].startswith("yes")) != state_outside_implied(a):
        errs.append("state_outside_git %s disagrees with the R10 rule" % ans["state_outside_git"])
    # R5/R11: a scheduler state other than `none` <=> the scheduler-commands-printed preauth row
    pre = {p["row"] for p in a["preauth"]}
    st = re.search(r"scheduler: .*state: ([\w-]+)", files["PIPELINE.state.md"])
    if st and (st.group(1) != "none") != ("scheduler-commands-printed" in pre):
        errs.append("scheduler.state=%s but preauth row scheduler-commands-printed is %s"
                    % (st.group(1), "present" if "scheduler-commands-printed" in pre else "absent"))
    # R13: MODULE_ROWS in the fixed order, standards row last
    pipe = files["PIPELINE.state.md"]
    sec = pipe.split("## Installed modules", 1)[1].split("\n\n")[0]
    mods = [l.split(" | ")[0][2:] for l in sec.split("\n") if l.startswith("| ")][1:]
    want = [m for m in MODULES if a["levels"][m] != "n/a"] + (["qk-standards"] if any(l["kind"] == "standards" for l in a["lanes"]) else [])
    if mods != want:
        errs.append("MODULE_ROWS order %r != fixed order %r (contract 2.4 R13)" % (mods, want))
    # R15 / 2.6: the MECHANICAL_RESULTS bullets
    att = files.get("state/evidence/attach-test-%s.md" % a["date"], "")
    mech = att.split("## Mechanical half", 1)[1].split("\n## ", 1)[0] if "## Mechanical half" in att else ""
    bullets = [l for l in mech.split("\n") if l.startswith("- ")]
    if bullets != mechanical(a, [l["name"] for l in a["lanes"] if l["mode"] == "worktree"]).split("\n"):
        errs.append("MECHANICAL_RESULTS bullets differ from the fixed list of contract 2.6")
    # optional builder document-only reading section: markers balanced, and it must not add numeric question rows
    if att.count("<!-- optional: builder document-only reading (begin) -->") != 1 or \
            att.count("<!-- optional: builder document-only reading (end) -->") != 1:
        errs.append("attach-test lacks the marked optional 'builder document-only reading' section (contract 2.6)")
    elif len(re.findall(r"^\| Q(\d+) \|", att, flags=re.M)) != 11:
        errs.append("the optional document-only reading section must hold rows Q1..Q11")
    # state files exactly as the tools parse them (projectroot.load_regex / read_watched on a temp copy)
    spec = importlib.util.spec_from_file_location("kit_pr_check", os.path.join(HERE, "..", "templates", "tools", "projectroot.py"))
    pr = importlib.util.module_from_spec(spec)
    old = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(pr)
    finally:
        sys.dont_write_bytecode = old
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "state"))
        for fn in ("live_paths.regex", "watched.txt"):
            with open(os.path.join(tmp, "state", fn), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(files["state/" + fn])
        try:
            pr.load_regex(tmp)
        except Exception as e:  # a bad regex line would break scratch_audit / run_once
            errs.append("state/live_paths.regex does not load: %s" % e)
        got = pr.read_watched(tmp)
        want_w = [("BOARD.md", "R", "BOARD_ARCHIVE.md")] if a["levels"]["mc-coordination"] in ("lite", "full") else []
        if got != want_w:
            errs.append("state/watched.txt parses to %r, expected %r (tripwire.py / guard.py format)" % (got, want_w))
    for fn in ("live_paths.regex", "watched.txt"):
        if not files["state/" + fn].startswith("# "):
            errs.append("state/%s must open with a comment line" % fn)
    return errs


def check_findings(a, files):
    """The five findings fixed in the generator/templates (contract 2.2, 2.4 R10, 2.6): text must agree with the answers."""
    errs = []
    c, coord, devops = files["CLAUDE.md"], files["COORDINATION.md"], files.get("roles/devops.md", "")
    pipe = files["PIPELINE.state.md"]
    declined = a["levels"]["mc-isolation"] == "n/a"
    no_wt = not any(l["mode"] == "worktree" for l in a["lanes"])
    for name, txt in (("CLAUDE.md", c), ("COORDINATION.md", coord), ("roles/devops.md", devops)):
        if declined and "(degraded)" in txt:
            errs.append("%s carries the 'degraded' integrate note although mc-isolation is declined" % name)
        if declined and ("WORKTREE CREATION RULE" in txt or "hats coordinate through" in txt):
            errs.append("%s carries worktree/trunk-coordination rules although mc-isolation is declined" % name)
        if no_wt and "hats coordinate through" in txt:
            errs.append("%s says chats coordinate through the trunk although no worktree lane exists" % name)
    if declined and "Level: n/a" not in coord:
        errs.append("COORDINATION isolation block does not say the module is declined")
    if no_wt and "worktree lanes" not in c:
        errs.append("CLAUDE.md does not say there are no worktree lanes")
    sec8 = c.split("## 8.", 1)[1].split("\n## ", 1)[0]
    if a["sched_state"] != "registered" and "nothing is watching" not in sec8:
        errs.append("CLAUDE.md section 8 does not state that nothing is watching until a task is registered")
    if not any(l["kind"] == "standards" for l in a["lanes"]):
        sec6 = c.split("## 6.", 1)[1].split("\n## ", 1)[0]
        if "add-module" in sec6 or "workflow-kit" in sec6:
            errs.append("CLAUDE.md section 6 points at the builder-side add-module although no standards lane exists")
        if "any root lane or the user may add" not in sec6:
            errs.append("CLAUDE.md section 6 does not say any root lane or the user may add STANDARDS.md by hand")
    if a["commit_made"] and "no commit yet" in files["PROCESS_DIARY.md"]:
        errs.append("PROCESS_DIARY says the repo has no commit yet although a commit exists")
    m = re.search(r"level_by_module: (.*)", pipe)
    if m:
        for mod in MODULES:
            if a["levels"][mod] == "n/a" and "%s: n/a" % mod not in m.group(1):
                errs.append("level_by_module does not list the declined module %s as n/a" % mod)
    return errs


def check_derivation(a, files):
    """Contract 2.4 / 2.5 / 1.3 consistency of the rendered project."""
    errs = []
    pipe, c, coord = files["PIPELINE.state.md"], files["CLAUDE.md"], files["COORDINATION.md"]
    if a["profile_mismatch"]:
        errs.append("input profile differs from the profile computed from the levels (R4: %s)" % a["profile"])
    if not re.fullmatch(r"[a-z0-9-]+", a["slug"]):
        errs.append("slug %r is not lowercase alphanumeric" % a["slug"])
    pre = {p["row"] for p in a["preauth"]}
    if ("create-parent-folder" in pre) != bool(a["parents_created"]):
        errs.append("create-parent-folder preauth row must exist iff a parent folder was created (1.3)")
    if a["sched_state"] != "none" and "scheduler-commands-printed" not in pre:
        errs.append("scheduler authorized yes needs the scheduler-commands-printed preauth row")
    sec = pipe.split("## System-wide", 1)[1].split("\n\n")[0] if "## System-wide" in pipe else ""
    rows = [l for l in sec.split("\n") if l.startswith("| ")][1:]
    want = [x.format(slug=a["slug"], root=a["root"]) for x in SCOPE_LABELS]
    got = [l.split(" | ")[0][2:] for l in rows]
    if got != want:
        errs.append("SCOPE_ROWS are not the eight R14 rows in order: %r" % got)
    if len(rows) == 8 and rows[6].split(" | ")[1].startswith("yes") != bool(a["parents_created"]):
        errs.append("SCOPE_ROWS parent-folder row disagrees with parents_created")
    n_tools = len(re.findall(r"^  - \{file: ", pipe, flags=re.M))
    att = files.get("state/evidence/attach-test-%s.md" % a["date"], "")
    if "doctor: exit 0, %d tool hashes match." % n_tools not in att:
        errs.append("attach-test MECHANICAL_RESULTS tool count does not equal the %d tool lines" % n_tools)
    if att.count("Expected answer to question 2") != 3:
        errs.append("attach-test must give the expected answer to question 2 for modes A, B and C")
    want_lbl = "derived from your answers" if a.get("profile_basis") == "asked" or any(
        str(v).endswith("(asked)") for v in (a.get("_given_answers") or {}).values()) else "derived without a user channel"
    if a["_confirm"] and "- Please confirm (%s): " % want_lbl not in pipe:
        errs.append("derived values but no please-confirm Handoffs bullet")
    if not a["_confirm"] and "Please confirm" in pipe:
        errs.append("please-confirm bullet present although nothing was derived")
    # lane identity (2.5)
    if "ONLY when the user names it" not in c or "wt-<lane>" not in c or "--lane-of" not in c:
        errs.append("CLAUDE.md lacks the lane identity rule (2.5)")
    if "LANE IDENTITY RULE" not in coord:
        errs.append("COORDINATION.md lacks the lane identity rule")
    for ln in a["lanes"]:
        if ln["kind"] not in ("builder", "visitor", "readonly"):
            continue
        txt = files["roles/%s.md" % ln["name"]]
        if "## Lane identity" not in txt:
            errs.append("charter %s lacks a '## Lane identity' section" % ln["name"])
        if ln["kind"] == "readonly":
            rest = re.sub(r"## Lane identity\n.*?(?=\n## |\Z)", "", txt, flags=re.S)
            if "visitor" in rest:
                errs.append("charter %s (read-only, not visitor) describes the lane `visitor` outside Lane identity" % ln["name"])
    return errs


def check_header(a, files):
    """Validate the rendered PIPELINE.state.md header against the contract 6.1 vocabularies and lane/charter rules."""
    errs = []
    txt = files["PIPELINE.state.md"]

    def hv(key):
        m = re.search(r"^%s: (.*)$" % key, txt, flags=re.M)
        if not m:
            errs.append("header key missing: %s" % key)
        return m.group(1) if m else ""
    if not re.fullmatch(r'none|".+"', hv("commit_trailer")):
        errs.append("commit_trailer must be `none` or a double-quoted string")
    pairs = re.findall(r"(\w+): (\w+) \((asked|brief|inferred)\)", hv("answers"))
    if [k for k, _, _ in pairs] != ANSWER_KEYS:
        errs.append("answers keys %r != %r" % ([k for k, _, _ in pairs], ANSWER_KEYS))
    for k, val, _ in pairs:
        if k in ANSWER_VALUES and val not in ANSWER_VALUES[k]:
            errs.append("answers.%s=%s not in %s" % (k, val, ANSWER_VALUES[k]))
    for row in re.findall(r"row: ([\w-]+)", hv("preauth")):
        if row not in PREAUTH_ROWS:
            errs.append("preauth row %r is not canonical %s" % (row, PREAUTH_ROWS))
    try:
        lanes, roles = json.loads(hv("lanes")), json.loads(hv("roles"))
    except ValueError as e:
        return errs + ["lanes/roles header is not single-line JSON: %s" % e]
    names = [l["lane"] for l in lanes]
    if names != [r["lane"] for r in roles]:
        errs.append("roles names %r != lanes names %r" % ([r["lane"] for r in roles], names))
    if names.count("visitor") != 1 or not any(l["lane"] == "visitor" and l["mode"] == "read-only" for l in lanes):
        errs.append("lanes must hold exactly one read-only lane named `visitor`")
    for n in names:
        if "roles/%s.md" % n not in files:
            errs.append("no charter rendered for lane %s" % n)
    for r in roles:
        if not re.fullmatch(r"[0-9a-f]{64}", r["charter_sha"]):
            errs.append("charter_sha of %s is not 64 hex" % r["lane"])
        elif r["charter_sha"] != sha(files["roles/%s.md" % r["lane"]]):
            errs.append("charter_sha of %s does not match the rendered charter" % r["lane"])
    integ_ok = bool(a.get("integrate_installed", False))
    for mod, lvl, deg in re.findall(r"([\w-]+): (lite|full|n/a)( \(degraded: [^)]*\))?", hv("level_by_module")):
        want = degraded_for(mod, lvl, integ_ok, any(l["mode"] == "worktree" for l in lanes))
        got = deg[len(" (degraded: "):-1] if deg else None
        if want != got:
            errs.append("level_by_module %s: %s degraded=%r, contract 7.1 says %r" % (mod, lvl, got, want))
    st = re.search(r"state: ([\w-]+)", hv("scheduler"))
    coord = files["COORDINATION.md"]
    if st and st.group(1) != "none" and "no scheduled task" in coord:
        errs.append("COORDINATION says 'no scheduled task' but scheduler.state=%s" % st.group(1))
    if st and st.group(1) == "unregistered-commands-printed" and "authorised but not registered" not in coord:
        errs.append("COORDINATION protection summary lacks the unregistered wording")
    att = files.get("state/evidence/attach-test-%s.md" % a["date"], "")
    rows = re.findall(r"^\| (\d+) \|", att, flags=re.M)
    if rows != [str(i) for i in range(1, 12)] or not all(m in att for m in ("Mode A", "Mode B", "Mode C", "Mode D")) \
            or "Chat half: PENDING (needs a human to start fresh chats; the builder cannot run them)." not in att:
        errs.append("attach-test file lacks the 11 questions / modes A-D / PENDING line")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("answers", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--templates", default=os.path.join(HERE, "..", "templates"))
    ns = ap.parse_args()
    tdir = os.path.abspath(ns.templates)
    bad = 0
    terrs = check_templates(tdir)
    for e in terrs:
        print("TEMPLATES FAIL: " + e)
    bad += bool(terrs)
    for path in ns.answers:
        with open(path, encoding="utf-8") as fh:
            a = json.load(fh)
        a.setdefault("trunk", "master")  # the generator detects it; this harness has no git
        name = os.path.basename(path)
        files, a = render(a, tdir)
        n, nh, errs = check(a, files)
        if ns.out:
            for fn, txt in files.items():
                p = os.path.join(ns.out, os.path.splitext(name)[0], fn)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(txt)
        print("%s: %s  (files=%d, CLAUDE.md lines=%d, sections=%d, lanes=%d)"
              % (name, "FAIL" if errs else "PASS", len(files), n, nh, len(a["lanes"])))
        for e in errs:
            print("  - " + e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
