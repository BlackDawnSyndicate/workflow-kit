# PROCESS_DIARY - how-we-work change log
Append-only, newest-first. Records changes to roles, cross-cutting rules, git/release flow and tooling.
- READ (grep a keyword) before changing a role, script or cross-cutting rule - do not undo or duplicate a prior decision.
- APPEND one entry after you create/remove/change a role, change a cross-cutting rule, change tooling, or learn from a process incident.
- One entry per decision, max 8 lines; link to the canonical doc instead of restating the rule. Re-read the file just before appending. {{DIARY_COMMIT_NOTE}}
- Archive entries older than 6 months or past 600 lines to `PROCESS_DIARY.archive.md` verbatim, leaving a pointer.

## {{DATE}} - Project built from workflow-kit {{KIT_VERSION}}   [TOOL]
WHAT: Created the umbrella layout, orientation file `..\CLAUDE.md`, lanes ({{LANE_NAMES}}), tools in `..\tools\` and state in `..\state\`; profile {{PROFILE}} (basis {{PROFILE_BASIS}}).
WHY: {{BUILD_REASON}}
BLAST RADIUS: every chat attaching to this project; the lane table in `..\CLAUDE.md` is the single copy of who may write where.
DON'T RE-DO: do not copy tools or the orientation file into lane branches; do not create worktrees for non-`worktree` lanes. Rules live in `COORDINATION.md`.
