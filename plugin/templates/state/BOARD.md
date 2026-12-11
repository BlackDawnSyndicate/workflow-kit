# BOARD - cross-lane request board

Board owner: {{INTEGRATOR}}   Sole writer: {{SOLE_WRITER}}
Board path: {{ROOT}}\state\BOARD.md

<!--
RULES (one canonical home - other docs link here, never restate)
1. FILE: new rows are added ONLY by the sole writer with board_add.py (it allocates the next free R-NNN across BOARD and BOARD_ARCHIVE). Chats that cannot write drop a file with inbox.py; the sole writer ingests it.
2. EDIT/CLOSE: only the sole writer, via board_apply.py, on the owner's or addressee's say-so.
3. NAME: kebab-case, 2-3 words (~24 chars), module first when module-scoped. NEVER renamed.
4. TRIAGE: a row addressed to you is never left silently OPEN: ACCEPTED, DECLINED (reason in Notes) or BLOCKED (X).
5. STATUS = glyph + ONE word + at most a short qualifier (~48 chars). Prose goes in Notes.
6. CLOSE ON CODE-LANDED: DONE = requested code landed (record commit/version in Notes). Verification is tracked separately and never keeps a row open. A regression is a NEW cross-linked row, never a reopen.
7. ACCEPTED = "I own it", nothing more.
8. Rows are addressed to a CHAT or ROLE, never to a subagent (subagents have no inbox).
9. NOTES: append-only blocks `**[Author · YYYY-MM-DD]** text`, separated by ` ↳ ` (ASCII fallback ` ~> `). Empty = `-`. Escape a literal pipe as \|. A note filed from the inbox carries a UTC timestamp `**[inbox · YYYY-MM-DDTHH:MMZ]**` (the `Z` marks UTC); every other date is a local date.
10. ADVISORY rows carry `ACKs: A [ ] · B [ ]` naming EVERY addressee; close only when all are ticked.
11. A live message to a peer chat is a nudge, never a substitute for filing.
12. Inbox check at session start and before handing off: `python -P {{ROOT}}\tools\board.py mine <lane>`.
13. QUESTIONS AND RULINGS do not close from the answering side. The answerer re-addresses the row to the asker, sets
    ADVISORY, and notes the answer (or where it lives). The asker closes it. A ruling that also edits a doc is still a ruling.
14. OTHER CHATS' ROWS: a chat never closes, renumbers or archives another chat's row. It recommends that to the owner.
    A regression found later is a NEW cross-linked row, never a reopen.
15. INTERLINK: every mention of a row names it (`R-NNN `name``), and each row's Links entry runs both ways: rows it
    mentions, rows that mention it, and rows related by feature, root cause or dependency. Sharing a module alone is not "related".
-->

## Status legend (glyph and word never contradict)
| Glyph | Word | ASCII fallback | Class | Meaning |
|---|---|---|---|---|
| 🟡 | OPEN | `[OPEN]` | live | filed, actionable, unclaimed |
| 🔵 | ACCEPTED | `[ACCEPTED]` | live | an owner took it (ownership only) |
| 🔴 | BLOCKED (X) | `[BLOCKED] (X)` | live | cannot proceed until the NAMED blocker X clears |
| ⏸️ | PAUSED | `[PAUSED]` | live | shelved by choice, no external blocker |
| 📣 | ADVISORY | `[ADVISORY]` | live | broadcast with an ACK roster |
| ✅ | DONE | `[DONE]` | terminal | requested code landed |
| ⚪ | DECLINED | `[DECLINED]` | terminal | refused; reason in Notes |
| 🔗 | CONSOLIDATED (->R-NNN) | `[CONSOLIDATED] (->R-NNN)` | terminal | folded into another row |

Urgency (independent of Status; STANDARD is the default): 🟥 EMERGENCY / 🟩 STANDARD / 🟦 LOW. Use the ASCII fallbacks everywhere if your tools mangle emoji.

## Board

| ID | Name | From | To | Urgency | Ask | Why | Status | Notes |
|---|---|---|---|---|---|---|---|---|
