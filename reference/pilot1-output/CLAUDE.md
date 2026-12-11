# pilot1 - standing instructions (every chat reads this at start)

Project: making fractal renders of cheese. Kit pilot deployment (kit 0.2.1-pilot). Read `COORDINATION.md` and `PIPELINE.state.md` first.

1. Which lane are you? devops or example-project. Your charter: `.claude\agents\<lane>.md`. Work in your own worktree `wt\<lane>` by path; edit only your subtree.
2. INBOX CHECK now and before handing work off: `python -P tools/board.py mine <lane>` (needs env BOARD=<root>/example-project/pilot1/state/BOARD.md). Triage every live row; never leave one silently OPEN. Reads by script; writes by the `board-writer` agent only.
3. The SessionStart hook prints any `state\ALERT.txt`. If it did: write nothing to the board, tell devops.
4. Never write outside this project folder; never touch ~\.claude, scheduled tasks, global git config or environment variables.
5. Rules and their kit versions: `COORDINATION.md` (isolation, board, state protection, verification, evidence tags, verbatim relay).
