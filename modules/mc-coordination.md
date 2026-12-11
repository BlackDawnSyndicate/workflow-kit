> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: mc-coordination
name: Coordination board
category: Multi-chat
version: 0.3.0
status: pilot
levels: [lite, full]
components_lite: [c-sole-writer, c-attributed-notes]
components_full: [c-parser-read, c-snapshot-guard, c-charter-template]
pairs_with: [mc-isolation, vr-state-protection, vr-verification]
principles: [MC-P1, MC-P2, VR-P1]
source_examples:          # optional - not needed to deploy; our monorepo's real files
  - <root>/coordination/REQUESTS.md
  - <root>/coordination/REQUESTS_ARCHIVE.md
  - <root>/example-family-a/tools/board.pl
  - <root>/example-family-a/tools/SETUP.md
  - <root>/example-family-a/tools/snapshot_coordination.ps1
  - <root>/example-family-a/tools/verify_board_integrity.ps1
  - <root>/example-family-a/tools/board_viewer.py
  - <root>/.claude/agents/board-warden.md
  - <root>/example-family-a/STANDARDS.md (C-017, C-020, C-021)
---

# Coordination board

## 1. Trigger - the pain
Several chats work in parallel and need directed things from each other ("B needs A to change X"). Said
aloud, those asks vanish; nobody can tell who owes what, two chats invent the same request number, finished
work sits marked open, and a shared file gets quietly damaged by well-meaning hand edits.

## 2. Decision test
- **You need this if:** do chats make directed asks of each other and lose track of who owes what?
- **Skip it if:** there are two chats or fewer. Use a TODO file or your issue tracker; the board's overhead
  (naming, statuses, ownership) is only worth it once asks cross three or more parties.
- **Start at lite if:** 3-5 chats, the file is edited rarely, and you can agree on one owner.
- **Go full if:** 6+ chats file concurrently, rows number in the dozens, or you have lost or corrupted the
  board once. (Ours reached ~11 concurrent chats and ~200 rows before full became non-optional.)

## 3. Install
Mechanism ladder: **rule -> script -> agent.** Lite is all rule; full adds the script and the agent.

### Lite
**Lite needs:** `templates/REQUESTS.template.md` (the board file, with schema, legend and rules), the
components `c-sole-writer` (rule part, flavour B) and `c-attributed-notes`, and one line in your project's
standing instructions file. No script, no agent.
1. Copy `templates/REQUESTS.template.md` to `<BOARD>` (skip if it exists). Choose the location: outside git
   if chats must see each other's rows instantly (section 7, 2026-07-19). **Same path from every worktree:**
   if worktrees are siblings of the main repo, put the board in a sibling folder so every worktree reaches it
   as `../coordination/<BOARD>`; otherwise use one absolute path (in the `BOARD` environment variable for the
   scripts, and in each chat's instructions). - verify: the file contains a schema header with nine columns, a status legend, an urgency
   legend and a numbered rules section.
2. Fill the template's `Board owner: <OWNER>` and `Board path: <BOARD_PATH>` lines (just those placeholders; keep the rules comment block). The owner may be the person/chat that publishes
   or integrates. Filing channel: ANYONE appends their own NEW row (re-read the file for the next free id
   right before writing; on a collision renumber the LATER filer and note the old number); only the owner
   (or the addressee, for rows addressed to them) edits or closes EXISTING rows. A chat message to the
   owner is not filing - the row is. - verify: the `Board owner:` line holds a real name.
3. Put the **inbox check** in the file every chat reads at start (the project's `CLAUDE.md`, or
   `COORDINATION.md` if you keep one): "At session start, and before handing work off, list live rows whose
   To column is you; triage each (never leave one silently OPEN)." The working grep (To is column 4, live =
   not DONE/DECLINED/CONSOLIDATED):
   `grep -E '^\| R-[0-9]+ \| [^|]+ \| [^|]+ \| <YOU> \|' <BOARD> | grep -vE '✅|⚪|🔗|\[(DONE|DECLINED|CONSOLIDATED)\]'`
   Or install the parser's `mine` mode early (full step 1). The old "`-> you`" grep is obsolete (the From
   and To columns are separate). - verify: the line exists in that file and the grep returns the seeded row.
4. Adopt the citation habit: always `R-050 \`kebab-name\`` plus a one-line gloss on first mention. - verify:
   the next status report cites rows that way.
5. Tell the user plainly: at lite the board is **unprotected outside git** (no snapshot, no shrink check)
   until the full level, or `vr-state-protection`, is installed. - verify: said, and
   recorded in the state file.

### Full
Everything in lite, then:
1. Install `c-parser-read` as `<PARSER>` (audit / list / mine / closed). - verify: `audit` on the template
   board prints no BAD line; a seeded escaped-pipe row and a trailing-space row are not flagged.
2. Replace append-by-anyone with a **single writer** built from `c-sole-writer` + `c-charter-template`
   (FULL and SCOPED modes, section 5); retire hand edits in the header (2026-07-23). With no agent runtime
   the "charter" is a written role description (a doc file) the owner chat follows. - verify: one trivial
   status flip through the agent, then `audit` is clean; with no agent runtime this is **N/A at deploy (no
   agent runtime)** - simulate with a single-row edit plus the shrink guard before and after.
3. **Pairs with `vr-state-protection`:** the single writer (previous step) writes through `c-safe-write` (compare-and-swap, write log; edit specs for row changes) and runs scripts via `python -P`; the tripwire in `c-snapshot-guard` watches for any write that bypassed it. Sole-writer says WHO writes; safe-write makes HOW safe. - verify: the writer's charter names `safe_write.py`/`board_apply.py` (or, without that module, a re-read-before-write rule).
4. Install `c-snapshot-guard`: pre-write shrink guard, an archive repo with allowlist `.gitignore`, the two
   archive files (section 4b), and the scheduled snapshot. **CONFIRM-FIRST:** the scheduled task is a
   global/system change; never create or change a scheduled task without the user's explicit yes in chat
   (START-HERE rule). If refused, record "scheduled snapshot: declined" in the state file and run the snapshot
   by hand before big writes. Scripts and snapshots live next to the board when there is no `tools/` dir.
   - verify: the deliberate-shrink test.
5. Add the advisory ACK roster convention (rules in the template). - verify: **N/A at deploy (needs history;
   there is no real advisory yet)** - check it on the first advisory filed.
6. Make the curator work the audit worklists each pass. - verify: seeded bad rows appear in `audit` (the
   worklist items that need history, such as RESOLVED-BUT-UNARCHIVED, are **N/A at deploy (needs history)**).
7. Optional human viewer/editor, declared by name as the one human writer; see its hazard in section 5.
   - verify: **N/A at deploy (needs history)** beyond confirming it is named in the header.

## 4. Artifacts (templates)

### 4a. The board `<BOARD>` - writer: owner (lite, flavour B) / writer agent (full)
Start from `templates/REQUESTS.template.md` (exact glyphs, codepoints and ASCII fallbacks live there; the
colours are conventions, not specific to the project this kit came from). Nine columns:
`| ID | Name | From | To | Urgency | Ask | Why | Status | Notes |`
- **ID** `R-NNN`, never reused even after archive. **Name** kebab-case, never renamed once filed.
- **From/To** a chat or role (never a subagent as addressee). **Urgency** EMERGENCY / STANDARD (default) / LOW.
- **Ask/Why** set once at filing. **Status** glyph + one word + short qualifier, about 48 characters.
- **Notes** attributed append-only log (`c-attributed-notes`), `-` when empty.

**Status set (one word per glyph):** OPEN (yellow circle) · ACCEPTED (blue circle) · BLOCKED (X) (red circle)
· PAUSED (pause bars) · ADVISORY (megaphone) · DONE (check) · DECLINED (white circle) · CONSOLIDATED
(->R-NNN) (link). Boundaries: a NAMED thing must happen first -> BLOCKED, else OPEN; cannot proceed ->
BLOCKED, chose not to -> PAUSED; unclaimed -> OPEN, owner committed -> ACCEPTED. "Built, needs adopting"
is not a status: split into provider DONE + consumer OPEN. An OPEN/ACCEPTED row that is really waiting
("gated on...") is a masked BLOCKED. (Our canonical copy: STANDARDS C-021.)

**Rules that make the statuses mean something**
- **Triage:** a request addressed to you is never left silently OPEN: ACCEPT, DECLINE (reason in Notes) or
  BLOCK (named blocker), and say so in Notes.
- **ACCEPTED = ownership acknowledgement only.** **DONE = the requested code has landed**; record the
  resolving commit/version in Notes. To fulfil a request the provider marks DONE with that version, and the
  requester pins the minimum provider version it needs.
- **Close on code-landed, not on verify.** In-game/user verification is a SEPARATE tracked item on your test
  punch-list, added when you flip DONE; it never keeps a board row open. If part of the ask's code is still
  unwritten, the row stays open on that part. Reaching the trunk is not a gate.
- **A regression is a NEW row, cross-linked, never a reopen.**
- **Subagents have no inbox.** A row addressed TO a subagent is a misroute: re-address it to the chat that
  dispatches the subagent. Subagents REPORT a payload; a chat (or the integrator) dispatches the writer. A
  row may originate from a subagent's payload (attributed in Notes), but is never addressed to it.
- **Cross-session pings are a nudge, never a substitute:** file durably first (2026-09-15).
- **ACK rosters:** an advisory carries `ACKs: A [ ] · B [ ]`; list EVERY addressee, including the
  non-owning lanes (UAT, Debugger, Prototype - omitted lanes missed R-044 and R-054); each ticks its own box;
  "read it, nothing to do" is valid; close when all are ticked.
- **Handles:** normalise chat names to one canonical handle each (the parser's map), or inbox queries miss rows.
- **Auto-generated reconcile requests:** a tool that files "please reconcile branch X" rows tags the Notes
  `(AUTO-RECONCILE:<branch>)`, and checks for an existing live row with that tag before filing, so repeated
  sweeps do not file duplicates.
- **Duplicate IDs** (two chats file at once): renumber the LATER filer, keep the id already referenced, note
  the old number on the moved row. **Duplicates:** keep the richer row, migrate unique evidence, close the
  other as CONSOLIDATED. **Same root cause, two rows:** cross-link, "one investigation".
- **Relay user text verbatim** into an Ask or note; **never hand-edit** under a sole writer; **script any
  mass mechanical transform**. Retired: a freeform "user testing" notes file (replaced 2026-08-23 by the
  structured test punch-list); do not recreate a second freeform surface beside the board.

### 4b. `<BOARD>_ARCHIVE.md` and `<BOARD>_ARCHIVE_FULL.md` - writer: the same owner (full only)
Closed rows, append-only, newest first, in SEPARATE git-tracked files. The condensed archive may truncate
Ask/Notes; the `_FULL` companion keeps the row verbatim (snapshots expire after 30 days). Setup and the
no-remote caveat are in `c-snapshot-guard`. The parser's audit also checks ids against the archive.

### 4c. `<PARSER>`, `<SNAPSHOT_SCRIPT>`, `<GUARD_SCRIPT>`, the writer charter (full only)
Templates are in the components. The parser is read-only; only the writer charter writes.

### Worked example (Example A) - optional, not needed to deploy
Board `coordination/REQUESTS.md` (outside git, reached as `../coordination/REQUESTS.md` from every worktree),
archives `REQUESTS_ARCHIVE.md` / `REQUESTS_ARCHIVE_FULL.md`, parser `example-family-a/tools/board.pl`, scripts
`snapshot_coordination.ps1`, `verify_board_integrity.ps1` and `tools/SETUP.md`, writer agent `board-warden`,
viewer `tools/board_viewer.py`. Our notes delimiter is ` ↳ `, author tag `**[Author · date]**`.

## 5. Role / charter essentials
The writer is built from `c-sole-writer` and `c-charter-template`. Module-specific points:
- **First step: locate the board and parser by absolute path** (cwd is not guaranteed).
- **Writable:** the board and, in full, its archive files; nothing else. Never runs git (the integrator
  commits the archive files). Runs the shrink guard before and after every write.
- **FULL (curator) mode, integrator chat only:** audit; fix structure/encoding; dedupe and renumber;
  cross-link; split buried follow-ups out of a closing row; vet claims against current code ("read the file
  before you route the row"); re-route misaddressed and subagent-addressed rows; chase ACK rosters; archive
  sweep when the board is quiet (ask first if chats are filing). Own merge/land sequencing but re-examine
  your own gates each pass. Work the audit worklists: RESOLVED-BUT-UNARCHIVED, masked BLOCKED, held-open-for-
  verify, subagent-addressed.
- **SCOPED mode, any chat:** `scope=<chat>`; reports that chat's inbox and rows it filed; writes ONLY rows
  addressed to or filed by that chat (file / update / note / its own ACK box). It must NOT renumber,
  archive, re-route, close an advisory, or touch another chat's row; it reports those as recommendations.
- **Never** close a row needing human judgement (declined, by-design); record the user's reasoning on the row.
- **Report an assessment, not raw glyphs:** blocking rows, real defects vs optional advice, weak ACK uptake,
  oldest untouched rows, decisions that belong to the user.
- **Environment notes:** harnesses sometimes drop an entire custom agent roster from one chat (7 events
  2026-07-21..10-07); route that chat's board writes through the integrator until it reloads.
  A permission classifier may deny a whole-file script used for a one-row change (see section 7).
- **Viewer clobber hazard (if you install a human viewer/editor):** a stale open row in the viewer can
  overwrite an agent's edit made since the viewer loaded. **Reload first**, then edit.

## 6. Verify (how do I know it's installed and working?)
- [ ] Board file contains the schema header (9 columns), status legend, urgency legend and rules sections.
- [ ] The owner is named; the inbox-check line is in the standing instructions file.
- [ ] (full) `<PARSER> audit` has no BAD line; `list` and `mine <chat>` return in one cheap call.
- [ ] (full) The writer charter names exactly one writable path; its `tools:` list was checked against its prose.
- [ ] (full) The deliberate-shrink test alerts; the archive repo exists with the allowlist `.gitignore`.
- [ ] Checks that need history (ACK uptake, "oldest untouched row", archive losslessness) are N/A at deploy
      (needs history).

**Smoke scenario - lite (eyeball + grep, no parser).** Add a row `R-002 b-expose-f` from A to B, status OPEN,
Notes `-`. Run the inbox grep for B: expect exactly that row. Edit it to ACCEPTED with a note block, then DONE
with "landed in B 0.2.1". Re-run the grep: expect it gone. Eyeball that the row still has nine cells, no bare
pipe, and a second row appended by another chat took the next id.

**Smoke scenario - full (parser + audit).** Same flow through the writer agent. `audit` is clean after each
step. Seed three defects (a missing cell, `BLOCKED` with no named blocker, a row addressed To a subagent
name): `audit` must name each. Run the guard on the board (OK), then the deliberate shrink (ALERT, exit 1),
then restore (OK).

**Smoke scenario - two lanes in a throwaway project (project-local, sole-writer path + verbatim relay).**
Setup: a scratch folder `<P>` with `.kit\`, `tools\` (kit scripts), `state\BOARD.md` (header `| ID | Name | From | To | Status | Notes |`, one seed row),
`.kit\watched.txt` = `BOARD.md|R|`, one `guard.sh snapshot`. Two lanes `laneA`, `laneB` (two chats, or two terminals).
1. laneA asks the sole writer to file `R-002 b-expose-f` (A -> B, OPEN): the writer appends the row via `safe_write.py replace --expect-sha <current>`. Expect exit 0, one `WRITE_LOG.jsonl` line.
2. laneA sends laneB a `SendMessage` nudge naming `R-002`; laneB reads the row from the board (not from the nudge).
3. laneB asks the writer to ACK it: a stale spec (`expect Status=DONE`) -> exit 3, board unchanged; the right spec (`expect OPEN`, set `ACCEPTED`, `append_note`) -> exit 0.
4. A user instruction is relayed laneA -> laneB **verbatim**: the user says "ship it by Friday, no scope creep"; laneA's request/note quotes exactly that string, in quotes, un-paraphrased (`c-verbatim-relay`). Expect laneB's reply to cite it unchanged.
5. `tripwire.py` after steps 1-3: exit 0, no `ALERT.txt` (writes were logged, hash chain intact).
Status: steps 1, 3 (mechanics) and 5 were **run in a sandbox 2026-10-09 and passed** (kit 0.2.1-pilot; stale spec exit 3, tripwire quiet). Steps 2 and 4 involve live chats/agents and are **UNTESTED**.

## 7. Incidents and anti-patterns (the reasons)
- 2026-07-19 - the board lived in git; a row was an uncommitted edit nobody could see, three rows sat on an
  unmerged branch, two chats minted the same id -> board moved OUTSIDE git (live on save); accepted price: no
  history, hence the snapshot and shrink guard.
- 2026-07-21 - an advisory was marked acknowledged on one chat's reply while three never saw it; later
  R-054, filed to "ALL", still missed three lanes -> ACK roster naming every addressee, lanes included.
- 2026-07-21/22 - bare R-numbers were unreadable to humans -> Name column; cite as `R-050 \`kebab-name\``.
- 2026-07-22 - three false "board is corrupt" reports -> the four parsing traps (`c-parser-read`).
- 2026-07-23 - repeated hand edits malformed the board -> sole editor + status/notes split. Same day, a
  95-row migration reasoned row by row cost ~205k tokens and hit the spend limit -> mass transforms are
  scripts.
- 2026-07-24 - dispatching the writer for a lookup cost tens of thousands of tokens -> reads by script.
- 2026-07-31 / 2026-09-22 - rows held open "awaiting verify" created limbo, and ACCEPTED was misread as
  "code landed" -> close on code-landed; ACCEPTED is ownership only; verify is a separate item.
- 2026-08-09 - an archived id was reused as a new live row -> audit scans live and archive ids together.
- 2026-08-18 - a request addressed to a subagent sat unowned -> subagent-addressed rows are misroutes.
- 2026-08-23 - schema v3 (separate From/To, Urgency) and the one-word-per-glyph status set -> parser
  enforces pairing, named blockers, masked-blocked. Same day the freeform user-testing file was retired.
- 2026-08-30 - a subagent whose charter implied it could dispatch the writers could not, and wrote two other
  owners' files directly -> subagents report and stop (`c-charter-template`).
- 2026-09-15 - a peer-session message was used to request work without filing it -> pings are a nudge only.
- 2026-09-26 - the live board was silently reverted by something external (~380 rows, ~5 weeks); recovered from an
  open browser tab -> snapshots + pre-write shrink guard.
- 2026-10-08 - it happened again (3.5 h lost, restored from a snapshot); root cause found 2026-10-09: a leftover
  restore script named `copy.py` in a scratch dir shadowed the stdlib `copy` module, so any failing script run from
  that dir re-ran it (see c-scratch-hygiene, c-snapshot-guard). Rule: never leave a script that writes a live shared file in a scratch
  dir, never name scripts after stdlib modules, guard one-off scripts with `__main__`, delete them after use.
- 2026-09-27 - the archive inside the board file died with it -> separate tracked archive (+ verbatim companion).
- 2026-10-07 - the classifier denied whole-file read-modify-write scripts used for one-row changes while an
  exact-string Edit passed; a peer proposed replaying a denied write -> single-row changes use Edit; a denied
  write is reported verbatim and never retried another way.
- Anti-patterns: renaming a filed row; bare `|` in a cell; whitespace-only notes cell; holding a row for QA;
  OPEN with "waiting on" in it; a row addressed to a subagent; bulk-rewriting the file while others write;
  dispatching the writer to read; treating a coordination repo with no remote as a backup.

## 8. Upgrade path and pairings
- **lite -> full:** add the parser (cheap, first), then the writer agent, then snapshot + guard + archives.
  Cost: one script, one charter, one scheduled task, tracked archive files. Trigger: the first malformed
  board, a lost row, or about six concurrent filers.
- **Pairs with:** `mc-isolation` (decides when a DONE row's code reaches the trunk); `vr-state-protection`
  (protects any other outside-git state with the same snapshot component); `vr-verification` (the test
  punch-list that DONE rows feed).
- **Portable vs project-specific:** the nine columns, status set and rules are portable; chat names, handle
  map, subagent list, paths, PowerShell scripts and colour glyph choices are yours to substitute.

## 9. Topology - where the lanes live, and how projects couple
Two shapes. Pick (i) unless you really have separate projects; (ii) is optional and system-wide-adjacent (`INSTALL-SCOPES.md`, row "coordination hub").

### (i) Lanes within ONE project (the default)
One **project root `<P>`** holds everything: `.claude\agents\` (the writer and other agents), `coordination\` or `state\` (the board and its
guards), the repo (trunk) and one **worktree per lane** (`<P>\wt\<lane>`, `mc-isolation`). A **lane** is a chat that owns a
worktree/branch and a role (e.g. `devops` = integrator, `example-project` = a feature lane). Lanes coordinate through exactly three channels:
the **shared board** (durable asks; sole-writer rules), **git integrate** (code reaches the trunk only through the integrator), and **`SendMessage`
nudges** (best-effort pings, never a substitute for filing the row). This is how the Example A `trauma` and `standards` chats work.
- **Lesson - lane chats in worktrees must still resolve the project's `.claude\agents`.** A chat opened inside a worktree may not see the
  project's agents (project-level agents are found from the project the session is rooted in; a worktree is a separate checkout, and a roster can
  silently drop - 7 events 2026-07-21..10-07 in Example A). Recipe: open every lane chat with **`<P>` as its working directory, or as an additional
  working directory** (so `<P>\.claude\agents` is an ancestor/added root), and work in the worktree by path. Do not rely on a copy of the agents
  inside the worktree: it is a stale snapshot of the trunk's version (agents read the trunk, not your branch).
- **Smoke test (run once per lane, record the result - the discovery rule itself is UNVERIFIED in this kit):** in the new lane chat, ask it to list
  its available agents, then dispatch the writer for a read-only no-op (e.g. `audit`); expect the roster to match `<P>\.claude\agents` and the
  call to succeed. A missing roster = reopen the chat with `<P>` as an added directory; until fixed, route that lane's board writes through the integrator.
- All tools run with `KIT_PROJECT_ROOT=<P>` (project `settings.local.json` env), so a lane in a worktree writes the same `<P>\state` board, not a copy.

### (ii) Coupled-but-separate projects (optional)
Two or more projects that must hand work to each other (e.g. a game mod and its tooling). Each project stays a full (i): own root, own `.kit\`, own
agents, own local board. Coupling adds one thing, the **coordination hub**: a shared directory declared in each project's **`.kit\hub.md`**
(`hub: <path>`, `project: <slug>`, `owner: <who writes the hub>`) that holds a **cross-project board** (same schema, `To` is `<slug>/<lane>`).
- Each project keeps its **own local board**; cross-project asks are filed on the hub board and mirrored by a row on the local board
  (`R-123 waits on hub H-004`). The hub has ONE sole writer (a named owner), the same rules as any board; run its tools with `--project-root <hub>`.
- The hub is **system-wide-adjacent**: it is a folder outside every project. The install asks first, records the path, and nothing else moves.
- **Agents and charters must be installed in EACH project.** Project-level agents are not visible across projects; there is no shared roster.
- **What does NOT work across projects (be honest with the user):** shared agents (each project installs its own copy, which can drift - diff
  them on upgrade); shared worktrees or one trunk (separate repos; cross-project code moves by delivering an artifact, `c-live-env-rule`); a
  guaranteed `SendMessage` channel (a nudge reaches a peer only if that session is open); a shared snapshot/tripwire (each project
  guards its own state; the hub guards itself); automatic discovery (a project does not know the hub exists unless `.kit\hub.md` says so).

## Changelog
- 0.3.0 - Topology section (lanes in one project; optional hub for coupled projects, honest limits); two-lane smoke scenario; board/tools are project-local (see `INSTALL-SCOPES.md`).
- 0.2.2 - sole-writer pairs with safe-write (`vr-state-protection`); incident cross-references.
- 0.2.1 - template owner/path lines, keep rules comment, confirm-first scheduled task, no-agent-runtime fallback, worktree path recipe, history-dependent verifies marked N/A.
- 0.2.0 - acceptance fixes: split components_lite/full, board template, exact glyphs + ASCII fallback, lite
  filing channel (append by anyone), inbox grep, two smoke scenarios, subagent report-not-dispatch, verbatim
  archive companion, extra real rules.
- 0.1.0 - initial pilot, distilled from the Example A request board as of 2026-10-08.
