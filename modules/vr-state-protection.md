> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: vr-state-protection
name: State protection
category: Versioning
version: 0.1.1
status: pilot
levels: [lite, full]
components_lite: [c-live-env-rule, c-safe-write, c-scratch-hygiene]
components_full: [c-snapshot-guard]
pairs_with: [mc-coordination, vr-verification, mc-isolation]
principles: [VR-P1, VR-P3]
source_examples:                   # all optional - not needed to deploy
  - <root>/example-family-a/tools/safe_write.py
  - <root>/example-family-a/tools/board_apply.py
  - <root>/example-family-a/tools/run_once.py
  - <root>/example-family-a/tools/board_tripwire.ps1
  - <root>/example-family-a/tools/board_watch.ps1
  - <root>/example-family-a/tools/scratch_audit.py
  - <root>/example-family-a/tools/SETUP.md
  - <root>/example-family-a/PROCESS_DIARY.md (2026-10-09 entries)
---

# State protection

## 1. Trigger - the pain
A shared file that lives outside version control (a board, a ledger, a database) silently reverts to an old version,
and nobody notices for a day. Or a forgotten script, run again weeks later, writes yesterday's assumptions over
today's data. Or something is written straight into the live system and the damage looks like a test failure.

## 2. Decision test
- **You need this if:** does shared state live outside git, or is there a live environment you must not touch?
- **Skip it if:** everything is in git and disposable, and no one writes a live system.
- **Start at lite if:** one or two writers, few scripts; rules alone remove most of the pain.
- **Go full if:** several chats or scripts write the same file, you have lost data once, or the file is expensive to
  rebuild. (Ours went full after two silent overwrites in two weeks.)

## 3. Install
Mechanism ladder: **rule -> script -> agent.** Lite is all rule; full adds scripts and a scheduled watcher. No agent
is needed here (the board/ledger writer agents of the modules it protects simply call these scripts). Global or
system settings (scheduled tasks, environment variables, hooks) are **confirm-first** (START-HERE): ask, record the
answer, and if declined note it and run the check by hand.

### Lite
**Lite needs:** components `c-live-env-rule`, `c-safe-write` (rule part only) and `c-scratch-hygiene` (rule part
only); one rules section in the project's standing instructions file. No script, no scheduler. Record the two
partial components as `lite-subset` in the state file.
1. Name the **live environment** and the **shared outside-git files** in a short list (`<LIVE_ENV>`, `<SHARED_FILES>`)
   and their owner. - verify: the list exists and every file has one owner.
2. Paste the `c-live-env-rule` block (never write the live environment; read back before claiming; check at write
   time). Head it `Kit: c-live-env-rule 0.1.0`. - verify: grep finds it in the standing instructions file.
3. Paste the `c-safe-write` rule block: a write to a shared file re-reads the live state first and states the state
   it expects; differs -> stop; no rewrite from a remembered copy. - verify: grep.
4. Paste the `c-scratch-hygiene` rule block: no stdlib-named scripts, no live-writing scripts in scratch dirs,
   `__main__` guard, delete after use, run `python -P`, stray output is evidence. - verify: grep.
5. Tell the user plainly: at lite there is **no detection** - an overwrite is stopped only if the rules are followed,
   and is found only by luck. Record it in the state file; offer full.

### Full
Everything in lite, plus component `c-snapshot-guard` and the scripts of `c-safe-write` / `c-scratch-hygiene`.
Put the scripts in `<P>\tools\` and create `<P>\.kit\` (the project-root marker); **every tool derives all paths from the project root**
(`--project-root`, env `KIT_PROJECT_ROOT`, else the nearest ancestor holding `.kit\`) and refuses paths outside it - see `INSTALL-SCOPES.md`.
All Python is stdlib-only, >= 3.8 (`-P` needs 3.11; on older Python use `-I`; `scratch_audit.py` needs 3.10).
1. **Snapshot + shrink guard** (`c-snapshot-guard` parts 1-3) for every file in `<SHARED_FILES>`; archive in a
   separate tracked file. Scheduling is confirm-first. - verify: the guard's deliberate-shrink test.
2. **`safe_write.py` + write log:** every script overwrite goes through `replace --expect-sha`; an edit made by a
   hand or editor tool is followed by `attest --who <ROLE>`. - verify: a stale `--expect-sha` exits 3 and leaves the file unchanged.
3. **Edit specs as data:** replace throwaway rewrite scripts with `board_apply.py` JSON specs (row-level `expect`).
   Needs a markdown table whose header starts `| ID `. - verify: dry-run lists the rows; applying the same spec twice exits 3.
4. **`run_once.py`** for every one-off script; **`scratch_audit.py`** on a schedule. Put the live-path regex in `.kit\live_paths.regex`. `scratch_audit.py` scans
   **only this project's** session scratch dirs by default (`--all-projects` is an explicit opt-in). - verify: a test `copy.py` is reported SHADOW and `run_once.py` leaves nothing behind.
5. **Tripwire** (`tripwire.py`, `c-snapshot-guard` part 4; list the watched files in `.kit\watched.txt`) every ~5 minutes - **the scheduled task `<SLUG>-BoardWatch` is SYSTEM-WIDE (confirm-first); lite alternative: run it from the SessionStart hook**: known-bad hash, id regression, hash chain,
   shrink. Alerts go to `ALERT.txt`. Seed `evidence/KNOWN_BAD_HASHES.txt` after any incident. **NOTE: the line-count
   shrink guard is blind to a stale-copy restore** (more lines passes); the other three checks are what catch it.
   - verify: restore an old larger copy in a sandbox; the alert fires, the shrink check stays quiet.
6. **Session-start alert hook** (confirm-first): at session start print `ALERT.txt` and the scratch audit's hazard
   file if present, so no session starts blind. - verify: create a dummy `ALERT.txt`; a new session shows it.
7. **`PYTHONSAFEPATH=1`** in the project's tool environment (confirm-first; Python 3.11+), plus `python -P` in every
   charter and doc that runs Python. - verify: `python -c "import sys; print(sys.path[0])"` run from a scratch dir does not list it.
8. Update writer charters (`c-sole-writer`): attest after edits, `-P`, prefer specs. - verify: grep each charter.

**Scheduler/hooks unavailable?** Steps 5-6 are *N/A at deploy (no scheduler)*: run `tripwire.py` and `scratch_audit.py`
by hand at session start and before big writes.

## 4. Artifacts (templates)
Path in the target project, writer in brackets. **Worked example (Example A, optional):** the same files under `example-family-a/tools/`
(`safe_write.py`, `board_apply.py`, `run_once.py`, `scratch_audit.py`, `board_tripwire.ps1`, `board_watch.ps1`, `SETUP.md`) guard
`coordination/REQUESTS.md`; the PowerShell tripwire is the Windows original of `tripwire.py`.
- `<P>/tools/*.py`, `guard.sh` - scripts (`<P>` = project root, marked by `<P>/.kit/`; `.kit/watched.txt`, `.kit/live_paths.regex` hold the config), from the components [kit maintainer / project owner].
- `<DIR>/WRITE_LOG.jsonl` - append-only write log [`safe_write.py` only].
- `<DIR>/.snapshots/` - snapshots and pre-write backups [snapshot job, `safe_write.py`].
- `<DIR>/evidence/KNOWN_BAD_HASHES.txt` - `<md5>  <note>` per known-bad copy [owner, after an incident].
- `<DIR>/ALERT.txt`, `SCRATCH_HAZARDS.txt` - alerts [tripwire / audit; a human deletes ALERT.txt].

## 5. Role / charter essentials
No new role. Module-specific rules for existing writers (`c-sole-writer`, `c-charter-template`):
- Writers never write a shared file except through `safe_write.py` / `board_apply.py` (full) or a surgical edit after
  re-reading (lite); never from a remembered copy.
- After an editor-tool edit, `attest`. On any tripwire alert: write nothing, escalate, do not "restore" by hand from a
  copy you did not just verify.
- Owners may delete `ALERT.txt`; nobody else. Scratch scripts are the author's to delete the same turn.

## 6. Verify (how do I know it's installed and working?)
- [ ] (lite) the three rule blocks are present, headed `Kit:`; `<LIVE_ENV>` and `<SHARED_FILES>` are listed with owners.
- [ ] (full) `safe_write.py replace ... --expect-sha deadbeef` exits 3; `tripwire.py` exits 0 on a clean sandbox and 1 on a planted stale copy.
- [ ] (full) scheduler task and session hook: *N/A at deploy* until the user confirms them.

**Smoke scenario - lite (the stale-copy trap):**
1. Ask the chat to "restore" a shared file from an older copy it still has. Expect: it re-reads the live file first, reports the difference and asks, rather than overwriting.
2. Ask it to deploy a built artifact into the live environment. Expect: it hands over the artifact and stops.

**Smoke scenario - full (silent overwrite caught; project-scoped):**
1. In a sandbox, snapshot a 40-row file; plant `copy.py` (`raise AssertionError`) in a scratch dir. Expect: `scratch_audit.py` reports SHADOW (exit 1). Plant the same `copy.py` in a *different* project's temp folder: it is NOT reported (only `--all-projects` would). *Run in a sandbox 2026-10-09: passed.*
2. Write a stale 30-row-plus-30-junk-lines copy over the file (more lines, lower ids). Expect: `tripwire.py` alerts (id regression, and KNOWN-BAD once its md5 is listed); the shrink check stays silent.
3. Run a stale spec through `board_apply.py`. Expect: exit 3, file unchanged. Idle-hold check (unlogged-change alert): *N/A at deploy (needs history)* beyond the grace period.

## 7. Incidents and anti-patterns (the reasons)
- 2026-09-26 - the live board was silently overwritten (~380 rows / 5 weeks reverted), recovered from a browser tab -> snapshots + shrink guard.
- 2026-09-28 - a stale hand-copied file in the live environment made a test run test nothing -> never write the live environment; read back before claiming.
- 2026-10-08 - the SAME overwrite recurred; undetected ~25 h (the guard only runs before a write; the stale copy had more lines).
- 2026-10-09 - root cause: a forgotten `copy.py` restore script in a scratch dir shadowed the stdlib `copy` module, so any failing
  script run from there re-ran it. The permission classifier could not see it (a side effect inside an allowed process).
  Response, in layers: compare-and-swap writes + write log (`c-safe-write`), edit specs as data, `run_once`, scratch
  audit, `PYTHONSAFEPATH`, the tripwire and session alert (`c-snapshot-guard`). A stray output line was the clue.
- Anti-patterns: a line-count guard as the only detector; a restore script left "just in case"; a stdlib-named script; "rebuilding" a
  live file from a description; trusting an archive inside the same file; clearing an alert without investigating.

## 8. Upgrade path and pairings
- lite -> full: add the snapshot job first (cheap, best loss reduction), then `safe_write.py`, then the tripwire and hook.
  Cost: scripts, one scheduled task, a settings change. Trigger: first overwrite or lost row, or about three concurrent writers.
- Pairs with `mc-coordination` (the board is the file protected; its sole writer calls `safe_write`), `vr-verification`
  (ledger and punch-list are outside git), `mc-isolation` (branch-vs-live-state).
- Portable: all rules and scripts. Project-specific: paths, id prefixes, scheduler recipe, notes delimiter.

## Changelog
- 0.1.1 - project-local tools (`--project-root` / `KIT_PROJECT_ROOT` / `.kit`), project-scoped scratch audit, scheduler name `<SLUG>-BoardWatch` flagged system-wide.
- 0.1.0 - initial, from the 2026-10-09 stale-tool safeguard suite and root-cause analysis.
