"""kitgen.py - the deterministic core of the project generator: validation, the derivation rules R1-R16 of contract 2.4,
and the rendering of every template (the deterministic part of the init skill). Pure functions over an answers dict; no file is written here.

Used by build_project.py (the generator) and by tests/render_check.py (the thin harness that checks what this renders).
All shared tables (degraded levels, module-to-tools lists, vocabularies, lane kinds, preauth names) live in
data/kit.json, the one copy that tests/build_check.py reads too.
Stdlib only, Python 3.11+.
"""
import copy
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def load_kit(path=None):
    with open(path or os.path.join(HERE, "data", "kit.json"), encoding="utf-8") as fh:
        return json.load(fh)


KIT = load_kit()
MODULES = KIT["modules"]
ANSWER_KEYS = KIT["answer_keys"]
VISITOR_ROLE = KIT["lane_kinds"]["visitor"]["role"]
B = chr(92)  # one backslash, for the Windows paths in the wordings
PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")
TOP_KEYS = {"project_name", "purpose", "slug", "root", "trunk", "date", "profile", "profile_basis", "build_reason",
            "live_env", "levels", "lanes", "integrate_installed", "declined", "scheduler", "answers", "preauth",
            "parents_created", "commit_trailer"}
LANE_KEYS = {"name", "mode", "kind", "subtree", "role"}


def jline(obj):
    """Single-line compact JSON (the header values of PIPELINE.state.md, contract 6)."""
    return json.dumps(obj, separators=(",", ":"))


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def subst(text, vals):
    return PLACEHOLDER.sub(lambda m: vals.get(m.group(1), m.group(0)), text)


def base_level(level):
    return level.split(" ")[0]


# ---------------------------------------------------------------- validation (generator input; exit 2 on any error)
def validate(a):
    """Return a list of precise error strings; empty = the answers are usable. Never raises on bad shapes."""
    errs = []
    if not isinstance(a, dict):
        return ["answers file must hold one JSON object"]
    for k in a:
        if k not in TOP_KEYS and not k.startswith("_"):
            errs.append("unknown key %r (allowed: %s)" % (k, ", ".join(sorted(TOP_KEYS))))
    for k in ("project_name", "purpose", "build_reason", "live_env", "commit_trailer"):
        v = a.get(k)
        if v is not None and (not isinstance(v, str) or not v.strip() or re.search(r"[\r\n\t\x00]", v)):
            errs.append("%s must be a non-empty single-line string" % k)
    if a.get("slug") is not None and not re.fullmatch(r"[a-z0-9-]{1,32}", str(a["slug"])):
        errs.append("slug %r must match [a-z0-9-]{1,32}" % (a["slug"],))
    if a.get("date") is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(a["date"])):
        errs.append("date %r must be YYYY-MM-DD" % (a["date"],))
    if a.get("trunk") is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,60}", str(a["trunk"])):
        errs.append("trunk %r is not a plain branch name" % (a["trunk"],))
    if a.get("profile_basis") is not None and a["profile_basis"] not in KIT["answer_sources"]:
        errs.append("profile_basis %r not in %s" % (a["profile_basis"], KIT["answer_sources"]))
    if a.get("integrate_installed") not in (None, True, False):
        errs.append("integrate_installed must be true or false")
    if a.get("integrate_installed") is True:
        errs.append("integrate_installed=true but the kit ships no tools/integrate.py")
    # levels
    lv = a.get("levels")
    if not isinstance(lv, dict):
        errs.append("levels must be an object with the four modules %s" % MODULES)
        lv = {}
    else:
        for m in MODULES:
            if lv.get(m) not in KIT["levels"]:
                errs.append("levels.%s=%r not in %s" % (m, lv.get(m), KIT["levels"]))
        for k in lv:
            if k not in MODULES:
                errs.append("levels has unknown module %r" % k)
    # lanes
    lanes = a.get("lanes")
    if not isinstance(lanes, list) or not lanes:
        errs.append("lanes must be a non-empty list of {name, mode, [kind, subtree, role]}")
        lanes = []
    seen, subtrees, kinds = set(), set(), []
    for i, ln in enumerate(lanes):
        if not isinstance(ln, dict):
            errs.append("lanes[%d] is not an object" % i)
            continue
        for k in ln:
            if k not in LANE_KEYS:
                errs.append("lanes[%d] has unknown key %r" % (i, k))
        name, mode = ln.get("name"), ln.get("mode")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,30}", name):
            errs.append("lanes[%d].name %r must match [a-z][a-z0-9-]{0,30}" % (i, name))
            continue
        if name in ("repo", "state", "tools"):
            errs.append("lane name %r is reserved" % name)
        if name in seen:
            errs.append("lane %r appears twice" % name)
        seen.add(name)
        if mode not in KIT["lane_modes"]:
            errs.append("lane %s: mode %r not in %s" % (name, mode, KIT["lane_modes"]))
            continue
        kind = ln.get("kind") or KIT["lane_kind_by_name"].get(name, "readonly" if mode == "read-only" else "builder")
        if kind not in KIT["lane_kinds"]:
            errs.append("lane %s: kind %r not in %s" % (name, kind, sorted(KIT["lane_kinds"])))
            continue
        kinds.append(kind)
        if mode not in KIT["lane_kinds"][kind]["mode"]:
            errs.append("lane %s: kind %s needs mode %s, got %s" % (name, kind, "/".join(KIT["lane_kinds"][kind]["mode"]), mode))
        if kind in ("devops", "standards", "visitor") and KIT["lane_kind_by_name"].get(name) != kind:
            errs.append("lane %s: kind %s is reserved for the lane named %s" % (name, kind, kind))
        if KIT["lane_kind_by_name"].get(name) and kind != KIT["lane_kind_by_name"][name]:
            errs.append("lane %s must have kind %s" % (name, KIT["lane_kind_by_name"][name]))
        st = ln.get("subtree")
        if st is not None:
            if kind != "builder":
                errs.append("lane %s: subtree only applies to builder lanes" % name)
            elif (not isinstance(st, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+(\\[A-Za-z0-9_.-]+)*\\?", st)
                  or any(p in (".", "..") for p in st.strip("\\").split("\\")) or st.strip("\\").startswith(".git")):
                errs.append("lane %s: subtree %r must be a relative folder path without .. (a-z, 0-9, _ . -)" % (name, st))
            else:
                key = st.strip("\\").lower()
                if key in subtrees:
                    errs.append("lane %s: subtree %r is used by another lane" % (name, st))
                subtrees.add(key)
        if ln.get("role") is not None and (not isinstance(ln["role"], str) or re.search(r"[\r\n|`]", ln["role"])):
            errs.append("lane %s: role must be a single-line string without | or backticks" % name)
    if lanes and not errs:
        pass
    if kinds.count("devops") != 1:
        errs.append("exactly one integrator lane named `devops` (mode root) is required, found %d" % kinds.count("devops"))
    if kinds.count("standards") > 1:
        errs.append("at most one `standards` lane")
    if kinds.count("visitor") > 1:
        errs.append("lane `visitor` appears twice")
    wt = [ln for ln in lanes if isinstance(ln, dict) and ln.get("mode") == "worktree"]
    if wt and lv.get("mc-isolation") == "n/a":
        errs.append("worktree lane(s) %s need mc-isolation lite or full, not n/a" % ", ".join(l["name"] for l in wt))
    # answers
    ans = a.get("answers")
    if ans is not None:
        if not isinstance(ans, dict):
            errs.append("answers must be an object")
        else:
            for k, v in ans.items():
                if k not in ANSWER_KEYS:
                    errs.append("answers has unknown key %r (allowed: %s)" % (k, ", ".join(ANSWER_KEYS)))
                    continue
                m = re.fullmatch(r"(\S+) \((%s)\)" % "|".join(KIT["answer_sources"]), v if isinstance(v, str) else "")
                if not m:
                    errs.append("answers.%s=%r must read '<value> (asked|brief|inferred)'" % (k, v))
                elif m.group(1) not in KIT["answer_values"][k]:
                    errs.append("answers.%s=%s not in %s" % (k, m.group(1), KIT["answer_values"][k]))
            if isinstance(ans.get("live_environment"), str) and ans["live_environment"].startswith("yes") and not a.get("live_env"):
                errs.append("answers.live_environment is yes: live_env (the description) is required")
    # preauth
    pre = a.get("preauth")
    if pre is not None:
        if not isinstance(pre, list):
            errs.append("preauth must be a list of {row, by}")
        else:
            rows = []
            for p in pre:
                if not isinstance(p, dict) or p.get("row") not in KIT["preauth_rows"]:
                    errs.append("preauth row %r not in %s" % (p.get("row") if isinstance(p, dict) else p, KIT["preauth_rows"]))
                    continue
                if p.get("by", "user via brief") not in KIT["preauth_by"]:
                    errs.append("preauth %s: by %r not in %s" % (p["row"], p.get("by"), KIT["preauth_by"]))
                if p["row"] in rows:
                    errs.append("preauth row %s appears twice" % p["row"])
                rows.append(p["row"])
    # scheduler
    sc = a.get("scheduler")
    if sc is not None:
        if not isinstance(sc, dict) or sc.get("authorized", "lite-alt") not in KIT["scheduler_authorized"]:
            errs.append("scheduler.authorized must be one of %s" % KIT["scheduler_authorized"])
        elif sc.get("state") is not None and (sc["state"] not in KIT["scheduler_states"][1:] or sc.get("authorized") != "yes"):
            errs.append("scheduler.state %r is only allowed with authorized yes, and must be one of %s"
                        % (sc["state"], KIT["scheduler_states"][1:]))
    # declined
    dec = a.get("declined", [])
    if not isinstance(dec, list):
        errs.append("declined must be a list")
    else:
        for m in dec:
            if m not in KIT["decline_order"]:
                errs.append("declined module %r not in %s" % (m, KIT["decline_order"]))
            elif m in MODULES and lv.get(m) not in ("n/a", None):
                errs.append("declined lists %s but levels.%s is %s (a declined module has level n/a)" % (m, m, lv.get(m)))
            elif m == "qk-standards" and "standards" in kinds:
                errs.append("declined lists qk-standards but a standards lane exists")
    if not isinstance(a.get("parents_created", []), list):
        errs.append("parents_created must be a list")
    return errs


# ---------------------------------------------------------------- derivation (contract 2.4)
def pick_profile(levels):
    """R4: (profile, closest preset or None, differing modules of the closest preset)."""
    best = None
    for p in KIT["presets"]:
        diff = [m for m, s in zip(MODULES, p["levels"]) if base_level(levels[m]) not in s]
        if not diff:
            return p["name"], None, []
        if best is None or len(diff) < len(best[2]):
            best = (p["name"], p["name"], diff)
    return "custom", best[1], best[2]


def writing_lanes(a):
    """Non-visitor lanes that can write: mode root or worktree (a read-only lane never counts)."""
    return [ln for ln in a["lanes"] if ln["kind"] != "visitor" and ln["mode"] in ("root", "worktree")]


def parallel_implied(a):
    """Contract 2.4 R10: parallel_chats is yes when mc-isolation is full, or lite with worktree lanes, or more than one
    non-visitor WRITING lane exists (an answer given with source asked or brief is never overridden)."""
    iso = a["levels"]["mc-isolation"]
    return (iso == "full" or (iso == "lite" and any(l["mode"] == "worktree" for l in a["lanes"]))
            or len(writing_lanes(a)) > 1)


def state_outside_implied(a):
    """Contract 2.4 R10: state_outside_git is yes when the board is installed (it always lives in state\\ outside git) or
    vr-state-protection is full."""
    return board_on(a) or a["levels"]["vr-state-protection"] == "full"


def confirm_label(a):
    """Contract 2.4 (R-handoff): the wording of the please-confirm bullet. `derived from your answers` when an interview
    happened (profile_basis is `asked`, or at least one GIVEN answers.* value carries source `asked`); otherwise
    `derived without a user channel` (a brief, or everything inferred)."""
    given = a.get("answers") if isinstance(a.get("answers"), dict) else {}
    asked = a.get("profile_basis") == "asked" or any(isinstance(v, str) and v.endswith("(asked)") for v in given.values())
    return "derived from your answers" if asked else "derived without a user channel"


def derive(a0):
    """Contract 2.4: fill every value the builder could not ask for. Returns a deep copy with `_confirm` (R-ordered)."""
    a = copy.deepcopy(a0)
    conf = []  # (rule number, text)
    folder = re.split(r"[\\/]", a["root"].rstrip("\\/"))[-1]
    if not a.get("project_name"):  # R1
        a["project_name"] = " ".join(w.capitalize() for w in re.split(r"[-_\s]+", folder) if w)
        conf.append((1, 'project name "%s" (from the umbrella folder name)' % a["project_name"]))
    if not a.get("slug"):  # R2
        first = a["project_name"].split()[0] if a["project_name"].split() else ""
        a["slug"] = re.sub(r"[^a-z0-9]", "", first.lower())[:12] or "project"
        conf.append((2, "slug `%s` (first word of the name, max 12)" % a["slug"]))
    if not a.get("purpose"):  # R3
        a["purpose"] = "Workflow-kit pipeline for %s." % a["project_name"]
        conf.append((3, 'purpose "%s"' % a["purpose"]))
    computed, closest, diff = pick_profile(a["levels"])  # R4
    a["profile_mismatch"] = bool(a.get("profile")) and a["profile"] != computed
    a["profile"] = computed
    if computed == "custom":
        conf.append((4, "profile `custom` (modules/levels differ from every preset; closest preset: %s, differs in %s)"
                     % (closest, ", ".join(diff))))
    a.setdefault("profile_basis", "inferred")  # R5
    a.setdefault("scheduler", {"authorized": "lite-alt"})  # init step 3 default: no answer = lite-alt
    for ln in a["lanes"]:  # R6-R8
        if "kind" not in ln:
            ln["kind"] = KIT["lane_kind_by_name"].get(ln["name"], "readonly" if ln["mode"] == "read-only" else "builder")
        if ln["kind"] == "builder":
            if not ln.get("subtree"):
                ln["subtree"] = ln["name"] + "\\"
                conf.append((7, "lane %s subtree `%s`" % (ln["name"], ln["subtree"])))
            elif not ln["subtree"].endswith("\\"):
                ln["subtree"] += "\\"
            ln["role"] = "builder of `%s`" % ln["subtree"]
        elif ln["kind"] in ("devops", "standards", "visitor"):
            ln["role"] = KIT["lane_kinds"][ln["kind"]]["role"]
        elif not ln.get("role"):
            ln["role"] = KIT["lane_kinds"]["readonly"]["role"]
            conf.append((8, 'lane %s role "triage / advisory"' % ln["name"]))
    if not any(l["kind"] == "visitor" for l in a["lanes"]):  # contract 2.1: the visitor lane is mandatory
        a["lanes"].append({"name": "visitor", "mode": "read-only", "kind": "visitor", "role": VISITOR_ROLE})
    a["lanes"] = [l for l in a["lanes"] if l["kind"] != "visitor"] + [l for l in a["lanes"] if l["kind"] == "visitor"]
    ans = {}  # R10
    for k in ANSWER_KEYS:
        ans[k] = a.get("answers", {}).get(k, "%s (inferred)" % KIT["answer_defaults"][k])
    if ans["parallel_chats"].endswith("(inferred)"):
        ans["parallel_chats"] = "%s (inferred)" % ("yes" if parallel_implied(a) else "no")
    if ans["state_outside_git"].endswith("(inferred)"):
        ans["state_outside_git"] = "%s (inferred)" % ("yes" if state_outside_implied(a) else "no")
    a["answers"] = ans
    inferred = [k for k in ANSWER_KEYS if ans[k].endswith("(inferred)")]
    a.setdefault("live_env", "none")
    if not a.get("build_reason"):  # R9
        val = lambda k: ans[k].split(" ")[0]
        cl = ["several chats work in parallel" if val("parallel_chats") == "yes" else "one chat works at a time",
              "output ships to others" if val("ships_to_others") == "yes" else "output stays in-house"]
        if val("live_environment") == "yes":
            cl.append("a live environment must never be written (%s)" % a["live_env"])
        if val("state_outside_git") == "yes":
            cl.append("shared state lives outside git")
        a["build_reason"] = "Pipeline for %s: %s; stakes %s." % (a["project_name"], ", ".join(cl), val("stakes"))
        conf.append((9, "build reason"))
    if inferred:
        conf.append((10, "inferred answers: " + ", ".join(inferred)))
    pre = [dict(p) for p in a.get("preauth", []) if p["row"] != "create-parent-folder"]  # R11
    for p in pre:
        p.setdefault("by", "user via brief")
    # R5/R11: a brief that asks for the scheduled task (commands printed/handed over) implies the preauth row, even when the
    # brief did not list it under pre-authorizations. Only possible when tripwire.py is installed (vr-state-protection full).
    sc = a["scheduler"]
    a["sched_unavailable"] = sc["authorized"] == "yes" and a["levels"]["vr-state-protection"] != "full"
    sched_on = sc["authorized"] == "yes" and not a["sched_unavailable"]
    a["sched_state"] = (sc.get("state") or "unregistered-commands-printed") if sched_on else "none"
    if sched_on and not any(p["row"] == "scheduler-commands-printed" for p in pre):
        pre.append({"row": "scheduler-commands-printed", "by": "user via brief"})
    a.setdefault("parents_created", [])
    if a["parents_created"]:
        pre.append({"row": "create-parent-folder", "by": "user via brief"})
    a["preauth"] = pre
    a.setdefault("declined", [])
    a["commit_made"] = bool(a.get("_commit_made", any(p["row"] == "initial-commit" for p in pre)))
    a["_confirm"] = [t for _, t in sorted(conf, key=lambda x: x[0])]
    a["_confirm_label"] = confirm_label(a0)
    a["_given_answers"] = dict(a0["answers"]) if isinstance(a0.get("answers"), dict) else {}
    return a


def scope_rows(a):
    """R14: the eight system-wide rows."""
    pre = {p["row"]: p["by"] for p in a["preauth"]}
    d, slug, root = a["date"], a["slug"], a["root"]
    rows = []

    def add(i, answer, who):
        rows.append("| %s | %s | %s | %s |" % (KIT["scope_labels"][i].format(slug=slug, root=root), answer, who, d))
    auth, st = a["scheduler"]["authorized"], a["sched_state"]
    if st == "registered":
        add(0, "yes (registered by the user; commands in CLAUDE.md section 8)", pre.get("scheduler-commands-printed", "builder (default)"))
    elif st != "none":
        add(0, "yes (commands printed in CLAUDE.md section 8 and the build summary; NOT registered)",
            pre.get("scheduler-commands-printed", "builder (default)"))
    elif auth == "no":
        add(0, "no", "builder (default)")
    else:
        add(0, "lite-alt (no task; tripwire runs on demand)", "builder (default)")
    if "session-start-hook" in pre:
        add(1, "yes (.claude\\settings.local.json written)", pre["session-start-hook"])
    else:
        add(1, "no", "builder (default)")
    add(2, "not done (the builder never writes these)", "builder (rule)")
    if "git-local-identity" in pre:
        add(3, "yes (`%s-devops`, --local only)" % slug, pre["git-local-identity"])
    elif "initial-commit" in pre:
        add(3, "yes (`%s-devops`, --local only)" % slug, pre["initial-commit"] + " (implied by initial-commit)")
    else:
        add(3, "no (no commit made)", "builder (default)")
    if "initial-commit" in pre:
        add(4, "yes (explicit paths in repo\\, state\\, tools\\; worktrees for the worktree lanes)", pre["initial-commit"])
    else:
        add(4, "no (commands recorded in Handoffs)", "builder (default)")
    add(5, "yes (created by init, local settings only)", "builder (contract 1.1)")
    if a["parents_created"]:
        add(6, "yes (created: %s)" % ", ".join(a["parents_created"]), pre["create-parent-folder"])
    else:
        add(6, "not needed (umbrella parent existed)", "builder (default)")
    add(7, "yes (no project file mentions the plugin or the kit path)", "builder (rule)")
    return "\n".join(rows)


def lane_cells(a, ln):
    root = a["root"]
    kind, mode = ln["kind"], ln["mode"]
    if kind == "devops":
        return "integrator/publisher", "`repo\\` git ops; shared root docs it owns", "none"
    if kind == "standards":
        return "owner of STANDARDS.md", "`repo\\STANDARDS.md` only, committed same turn", "none"
    if kind in ("visitor", "readonly"):
        return ln["role"], "nothing in repo; own files under `state\\evidence\\`", "none"
    role = "builder of `%s`" % ln["subtree"]
    if mode == "worktree":
        return (role, "`wt-%s\\%s**` only" % (ln["name"], ln["subtree"]),
                "`%s\\wt-%s` (branch `%s`)" % (root, ln["name"], ln["name"]))
    return role, "`repo\\%s**` only, committed same turn" % ln["subtree"], "none"


def writes_path(ln):
    """Bare writable path (no backticks) for WRITES: wt-api/api/** or repo/docs/** ; empty for non-builders."""
    if ln["kind"] != "builder":
        return ""
    base = ("wt-%s\\" % ln["name"]) if ln["mode"] == "worktree" else "repo\\"
    return base + ln["subtree"] + "**"


def lane_table(a):
    def key(l):
        if l["kind"] == "devops":
            return 0
        if l["kind"] == "standards":
            return 1
        if l["kind"] == "visitor":
            return 5
        return {"root": 2, "worktree": 3, "read-only": 4}[l["mode"]]
    rows = ["| Lane | Role | Mode | Writes | Worktree | Charter |", "|---|---|---|---|---|---|"]
    for ln in sorted(a["lanes"], key=key):
        role, writes, wt = lane_cells(a, ln)
        rows.append("| `%s` | %s | `%s` | %s | %s | `.claude\\roles\\%s.md` |"
                    % (ln["name"], role, ln["mode"], writes, wt, ln["name"]))
    return "\n".join(rows)


def subagents(a):
    if a["levels"]["mc-coordination"] == "n/a":
        return "None installed; chats do this work themselves.", []
    if a["levels"]["mc-coordination"] != "full":
        return ("None installed; chats do this work themselves (the board is then written by the %s lane via board_add.py)."
                % a["integrator"]), []
    hdr = "| Agent | What it does | Writes ONE file | Charter | Dispatch |\n|---|---|---|---|---|\n"
    row = ("| `board-writer` | sole writer of the request board: files rows, flips status, notes, ingests inbox drops "
           "| `state\\BOARD.md` (+ archive on a sweep) | `.claude\\agents\\board-writer.md` "
           "| writes only; to read, run `board.py` directly |")
    return hdr + row, ["board-writer"]


def standards(a):
    if any(l["kind"] == "standards" for l in a["lanes"]):
        return ("`repo\\STANDARDS.md` = the ratified conventions (id, rule, dated reason, lanes bound) every lane follows. "
                "Owner: lane `standards`, the only editor.\n"
                "Never hand-edit it, even a typo: %s "
                "Charter: `.claude\\roles\\standards.md`."
                % ("file a board request (or `inbox.py drop --to standards`) to the owner." if board_on(a)
                   else "ask the user to relay the change to the owner."))
    return ("none: no STANDARDS.md and no standards owner. Nothing is owned; any root lane or the user may add "
            "`repo\\STANDARDS.md` by hand and commit it the same turn.")


def optional_agents(installed):
    out = []
    for spec in KIT["optional_agents"]:
        yes = spec["key"] in installed
        tail = "Charter: `.claude\\agents\\%s.md`." % spec["key"] if yes else "(not installed: do not look for it)"
        out.append("- %s: installed %s. When: %s. %s" % (spec["label"], "yes" if yes else "no", spec["when"], tail))
    return "\n".join(out)


def scheduling(a):
    root, slug = a["root"], a["slug"]
    tn = '"%s-BoardWatch"' % slug
    st = a["sched_state"]
    if st == "unregistered-commands-printed":
        return ("Scheduled task %s-BoardWatch authorised; the user registers it (the builder never does). "
                "Until the user registers it, nothing is watching.\n"
                'Add: schtasks /Create /SC MINUTE /MO 5 /TN %s /TR "python -P %s\\tools\\tripwire.py --quiet"\n'
                "Check: schtasks /Query /TN %s   Remove: schtasks /Delete /TN %s /F" % (slug, tn, root, tn, tn))
    if st == "registered":
        return ('Scheduled task %s-BoardWatch registered by the user: every 5 minutes it runs '
                '`python -P %s\\tools\\tripwire.py --quiet`.\n'
                "Check: schtasks /Query /TN %s   Remove: schtasks /Delete /TN %s /F" % (slug, root, tn, tn))
    if not has_tool(a, "tripwire.py"):
        return ("none; no tripwire is installed (vr-state-protection is %s), so nothing raises `state\\ALERT.txt` by itself. "
                "With no session open nothing is watching." % a["levels"]["vr-state-protection"])
    return ("none; tripwire runs from tools on demand (python -P %s\\tools\\tripwire.py --check). "
            "With no session open nothing is watching." % root)


def tool_files(a):
    lv = a["levels"]
    t = list(KIT["tools"]["core"])
    for mod, by_level in KIT["tools"]["by_module"].items():
        t += by_level.get(lv[mod], [])
    out = []
    for f in t:
        if f not in out:
            out.append(f)
    return out


def has_tool(a, name):
    """True when the kit tool `name` (e.g. tripwire.py) is installed in this project's tools\\."""
    return name in tool_files(a)


def board_on(a):
    """The request board, drop-box and their tools exist (mc-coordination lite or full)."""
    return a["levels"]["mc-coordination"] != "n/a"


def yn(flag):
    return "yes" if flag else "no"


def tier(board, agent):
    """Snippet key for text that differs by board / board-writer agent: `bw` (agent installed), `board`, `none`."""
    return "bw" if agent else ("board" if board else "none")


def mech_items(a, wts):
    """Contract 2.6: the MECHANICAL_RESULTS checks in their fixed order: (key, label, bullet text, installed). A check whose
    tool is not installed reads `<tool>: not installed, skipped.`"""
    tools, r, integ = tool_files(a), a["root"], a["integrator"]
    out = [("doctor", "project.py doctor",
            "- project.py doctor: exit 0, %d tool hashes match." % len([t for t in tools if t.endswith(".py")]), True),
           ("where", "project.py where",
            "- project.py where: exit 0; %d lanes printed; `--lane-of %s` and `--lane-of %s\\repo`: visitor."
            % (len(a["lanes"]), r, r), True)]
    for w in wts:
        lab = "project.py where --lane-of %s\\wt-%s" % (r, w)
        out.append(("wt:" + w, lab, ("- %s: %s." % (lab, w)) if a["commit_made"] else
                    ("- %s: not run (worktree not created: no initial commit)." % lab), a["commit_made"]))
    if not wts:
        lab = "project.py where --lane-of %s\\wt-<lane>" % r
        out.append(("wt-none", lab, "- %s: not applicable (no worktree lanes)." % lab, True))

    def tool(key, name, label, text):
        ok = name in tools
        out.append((key, label, ("- " + text) if ok else "- %s: not installed, skipped." % name, ok))
    tool("board-audit", "board.py", "board.py audit", "board.py audit: exit 0.")
    tool("board-mine", "board.py", "board.py mine %s" % integ, "board.py mine %s: exit 0 with no env var set." % integ)
    tool("tripwire", "tripwire.py", "tripwire.py --check", "tripwire.py --check: exit 0, no ALERT.")
    tool("safe-write", "safe_write.py", "safe_write.py replace with a wrong --expect-sha",
         "safe_write.py replace with a wrong --expect-sha: refused, exit 3.")
    out.append(("root", "project.py run from a subfolder and with a path argument from another cwd",
                "- project.py run from a subfolder and with a path argument from another cwd: same root; an outside-root path "
                "refused, exit 2." if "safe_write.py" in tools else
                "- project.py run from a subfolder and with a path argument from another cwd: same root; no write tool is "
                "installed, so no outside-root refusal to test.", True))
    tool("inbox", "inbox.py", "inbox.py drop, list, plan",
         "inbox.py drop, list, plan: ok; the test drop moved to processed\\ with inbox.py done.")
    return out


def mechanical(a, wts, mode="fixed"):
    """The MECHANICAL_RESULTS block. mode `fixed` = the contract 2.6 bullets (all passed); `pending` = every check PENDING."""
    items = mech_items(a, wts)
    if mode == "pending":
        return "\n".join("- %s: PENDING (not yet run)." % lab for _, lab, _, ok in items if ok)
    return "\n".join(text for _, _, text, _ in items)


def live_paths_text(a):
    """Contract 2.6: state\\live_paths.regex. Only comments are written (the builder cannot invent patterns); with no
    pattern line the tools fall back to the default `[\\/]state[\\/]`."""
    readers = ("(read by scratch_audit.py and run_once.py)" if has_tool(a, "scratch_audit.py")
               else "(no scratch tool is installed to read this file: the rule is kept by hand)")
    lines = ["# live_paths.regex - one Python regular expression per line; do not escape |. Comment lines start with #.",
             "# A script that writes a path matching any line must carry an `if __name__ == \"__main__\":` guard %s." % readers,
             "# With no pattern line the default [\\/]state[\\/] applies."]
    lines.append("# Live environment: %s" % a.get("live_env", "none"))
    if a["answers"]["live_environment"].startswith("yes"):
        lines.append("# Add one regex per live shared path below this line.")
    return "\n".join(lines) + "\n"


def watched_text(a):
    """Contract 2.6: state\\watched.txt, lines NAME|PREFIX|ARCHIVE exactly as tripwire.py / guard.py parse them."""
    who = ("watched by tripwire.py and guard.py" if has_tool(a, "tripwire.py")
           else "a state watcher would watch (none is installed, so nothing reads this file yet)")
    lines = ["# watched.txt - files %s; one per line: NAME|PREFIX|ARCHIVE." % who,
             "# NAME is relative to state\\; PREFIX is the row-id prefix (empty if none); ARCHIVE is its archive file (empty if "
             "none). Comment lines start with #."]
    if board_on(a):
        lines.append("BOARD.md|R|BOARD_ARCHIVE.md")
    else:
        lines.append("# No board installed: nothing is watched. Add NAME|PREFIX|ARCHIVE lines when a watched file exists.")
    return "\n".join(lines) + "\n"


def settings_local_text(a):
    """init step 3: the optional SessionStart comfort hook (JSON-escaped backslashes)."""
    return json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command",
                                                              "command": "python -P -B %s\\tools\\project.py where" % a["root"]}]}]}}) + "\n"


def iso_kind(a):
    """Which isolation text applies: `declined` (mc-isolation n/a), `worktrees` (at least one worktree lane), else `single`."""
    if a["levels"]["mc-isolation"] == "n/a":
        return "declined"
    return "worktrees" if any(l["mode"] == "worktree" for l in a["lanes"]) else "single"


def rd(tdir, *p):
    with open(os.path.join(tdir, *p), encoding="utf-8") as fh:
        return fh.read()


def phrases(a, agents):
    """The short wordings that depend on WHICH tools are installed (tool_files) and whether the board-writer agent is.
    A document may name a kit tool only when it is installed (kit.json `not_installed_suffix` is the one exception)."""
    board, bw, integ = board_on(a), bool(agents), a["integrator"]
    wr = [t for t in ("safe_write.py", "board_apply.py", "board_add.py") if has_tool(a, t)]
    wr_list = " / ".join("`%s`" % t for t in wr)
    state_items = ((["BOARD.md"] if board else []) + ["WRITE_LOG.jsonl"] + (["ALERT.txt"] if has_tool(a, "tripwire.py") else [])
                   + (["inbox\\"] if board else []) + ["evidence\\", "PIPELINE.state.md"])
    extra = "".join(", " + n for n in ("guard.py", "tripwire.py") if has_tool(a, n))
    return {
        "BOARD_OR_WORD": "a board request or the user's word" if board else "the user's word",
        "REQ_FILED": "filed via the board" if board else "made by the user",
        "REQ_FILED_DROP": "filed via the board or the drop-box" if board else "made by the user",
        "ASK_INTEG": ("file a request to the integrator (%s) on the board" % integ) if board
        else "ask the user to bring in the integrator (%s)" % integ,
        "ASK_VIA": "the board" if board else "the user",
        "STD_REQ": "file a board request (or inbox drop)" if board else "ask the user to relay the change",
        "READONLY_REQ": "file requests via the drop-box" if board else "ask the user instead (no drop-box is installed)",
        "VISITOR_REQ_CHANNEL": "files requests through the drop-box" if board else "asks the user for anything it needs",
        "VISITOR_DROP_TAIL": " and, via the drop-box only, file requests" if board else "",
        "VISITOR_NEVER_BOARD": "the board or " if board else "",
        "STATE_LIST": ", ".join(state_items),
        "WHERE_PARTS": "root, lane table, `lane by cwd`, ALERT status" + (", `inbox: N pending`" if board else ""),
        "STATE_WRITE_TOOLS": wr_list,
        "SHARED_FILES": "`state%sBOARD.md` (+ archives, inbox)" % B if board else "none installed",
        "SAFE_WRITE_TOOLS": ("Tools: %s; each write is logged to `state%sWRITE_LOG.jsonl`." % (", ".join("`%s`" % t for t in wr), B))
        if wr else "No write tool is installed here, so there is no write log.",
        "SAFE_WRITE_ATTEST": "3. After a hand edit by a tool that does not log: `safe_write.py attest <file> --who <lane>`."
        if has_tool(a, "safe_write.py") else "3. After a hand edit, name the file and why in `repo%sPROCESS_DIARY.md` (no attest tool is installed)." % B,
        "RUN_ONCE_NOTE": " (`run_once.py`)" if has_tool(a, "run_once.py") else "",
        "COORD_CONSEQUENCE": KIT["consequence"]["mc-coordination"],
        "BW_SCOPED": " Chats that can dispatch board-writer may use its scoped mode." if bw else "",
        "BW_DISPATCH": " Dispatch board-writer for writes when available." if bw else "",
        "BW_EXTRA_TOOLS": extra,
        "BW_SWEEP_GUARD": " (guard before, fresh snapshot after)" if has_tool(a, "guard.py") else "",
        "DEVOPS_PURPOSE_TAIL": (", and acts as sole board writer when no board-writer agent is dispatchable" if bw else
                                ", and is the sole board writer (no board-writer agent is installed)") if board else "",
        "NEVER_BOARD_HAND": "; write the board by hand or a bare redirect" if board else "",
        "DEVOPS_DUTIES_HEAD": ("Inbox check (`board.py mine %s`), integrate on request (section Integrating), commit state archive "
                               "files after archive writes," % integ) if board else "Integrate on request (section Integrating),",
    }


def common_vals(a, tdir):
    man = json.loads(rd(tdir, "tools", "MANIFEST.json"))
    lv = a["levels"]
    wts = [l["name"] for l in a["lanes"] if l["mode"] == "worktree"]
    integ = next(l["name"] for l in a["lanes"] if l["kind"] == "devops")
    a["integrator"] = integ
    sub, agents = subagents(a)
    stds = next((l["name"] for l in a["lanes"] if l["kind"] == "standards"), None)
    tools = {t["file"]: t for t in man["tools"]}
    wanted = set(tool_files(a))  # MANIFEST order (sorted by file name), as the hand-built pilots list them
    tl = "\n".join("  - {file: %s, version: %s, sha256: %s}" % (t["file"], t["version"], t["sha256"])
                   for t in man["tools"] if t["file"] in wanted)
    integ_ok = bool(a.get("integrate_installed", False))
    if integ_ok and not os.path.exists(os.path.join(tdir, "tools", "integrate.py")):
        raise SystemExit("integrate_installed=true but the kit ships no tools/integrate.py")
    st = a["sched_state"]
    sched_auth = "yes" if st != "none" else ("no" if a["scheduler"]["authorized"] == "no" else "lite-alt")
    prot = ("rule blocks plus safe_write/tripwire/guard tools" if lv["vr-state-protection"] == "full"
            else "rule blocks only") + {
        "none": "; no scheduled task.",
        "unregistered-commands-printed": "; scheduled task %s-BoardWatch authorised but not registered (commands "
        "printed; the user registers it, until then nothing is watching)." % a["slug"],
        "registered": "; scheduled task %s-BoardWatch registered by the user." % a["slug"]}[st]
    lv_out, notes, handoffs = {m: lv[m] for m in MODULES}, {}, []  # fixed module order (contract 2.4 R13)
    for mod in MODULES:
        lvl = lv[mod]
        if lvl in ("lite", "full"):
            notes[mod] = KIT["shipped"][mod][lvl]
        row = next((d for d in KIT["degraded"] if d["module"] == mod and d["level"] == lvl), None)
        if not row:
            continue
        if row.get("only_if") == "worktree-lane" and not wts:
            continue  # contract 7.1: nothing to integrate without a worktree lane, so nothing is missing
        miss = row["missing"]
        if integ_ok and "missing_if_integrate_installed" in row:
            miss = row["missing_if_integrate_installed"]
        lv_out[mod] = "%s (degraded: %s)" % (lvl, miss)
        notes[mod] = "degraded: " + miss + " not shipped"
        handoffs.append("- %s degraded (%s not shipped): %s; install the missing parts later with "
                        "/workflow-kit:add-module." % (mod, miss, row["handoff_substitute"].format(integrator=integ)))
    ans = a["answers"]
    if not a["commit_made"]:  # R16: the no-commit handoff (the no-initial-commit handoff)
        r = a["root"]
        files = ("README.md COORDINATION.md PROCESS_DIARY.md TESTED.md CONTRIBUTING.md CHANGELOG.md VERSION .gitignore "
                 ".gitattributes" + (" STANDARDS.md" if stds else "")
                 + "".join(" %s.gitkeep" % l["subtree"] for l in a["lanes"] if l["kind"] == "builder"))
        wt = "".join("; git -C %s\\repo worktree add %s\\wt-%s -b %s" % (r, r, w, w) for w in wts)
        why = "not authorized" if not any(p["row"] == "initial-commit" for p in a["preauth"]) else "no repository was created"
        handoffs.append("- Initial commit not made (%s). The integrator runs: git -C %s\\repo add %s; "
                        "git -C %s\\repo commit -m \"Initial commit (workflow-kit scaffold)\"; the same add and commit in "
                        "%s\\state (.gitignore .gitattributes%s) and %s\\tools (the .py files, MANIFEST.json, "
                        ".gitignore, .gitattributes)%s."
                        % (why, r, files, r, r, " BOARD_ARCHIVE.md" if board_on(a) else "", r,
                           ("; then per worktree lane" + wt) if wts else ""))
    if a["sched_unavailable"]:
        handoffs.append("- Scheduled task requested but not set up: vr-state-protection is %s, so tripwire.py (not installed) cannot run; "
                        "no task and no commands printed. Raise the module to full with /workflow-kit:add-module, then ask again."
                        % lv["vr-state-protection"])
    if ans["live_environment"].startswith("yes"):
        handoffs.append("- state\\live_paths.regex holds no patterns for the live environment (%s): add one regex per live path."
                        % a.get("live_env", "none"))
    if a["_confirm"]:
        handoffs.append("- Please confirm (%s): " % a["_confirm_label"] + "; ".join(a["_confirm"]) + ".")
    declined = [m for m in KIT["decline_order"] if lv.get(m) == "n/a" or m in a["declined"]]
    tr = a.get("commit_trailer")
    if stds:
        lv_out["qk-standards"] = "lite"
        notes["qk-standards"] = "lane `%s` owns repo\\STANDARDS.md (stub)" % stds
    kind = iso_kind(a)
    wnote = ("this project: " + ", ".join("wt-" + w for w in wts)) if wts else "this project: none, no worktree lanes"
    integ_note = {
        "worktrees": ("integrate.py installed (`python -P %s\\tools\\integrate.py`, dry-run default)." % a["root"])
        if integ_ok else ("integrate tool not installed (degraded): `%s` integrates by hand with the recipe in its charter."
                          % integ),
        "single": "no worktree lanes, so nothing to integrate: root lanes commit straight to `%s`." % a["trunk"],
        "declined": "no integrate step (mc-isolation declined).",
    }[kind]
    integ_tpl = {"worktrees": "integrate-installed.md" if integ_ok else "integrate-manual.md", "single": "integrate-none.md",
                 "declined": "integrate-declined.md"}[kind]
    v = {
        "PROJECT_NAME": a["project_name"], "PURPOSE": a["purpose"], "SLUG": a["slug"], "ROOT": a["root"],
        "TRUNK": a["trunk"], "KIT_VERSION": man["built_from_kit"], "DATE": a["date"], "PROFILE": a["profile"],
        "PROFILE_BASIS": a["profile_basis"], "INTEGRATOR": integ,
        "LANE_NAMES": ", ".join(l["name"] for l in a["lanes"]),
        "WORKTREE_NOTE": wnote,
        "STANDARDS_OWNER": "lane `%s`" % stds if stds else "none",
        "SOLE_WRITER": ("board-writer agent (lane `%s` as fallback)" % integ) if agents else "lane `%s`" % integ,
        "LIVE_ENV": a.get("live_env", "none"),
        "ISOLATION_LEVEL": lv_out["mc-isolation"], "COORD_LEVEL": lv_out["mc-coordination"],
        "STATE_LEVEL": lv_out["vr-state-protection"], "VERIFY_LEVEL": lv_out["vr-verification"],
        "ISOLATION_CONSEQUENCE": KIT["consequence"]["mc-isolation"],
        "PROTECTION_SUMMARY": prot, "BUILD_REASON": a["build_reason"],
        "LANE_TABLE": lane_table(a), "SUBAGENT_TABLE": sub, "STANDARDS_SECTION": standards(a),
        # the kit ships no charter templates for the library agents, so none is ever "installed" by init
        "OPTIONAL_AGENTS": optional_agents([]), "SCHEDULING": scheduling(a),
        "TOOLS_LINES": tl,
        "LEVEL_BY_MODULE": "{" + ", ".join("%s: %s" % kv for kv in lv_out.items()) + "}",
        "ANSWERS": "{" + ", ".join("%s: %s" % kv for kv in ans.items()) + "}",
        "SCHEDULER": "{kind: %s, name: %s, authorized: %s, state: %s, date: %s}"
        % ((("windows-task", a["slug"] + "-BoardWatch") if st != "none" else ("none", "-"))
           + (sched_auth, st, a["date"])),
        "PREAUTH": "[" + ", ".join("{row: %s, by: %s, date: %s}" % (p["row"], p["by"], a["date"])
                                   for p in a.get("preauth", [])) + "]",
        "COMPONENTS_JSON": "[]",
        "COMMIT_TRAILER": tr if tr else "none specified (no Co-Authored-By).",
        "COMMIT_TRAILER_VALUE": json.dumps(tr) if tr else "none",
        "MECHANICAL_RESULTS": mechanical(a, wts),
        "INTEGRATE_NOTE": integ_note,
        "DIARY_COMMIT_NOTE": "Commit it the same turn." if a["commit_made"] else
        "Commit it the same turn (the repo has no commit yet: the handoff is recorded in `state\\PIPELINE.state.md`).",
        "MODULE_ROWS": "\n".join("| %s | %s | %s | %s | %s |"
                                 % (m, l, man["built_from_kit"], a["date"], notes[m])
                                 for m, l in lv_out.items() if l != "n/a"),
        "DECLINED_ROWS": "\n".join("| %s | %s | %s |" % (m, a["date"], KIT["consequence"][m]) for m in declined)
        or "| (none) | - | - |",
        "SCOPE_ROWS": scope_rows(a),
        "UNINSTALL_NOTE": "delete %s; nothing else was written." % a["root"],
        "HANDOFFS": "\n".join(handoffs) if handoffs else "- none",
        "LANES_JSON": jline([{"lane": l["name"], "role": lane_cells(a, l)[0], "mode": l["mode"],
                              "worktree": "yes" if l["mode"] == "worktree" else "no",
                              "branch": l["name"] if l["mode"] == "worktree"
                              else (None if l["mode"] == "read-only" else a["trunk"])}
                             for l in a["lanes"]]),
    }
    v.update(phrases(a, agents))
    # snippet files (templates\snippets, templates\roles\integrate-*.md): chosen by isolation kind, then substituted with
    # the values above; the snippet files themselves are never copied into the project
    snip = lambda *p: subst(rd(tdir, *p).rstrip("\n"), v)
    v["INTEGRATE_SECTION"] = snip("roles", integ_tpl)
    v["ISOLATION_HEAD"] = snip("snippets", "isolation-head-%s.md" % kind)
    v["ISOLATION_WORKTREES"] = snip("snippets", "isolation-worktrees-%s.md" % kind)
    v["WORKTREE_RULE"] = snip("snippets", "worktree-rule-%s.md" % kind)
    v["DEVOPS_ISOLATION_RULES"] = snip("snippets", "devops-isolation-%s.md" % kind)
    board, trip = board_on(a), has_tool(a, "tripwire.py")
    for key, name, k in (
            ("ALERT_RULE", "alert-rule", yn(trip)), ("DETECT_NOTE", "detect-note", yn(trip)),
            ("STATE_WRITES", "state-writes", yn(bool(v["STATE_WRITE_TOOLS"]))), ("DROP_RULE", "drop-rule", yn(board)),
            ("BOARD_VOCAB", "board-vocab", yn(board)), ("SUBAGENTS_NOTE", "subagents-note", tier(board, bool(agents))),
            ("INBOX_STEP", "inbox-step", yn(board)), ("COORD_SECTION", "coord-section", yn(board)),
            ("DEVOPS_ALERT", "devops-alert", yn(trip)),
            ("BUILDER_WHERE", "builder-where", yn(board)), ("BW_ALERT", "bw-alert", yn(trip)),
            ("BW_GUARD", "bw-guard", yn(has_tool(a, "guard.py"))), ("BW_BULK", "bw-bulk", yn(has_tool(a, "run_once.py")))):
        v[key] = snip("snippets", "%s-%s.md" % (name, k))
    return v, agents


def render(a0, tdir, mech=None):
    """Render every file of a project from the answers. Returns ({key: text}, derived answers). `mech` = None (the fixed
    contract 2.6 bullets), `pending` (every check PENDING, before the self-checks ran) or a list of bullet strings."""
    a = derive(a0)
    v, agents = common_vals(a, tdir)
    wts = [l["name"] for l in a["lanes"] if l["mode"] == "worktree"]
    if mech == "pending":
        v["MECHANICAL_RESULTS"] = mechanical(a, wts, "pending")
    elif mech is not None:
        v["MECHANICAL_RESULTS"] = "\n".join(mech)
    files = {"CLAUDE.md": subst(rd(tdir, "CLAUDE.md"), v)}
    for fn in ("COORDINATION.md", "PROCESS_DIARY.md", "project-README.md"):
        files[fn] = subst(rd(tdir, fn), v)
    parts = re.split(r"^=== (.+?) ===\n", rd(tdir, "repo-docs.md"), flags=re.M)
    has_std = any(l["kind"] == "standards" for l in a["lanes"])
    for i in range(1, len(parts), 2):
        if parts[i] == "STANDARDS.md" and not has_std:
            continue
        files["repo-docs/" + parts[i]] = subst(parts[i + 1], v)
    for fn in (("BOARD.md", "BOARD_ARCHIVE.md") if board_on(a) else ()):  # no board without mc-coordination
        files["state/" + fn] = subst(rd(tdir, "state", fn), v)
    files["state/evidence/attach-test-%s.md" % a["date"]] = subst(rd(tdir, "state", "attach-test.md"), v)
    files["state/live_paths.regex"] = live_paths_text(a)
    files["state/watched.txt"] = watched_text(a)
    files["state/WRITE_LOG.jsonl"] = ""
    if any(p["row"] == "session-start-hook" for p in a["preauth"]):
        files["settings.local.json"] = settings_local_text(a)
    role_shas, agent_shas = [], []
    for ln in a["lanes"]:
        _, writes, wt = lane_cells(a, ln)
        wk = ln["mode"] == "worktree"
        lv = dict(v, LANE=ln["name"], MODE=ln["mode"], LANE_ROLE=lane_cells(a, ln)[0], SUBTREE=ln.get("subtree", ""),
                  WRITES=writes_path(ln), WORKTREE=wt,
                  WORK_PATH=("%s\\wt-%s" % (a["root"], ln["name"])) if wk else a["root"] + "\\repo",
                  BRANCH=ln["name"] if wk else a["trunk"])
        tr = tier(board_on(a), bool(agents))
        lv["BUILDER_REQUESTS"] = subst(rd(tdir, "snippets", "builder-requests-%s.md" % tr).rstrip(chr(10)), lv)
        lv["DEVOPS_BOARD"] = subst(rd(tdir, "snippets", "devops-board-%s.md" % yn(board_on(a))).rstrip(chr(10)), lv)
        lv["VISITOR_ASK"] = subst(rd(tdir, "snippets", "visitor-ask-%s.md" % tr).rstrip(chr(10)), lv)
        if ln["kind"] == "builder":
            lv["BUILDER_GIT_RULES"] = subst(rd(tdir, "snippets", "builder-git-%s.md" % ("worktree" if wk else "root")).rstrip("\n"), lv)
        txt = subst(rd(tdir, "roles", KIT["lane_kinds"][ln["kind"]]["role_template"]), lv)
        files["roles/%s.md" % ln["name"]] = txt
        role_shas.append((ln["name"], sha(txt)))
    for ag in agents:
        txt = subst(rd(tdir, "agents", ag + ".md"), v)
        files["agents/%s.md" % ag] = txt
        agent_shas.append((ag, sha(txt)))
    v2 = dict(v, CLAUDE_MD_SHA=sha(files["CLAUDE.md"]),
              AGENTS_JSON=jline([{"name": n, "charter_sha": h} for n, h in agent_shas]),
              ROLES_JSON=jline([{"lane": n, "charter_sha": h} for n, h in role_shas]))
    files["PIPELINE.state.md"] = subst(rd(tdir, "PIPELINE.state.md"), v2)
    return files, a
