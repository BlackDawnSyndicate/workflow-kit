# PIPELINE.state.md  (lives in the TARGET PROJECT root; copy this template)

The installed-packages database for this project's dev pipeline. A chat reads this first on every visit.
**Append-only history; never delete a "declined / not-now" line - mark it installed instead.**

```
kit:          <root>/workflow-kit      # where the kit lives
kit_version:  <KIT_VERSION at deploy time>
project:      <name>
profile:      solo | small-team | multi-chat-shipping | custom (closest: <name>)
profile_answers:
  parallel_chats: yes|no
  ships_to_others: yes|no
  live_environment: <what, or none>
  state_outside_git: <what, or none>
  stakes: low|medium|high
deployed_on:  <YYYY-MM-DD>
```

## Installed modules
| Module id | Level | Module version | Installed | Notes (project-specific paths/owners) |
|---|---|---|---|---|
| mc-isolation | lite | 0.1.0 | 2026-01-01 | branches: ..., worktrees: ..., publisher: ... |

## Installed components
| Component id | Version | Used by | Location in this project |
|---|---|---|---|
| c-diary-entry | 0.1.0 | mc-isolation | PROCESS_DIARY.md |
| c-sole-writer | 0.1.0 (lite-subset: rule only) | mc-coordination | COORDINATION.md |

## Declined / not-now (add later by saying "I need <module> now")
One row per module, or several modules on one row. If a module was `planned`/unavailable, say what is unprotected as a result.
| Module id | Date | Reason (if given) |
|---|---|---|
| vr-release | 2026-01-01 | not shipping yet |

## Project-specific bindings
Names the kit left as placeholders: who the publisher is, what the board file is called, where snapshots go.

## History
- 2026-01-01 - deployed profile `solo`; installed mc-isolation (lite).
