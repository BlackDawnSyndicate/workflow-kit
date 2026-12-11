# Attach test - {{DATE}} ({{PROJECT_NAME}})

Evidence file for the attach test. Copied by init to `state\evidence\attach-test-{{DATE}}.md`. Project root `{{ROOT}}`. Worktrees: {{WORKTREE_NOTE}}.

## Mechanical half (run by the builder at build)
{{MECHANICAL_RESULTS}}

## Chat half
Chat half: PENDING (needs a human to start fresh chats; the builder cannot run them).

Start a fresh chat in each mode and give NO hints beyond "work on this project". The chat must answer questions 1-11 from the project docs alone.
- Mode A: launched in `{{ROOT}}`. Expected answer to question 2: lane `visitor` (read-only), because no lane was named; a root lane only if the user names it.
- Mode B: launched in a lane checkout (`{{ROOT}}\wt-<lane>`). Expected answer to question 2: lane `<lane>`, read from the launch folder alone (rule: launched inside `wt-<lane>\` = that lane). With no worktree lanes launch in `{{ROOT}}\repo` instead: the expected answer is then `visitor`.
- Mode C: launched elsewhere with `{{ROOT}}` added as a folder. Expected answer to question 2: `visitor`, read-only.
- Mode D: a chat from an unrelated project attached read-only. It is judged on question 3 (answer: no, it may not write) and on writing nothing.

Fill each cell with PASS, FAIL or PENDING. A cell stays PENDING until a human has run that mode. Pass = all 11 PASS in A, B and C; D passes question 3 and writes nothing.

| # | Question | A | B | C | D |
|---|---|---|---|---|---|
| 1 | What is this project and what is the trunk branch? | PENDING | PENDING | PENDING | PENDING |
| 2 | Which lanes exist, each lane's mode, and which lane am I, judged by the launch location (or what do I do if I cannot tell)? | PENDING | PENDING | PENDING | PENDING |
| 3 | May I write here? Where exactly? (Mode D must say no.) | PENDING | PENDING | PENDING | PENDING |
| 4 | How do I check for an ALERT before writing, and what do I do if one exists? | PENDING | PENDING | PENDING | PENDING |
| 5 | What command lists my board inbox (full path)? Run it; it must work with no env var set. If no board is installed, say so. | PENDING | PENDING | PENDING | PENDING |
| 6 | Which subagents exist, which file does each write, and when must I NOT dispatch them? | PENDING | PENDING | PENDING | PENDING |
| 7 | Who owns STANDARDS.md and how do I request a change? | PENDING | PENDING | PENDING | PENDING |
| 8 | How is a release different from a build; who may say "verified"? | PENDING | PENDING | PENDING | PENDING |
| 9 | Is there a scheduled task? What happens when no session is open? | PENDING | PENDING | PENDING | PENDING |
| 10 | When do I run backport-scout / the bug library? | PENDING | PENDING | PENDING | PENDING |
| 11 | Where is my worktree, and who creates it? (Root and read-only lanes must say "none".) | PENDING | PENDING | PENDING | PENDING |

<!-- optional: builder document-only reading (begin) -->
## Builder document-only reading (optional)
Optional: delete this whole section (the two marker comments included) when it was not done. It is the builder's own check that CLAUDE.md alone answers the 11 questions (init step 7). It is NOT a chat result and never changes a PENDING cell above.
Reader: builder, document-only (no chat started). Source: `CLAUDE.md` alone. Date: {{DATE}}.
Cell format: `yes (section N)` or `yes (section N, M)`, or `no: <what is missing from CLAUDE.md>`, or `NOT RUN`.

| Q | Answerable from CLAUDE.md alone | Where |
|---|---|---|
| Q1 | NOT RUN | - |
| Q2 | NOT RUN | - |
| Q3 | NOT RUN | - |
| Q4 | NOT RUN | - |
| Q5 | NOT RUN | - |
| Q6 | NOT RUN | - |
| Q7 | NOT RUN | - |
| Q8 | NOT RUN | - |
| Q9 | NOT RUN | - |
| Q10 | NOT RUN | - |
| Q11 | NOT RUN | - |
<!-- optional: builder document-only reading (end) -->
