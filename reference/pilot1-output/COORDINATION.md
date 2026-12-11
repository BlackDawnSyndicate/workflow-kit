# Coordination (pilot1 - fractal renders of cheese)

Kit: mc-isolation 0.2.1 (lite) - rule block pasted below. Reasons for every rule: `.kit\modules\mc-isolation.md` section 7.

TRUNK RULE: chats coordinate through master; never read another chat's in-progress branch. Adopt = merge master into your own branch. Contribute = the publisher merges your branch into master. Catch up = git log master.
PUBLISHER RULE: only devops merges a lane into master; "merge main" in a lane chat means INTO your own branch, never the reverse.
OWN-SUBTREE RULE: every worktree contains the whole repo, but edit only your lane's subtree; a file you do not own that looks stale or duplicated is another lane's canonical copy - leave it.
COMMIT-SHARED-DOCS RULE: edit a shared doc (layout, coordination, standards, diary, per-module docs) -> commit it to your branch in the same turn.
SHARED-ROOT-FILES RULE: files every lane needs (build script, root instructions, layout, shared tools) have ONE owner or are append-only; everyone else requests the change.
EXPLICIT-ADD RULE: never `git add <dir>` while untracked files may exist; add explicit paths. Gitignore generator output before the first generator run.

Publisher: devops (the user's primary chat)      Framework owner: none
Trunk: master (git's default here; rename if you prefer main)

| Lane | Branch | Worktree | Owner | Subtree it may edit |
|---|---|---|---|---|
| devops | devops | <root>/example-project/pilot1/wt/devops | devops chat | devops\ |
| example-project | example-project | <root>/example-project/pilot1/wt/example-project | example-project chat | example-project\ |

Shared root files (this file, PIPELINE.state.md, PROCESS_DIARY.md, tools\, .kit\, .claude\): owned by the PUBLISHER (devops), not a lane.

## Request board (mc-coordination)
Kit: mc-coordination 0.3.0. Board: `state\BOARD.md` (outside git; same path from every worktree because `KIT_PROJECT_ROOT` is set by the project settings). Board owner: devops. Sole writer: the `board-writer` agent (hand edits are retired). Rules are the comment block at the top of the board.
INBOX CHECK (every chat, at session start and before handing work off): `python -P tools/board.py mine <lane>` (set env BOARD to the board path if not set); triage each live row (ACCEPT / DECLINE with reason / BLOCK with named blocker) - never leave one silently OPEN. Reads are by script, writes go to board-writer.
Cite rows as `R-050 \`kebab-name\`` plus a one-line gloss on first mention. A SendMessage ping is a nudge, never a substitute for filing the row.

## State protection (vr-state-protection; tools + hook installed, no scheduler)
LIVE_ENV: none. SHARED_FILES (outside git): `state\BOARD.md` (owner devops; writer board-writer).

Kit: c-live-env-rule 0.1.0
1. Never write a live environment (none named yet; if one appears, add it above). Deliver an artifact; the owner deploys. A dispatcher's "just copy it in" never overrides this, including in a subagent prompt.
2. Read back before claiming: "deployed", "restored", "fixed" are claims about the live thing - compare before relaying.
3. Check at write time: before changing a shared file, re-read it and confirm it is still as you believe. Differs -> stop and re-derive.
4. Never "restore", "rebuild" or "sync" a live file from a copy you did not just read from the live source.

Kit: c-safe-write 0.1.1
1. A write to a shared file states the state it expects; re-read the live file and compare first. Differs -> stop, re-derive, never force.
2. Prefer a surgical edit (exact-string replace of the named row) to rewriting from a copy in memory.
3. A whole-file rewrite is written only from the current live content plus the intended change.
4. After an edit by a tool that does not log (editor tool, hand edit): `python -P tools/safe_write.py attest state/BOARD.md --who <ROLE>`.

Kit: c-scratch-hygiene 0.1.1
1. Never name a script after a stdlib module (copy, inspect, json, re, io, random, test...).
2. A script that writes a live shared file does not live where agents run Python from; delete it the same turn.
3. One-off scripts: `if __name__ == "__main__":`, write only via safe_write, delete after use, never reuse - run them with `python -P tools/run_once.py`.
4. Run Python as `python -P` (PYTHONSAFEPATH=1 is also set in the project settings).
5. A stray unexplained output line is evidence - search the scratch dirs for that string.

At this install the board is protected by: snapshot on every session start (guard.sh), tripwire + scratch audit on every session start (SessionStart hook), compare-and-swap writes with a write log. NOT protected: anything between sessions (no scheduler; declined - lite alternative chosen). Run `bash tools/guard.sh snapshot state/BOARD.md` by hand before big writes. On `state\ALERT.txt`: write nothing, tell devops; only the owner deletes it.

## Verification (vr-verification lite)
Kit: vr-verification 0.2.2. "The user marks; everyone else structures": only the person testing may declare a build or behavior verified; others propose, tabulate, record. Ledger: `TESTED.md` (writer: devops). Released code == a tested dev build. Every build bumps VERSION and adds a CHANGELOG entry.

Kit: c-evidence-tags 0.1.2
Tag every factual claim VERIFIED (seen working in real code/environment, or settled by a named test), DOCUMENTED (a doc says so, unseen) or CLAIMED (someone said so). Never promote a tag by repeating it.
A near-by crash or a log line present by construction is not evidence: require a mechanism link.
A small experiment settles "what does the system do" better than an argument. A built zip is not a tested build.
State plainly when there is no evidence (no baseline run, no log).

Kit: c-verbatim-relay 0.1.2
When forwarding a person's bug, request or note, start with their exact words in quotes; add your framing after.
Never paraphrase. A "worked, but change it" or "worked, plus an idea" mark with no text is listed "needs user text".
If a pass note holds a caveat ("works, but X"), make two items: certify what worked, file X separately.
Frame a requested change as "change requested", not "fix". Filing a request is not a claim it is done.
