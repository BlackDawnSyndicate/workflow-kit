# Category A - Multi-chat

**Problem space:** several chats (or people) work in parallel and cannot see each other. The failures are
clobbered files, lost asks, unclear authority, and helper roles that drift.

## Principles that ride with this category
- **MC-P1 One writer per shared file.** Every file two parties could edit has exactly one owner (a person, a role,
  or one designated agent). Everyone else *asks*. (Reason: 2026-07-23 hand-edits repeatedly malformed the shared
  board until a sole editor was imposed; 2026-07-09 two chats edited one repo and a version label collided.)
- **MC-P2 Reads by script, writes by the owner.** Mechanical lookups (list, audit, "what is mine") use a cheap
  parser script; only a write or a judgement call goes to the owner/agent. (Reason: dispatching an agent for a
  read cost tens of thousands of tokens; a parser costs ~1-2k.)
- **MC-P3 Coordinate through the shared trunk, never through another chat's in-progress work.** Adopt = merge the
  trunk into your lane; contribute = publish to the trunk; catch up = read the log, not the other chat.

## Modules
`mc-isolation` · `mc-coordination` · `mc-roles` · `mc-agents` (see CATALOG.md)
