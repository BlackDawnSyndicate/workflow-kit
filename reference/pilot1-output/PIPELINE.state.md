# PIPELINE.state.md

```
kit:          <root>/workflow-kit      # vendored at .kit\ (never read at run time)
kit_version:  0.2.1-pilot
project:      pilot1 (making fractal renders of cheese) - slug: pilot1
profile:      custom (closest: multi-chat-shipping)   # module list given by the user in the deploy brief, not ticked by questionnaire
profile_answers:   # INFERRED from the brief; the 5 questions were not asked (deploying chat is a subagent with no user channel)
  parallel_chats: yes (2 lanes: devops, example-project)
  ships_to_others: unknown (assumed no - pilot)
  live_environment: none
  state_outside_git: state\BOARD.md (+ snapshots, write log)
  stakes: low (pilot)
deployed_on:  2026-10-09
P (project root): <root>/example-project/pilot1
```

## Installed modules
| Module id | Level | Module version | Installed | Notes |
|---|---|---|---|---|
| mc-isolation | lite (PARTIAL) | 0.2.1 | 2026-10-09 | COORDINATION.md + PROCESS_DIARY.md + lane subtrees written, but NOT committed; branches/worktrees `wt\devops`, `wt\example-project` NOT created (git has no initial commit; user must commit first). Publisher: devops. Trunk: master. Framework owner: none. Profile preselected full; lite chosen (no c-integrate-sweep). |
| mc-coordination | full for files/tools, minus scheduler (user-directed "lite->full") | 0.3.0 | 2026-10-09 | board `state\BOARD.md` (owner devops), parser tools\board.py, sole writer agent `board-writer` (.claude\agents), archive repo `state\.git` (allowlist .gitignore, local identity pilot1-devops), snapshot via guard.sh at SessionStart. Full step 5 (ACK roster) and 6-7: N/A at deploy (needs history). |
| vr-state-protection | full for files/tools; scheduler = lite alternative | 0.1.1 | 2026-10-09 | tools\ safe_write, board_apply, run_once, scratch_audit, tripwire, guard.sh; env + SessionStart hook in .claude\settings.local.json; PYTHONSAFEPATH=1 set in the project settings env only. Rule blocks in COORDINATION.md. |
| vr-verification | lite | 0.2.2 | 2026-10-09 | TESTED.md (writer devops), CONTRIBUTING.md rule, VERSION + CHANGELOG at 0.0.1-dev.1. Interpretation: the brief's "lite->full" qualifier was read as applying to the state/tool modules; vr-verification kept lite (nothing to punch-list yet). |

## Installed components
| Component id | Version | Used by | Location |
|---|---|---|---|
| c-diary-entry | 0.1.0 | mc-isolation | PROCESS_DIARY.md |
| c-sole-writer | 0.1.3 | mc-coordination | .claude\agents\board-writer.md, COORDINATION.md |
| c-attributed-notes | 0.1.2 | mc-coordination | board comment block rule 9; board-writer.md |
| c-parser-read | 0.1.2 | mc-coordination | tools\board.py |
| c-snapshot-guard | 0.2.1 | mc-coordination, vr-state-protection | tools\tripwire.py, tools\guard.sh, state\.snapshots, state\.git; scheduler part NOT installed |
| c-charter-template | 0.1.2 | mc-coordination | .claude\agents\*.md |
| c-live-env-rule | 0.1.0 (lite) | vr-state-protection | COORDINATION.md |
| c-safe-write | 0.1.1 | vr-state-protection, mc-coordination | tools\safe_write.py, tools\board_apply.py, COORDINATION.md |
| c-scratch-hygiene | 0.1.1 | vr-state-protection | tools\run_once.py, tools\scratch_audit.py, COORDINATION.md |
| c-ledger-format | 0.1.2 | vr-verification | TESTED.md |
| c-evidence-tags | 0.1.2 | vr-verification | COORDINATION.md |
| c-verbatim-relay | 0.1.2 | vr-verification | COORDINATION.md |
| c-integrate-sweep | - | mc-isolation (full) | NOT installed (lite) |

## INSTALL-SCOPES (b) answers
| Row | Answer | Date |
|---|---|---|
| Windows scheduled task pilot1-BoardWatch | lite-alternative (SessionStart hook runs tripwire.py, scratch_audit.py, guard.sh snapshot+prune); no task created | 2026-10-09 |
| ~\.claude | no (never touched) | 2026-10-09 |
| Plugin enablement | no | 2026-10-09 |
| Cross-project hub | no (no .kit\hub.md) | 2026-10-09 |
| settings.local.json env + hook (project scope) | yes, per the user's brief | 2026-10-09 |
| PYTHONSAFEPATH=1 | yes, in project settings env only | 2026-10-09 |
| git safe.directory | not needed so far | 2026-10-09 |
Files written outside P: none. Uninstall: delete `.claude\settings.local.json` hook/env entries; remove `.claude\agents\{board-writer,devops,example-project}.md`; delete `state\`, `tools\`; `git worktree remove` the lane worktrees when created.

## Declined / not-now
| Module id | Date | Reason |
|---|---|---|
| mc-roles, vr-release | 2026-10-09 | profile preselected; not in the user's module list. Unprotected: no formal merge/publish role charters beyond devops.md; no release cut checklist or scrub. |
| mc-agents, qk-*, ke-* | 2026-10-09 | not in the user's list (offer-only in profile). |
| scheduled snapshot/tripwire | 2026-10-09 | lite alternative chosen. Gap: no detection while no session is open; snapshot cadence = once per session start. |

## Project-specific bindings
Board file: state\BOARD.md. Trunk: master. Handles: devops, example-project. SUBAGENTS (no inbox): board-writer. Notes delimiter ` ↳ `, author tag `**[Author · date]**`. ESCALATION: devops chat.

## History
- 2026-10-09 - deployed (custom, closest multi-chat-shipping): mc-isolation lite (partial: awaiting initial commit + worktrees), mc-coordination, vr-state-protection, vr-verification lite. Smoke (mechanical steps 1,3,5) passed in a sandbox; steps 2 and 4 pending live chats. See README-PILOT.md.
