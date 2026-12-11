# Pilot 1 findings (2026-10-09) - kit 0.2.1-pilot into a throwaway project

Setup: kit vendored at `.kit\`, deployed by a subagent following START-HERE; profile multi-chat-shipping, two lanes (devops, example-project), no scheduled task. A `standards` chat from another project then attached read-only. The project was deleted afterwards; a trimmed copy of its output is in `reference/pilot1-output/`.

## Live findings
1. Project settings (env, SessionStart hook) follow the directory a chat is LAUNCHED in, not folders attached later. An attached foreign chat got its own project's hook, not pilot1's, and `KIT_PROJECT_ROOT`/`BOARD`/`CLAUDE_WHO` were unset.
2. Example A chats (43 of 45 checked) all launch at the umbrella folder above the repo and worktrees, then edit in a worktree by path. Worktrees belong to builder lanes; devops uses the main checkout.
3. `integrate.sh` WIP-checkpoints with `git add -A` in every lane worktree (uncommitted AND untracked, size-guarded), so a blind integrate sweeps dangling files. In the main checkout, uncommitted TRACKED changes block the sweep.
4. The attached `standards` chat self-oriented correctly from the docs (no standards lane, wrote nothing, flagged the wrong hook/env). Legibility works as enforcement.

## Doc defects logged by the deploying agent (21)
1. START-HERE profile questions assume a user channel; no rule for deployers without one.
2. INSTALL-SCOPES: no way to record pre-authorization for confirm-first rows.
3. mc-isolation says commit docs/.gitkeep before worktrees; no deploy-without-commit handoff.
4. mc-isolation step 0 needs a clean `git status`; a fresh repo with untracked `.kit\` fails it.
5. Trunk name: docs say `main`; git default here was `master`; no detect step.
6. Tripwire UNLOGGED check needs two runs >= grace apart; verify text silent on this; ALERT.txt appends stack.
7. SessionStart-only tripwire gives no detection during a session; gap not stated.
8. Smoke `expect OPEN` must be the exact cell text (`OPEN` with glyph); two-lane scenario used a 6-col header vs the 9-col template.
9. `board_apply` ignores `CLAUDE_WHO` (logs "board_apply"); delimiter comment wrong.
10. Contradiction: c-sole-writer allows an Edit-tool single-row change; vr-state-protection says everything via safe_write/specs; no sanctioned new-row path (board_apply cannot append rows).
11. Relative paths resolve against the project root, not the cwd; the "refused outside root" check is confusing from a subfolder.
12. extract_blocks has no block-to-tool-filename manifest; `prune.py` easy to install by mistake.
13. cp1252 console crashes on the arrow character; `board.py` needs a BOARD env var documented only in its header.
14. `sed` substitution of Windows paths mangles backslashes; say to use an editor tool.
15. `live_paths.regex` format unspecified; the example's escaped pipe is wrong for a plain-regex file.
16. No SessionStart hook recipe text (bash vs PowerShell, exit 0, snapshot pruning).
17. PIPELINE.state template lacks fields for partial level, scheduler alternative, per-row answers, profile-by-brief.
18. `wt\` and `state\` (own `.git`) must be gitignored in the parent repo; not documented.
19. Worktree chats: settings.local.json is untracked so absent; unclear if env/hook apply via an added directory (answered by finding 1: they do not).
20. Lane charters in `.claude\agents\` become dispatchable subagents by mistake; they are role descriptions for chats.
21. c-diary-entry demands a same-turn commit (conflicts with no-commit deploys); no first-entry template.

## Design consequences adopted
- The plugin is the BUILDER; the built project is self-contained and survives plugin removal.
- Chat role and isolation are separate: a lane table with a mode (worktree / root / read-only); only builder lanes get worktrees.
- Safety lives in the project's own tools (compare-and-swap, write log, tripwire), not in hooks the project cannot carry; legibility (one orientation entry, charters, lane table) is the enforcement for chats.
- Unverified still: plugin agents in `--add-dir` sessions; whether hooks fire inside subagents; Bash-tool access to a project-root variable.
