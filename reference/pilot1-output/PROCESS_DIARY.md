# PROCESS_DIARY - how-we-work change log
Append-only, newest-first. Records changes to roles, cross-cutting rules, git/release flow and tooling.
- READ (grep a keyword) before changing a role, script or cross-cutting rule - do not undo or duplicate a prior decision.
- APPEND one entry after you create/remove/change a role, change a cross-cutting rule, change tooling, or learn from a process incident.
- One entry per decision, max 8 lines; link to the canonical doc instead of restating the rule. Re-read the file just before appending.

## 2026-10-09 - adopted mc-isolation lite (pilot deploy)   [RULE]
WHAT: COORDINATION.md rule block, lanes devops + example-project, this diary; also mc-coordination (board, board-writer), vr-state-protection (tools, SessionStart hook, no scheduler), vr-verification lite.
WHY: kit pilot deployment to test the kit docs (deploying chat, kit 0.2.1-pilot).
BLAST RADIUS: all chats; project settings .claude\settings.local.json (env + SessionStart hook).
DON'T RE-DO: do not create a scheduled task or touch ~\.claude without the user's explicit yes; see INSTALL-SCOPES.md.
