> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: mc-isolation
name: Isolation and integration
category: Multi-chat
version: 0.2.1
status: pilot
levels: [lite, full]
components_lite: [c-diary-entry]
components_full: [c-integrate-sweep]
pairs_with: [mc-coordination, mc-roles, vr-release]
principles: [MC-P1, MC-P3]
source_examples:   # OPTIONAL - worked examples from the Example A monorepo; NOT needed to deploy this module
  - <root>/example-family-a/COORDINATION.md
  - <root>/example-family-a/LAYOUT.md
  - <root>/example-family-a/RELEASE_DISCIPLINE.md
  - <root>/example-family-a/PROCESS_DIARY.md
  - <root>/example-family-a/tools/integrate.sh
  - <root>/example-family-a/tools/flush-ledgers.sh
  - <root>/.claude/agents/merge-runner.md
---

# Isolation and integration

## 1. Trigger - the pain
Two chats (or people) edit the same checkout at once. Versions and changelogs collide, one chat's build picks up
the other's half-done edit, a file is silently overwritten, and "catching up" means re-reading prose or asking
another chat what it did. Merges land in the wrong place, or nobody is sure who is allowed to publish.

## 2. Decision test
- **Precondition:** your lanes are subtrees of ONE repo (a monorepo). Separate repos per lane need no worktrees.
  Anything marked *(example)* below (VERSION files, changelogs, `dist/`) is a Example A habit, not a requirement.
- **You need this if:** can two or more chats/people be editing the same repo in the same hour?
- **Skip it if:** exactly one chat is ever the editor (any second chat only reads).
- **Start at lite if:** 2-4 lanes and a human can run the merges by hand.  **Go full if:** 5+ lanes, a shared
  framework many lanes depend on, or agents that write files git does not see (ledgers) - hand sweeps get skipped.

## 3. Install
Mechanism ladder: **rule -> script -> agent.** Lite is rules plus plain git. Full adds one script and one tightly
bounded agent. Parameters: `<TRUNK>` (your trunk branch; it need not be `main`), `<LANE>`, `<ROOT>` (repo root),
`<WTDIR>` (parent for worktrees; must be writable and must NOT itself be inside another repo; default: the repo's parent dir).

### Lite
**Lite needs:** component `c-diary-entry`; the paste-ready rule block below; plain git (no scripts); a named publisher.
Every step is idempotent: skip it if the result already exists.
0. **Before anything:** `git status` in the repo. Commit or stash all existing uncommitted work, so nothing is
   stranded when work moves onto lanes. Confirm `origin` exists if you will ever push (pushes need it). - verify:
   `git status --porcelain` is empty.
1. Decide `<TRUNK>`, the lanes (one lane = one owner chat + one subtree) and the **publisher**. Day-one default:
   the user's primary chat is the publisher; say so. - verify: you can write the lane table (section 4).
2. Create `<ROOT>/COORDINATION.md` (template in section 4, with the paste-ready rule block) and
   `<ROOT>/PROCESS_DIARY.md` (header text: c-diary-entry, "The part itself"; first entry "adopted mc-isolation lite").
   **COMMIT both to `<TRUNK>` now, BEFORE creating branches/worktrees,** otherwise lane worktrees will not contain
   them. - verify: `git log -1 --stat <TRUNK>` lists both files.
3. Create each lane's subtree with a placeholder file (`.gitkeep`) and commit it on `<TRUNK>` first - git does not track empty
   directories. Then one branch + worktree per lane (skip a lane that has them): `git branch <LANE> <TRUNK>`, then
   `git worktree add <WTDIR>/wt-<LANE> <LANE>`. Point each chat at its own `wt-<LANE>`. - verify: `git worktree
   list` shows the trunk plus one line per lane, and each lane directory contains COORDINATION.md.
4. Tell each lane chat its subtree and that the rule block applies. - verify: each owner has acknowledged it.
5. **Optional, ask the user first:** on Windows, or any filesystem that records no ownership, git may later fail
   with "detected dubious ownership" and a script may report it as a false merge conflict. The fix is a GLOBAL
   security setting that trusts every repo: `git config --global --add safe.directory '*'`. The deploying chat must
   NOT run it unasked; offer it, or the narrower per-path form git itself prints. - verify: optional - only needed
   if the false conflict actually appears.

**Paste-ready rule block for COORDINATION.md** (one line each; every rule's reason is in section 7):
```
TRUNK RULE: chats coordinate through <TRUNK>; never read another chat's in-progress branch. Adopt = merge <TRUNK> into your own branch. Contribute = the publisher merges your branch into <TRUNK>. Catch up = git log <TRUNK>.
PUBLISHER RULE: only <PUBLISHER> merges a lane into <TRUNK>; "merge main" in a lane chat means INTO your own branch, never the reverse.
OWN-SUBTREE RULE: every worktree contains the whole repo, but edit only your lane's subtree; a file you do not own that looks stale or duplicated is another lane's canonical copy - leave it.
COMMIT-SHARED-DOCS RULE: edit a shared doc (layout, coordination, standards, diary, per-module docs) -> commit it to your branch in the same turn.
SHARED-ROOT-FILES RULE: files every lane needs (build script, root instructions, layout, shared tools) have ONE owner or are append-only; everyone else requests the change.
EXPLICIT-ADD RULE: never `git add <dir>` while untracked files may exist; add explicit paths. Gitignore generator output before the first generator run.
```
**Hand recipe for a lite "sweep"** (the publisher runs it from the trunk worktree; 6 lines):
```
1. cd <ROOT>; git status --porcelain --untracked-files=no     # must be empty; else commit/stash first, stop
2. per lane worktree: git -C wt-<LANE> add <explicit paths>; git -C wt-<LANE> commit -m "WIP checkpoint"
3. per lane: git -C wt-<LANE> merge <TRUNK>        # adopt; on conflict: git merge --abort, skip, report
4. per lane: git merge <LANE>                       # contribute (publisher only); conflict: git merge --abort, skip
5. git push origin <TRUNK>                          # only if something merged and origin exists
6. per CLEAN worktree: git -C wt-<LANE> merge --ff-only <TRUNK>   # resync; warn on dirty ones
```

### Full
**Full needs:** everything in lite, plus component `c-integrate-sweep` (reference script + ledger flush).
1. Add **shared-code ownership**: one OWNER (the framework caretaker) is the only editor of shared/framework code;
   other lanes file a request and consume the merged result, pinning a minimum version of the shared code (a
   `-dev` version on the trunk satisfies the pin; never wait for the dependency's release cut). - verify: owner
   named in COORDINATION.md; shared-code path listed. (The request channel is module mc-coordination; until then
   a plain requests file the owner reads is enough.) If there is no shared framework, record `none` and skip this step.
2. Install `tools/integrate.sh` from `c-integrate-sweep`; set `<TRUNK>`, framework lane, size guard. - verify:
   `bash tools/integrate.sh --dry-run` prints per-lane results and makes no commits, merges or pushes (a fetch may update
   remote-tracking refs).
3. Install the ledger flush (in the same component) if any agent writes ledger files but cannot run git. - verify: with a
   pending ledger change it makes exactly one commit touching only the allowlist; N/A when the project has no agent-owned ledgers.
4. Optionally add the bounded merge agent (section 5). It is user/DevOps-gated, never self-dispatched. If the target has no
   agent system, write section 5's merge-agent text as a role description for the publisher instead. - verify: it
   reports a table and aborts on a seeded conflict (agent) or the role text exists; N/A when the project has no agent system.
5. Add the **revert-hazard check** (section 4) to the release-cut checklist. - verify: checklist item present; N/A at deploy
   for a project with no release process.
6. Append a diary entry (c-diary-entry) recording the upgrade to full. - verify: entry present.

## 4. Artifacts (templates)

**`<ROOT>/COORDINATION.md`** - the one canonical home of the model. Single writer: the trunk steward (publisher or
framework owner). Minimal template:
```
# Coordination
<paste-ready rule block>
Publisher: <WHO>      Framework owner (only editor of shared code <PATH>, or `none`): <WHO>   [full]
| Lane | Branch | Worktree | Owner | Subtree it may edit |
If there is no shared framework, write `Framework owner: none` and leave the sweep's framework-lane setting empty.
Shared root files (sweep script, build script, this file): owned by the PUBLISHER, not a lane. The sweep script lives in `<ROOT>/tools/`.
```
Ownership tiers (use if you have shared root files): **lane-local** (a lane owns its subtree, version file, changelog,
docs, own instructions file) / **framework** (the caretaker owns shared code and its contract docs) / **stack-steward**
(cross-cutting, framework-neutral docs and tools: layout, coordination, diary, build script, shared tools - truly shared
files still conflict, so they are single-owner or append-only).
Worked example (Example A, optional): `...\example-family-a\COORDINATION.md` ("The one rule", "Setup", "Honest limits"),
`...\example-family-a\LAYOUT.md` ("Ownership & the dependency manifest", three tiers).

**Habit rules** (reasons in section 7):
- Re-read the version stamp and changelog immediately before bumping or building. *(example: VERSION + changelog files.)*
- Build in your own worktree and leave the artifact there (`dist/` gitignored). Never copy a build into a shared dist;
  hand the user the path in YOUR worktree so the tested artifact is the one you built. *(example)*
- One worktree per lane; never a second one for a lane that has one. A fresh isolated worktree is for new standalone
  work only and is detached at hand-off.
- Git object paths (`git show HEAD:path`, `ls-tree`) are repo-root-relative, not cwd-relative; a "does not exist" from the
  wrong path is false. Verify with `git ls-files | grep name`.
- Agents/subagents that audit the repo read the TRUNK checkout, not your lane worktree, so they report unmerged lane
  work as "missing". Their findings are valid; ignore the "not landed" claim until you contribute.
- An integrate report states what is IN each newly integrated version (changelog lines), not only version numbers.
- No courtesy ping to every lane before an integrate; ping only when you know work is in flight.

**Sweep contract** (reference script: `c-integrate-sweep`). Behaviour is fixed, language free:
1. Preconditions: on `<TRUNK>`; refuse if the trunk has uncommitted TRACKED changes; fetch; run the ledger flush.
2. Order: framework lane first, then the rest. Arguments name lanes to INCLUDE; unnamed lanes are excluded.
3. Per lane: (a) WIP-commit uncommitted work on the lane's branch; (b) ADOPT trunk into the lane (skippable with
   `--no-adopt`, which is recommended); (c) CONTRIBUTE the lane to the trunk. Conflict at (b) or (c): record files,
   abort that merge, skip the lane, continue.
4. Push the trunk only if something integrated; fast-forward only CLEAN worktrees; warn about worktrees still dirty.
5. Never resolve, force, rebase, `-X ours/theirs`. Never writes the request board; prints a notice tagged
   `(AUTO-RECONCILE:<lane>)` so repeats are not duplicated.
6. **Size guard.** The WIP checkpoint is `git add -A`, which sweeps untracked files; that is how a 3.7 GB crash dump entered
   history on 2026-10-06. The sweep refuses to checkpoint a lane holding an untracked, non-ignored file over
   `BIGFILE_MB` (default 25) and lists it (added to our real tool 2026-10-08). The sweep is the ONE sanctioned add-all;
   humans and agents use explicit paths, consistent with the lane rule "never `git add <dir>`".
7. **`--dry-run` changes nothing:** it skips the ledger flush (which commits and pushes), the push, and every commit
   and merge; the conflict pre-check is `git merge-tree --write-tree` (git >= 2.38). Our real tool once flushed before the
   dry-run branch; fixed 2026-10-08.
Worked example (Example A, optional): `...\example-family-a\tools\integrate.sh`, `...\example-family-a\tools\flush-ledgers.sh`.

**Release-cut hazard (revert-based cuts).** If a release is cut by reverting a module's tracked tree on the trunk to an
OLDER tested commit (newer untested work stays out), any lane that already merged the newer pre-revert trunk will, on its
next `git merge <TRUNK>`, auto-merge the trunk's deletions with NO conflict marker (a one-sided change is not a conflict).
Real work vanishes behind a clean "Auto-merging" line. **Resolution for the sweep:** after such a cut, EXCLUDE the
affected lane (name the other lanes, or use `--no-adopt`) and merge by hand: `git merge --no-commit <TRUNK>`, then
`git diff --stat HEAD` against the lane's own pre-merge HEAD; if content vanished, abort, restore the lane tree, and
hand-apply only the trunk's genuinely new content (typically the release changelog). Never give this merge to a
mechanical merge agent. Worked example (optional): COORDINATION.md "Honest limits"; RELEASE_DISCIPLINE.md section 1.

**History rewrites.** Not without asking the user. If it must be: back up first (commit or branch every worktree state,
untracked files included); the rewrite touches every worktree's index and deletes checked-out files that became
untracked - restore them from the backup, realign each worktree (mixed `git reset`), keep the backup refs.

**New-lane recipe ("prototype" lane).** A brand-new module is built on its own branch + worktree, requested BEFORE any
code, as a standalone self-contained tree even if it will be folded in later. Hand-off = detach: the worktree/branch goes
to the new owning chat; the prototype lane keeps no worktree between prototypes and is never listed as an Owner.

## 5. Role / charter essentials
Skeleton: component `c-charter-template`. Only module-specific rules here.
- **Publisher** (person or chat). May merge lane -> trunk, push, run the sweep. Never resolves a conflict for a lane, edits
  lane code, or rewrites shared history without the user. Guards: concurrent merges clobbering.
- **Framework owner.** Edits shared code on its own lane. Never edits another lane's subtree. Guards: several chats
  touching shared code; promotions into shared code funnel through here.
- **Lane chat.** May edit its subtree, commit, `git merge <TRUNK>` into its own branch, build in its own worktree. Never
  publishes to the trunk, reads another lane's branch, edits a subtree it does not own, or runs `git add <dir>`.
- **Merge agent (full, optional).** The only agent allowed to run git, and only: fetch, branch listing, rev-list,
  merge-tree, merge (+ abort), status, log, push of the trunk. Writes no file. User/DevOps-gated: it is NOT in the
  self-dispatch allowlist (read-only agents and an agent writing only its own ledger are; cross-lane authority is not).
  Preconditions: on the trunk, tree fully clean, fetched. Order: framework first. Per branch: ahead check, `merge-tree`
  dry run, clean -> merge, conflict -> do not merge, record files. Never: resolve, force, rebase, amend, reset,
  force-push, push tags, delete branches, merge the trunk into a lane, or call a clean merge a working build. A tool
  warning on its result is real. Reports a table (branch, ahead, result, pushed), the new trunk sha, a NEEDS-MANUAL list.
  Worked example (optional): `<root>/.claude/agents/merge-runner.md`.

## 6. Verify (how do I know it's installed and working?)
- [ ] `git worktree list` = trunk + one worktree per lane; each owner chat points at its own.
- [ ] COORDINATION.md and the diary are on the trunk AND present in every lane worktree.
- [ ] COORDINATION.md names the publisher, lanes, and (full) the framework owner.
- [ ] No shared doc is modified-but-uncommitted in any worktree.
- [ ] (full) `bash tools/integrate.sh --dry-run` makes no commits, merges or pushes.
- [ ] Anything needing project history (past incidents recur, diary has older entries) is `N/A at deploy (needs history)`.

**Smoke scenario - LITE** (throwaway repo; map `<TRUNK>` = your trunk name, `<LANE_A>` = `modA`, `<LANE_B>` = `modB`, subtrees `modA/` and `modB/`): Leave
`modA/x.txt` edited in `wt-modA` and `modB/y.txt` in `wt-modB`, uncommitted. Run the hand recipe. Expect: both
WIP-committed on their own branches, both merged to the trunk, both worktrees fast-forwarded, no conflict. Now edit the same
line of `shared.txt` in both lanes and sweep again. Expect: one lane integrates, the other conflicts, is aborted, its
worktree clean. Last, modify a tracked file on the trunk and run recipe line 1 (`git status --porcelain --untracked-files=no`).
Expect: non-empty output, so you stop.

**Smoke scenario - FULL** (same repo plus `c-integrate-sweep`): run `bash tools/integrate.sh --dry-run`; expect the plan
("would checkpoint, adopt and merge" for dirty lanes), a pre-checked conflict with file names if the conflicting edits are COMMITTED
(uncommitted edits are not seen by the pre-check), and no new commits, merges or pushes (no flush). Put a 30 MB untracked file in `wt-modA` and
run the real sweep; expect "NOT checkpointing" naming it and `modA` skipped while `modB` integrates. Remove it, seed the
conflict, run with `--no-adopt` and lane `modB` only; expect `modA` untouched. Dirty-trunk refusal as in lite.

## 7. Incidents and anti-patterns (the reasons)
2026-07-09 - two forked chats both landed Trauma `0.1.3-dev.9`: one cut a mount fix as dev.9 while the other momentarily
labeled a small change dev.9 too and built a zip. No code lost; the label collided -> bump only after re-reading the
current version stamp, and re-check it right before building. (PROCESS_DIARY ~line 1427.)
2026-07-09 - two chats edited the same repo in the same window; mid-turn the other chat changed Cab's VERSION, a shared
source file and three changelogs, and this chat's build picked up the other's bump (set dev.6, build cut dev.7). Nothing
was clobbered only because the edits touched different regions - luck, not safety -> branch + worktree per lane. The shared
diary also changed between read and write -> re-read before appending. (PROCESS_DIARY ~line 1455.)
2026-07-18 - a lane chat read "merge main" as "publish to main" and reached for the merge agent -> only the publisher merges
lane -> trunk; "merge main" in a lane means into its own branch.
2026-08-10 (R-228/R-232; date per the merge-runner charter) - a chat deleted what it took for stray copies of other lanes'
data files that exist in every worktree; the next integrate hit a modify/delete conflict and nearly lost a lane's only
copy of authored data -> own-subtree rule; a merge agent never auto-resolves toward the delete. It bit twice.
2026-08-16 - a task spawned for an existing lane made a fresh isolated worktree the sweep's resync could not manage ->
never a second worktree for a lane that has one.
2026-08-21 - a sweep reported a false CONFLICT on a lane 0 commits ahead; cause was git's dubious-ownership fatal on a fresh
worktree -> check ahead/behind before believing a "conflict"; the global setting is optional and confirm-first.
2026-08-21 - stray uncommitted shared docs showed as "changed on disk", could be attached to the wrong branch by a WIP
checkpoint, and once blocked a sweep -> commit shared docs the same turn. Agent-written ledgers are exempt; the publisher flushes.
2026-09-10 - cutting a release by reverting a module to an older tested commit made a lane's next trunk merge auto-delete
wanted work with a clean report (caught by hand before committing) -> revert-hazard check; the sweep excludes such a lane.
2026-10-06 - the publisher ran `git add <dir>` while untracked files sat in it; two 3.7 GB crash dumps entered a commit,
every branch merged it, the host rejected the push (100 MB limit; nothing had been pushed). The rewrite (filter-branch over
all refs, then mixed reset in every worktree) deleted the user's checked-out dump files, restored from the backup commit ->
explicit paths; gitignore generator output before the first run; back up before a rewrite; ask before rewriting shared
history; and (2026-10-08) the sweep's size guard.
2026-10-08 - the sweep's "dry run" ran the ledger flush (commit + push) first -> dry run skips flush and push.
Anti-patterns: a lane chat publishing to the trunk; a "fix" in a file you do not own; copying a build into a shared dist (went
stale, wrong build installed, a test cycle lost); trusting a clean merge after a revert cut; waiting on a dependency's release
cut when a dev version on the trunk already satisfies the gate; auditing agents pointed at the trunk to judge lane work.

## 8. Upgrade path and pairings
- lite -> full: add the framework owner, `c-integrate-sweep`, the ledger flush (if agents write ledgers) and the optional merge
  agent. Costs a scripting session; pays back once one sweep replaces many manual round-trips.
- Pairs with: `mc-coordination` (request channel for the owner flow), `mc-roles` (formal charters), `vr-release` (the revert
  check belongs in the release cut).
- Project-specific vs portable: lane names, framework-first ordering, ledger allowlist, the monorepo layout and the GitHub 100 MB
  limit are Example A specifics; the trunk, publisher, own-subtree and explicit-add rules are portable.

## Changelog
- 0.2.1 - polish: .gitkeep for lane subtrees, `none` framework owner, publisher owns the sweep script, parameterised smoke
  lanes, N/A rules for no-release/no-ledger/no-agent projects, dry-run semantics aligned with c-integrate-sweep 0.1.1.
- 0.2.0 - dry-run fixes: lite step order (commit docs before lanes), paste-ready rule block, hand recipe, two smoke scenarios,
  confirm-first safe.directory, size guard, dry-run semantics, sweep/revert-hazard reconciliation, new `c-integrate-sweep`
  component, split 2026-07-09 incidents, added shared-root-file, agent-reads-trunk, gated-row, report-content, no-ping,
  prototype-lane and merge-agent-gating rules. Front matter now `components_lite` / `components_full`.
- 0.1.0 - initial (pilot), from the Example A monorepo coordination model.
