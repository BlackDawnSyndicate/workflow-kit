Board `state\BOARD.md` (outside git, own tiny repo). Sole writer: {{SOLE_WRITER}}. Rules: the comment block at the top of the board.
- INBOX CHECK at session start and before handing off: `python -P {{ROOT}}\tools\board.py mine <lane>`; triage every row addressed to you (ACCEPT / DECLINE with reason / BLOCK with named blocker). ACCEPTED = ownership only; DONE = code landed; verification is tracked separately.
- Cite rows as R-050 `kebab-name` + a one-line gloss. A live ping to a peer is a nudge, never a substitute for filing.
- Read-only chats file through the drop-box (`inbox.py drop`); the sole writer ingests (`inbox.py plan --json` -> save `rows_spec` -> `board_add.py BOARD SPEC.json --who NAME` -> `inbox.py done <file>`).{{BW_SCOPED}} Subagents have no inbox.
