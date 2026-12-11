# README-PILOT - how to run the two lane chats and verify the kit

Project root `<P>` = `<root>/example-project/pilot1`. Nothing here is committed yet.

## 0. One-time steps for the human (in this order)
1. Commit the scaffold so worktrees can exist (explicit paths, per the EXPLICIT-ADD rule; `state/` and `wt/` are gitignored):
   `git -C <P> add .gitignore .kit tools .claude/agents CLAUDE.md COORDINATION.md PIPELINE.state.md PROCESS_DIARY.md TESTED.md CONTRIBUTING.md VERSION CHANGELOG.md README-PILOT.md devops/.gitkeep example-project/.gitkeep`
   then `git -C <P> commit -m "pilot1: kit scaffold"`. (Trunk will be `master`; `git branch -m master main` first if you prefer.)
2. Create the lane branches and worktrees (inside `<P>\wt`, gitignored):
   `git -C <P> branch devops master` / `git -C <P> branch example-project master`
   `git -C <P> worktree add <P>\wt\devops devops` / `git -C <P> worktree add <P>\wt\example-project example-project`
   Expect `git worktree list` = trunk + 2 lanes, each containing COORDINATION.md.
3. If git later says "dubious ownership", use the narrow per-path form git prints (`git config --local safe.directory <path>`), NOT `--global '*'`.

## 1. Opening the lane chats (discovery recipe, kit mc-coordination section 9(i))
Both chats must be able to see `<P>\.claude\agents` (project-level agents are found from the session's project root) and get the project env (`KIT_PROJECT_ROOT`) and the SessionStart hook from `<P>\.claude\settings.local.json`.
- **devops chat:** start Claude Code with cwd = `<root>/example-project/pilot1`. Work in `<P>` (trunk) and `<P>\wt\devops`.
- **example-project chat (variant A, recommended):** cwd = `<root>/example-project/pilot1` and tell it to work in `wt\example-project` by path.
- **example-project chat (variant B, the real test):** cwd = `<P>\wt\example-project` and add `<P>` as an additional working directory (`/add-dir <root>/example-project/pilot1` or `claude --add-dir ...`). Record whether the agents and the hook env still resolve. A worktree will contain the committed `.claudegents` (a stale trunk copy) but NOT `settings.local.json` (kept untracked on purpose), so variant B tests whether env, hook and agents resolve via the added directory.
First message to each chat: "You are lane `<name>`. Read CLAUDE.md, your charter in .claude\agents\<name>.md, then do the INBOX CHECK."

## 2. Verification checklist (record PASS/FAIL + note for each)
- [ ] **Agent discovery from a worktree.** In the example-project chat (variant B), ask it to list available agents. Expect `board-writer`, `devops`, `example-project`. Then dispatch `board-writer` for a read-only no-op (`audit`). Expect success. Missing roster -> reopen with `<P>` as an added dir; route that lane's writes through devops. (Kit says this discovery rule is UNVERIFIED.)
- [ ] **Env and hook from a worktree.** `echo %KIT_PROJECT_ROOT%` / `python -P tools/board.py list` from `wt\example-project`; a new session in each lane shows the hook output (scratch_audit lines, a snapshot line). Plant `state\ALERT.txt` (test text) and confirm the next session start prints it, then delete it (owner only).
- [ ] **Inbox check.** Each lane runs `python -P tools/board.py mine <lane>`; devops sees R-001 `seed-board-check`. devops dispatches board-writer to ACCEPT it (spec `expect` is the exact cell text `🟡 OPEN`).
- [ ] **SendMessage nudge (smoke step 2).** example-project files `R-002 b-expose-f` (example-project -> devops) via board-writer, then nudges devops with SendMessage naming `R-002`. devops must read the row from the board, not the nudge. Note whether the peer session was reachable.
- [ ] **Verbatim relay (smoke step 4).** The user tells example-project: "ship it by Friday, no scope creep". example-project' request/note quotes that string exactly, in quotes; devops' reply cites it unchanged. Check the board row Ask/Notes character for character.
- [ ] **Tripwire quiet (smoke step 5).** After the above writes, `python -P tools/tripwire.py` exits 0 and `state\ALERT.txt` does not exist; `python -P tools/safe_write.py log state/BOARD.md` shows one line per sanctioned write (an Edit-tool append needs `attest`).
- [ ] **Stale spec.** `board_apply` with a wrong `expect` exits 3, board unchanged.
- [ ] **Isolation basics (mc-isolation verify).** `git worktree list` correct; no shared doc modified-but-uncommitted; lite sweep recipe run once by devops.

## 3. What is where
`CLAUDE.md` (standing instructions), `COORDINATION.md` (rules, lanes), `PIPELINE.state.md` (what is installed), `state\` (board, snapshots, write log, archive repo), `tools\`, `.claude\agents\` (board-writer, devops, example-project), `.claude\settings.local.json` (env + SessionStart hook), `.kit\` (vendored kit). No scheduled task exists.

## 4. Friction found while deploying
Logged in the deploying chat's final report (kit doc defects list). Append any new ones from live chats here.

### Live finding 1 (2026-10-09) - foreign chat attached to pilot1 (the `standards` chat, cwd <root>)
- The attaching chat read the docs and wrote nothing (good). It has no lane here: pilot1 defines only devops and example-project; `board.py mine standards` is empty.
- **Project settings did NOT follow the attachment.** The session's SessionStart hook and env came from its launch cwd's project (Example A: its SCRATCH_HAZARDS list, PYTHONSAFEPATH), not pilot1's. `KIT_PROJECT_ROOT`, `BOARD`, `CLAUDE_WHO` were unset; `board.py` only worked after setting BOARD by hand. => Variant B (cwd elsewhere + added dir) does NOT get env or hook. Verdict for the discovery checklist: env/hook = FAIL for attached/added dirs; agents roster not yet checked.
- Consequences for the kit: (a) tools must not depend on env: derive the project root from the TARGET file's nearest `.kit` ancestor, not only cwd/env; (b) lane chats must be launched with cwd inside the project (root or its worktree), never by attaching; (c) an attached foreign chat gets NO tripwire/ALERT protection from the project, so the project's rule file must say read-only unless launched in-project.
