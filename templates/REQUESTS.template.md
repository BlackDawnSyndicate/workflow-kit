# REQUESTS - cross-chat work-request board

Board owner: <OWNER>
Board path: <BOARD_PATH>

<!--
COPY THIS FILE to your board path (see mc-coordination, lite step 1). Fill in the two lines above
(only those placeholders). KEEP this comment block: it is the board's canonical rules, and it is what a new
chat reads. Do not delete or paraphrase it.

RULES (one canonical home - other docs link here, never restate)
1. FILE: anyone appends their own NEW row at the bottom of the table. Re-read the file immediately
   before taking an id (next free R-NNN). If two filers collide, the LATER filer is renumbered and a note
   names the old number. (Full level: filing goes through the single writer instead.)
2. EDIT/CLOSE: only <OWNER> (or the addressee, for their own rows) edits or closes EXISTING rows.
3. NAME: kebab-case, 2-3 words (~24 chars for new rows), module first when module-scoped. NEVER renamed.
4. TRIAGE: a row addressed to you is never left silently OPEN. Set ACCEPTED, DECLINED (reason in Notes)
   or BLOCKED (X) and say so in Notes.
5. STATUS = glyph + ONE word + at most a short qualifier, ~48 chars, no prose. Prose goes in Notes.
6. CLOSE ON CODE-LANDED: DONE means the requested code has landed (record the resolving commit/version in
   Notes). In-game/user verification is tracked separately and never keeps a row open. A regression is a
   NEW row, cross-linked - never a reopen. The requester pins the minimum version of the provider.
7. ACCEPTED = "I own it", nothing more. Not "code landed".
8. Rows are addressed to a CHAT or ROLE, never to a subagent (subagents have no inbox).
9. NOTES: append-only blocks `**[Author · YYYY-MM-DD]** text`, separated by ` ↳ `. Empty = a single `-`.
   Escape a literal pipe in any cell as \|.
10. ADVISORY rows carry `ACKs: A [ ] · B [ ]` naming EVERY addressee (include non-owning lanes). Each
    addressee ticks its own box; "read it, nothing to do" is a valid ACK. Close only when all are ticked.
11. A live message to a peer chat is a nudge, never a substitute for filing here.
12. Inbox check: at session start and before handing work off, list live rows whose To column is you.
13. QUESTIONS AND RULINGS do not close from the answering side. The answerer re-addresses the row to the asker, sets
    ADVISORY, and notes the answer (or where it lives). The asker closes it. A ruling that also edits a doc is still a ruling.
14. OTHER CHATS' ROWS: a chat never closes, renumbers or archives another chat's row. It recommends that to the owner.
    A regression found later is a NEW cross-linked row, never a reopen.
15. INTERLINK: every mention of a row names it (`R-NNN `name``), and each row's Links entry runs both ways: rows it
    mentions, rows that mention it, and rows related by feature, root cause or dependency. Sharing a module alone is not "related".
-->

## Status legend (exact characters; the glyph and the word never contradict)

| Glyph | Codepoint | Word | ASCII fallback | Class | Meaning |
|---|---|---|---|---|---|
| 🟡 | U+1F7E1 | OPEN | `[OPEN]` | live | filed, actionable now, unclaimed, nothing blocks it |
| 🔵 | U+1F535 | ACCEPTED | `[ACCEPTED]` | live | an owner took it (ownership only) |
| 🔴 | U+1F534 | BLOCKED (X) | `[BLOCKED] (X)` | live | cannot proceed until the NAMED blocker X clears |
| ⏸️ | U+23F8 (+U+FE0F) | PAUSED | `[PAUSED]` | live | deliberately shelved by choice, no external blocker |
| 📣 | U+1F4E3 | ADVISORY | `[ADVISORY]` | live | broadcast with an ACK roster |
| ✅ | U+2705 | DONE | `[DONE]` | terminal | requested code landed |
| ⚪ | U+26AA | DECLINED | `[DECLINED]` | terminal | refused; reason in Notes |
| 🔗 | U+1F517 | CONSOLIDATED (->R-NNN) | `[CONSOLIDATED] (->R-NNN)` | terminal | folded into another row |

## Urgency legend (independent of Status; STANDARD is the default)

| Glyph | Codepoint | Word | ASCII fallback |
|---|---|---|---|
| 🟥 | U+1F7E5 | EMERGENCY | `[EMERGENCY]` |
| 🟩 | U+1F7E9 | STANDARD | `[STANDARD]` |
| 🟦 | U+1F7E6 | LOW | `[LOW]` |

The colours are conventions, not anything specific to the project this kit came from; use the ASCII
fallback everywhere if your tools mangle emoji (the status word alone must then be what a parser tests).

## Board

| ID | Name | From | To | Urgency | Ask | Why | Status | Notes |
|---|---|---|---|---|---|---|---|---|
| R-001 | example-first-request | ChatA | ChatB | 🟩 STANDARD | Expose function F in the shared module | ChatA needs it to finish feature G | 🟡 OPEN | **[ChatA · 2026-01-01]** filed |
