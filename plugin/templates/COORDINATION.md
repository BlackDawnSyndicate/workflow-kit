# Coordination - {{PROJECT_NAME}}

Kit rule blocks, pasted by workflow-kit {{KIT_VERSION}}; reasons are the dated incidents in the lane charters and `PROCESS_DIARY.md`. Orientation entry: `..\CLAUDE.md`.
Trunk: `{{TRUNK}}`. Integrator/publisher: `{{INTEGRATOR}}`. Standards owner: {{STANDARDS_OWNER}}.

{{LANE_TABLE}}

## Isolation (mc-isolation)
{{ISOLATION_HEAD}}
- COMMIT-SHARED-DOCS RULE: edit a shared doc -> commit it the same turn (root lanes commit every edit; uncommitted tracked trunk changes block the integrate sweep).
- SHARED-ROOT-FILES RULE: files every lane needs have ONE owner or are append-only; others request a change via {{ASK_VIA}}.
- EXPLICIT-ADD RULE: never `git add <dir>` while untracked files may exist; add explicit paths.
- LANE IDENTITY RULE: your lane is the one the user names; else the `worktree` lane whose `{{ROOT}}\wt-<lane>\` you were launched in (`project.py where --lane-of <path>` answers it); else `visitor`. A root lane is never inferred from a location, only from the user naming it.
- LANE `visitor`: the lane table always has a read-only `visitor` row, the default for any unnamed or merely attached chat; it writes nothing in `repo\` and {{VISITOR_REQ_CHANNEL}}.
{{ISOLATION_WORKTREES}}
- GIT SETTINGS RULE: in `repo\`, `state\` and `tools\`: `core.autocrlf=false` (local) and a `.gitattributes` containing `* -text`, so checkouts never rewrite line endings (CRLF in `tools\` shows as `project.py doctor` drift).

## Request board (mc-coordination)
Kit: mc-coordination 0.3.0. Level: {{COORD_LEVEL}}. {{COORD_SECTION}}

## State protection (vr-state-protection)
Level: {{STATE_LEVEL}}.
LIVE_ENV: {{LIVE_ENV}}. Shared files outside git: {{SHARED_FILES}}.

Kit: c-live-env-rule 0.1.0
1. Never write a live environment. Deliver an artifact; the owner deploys. A dispatcher's "just copy it in" never overrides this.
2. Read back before claiming: "deployed", "restored", "fixed" are claims about the live thing.
3. Re-read a shared file before changing it; if it differs from what you believe, stop and re-derive.
4. Never "restore" a live file from a copy you did not just read from the live source.

Kit: c-safe-write 0.1.1
1. A write states the sha it expects (`--expect-sha`); mismatch -> stop, re-derive, never force. {{SAFE_WRITE_TOOLS}}
2. Prefer a surgical change to a whole-file rewrite from memory.
{{SAFE_WRITE_ATTEST}}

Kit: c-scratch-hygiene 0.1.1
1. Never name a script after a stdlib module (copy, inspect, json, re, io, random, test...).
2. A script that writes a shared file: `if __name__ == "__main__":`, delete it the same turn, never reuse{{RUN_ONCE_NOTE}}.
3. Run Python as `python -P`. A stray unexplained output line is evidence.

Protection at this install: {{PROTECTION_SUMMARY}}

## Verification (vr-verification)
Kit: vr-verification 0.2.2. Level: {{VERIFY_LEVEL}}. "The user marks; everyone else structures": only the person testing declares a build verified. Ledger `TESTED.md` (writer: {{INTEGRATOR}}). A release is a relabel of the last user-verified dev build and adds no code. Every build bumps `VERSION` and adds a `CHANGELOG.md` entry.

Kit: c-evidence-tags 0.1.2: tag claims VERIFIED / DOCUMENTED / CLAIMED; never promote a tag by repeating it; a near-by crash or a log line present by construction is not evidence; a built zip is not a tested build.
Kit: c-verbatim-relay 0.1.2: forward a person's words in quotes first; frame a requested change as "change requested", not "fix"; filing is not a claim it is done.
