# BUILT-PROJECT-CONTRACT (draft 2, kit 0.3 design)

What a project built by the kit MUST contain so any chat attached to it can self-orient with the plugin deleted.
The plugin (builder: scaffold / upgrade / audit) is not part of this contract; nothing below depends on it at run time.
`<U>` = umbrella folder. Keywords MUST / SHOULD / MAY as usual.

## 0. Principles
1. **Self-contained.** Delete the plugin, the kit folder and the plugin data dir: the project keeps working, and a fresh chat can still orient, write safely, and be audited by hand.
2. **Any attach mode works.** Launched in `<U>`, `<U>\repo`, a worktree, or attached from elsewhere. Orientation comes from files, never from env vars or hooks.
3. **Role is not isolation.** A chat's ROLE (what it owns) and its MODE (where it works) are separate columns of the lane table.
4. **Legibility is the chat-level enforcement; tools are the state-level enforcement.** Hooks are optional comfort, never load-bearing.

## 1. Folder layout

```
<U>\                         umbrella; NOT a git repo itself (a chat is launched here)
|- CLAUDE.md                 THE orientation entry file (section 2)             untracked (see 1.1)
|- .claude\
|   |- agents\               dispatchable SUBAGENT definitions only (section 3b)
|   |- settings.local.json   OPTIONAL comfort (SessionStart prints ALERT). Never load-bearing.
|   `- roles\                chat ROLE charters, one file per lane (section 3a); NOT an agents dir
|- repo\                     the main checkout, trunk branch; the ONLY git repo of the work    TRACKED
|   |- README.md             line 1: "Orientation: ..\CLAUDE.md" (the pointer for attached-folder chats)
|   |- COORDINATION.md       rules block (isolation, board, state protection, verification)    tracked
|   |- PROCESS_DIARY.md  TESTED.md  CHANGELOG.md  VERSION  CONTRIBUTING.md                    tracked
|   |- .gitignore  .gitattributes   `* -text`; the same .gitattributes is in state\ and tools\ (1.1)   tracked
|   |- STANDARDS.md          only if a standards owner exists (section 2.7)                    tracked
|   `- <lane subtrees>\      one per lane (+ .gitkeep)                                          tracked
|- wt-<lane>\                sibling worktree, ONLY for `worktree`-mode lanes                  untracked (git worktree)
|- state\                    OUTSIDE git, with its own tiny archive repo (state\.git)          untracked, own git
|   |- BOARD.md  BOARD_ARCHIVE.md  WRITE_LOG.jsonl  ALERT.txt  SCRATCH_HAZARDS.txt
|   |- .snapshots\  evidence\   PIPELINE.state.md  (section 6)
|   |   `- evidence\attach-test-<date>.md   attach-test record, from templates\state\attach-test.md (section 8)
|   |- inbox\               drop-box for read-only chats (section 5.1); inbox\processed\ = ingested drops
|   `- live_paths.regex  watched.txt
`- tools\                    shipped, stdlib-only Python, version-stamped (section 4); its OWN small git repo (tools\.git)   not in repo\; hashes listed in PIPELINE.state.md
```

### 1.1 Tracked / untracked / ignored
| Path | In which git | Why |
|---|---|---|
| `repo\**` | `repo` (trunk + lane branches) | the work and shared docs |
| `wt-*\` | not in any repo's tree (git worktrees of `repo`) | sibling of `repo`, never inside it, so no ignore rule is needed in the work repo (resolves finding 18) |
| `state\**` | `state\.git` only, allowlist `.gitignore` for archive files | must not revert with a branch checkout; a board in git is clobbered by worktree switches (Example A moved its board out 2026-07-19) |
| `tools\` | `tools\.git` only (init creates it: allowlist `.gitignore` = `*.py`, `MANIFEST.json`, `.gitignore`; local identity only, never global) | tool changes are committed THERE (by devops/root lane), giving history without living in any lane branch. The sha256 list in `PIPELINE.state.md` stays and is the integrity check; a committed-but-unlisted change shows in `/audit` as drift |
| `CLAUDE.md`, `.claude\` | none | project infrastructure, identical for every lane; kept out of work branches so a WIP sweep (`git add -A`) cannot capture or fork them (finding 3). Integrity for `CLAUDE.md`/`.claude\` = sha256 list in `PIPELINE.state.md`. |
| `repo\.gitignore` | tracked | MUST list only per-checkout junk (`__pycache__/`, `*.pyc`, `dist/`); it never needs `state\` or `wt\` |
| `.gitattributes` (in `repo\`, `state\` AND `tools\`) | tracked in each | MUST contain `* -text` (no line-ending conversion), AND each of the three repos MUST have `core.autocrlf=false` set LOCALLY (`git config --local`). A machine with a global `core.autocrlf=true` otherwise yields CRLF worktrees and CRLF `tools\` checkouts, which `project.py doctor` reports as DRIFT. The allowlist `.gitignore` of `state\` and `tools\` includes `!.gitattributes`. The audit checks both (MUST) |

### 1.2 Degenerate case: single repo, no worktree lanes (legal)
A project MAY have no `worktree` lanes at all (one editor, or several root/read-only lanes). The umbrella layout is unchanged (`repo\` is still the only repo; there are simply no `wt-*` folders and no `integrate.py`). All writing lanes are `root`; the lane table says "Worktree: none" for every row and the orientation file states "no worktree lanes". `project.py doctor` MUST accept this shape; mc-isolation is then recorded as `lite` or `n/a`. A worktree lane can be added later (`/add-module` or by hand) without restructuring.

### 1.3 Creating `<U>` and its parents
When the brief (or the user) names `<U>`, init MAY create `<U>` itself, and any missing parent folders of `<U>`, with `mkdir`. `<U>` itself is inside the umbrella and needs no preauth row. Creating missing PARENTS is the one write outside `<U>`: it is recorded as the `create-parent-folder` preauth row only if a parent was actually created (and then listed in Handoffs and the summary); if every parent already existed, omit the row and note `umbrella parent existed` (SCOPE_ROWS, 2.4). Init creates only the folders `<U>`'s path requires, nothing else outside `<U>`, and never writes into an existing non-empty `<U>` that lacks `state\PIPELINE.state.md` without asking first. When `<U>` was only proposed (not named by the brief or the user), init asks before creating it.

## 2. The orientation entry file: `<U>\CLAUDE.md`
One file, **<= 120 lines**, named `CLAUDE.md` because Claude Code loads an ancestor `CLAUDE.md` automatically for chats launched in `<U>`, `repo\` or any `wt-*\` (all are descendants of `<U>`). Attached-folder chats do not get auto-load, so `repo\README.md` line 1 and `state\ALERT.txt`/`tools\` headers point at it. It MUST link rather than restate; each section <= ~15 lines. The file's `## ` headings are numbered exactly `## 1.` to `## 10.` (contiguous, equal to the list numbers below; the `# ` title line is not numbered). Required sections in this order:

1. **Header**: project name, one-line purpose, kit version stamp, trunk branch name (detected, not assumed; resolves finding 5). The stamp line is exactly ``Built by workflow-kit X.Y.Z, <date>; self-contained (works with the builder removed). Contract version: the `contract:` line of `state\PIPELINE.state.md` (`project.py version` prints it).`` The project never names a document it does not contain: no file of a built project mentions `BUILT-PROJECT-CONTRACT`, `INSTALL-SCOPES`, `START-HERE`, `PILOT-FINDINGS` or `CATALOG.md` (the kit's own documents; `render_check.py` and `build_check.py` fail on it).
2. **Structure**: the tree of section 1 reduced to one line per folder, plus "where do I run tools from" (2.9).
3. **Lane table** (roles and modes; format below). Includes "who am I?" by the lane identity rule (2.5): the lane the user names, else the `worktree` lane whose `wt-<lane>\` the chat was launched in, else `visitor` (read-only), which asks. A root lane is never inferred from a location. The `visitor` row always exists in the table (2.1).
4. **Subagents**: table name | what it does | writes which ONE file | charter path (`.claude\agents\<name>.md`) | dispatch for writes only or also reads. States that subagents have no inbox and never run git.
5. **Vocabulary**: request/board (columns, statuses, ids always cited as `R-050 name`), testing (VERIFIED/DOCUMENTED/CLAIMED; "the user marks, everyone else structures"), release (a release = relabel of last user-verified dev build; ledger `TESTED.md`), diary entries. One line each + link into `COORDINATION.md`.
6. **Standards**: what `STANDARDS.md` is, the single owner lane, rule "never hand-edit; file a board request to the owner". If no standards doc: say "none".
7. **When to run** the optional agents: backport-scout (after a feature/fix in one lane, sweep siblings), oracle-style bug library (record a bug the moment seen; consult before risky edits), cookbook/chef (before building something new), with "installed: yes/no" for each. Absent ones are listed as "not installed" so the chat does not hunt.
8. **Scheduling**: whether a scheduled task exists (name, what it does, how to see it: `schtasks /Query /TN <slug>-BoardWatch`), else "none; detection runs only at session start / by hand" (finding 7). Guidance on when a human or `/loop` should run snapshot/tripwire.
9. **Safe-attach rules** (verbatim block, section 2.9).
10. **First five minutes**: ordered checklist: read ALERT, find your lane, run inbox check, read the lane charter, read the last 5 diary entries.

The orientation file MUST surface the pending drop-box count: it gives the command ("Pending inbox drops: `python -P tools\project.py where`"), and `project.py where` prints `inbox: N pending` (files in `state\inbox\` excluding `processed\`) next to the ALERT status. A static file cannot hold a live count; the optional SessionStart comfort hook may print it. Section 10 of `CLAUDE.md` says it plainly: any lane, read-only lanes (`visitor`, ...) included, finds the pending count with `project.py where`; `inbox.py list` stays the sole writer's detailed listing. Inbox timestamps are UTC (section 5.1); build, diary and board dates are local dates, and the orientation file says so.

### 2.1 Lane table format (in `CLAUDE.md`, the single copy; `PIPELINE.state.md` records the answers; exact rendering in 2.2)
| Lane | Role (one line) | Mode | Writes | Worktree | Charter |
|---|---|---|---|---|---|
| `<lane>` | builder of `<subtree>` | `worktree` | `wt-<lane>\<subtree>\**` only | `<U>\wt-<lane>` branch `<lane>` | `.claude\roles\<lane>.md` |
| `devops` | integrator/publisher | `root` | `repo\` git ops; shared root docs it owns | none (main checkout) | `.claude\roles\devops.md` |
| `standards` | owner of STANDARDS.md | `root` | that one doc, committed same turn | none | roles\standards.md |
| `visitor` | default for any unnamed or merely attached chat | `read-only` | nothing in repo; may file requests via the drop-box (or the board writer's scoped mode), may write own dated files under `state\evidence\` | none | roles\visitor.md |
| `debugger`, `translator`, ... (optional, user-named) | triage / advisory | `read-only` | same as `visitor` | none | roles\<name>.md |

**The `visitor` row is MANDATORY**: every project's lane table (and `lanes:` header, and `.claude\roles\`) holds a read-only lane named exactly `visitor`, whether or not the user asked for read-only lanes. It is what CLAUDE.md section 3 tells an unnamed chat to be, so it must exist. Its charter is installed from `templates\roles\visitor.md`; any additional user-named read-only lane (`debugger`, ...) gets its own charter derived from the same read-only base template (lane name substituted). A project therefore has at least one read-only lane.

Mode semantics (MUST be quoted in the table legend):
- `worktree`: own branch in `<U>\wt-<lane>`; edits only own subtree by absolute path; never touches `repo\` working files.
- `root`: edits in `repo\` (trunk checkout). Allowed only for the lanes marked so; uncommitted TRACKED changes there block the integrate sweep, so a root lane commits each edit the same turn.
- `read-only`: reads anything, writes nothing in the work tree; files requests ONLY through the drop-box (`tools\inbox.py drop`, section 5.1), or through board-writer's scoped mode if the chat can dispatch it; may write its own dated file under `state\evidence\`. **Subagents are always read-only except their one declared file.**
Worktrees are created ONLY for `worktree` rows; the builder will not create one for any other mode. WHO creates a worktree: the `devops` (root integrator) lane, on a request filed via the board (or drop-box), with `git -C <U>\repo worktree add <U>\wt-<lane> <lane>` (`-b <lane>` form if the branch does not exist yet). Builders never create their own; this is stated in `CLAUDE.md` (section 3), `COORDINATION.md` and the devops and builder charters. At build time init creates them only when the initial commit is authorized (init step 7).

### 2.2 Generated blocks: exact rendering
The builder fills five blocks in `CLAUDE.md` (LANE_TABLE also in `COORDINATION.md`). Each is plain markdown, no leading/trailing blank lines, ASCII hyphens. `plugin\tests\render_check.py` implements these recipes as the reference; init's placeholder table points here.

**LANE_TABLE** (the 2.1 table, one row per lane, in this order: root integrator, standards owner if any, other root lanes, `worktree` lanes, user-named `read-only` lanes, then `visitor` LAST; `visitor` is always present, 2.1). Header exactly `| Lane | Role | Mode | Writes | Worktree | Charter |` then `|---|---|---|---|---|---|`. Cells: Lane = backticked name; Mode = backticked `worktree|root|read-only`; Charter = `.claude\roles\<lane>.md`. Examples by mode:
```
| `devops` | integrator/publisher | `root` | `repo\` git ops; shared root docs it owns | none | `.claude\roles\devops.md` |
| `standards` | owner of STANDARDS.md | `root` | `repo\STANDARDS.md` only, committed same turn | none | `.claude\roles\standards.md` |
| `api` | builder of `api\` | `worktree` | `wt-api\api\**` only | `D:\Work\acme\wt-api` (branch `api`) | `.claude\roles\api.md` |
| `docs` | builder of `docs\` | `root` | `repo\docs\**` only, committed same turn | none | `.claude\roles\docs.md` |
| `debugger` | triage / advisory | `read-only` | nothing in repo; own files under `state\evidence\` | none | `.claude\roles\debugger.md` |
| `visitor` | default for unnamed or attached chats | `read-only` | nothing in repo; own files under `state\evidence\` | none | `.claude\roles\visitor.md` |
```
`WORKTREE` (the Worktree cell, also the `{{WORKTREE}}` placeholder in the builder charter) has ONE format everywhere: an ABSOLUTE path plus branch, exactly `` `D:\Work\acme\wt-api` (branch `api`) `` (backticks around the path and around the branch name; no literal `<U>` form); `none` for non-worktree lanes. Because the value itself contains backticks, no template may wrap `{{WORKTREE}}` in a code span (`render_check.py` fails any role-charter line with unbalanced backticks). `{{WRITES}}` in charters is the bare glob without backticks (`wt-api\api\**`, root builder lane `repo\docs\**`); only the lane table adds the code span and " only". A project with no `worktree` lane has "none" in every Worktree cell and WORKTREE_NOTE says so (1.2).

**SUBAGENT_TABLE**: lists only agents whose file exists in `.claude\agents\` at build time. Header `| Agent | What it does | Writes ONE file | Charter | Dispatch |`. This kit version ships one charter template, `board-writer`, installed when mc-coordination is `full`:
```
| `board-writer` | sole writer of the request board: files rows, flips status, notes, ingests inbox drops | `state\BOARD.md` (+ archive on a sweep) | `.claude\agents\board-writer.md` | writes only; to read, run `board.py` directly |
```
Agents the module table names but the kit has no template for (`merge-runner`, `release-warden`, `testtube`) are never listed unless the user supplies the charter file. No agents installed: the block is the single line `None installed; chats do this work themselves (the board is then written by the SOLE_WRITER lane via board_add.py).` The surrounding text states subagents have no inbox, never run git, and dispatch is for writes only.

**STANDARDS_SECTION**: a root `standards` lane exists ONLY when the user asked for a standards owner; it is then the single editor of `repo\STANDARDS.md` (init writes a stub). With the lane (2 lines):
```
`repo\STANDARDS.md` = the ratified conventions (id, rule, dated reason, lanes bound) every lane follows. Owner: lane `standards`, the only editor.
Never hand-edit it, even a typo: file a board request (or `inbox.py drop --to standards`) to the owner. Charter: `.claude\roles\standards.md`.
```
Without: the single line `none: no STANDARDS.md and no standards owner. Nothing is owned; any root lane or the user may add `repo\STANDARDS.md` by hand and commit it the same turn.` A built project never points at the builder-side `/workflow-kit:add-module` (the project works with the builder removed).

**OPTIONAL_AGENTS**: always three bullets, one per library agent, `installed` = a charter file exists at `.claude\agents\<name>.md`. The kit ships no template for these; a wanted-but-absent one is recorded as `no` and listed under Handoffs. Format: `- <name>: installed yes|no. When: <when>. <tail>`. The tail of EVERY not-installed bullet is the parenthesis `(not installed: do not look for it)`; the tail of an installed bullet is `Charter: .claude\agents\<name>.md` instead:
```
- backport-scout: installed no. When: after a feature or fix in one lane, sweep the other lanes for what should propagate. (not installed: do not look for it)
- oracle (bug library): installed no. When: record a bug the moment it is seen; consult before risky edits. (not installed: do not look for it)
- cookbook/chef: installed no. When: before building something new, ask for a known shape. (not installed: do not look for it)
```

**SCHEDULING**: one of three forms, from `scheduler.state`. Whenever the state is not `registered`, section 8 MUST say that nothing is watching until the user registers a task (finding 2). `unregistered-commands-printed` (the task is authorised): `Scheduled task <SLUG>-BoardWatch authorised; the user registers it (the builder never does). Until the user registers it, nothing is watching.` then the lines `Add: schtasks /Create /SC MINUTE /MO 5 /TN "<SLUG>-BoardWatch" /TR "python -P <U>\tools\tripwire.py --quiet"` and `Check: schtasks /Query /TN "<SLUG>-BoardWatch"   Remove: schtasks /Delete /TN "<SLUG>-BoardWatch" /F` (three lines in the real file). `registered` (the user confirmed they ran it): `Scheduled task <SLUG>-BoardWatch registered by the user: every 5 minutes it runs `python -P <U>\tools\tripwire.py --quiet`.` then the Check/Remove line (two lines). Otherwise (`none`: `no` or `lite-alt`, and always when `tripwire.py` is not installed): `none; tripwire runs from tools on demand (python -P <U>\tools\tripwire.py --check). With no session open nothing is watching.`

**ISOLATION TEXT** (finding 1). The isolation wording is chosen by one value, the isolation kind, never by a template language: `declined` (mc-isolation `n/a`), `worktrees` (at least one `worktree` lane), else `single` (mc-isolation lite/full, no worktree lane). The templates hold placeholders (`ISOLATION_HEAD`, `ISOLATION_WORKTREES`, `WORKTREE_RULE`, `DEVOPS_ISOLATION_RULES`, `BUILDER_GIT_RULES`, `INTEGRATE_SECTION`) and the generator substitutes the snippet file `templates\snippets\<placeholder-name>-<kind>.md` (`templates\roles\integrate-*.md` for the integrate section; builder snippets are chosen by the lane's mode). Rules: the `degraded` integrate note appears only for kind `worktrees`, never when mc-isolation is `n/a`; "chats coordinate through the trunk" and the worktree-creation rule appear only for kind `worktrees` (a single-writer project says root lanes commit straight to the trunk); the lane identity rule, the `visitor` lane and the git settings rule appear for every kind. A root builder lane's charter never tells it to merge the trunk into its own branch.

**PROTECTION_SUMMARY** (one sentence in `COORDINATION.md`): `<base><suffix>` where base = `rule blocks only` (vr-state-protection lite) or `rule blocks plus safe_write/tripwire/guard tools` (full), and the suffix follows the `scheduler.state` header value:
| `scheduler.state` | suffix |
|---|---|
| `none` | `; no scheduled task.` |
| `unregistered-commands-printed` | `; scheduled task <SLUG>-BoardWatch authorised but not registered (commands printed; the user registers it, until then nothing is watching).` |
| `registered` | `; scheduled task <SLUG>-BoardWatch registered by the user.` |
The text `no scheduled task` MUST NOT appear for the two other states (it would contradict the authorised-but-unregistered state).

### 2.3 Inline placeholder values
All other `{{PLACEHOLDER}}` names, their sources and formats are defined by the generator (`plugin\generator\kitgen.py`, one substitution map per template set); a template placeholder the generator does not fill is a bug, and `render_check.py` fails on any `{{` left after rendering. Values the builder has no user channel to ask for follow the derivation rules of 2.4: nothing is left to the builder's invention.

### 2.4 Derivation rules (no user channel): the one deterministic table
The builder's required inputs are only: `root` (`<U>`), `trunk` (detected), `date`, the four module `levels` (`mc-isolation`, `mc-coordination`, `vr-verification`, `vr-state-protection`; value `lite|full|n/a`), the lane list (name + mode per lane) and `integrate_installed`. Everything else is taken from the user or brief when given, else derived by the rules below, exactly. Every value derived this way is listed in ONE Handoffs bullet starting `- Please confirm (<basis>): ` (items joined by `; `, in rule order, omitted entirely when nothing was derived). **R-handoff, the exact `<basis>` rule:** `<basis>` = `derived from your answers` when an interview took place, i.e. `profile_basis` is `asked` OR at least one value the answers file GIVES under `answers` carries the source `asked` (defaults the generator fills in do not count); otherwise `derived without a user channel` (`profile_basis` `brief` or `inferred`, and no given answer sourced `asked`: a brief, or nothing asked). The rest of the bullet is identical for both bases; `render_check.py` implements the rule. `plugin\tests\render_check.py` implements this table as the reference and fails when a sample renders differently.
| # | Value | Rule when not given | Please-confirm item |
|---|---|---|---|
| R1 | `PROJECT_NAME` | the LAST folder name of `<U>` only (never a parent), `-` and `_` replaced by a space, each word capitalised (first letter upper, rest lower): `D:\Work\acme-widgets` -> `Acme Widgets`; `D:\Work\clients\acme_portal` -> `Acme Portal` (the parent `clients` is not used) | `project name "<value>" (from the umbrella folder name)` |
| R2 | `SLUG` | the first word of `PROJECT_NAME`, lowercased, non-alphanumerics removed, cut to 12 characters; empty result -> `project` | ``slug `<value>` (first word of the name, max 12)`` |
| R3 | `PURPOSE` | `Workflow-kit pipeline for <PROJECT_NAME>.` | `purpose "<value>"` |
| R4 | `PROFILE` | ALWAYS computed from the four levels (a given name must equal it; the answers do not enter the match). A preset matches when every module's level is in its set: `solo` = isolation `n/a`, coordination `n/a`, verification `lite`, state-protection `n/a` or `lite`; `small-team` = `lite`, `n/a` or `lite`, `lite`, `n/a` or `lite`; `multi-chat-shipping` = `full`, `lite` or `full`, `full`, `lite` or `full` (columns in the module order above; a degraded level counts as its base level). No preset matches -> `custom` | ``profile `custom` (modules/levels differ from every preset; closest preset: <P>, differs in <modules, ', '>)``, where `<P>` = the preset with the fewest differing modules, ties broken in the order solo, small-team, multi-chat-shipping |
| R5 | `PROFILE_BASIS`, `scheduler` | basis `inferred` (the builder had no channel and the brief named no profile). Scheduler, by what the brief says: **nothing about a scheduled task** -> `{kind: none, name: -, authorized: lite-alt, state: none}` ("scheduler none": no task, SCHEDULING uses the `none` form). **The brief asks for a scheduled task and says its commands are to be printed or handed over** (any wording to that effect) -> it implies the `scheduler-commands-printed` preauth row (R11) and `{kind: windows-task, name: <SLUG>-BoardWatch, authorized: yes, state: unregistered-commands-printed}`, even when the brief does not list it under pre-authorizations. A brief that also says the user already registered it gives `state: registered` (the builder never sets it on its own; the row stays, because the commands were printed first). A task asked for while `vr-state-protection` is not `full` cannot be set up (`tripwire.py` is not installed): scheduler stays as for nothing, no row is recorded, and R16 adds a Handoffs bullet | none |
| R6 | lane `kind` | the lane named `devops` = integrator; `standards` = standards owner; `visitor` = the mandatory read-only lane; any other `read-only` lane = `readonly`; any other lane = `builder` | none |
| R7 | `SUBTREE` (builder lanes, `worktree` or `root`) | `<lane name>\` (the brief may name another; a missing trailing backslash is added) | ``lane <name> subtree `<value>` `` |
| R8 | `LANE_ROLE` / lane-table Role | `devops` = `integrator/publisher`; `standards` = `owner of STANDARDS.md`; builder = ``builder of `<SUBTREE>` ``; `visitor` = `default for unnamed or attached chats`; any other read-only lane = `triage / advisory` | ``lane <name> role "triage / advisory"`` (only for a user-named read-only lane without a role) |
| R9 | `BUILD_REASON` | ``Pipeline for <PROJECT_NAME>: <clauses joined by ", ">; stakes <stakes>.`` The sentence is conditional on the final `answers` (after R10), clauses in this order: `parallel_chats` yes -> `several chats work in parallel`, no -> `one chat works at a time`; `ships_to_others` yes -> `output ships to others`, no -> `output stays in-house`; `live_environment` yes -> ``a live environment must never be written (<LIVE_ENV>)``; `state_outside_git` yes -> `shared state lives outside git` (the last two clauses are omitted for `none` / `no`); `<stakes>` = the `stakes` value. `one chat works at a time` therefore appears only when `parallel_chats` is `no`, which R10 allows for a derived answer only when mc-isolation is not `full`, no `worktree` lane exists and at most one non-visitor WRITING lane exists. The sentence is built from the final answers (after R10), never from the module levels directly. A brief that states its own reason is used verbatim instead | `build reason` |
| R10 | `ANSWERS` | the answers the user or brief gave (source `asked` / `brief`) are kept as given; every other key is taken from the 6.1 defaults table, source `inferred`, EXCEPT two structural answers. `parallel_chats`: when it is not given, or given only as `inferred`, it is `yes (inferred)` if `mc-isolation` is `full`, OR `mc-isolation` is `lite` and a `worktree` lane exists, OR more than one non-visitor WRITING lane exists (mode `root` or `worktree`; read-only lanes never count), else `no (inferred)` (`mc-coordination` `full` alone does NOT imply parallel chats: a board serves one writer too). `state_outside_git`: when not given, or given only as `inferred`, it is `yes (inferred)` if `mc-coordination` is installed (`lite` or `full`: the board always lives in `state\`, outside git) OR `vr-state-protection` is `full`, else `no (inferred)`. An `asked` / `brief` value is never overridden (changed 2026-10-13, finding 4) | ``inferred answers: <keys whose source is inferred>`` |
| R11 | `PREAUTH` | the rows the brief or user gave, except `create-parent-folder`, which is present (by `user via brief`) if and only if the builder actually created a missing parent folder of `<U>` (input `parents_created`), else absent (1.3); plus `scheduler-commands-printed` (`user via brief`, appended last) when R5 implies it and it was not listed | none |
| R12 | `DECLINED_ROWS` | one row `\| <module> \| <date> \| <consequence> \|` per module whose level is `n/a` plus each module the brief declined (input `declined`), in the order mc-isolation, mc-coordination, vr-verification, vr-state-protection, qk-standards. Empty: exactly `\| (none) \| - \| - \|`. Consequence text, exact: mc-isolation `chats can overwrite each other's files; no branch or worktree separation`; mc-coordination `requests between chats are untracked and get lost`; vr-verification `no known-good ledger; nothing to roll back to`; vr-state-protection `shared files outside git have no snapshot, tripwire or compare-and-swap writes; a stale overwrite goes unnoticed`; qk-standards `conventions are not written in one owned document and drift between lanes` | none |
| R13 | `MODULE_ROWS` | one row `\| <module> \| <level as in level_by_module> \| <kit version> \| <date> \| <note> \|` per installed module (not `n/a`) in this FIXED order: `mc-isolation`, `mc-coordination`, `vr-verification`, `vr-state-protection`; then the standards row `qk-standards` last when a standards lane exists. The same order is used by `LEVEL_BY_MODULE`, the degraded Handoffs bullets (R16) and `DECLINED_ROWS` (R12, which appends `qk-standards`). Note = the `Shipped` cell of the 7.1 row for the module and level, backticks removed; a degraded level: ``degraded: <missing> not shipped``; the standards row: ``lane `<name>` owns repo\STANDARDS.md (stub)`` | none |
| R14 | `SCOPE_ROWS` | exactly the eight rows of the table below, in that order, columns `\| Row \| Answer \| Who \| Date \|` | none |
| R15 | `MECHANICAL_RESULTS` | the fixed bullet list of 2.6 (first bullet ``- project.py doctor: exit 0, <N> tool hashes match.`` with `<N>` = the number of `.py` lines in `TOOLS_LINES`, never a literal; every later bullet is also fixed text, 2.6) | none |
| R16 | `HANDOFFS` | in this order: one bullet per degraded module in R13 module order, each the exact template of 7.1; when no `initial-commit` row exists, the no-commit bullet `- Initial commit not made (not authorized). The integrator runs: git -C <U>\repo add <repo files>; git -C <U>\repo commit -m "Initial commit (workflow-kit scaffold)"; the same add and commit in <U>\state (.gitignore .gitattributes BOARD_ARCHIVE.md) and <U>\tools (the .py files, MANIFEST.json, .gitignore, .gitattributes)` + (when worktree lanes exist) `; then per worktree lane; git -C <U>\repo worktree add <U>\wt-<lane> -b <lane>` per lane + `.` (`<repo files>` = README.md COORDINATION.md PROCESS_DIARY.md TESTED.md CONTRIBUTING.md CHANGELOG.md VERSION .gitignore .gitattributes, then STANDARDS.md when a standards lane exists, then `<subtree>.gitkeep` per builder lane); then, when R5 found a task asked for but `vr-state-protection` is not `full`, the bullet ``- Scheduled task requested but not set up: vr-state-protection is <level>, so tripwire.py is not installed; no task and no commands printed. Raise the module to full with /workflow-kit:add-module, then ask again.``; then, when `live_environment` is `yes`, the bullet ``- state\live_paths.regex holds no patterns for the live environment (<LIVE_ENV>): add one regex per live path.``; then the please-confirm bullet; if none: `- none` | none |

**R14 SCOPE_ROWS** (`<SLUG>`, `<U>` substituted; `Who` = the `by` of the preauth row that decided it, else `builder (default)`; an answer of `no` is always `Who` = `builder (default)`):
| # | Row | Answer when granted | Answer when not granted |
|---|---|---|---|
| 1 | `scheduled task <SLUG>-BoardWatch` | `yes (commands printed in CLAUDE.md section 8 and the build summary; NOT registered)` when `scheduler.state` is `unregistered-commands-printed` (Who = row `scheduler-commands-printed`); `yes (registered by the user; commands in CLAUDE.md section 8)` when it is `registered` | `lite-alt (no task; tripwire runs on demand)` when `lite-alt`; `no` when `no` |
| 2 | `SessionStart comfort hook` | `yes (.claude\settings.local.json written)` (row `session-start-hook`) | `no` |
| 3 | `~\.claude, plugin enablement, cross-project hub` | `not done (the builder never writes these)`, Who `builder (rule)` | (same) |
| 4 | `local git identity in repo\, state\, tools\` | ``yes (`<SLUG>-devops`, --local only)`` when row `git-local-identity` OR `initial-commit` exists (Who = that row's `by`; when only `initial-commit` decided it append ` (implied by initial-commit)`) | `no (no commit made)` |
| 5 | `initial commit + worktrees` | `yes (explicit paths in repo\, state\, tools\; worktrees for the worktree lanes)` (row `initial-commit`) | `no (commands recorded in Handoffs)` |
| 6 | `own git repos state\.git and tools\.git` | `yes (created by init, local settings only)`, Who `builder (contract 1.1)` | (same) |
| 7 | `parent folders of <U>` | `yes (created: <paths joined by ", ">)` when `parents_created` is non-empty (row `create-parent-folder`) | `not needed (umbrella parent existed)` |
| 8 | `plugin independence` | `yes (no project file mentions the plugin or the kit path)`, Who `builder (rule)` | (same) |

### 2.5 Lane identity (where a chat was launched)
A chat decides its lane in this order; the first match wins:
1. **The user named a lane** -> that lane (the user overrides any location).
2. **Launched inside `<U>\wt-<lane>\`** (the cwd is that folder or below) and `<lane>` is a `worktree` lane of the lane table -> lane `<lane>`, with no further hint.
3. **Launched in `<U>\repo\`, in `<U>`, or attached from elsewhere**, with no instruction -> `visitor` (read-only; it asks which lane before writing).
A **root lane** (`devops`, `standards`, a root builder) is assumed ONLY when the user names it; a location never implies one. A `wt-<folder>` that is not a lane's worktree implies `visitor`. This rule is stated in `CLAUDE.md` section 3 and 9, in `COORDINATION.md`, and in every builder and read-only charter (`templates\roles\builder.md`, `visitor.md`). `project.py where` prints the lane table and `lane by cwd`; `project.py where --lane-of PATH [--json]` prints the lane PATH implies (rule 2/3 only) so a chat can check itself. The printed reason is one of four, never mixed up: inside a lane worktree = `inside wt-<lane>\ (worktree of lane <lane>)`; PATH is `<U>` itself (also `.` or a trailing slash) or anything under it that is not a `wt-` folder (`repo\`, ...) = `launched in the umbrella or repo: no lane named, read-only visitor until the user names a lane`; a `wt-<folder>` that is not a lane's worktree = `wt-<folder>\ is not the worktree of a lane in the lane table: read-only visitor until the user names a lane`; a path outside `<U>` = `path is outside the project root: attached from elsewhere, read-only until the user names a lane`. The attach test (section 8) checks it: mode B must answer with its `wt-<lane>`, modes A, C and D with `visitor`.

### 2.6 Fixed wordings (the texts the builder must not invent)
Written by init exactly as below and checked by `render_check.py` (and, where noted, `build_check.py`). Each comment line starts with `#`; every file is LF, ends with one newline.

**`state\live_paths.regex`** (read by `scratch_audit.py` and `run_once.py` through `projectroot.load_regex`: one Python `re` per non-comment line, `#` comments, no escaping of `|`; a file with no pattern line makes the tools fall back to `[\/]state[\/]`). The builder cannot invent patterns for a live environment it only has a description of, so it writes comments only. Live environment `none`:
```
# live_paths.regex - one Python regular expression per line; do not escape |. Comment lines start with #.
# A script that writes a path matching any line must carry an `if __name__ == "__main__":` guard (read by scratch_audit.py and run_once.py).
# With no pattern line the default [\/]state[\/] applies.
# Live environment: none
```
Live environment `yes` (adds the last line; R16 adds the matching Handoffs bullet):
```
# live_paths.regex - one Python regular expression per line; do not escape |. Comment lines start with #.
# A script that writes a path matching any line must carry an `if __name__ == "__main__":` guard (read by scratch_audit.py and run_once.py).
# With no pattern line the default [\/]state[\/] applies.
# Live environment: <LIVE_ENV>
# Add one regex per live shared path below this line.
```
Without `scratch_audit.py` installed (vr-state-protection not full) the second comment line ends `(no scratch tool is installed to read this file: the rule is kept by hand).` instead of `(read by scratch_audit.py and run_once.py).`

**`state\watched.txt`** (read by `tripwire.py` and `guard.py` through `projectroot.read_watched`: one `NAME|PREFIX|ARCHIVE` per non-comment line, NAME relative to `state\`, PREFIX and ARCHIVE may be empty; note the CLI form `tripwire.py --file NAME:PREFIX:ARCHIVE` uses colons, the file uses pipes). Board installed (`mc-coordination` lite or full):
```
# watched.txt - files watched by tripwire.py and guard.py; one per line: NAME|PREFIX|ARCHIVE.
# NAME is relative to state\; PREFIX is the row-id prefix (empty if none); ARCHIVE is its archive file (empty if none). Comment lines start with #.
BOARD.md|R|BOARD_ARCHIVE.md
```
No board (`mc-coordination` `n/a`): the same two comment lines, then
`# No board installed: nothing is watched. Add NAME|PREFIX|ARCHIVE lines when a watched file exists.`
Without `tripwire.py` installed (vr-state-protection not full) the first comment line reads `# watched.txt - files a state watcher would watch (none is installed, so nothing reads this file yet); one per line: NAME|PREFIX|ARCHIVE.`
`render_check.py` loads both files with the shipped `projectroot.py` parser and fails if the pattern does not compile or `watched.txt` does not parse to exactly the expected tuples.

**`MECHANICAL_RESULTS`** (R15): the bullets below, in this order, one per check, written after the check ran and passed (a failing check is not written as a bullet: stop and report). `<N>` = the number of `.py` lines in `TOOLS_LINES`; `<L>` = the number of lanes; `<integrator>` = the integrator lane name. A check whose tool is not installed reads `- <tool>.py: not installed, skipped.` in the same position. The outside-root bullet reads `... same root; an outside-root path refused, exit 2.` only when `safe_write.py` is installed (it is the tool that refuses); otherwise `... same root; no write tool is installed, so no outside-root refusal to test.`
```
- project.py doctor: exit 0, <N> tool hashes match.
- project.py where: exit 0; <L> lanes printed; `--lane-of <U>` and `--lane-of <U>\repo`: visitor.
- project.py where --lane-of <U>\wt-<lane>: <lane>.                      (one bullet per worktree lane whose worktree exists)
- project.py where --lane-of <U>\wt-<lane>: not run (worktree not created: no initial commit).   (instead, when it does not)
- project.py where --lane-of <U>\wt-<lane>: not applicable (no worktree lanes).    (the single bullet, with the literal text `wt-<lane>`, when the project has no worktree lane)
- board.py audit: exit 0.
- board.py mine <integrator>: exit 0 with no env var set.
- tripwire.py --check: exit 0, no ALERT.
- safe_write.py replace with a wrong --expect-sha: refused, exit 3.
- project.py run from a subfolder and with a path argument from another cwd: same root; an outside-root path refused, exit 2.
- inbox.py drop, list, plan: ok; the test drop moved to processed\ with inbox.py done.
```
The attach-test file is a build-time record: a fresh build records exactly the installed count (`render_check` and the generator tests stay strict), but `build_check` accepts any positive `<N>` not greater than the current number of tool lines in `PIPELINE.state.md`, so tools added after the build never invalidate the evidence (tools are only ever added; a removal is caught by `doctor` itself).

**Builder document-only reading** (optional section of the attach-test file; `templates\state\attach-test.md` carries it). The builder's own check that `CLAUDE.md` alone answers questions 1-11 (init step 7); not a chat result, never changes a `PENDING` cell. The section sits between the two marker lines `<!-- optional: builder document-only reading (begin) -->` and `<!-- optional: builder document-only reading (end) -->`, under the heading `## Builder document-only reading (optional)`, holds the lines `Reader: builder, document-only (no chat started). Source: ``CLAUDE.md`` alone. Date: <date>.` and `Cell format: ``yes (section N)``, or ``no: <what is missing from CLAUDE.md>``, or ``NOT RUN``.`, then a table `| Q | Answerable from CLAUDE.md alone | Where |` with the 11 rows `| Q1 | NOT RUN | - |` ... `| Q11 | ... |` (row ids `Q1`..`Q11`, so they never collide with the numeric rows `| 1 |`..`| 11 |` of the chat-half table). A cell may name several sections: `yes (section 2, 3)`. The builder replaces `NOT RUN` with its findings by `build_project.py --out <U> --fill-reading READING.json` (2.8; never by editing inside the project), or leaves the section as `NOT RUN`, or a human deletes the whole section including both markers. `build_check.py` accepts either (all 11 `Q` rows, or no section). For a `yes` answer cell 3 repeats `section N[, M]`; for a `no: <gap>` answer cell 3 is `-` unless a section is named.

**`level_by_module` and declined modules** (decided 2026-10-13): the header lists all four core modules in the fixed order; a declined module (level `n/a`, also listed in the declined table) is written `n/a` (`mc-isolation: n/a`), never omitted. `qk-standards` appears only as `lite` when a standards lane exists. A module in the answers' `declined` list must have level `n/a` (a contradiction is a bad answer).

**Fixed module order** (`MODULE_ROWS`, `LEVEL_BY_MODULE`, degraded Handoffs bullets): `mc-isolation`, `mc-coordination`, `vr-verification`, `vr-state-protection`, then `qk-standards` (R13).

**Attach-test file while the checks run** (generator): each mechanical bullet is first written as `- <check>: PENDING (not yet run).`; after the generator ran the checks the bullets are replaced by the fixed texts above (all passed) or, for a failed check, `- FAIL <check>: <detail>` (and the generator exits 1). **Degraded Handoffs bullets**: one exact template per module in 7.1.

### 2.8 The generator (the executable form of 2.2 - 2.6)
`plugin\generator\build_project.py ANSWERS.json --out <U> [--plugin-root DIR] [--git none|init|commit] [--dry-run]` performs all the deterministic work of building a project: validate the answers against 6.1 (exit 2, nothing written), derive R1-R16, render every template, copy `tools\` byte-exact, write the state files, optionally `git init`/commit/worktrees, run the mechanical self-checks for real and write their results into the attach-test file, print the Handoffs. Exit codes: 0 ok, 1 a self-check or git step failed, 2 bad input, 3 `<U>` already holds a project or kit files (use `/audit`). The shared tables (degraded levels, module-to-tools lists, vocabularies, lane kinds, preauth names, presets, scope labels) live ONLY in `plugin\generator\data\kit.json`; `generator\kitgen.py` (render), `tests\render_check.py` (checks over the render) and `tests\build_check.py` (independent post-hoc verifier of a built project) read it. `--git commit` forces the `initial-commit` row (`by: user`). **`--fill-reading READING.json`** (init step 7) works on an already built project: `build_project.py --out <U> --fill-reading READING.json [--dry-run]`, NO `ANSWERS.json` (ANSWERS is required in every other call; passing one together with `--fill-reading` is exit 2). READING.json = `{"Q1": {"answer": "yes", "where": "section 1"}, ... "Q11": {...}}`: exactly the keys `Q1`..`Q11`; `answer` is `yes` or `no: <what is missing>` (single line, no `|`); `where` is `section N` or `section N, M` (required for `yes`; for `no:` optional, or `-`). Refused with exit 2 and nothing written when a key or cell is invalid, `<U>\CLAUDE.md` or the attach-test file is missing, or the marked section is not intact (both markers once, the `Reader:` line, rows Q1..Q11). It rewrites ONLY the rows between the two marker comments, through the shipped `tools\safe_write.py replace` (compare-and-swap on the file's sha256, backup, `WRITE_LOG.jsonl` entry) or, when `safe_write.py` is not installed, an equivalent in-process compare-and-swap (sha re-check, temp file + `os.replace`, read-back); then re-runs the cheap attach-test check (markers, rows Q1..Q11 and their cell formats, chat-half table and mechanical bullets intact). Exit 0 filled and re-checked, 1 the write or the re-check failed, 2 bad input. The skill therefore never needs Edit inside the project. The generator never writes outside `<U>` (missing parents of `<U>` only with the `create-parent-folder` row), never touches global git config, `~\.claude`, env vars or scheduled tasks, and removes only its own probe files (`state\evidence\probe.txt`, the processed test drop).

**The init skill is thin** (`plugin\skills\init\SKILL.md`, 8 steps): it (1) decides whether the project is new (existing -> `/audit`), (2) interviews the user or, with no user channel, passes a minimal answers file and lets the generator derive the rest by 2.4, (3) asks each confirm-first row on its own and records it as a `preauth` row or a `scheduler` answer (the scheduled task is never created by the builder; the generator only prints the commands), (4) writes `ANSWERS.json` (the schema is the generator's validation, documented in the skill and exemplified by `plugin\tests\samples\*.json`), (5) runs the generator, (6) runs `tests\build_check.py` when reachable, (7) fills the one thing the generator cannot, the builder's document-only reading of the 11 questions in the marked optional section of the attach-test file, and (8) prints the generator's Handoffs plus what the user must do. It holds no template, derivation or placeholder table; those live in the generator and this contract. A generator failure is reported, never patched by hand.

**Upgrade report** (`plugin\generator\render_diff.py PROJECT [--lines N | --full] [--keep]`, stdlib): rebuilds the answers from `state\PIPELINE.state.md`, re-renders with the CURRENT generator into a temporary folder (never into the project) and prints per file `identical` / `differs` (trimmed unified diff) / `only-in-new` / `only-in-project` / `skipped` (project-owned data: diary, ledger, changelog, VERSION, STANDARDS, board files, write log, PIPELINE itself, evidence), plus whether the project file still matches the sha recorded in `PIPELINE.state.md` (`unedited locally`) or is `LOCALLY EDITED`. Exit 0 always for the report, 2 when the state cannot be read or rebuilt. Used by `/workflow-kit:upgrade`.

### 2.9 Safe-attach block (verbatim in `CLAUDE.md`)
- Run tools by explicit path from `<U>`: `python -P <U>\tools\<tool>.py ...` (absolute path, or relative to the project when your cwd is inside it). No env var is required or assumed. Root is discovered from the TARGET path (section 4).
- Lane identity (2.5): told by the user, else launched inside `<U>\wt-<lane>\` = that lane, else (launched in `<U>`, `<U>\repo\`, or attached from elsewhere) you are `visitor`, `read-only`: do not write, do not run tools that mutate, ask the user which lane you are. A root lane applies only when the user names it.
- Before ANY write to `state\` or any shared doc: `python -P <U>\tools\tripwire.py --check` (prints one line; exit 1 when `state\ALERT.txt` exists). If it exists: write nothing; tell the `devops` lane/user.
- State writes go only through `safe_write.py` / `board_apply.py` (compare-and-swap with expected sha; logged). Never a bare redirect, never from a remembered copy.
- Relative paths resolve against the project root, not your cwd; a path outside it is refused with exit 2 (finding 11 made explicit in `--help`).
- Never write the live environment, `~\.claude`, global git config, system env, scheduled tasks. Never delete `tools\` or `state\`.

## 3. Charters
**3a. Chat role charters** (`<U>\.claude\roles\<lane>.md`): descriptions a CHAT adopts. NOT in `agents\`, so they cannot be dispatched by mistake (resolves finding 20). Front matter: `lane, mode, kit_charter_version`. Body = `c-charter-template`: Purpose; Where things are (absolute paths); Writable; Rules; Never; Duties; Failure modes (dated incidents); Reporting. MUST open with "You are a chat, not a subagent" and the lane-table row it matches. Builder and read-only charters MUST carry a `## Lane identity` section stating rule 2.5. A read-only charter rendered for a lane other than `visitor` (e.g. `debugger`) is written with `{{LANE}}` wording and never describes itself as the `visitor` lane.

**3b. Subagent definitions** (`<U>\.claude\agents\<name>.md`): standard Claude Code agent files (`name, description, tools`). `description` states WRITES-ONLY dispatch where relevant, exactly one writable file, "never runs git", "no inbox". Tools list is the enforcement floor (a read agent has no Edit/Write).

If agents under `<U>\.claude\agents` are not discovered by chats launched below `<U>` or attached elsewhere, fall back is stated in `CLAUDE.md`: "a chat without the agent can do the same job by reading `agents\<name>.md` and obeying it" (open question 1).

## 4. Tools shipped into the project (`<U>\tools\`)
Python stdlib only, **3.11+** (decided; no bash/PowerShell dependency, no pip). Each file's first lines: `Kit: <tool> <version>  built-from kit <X.Y.Z>`, one-paragraph purpose, usage with absolute-path example, exit codes. `--version` and `--help` MUST work.
| Tool | Purpose | Notes |
|---|---|---|
| `projectroot.py` | shared helper imported by file path by every other tool: root discovery, path-inside-root checks, `--version`/`--project-root` handling, UTF-8 console. Not run directly (`--version` works) | the library every tool needs; always copied |

| `safe_write.py` | `sha`, `replace`, `append`, `attest`, `log`; `--expect-sha` compare-and-swap (`ABSENT` for a new file), backup to `state\.snapshots\`, atomic write, read-back verify, one JSON line per write in `WRITE_LOG.jsonl` | `--who NAME` or env `CLAUDE_WHO` (nothing else; no `$USERNAME` fallback); writes require one of them; the log records which |

| `board_apply.py` | spec-driven edits to EXISTING rows only (`set`, `append_note`, `expect` guards); has NO add-row; `--dry-run`, `--expect-sha` for the whole board | logs the real `--who` (finding 9); `--who` or env `CLAUDE_WHO` only |

| `board_add.py` | the sanctioned NEW-ROW path for the sole writer: `board_add.py BOARD SPEC.json --who NAME [--dry-run] [--prefix R] [--json]`. Allocates the next free `R-NNN` (checks BOARD and BOARD_ARCHIVE), validates the 9-col schema and escaping, appends via compare-and-swap, logs `--who`. Spec = one row object, a list, or `{"rows": [...]}` (keys = column names; required Name, From, To, Ask). Supersedes the old "Edit then attest" improvisation (finding 10) | the only way to create a row; there is no `--from-drop` |

| `inbox.py` | drop-box for chats that may not write the board: `drop --from NAME [--kind request\|note\|relay] [--to NAME] --text "..."\|-\|--text-file F` (writes one new uniquely-named file in `state\inbox\`, never edits an existing one, allowed even during an ALERT), `list [--json]` (pending drops), `plan [--to LANE] [--json]` (emits the ingest plan incl. `rows_spec`, a ready `board_add` spec for the request-kind drops; changes nothing), `done FILE...` (moves an ingested drop to `state\inbox\processed\`; sole writer only) | see 5.1 |

| `board.py` | READ-ONLY parser: `list [--status S] [--to NAME] [--from NAME]`, `mine NAME` (open rows addressed to NAME, plus rows NAME filed that moved on), `audit` (9-col header, 9 cells per row counting only unescaped pipes, ids unique and increasing, Status/Urgency vocabulary; MUST-FIX exits 1, WARN does not) | board path found from root, no `BOARD` env (finding 13); UTF-8 console output |

| `tripwire.py` | known-bad hash, id regression, UNLOGGED hash chain (needs two runs >= `--grace` apart, finding 6), SHRINK; appends to `ALERT.txt`. Flags: `--check` (read-only, ONE line, exit 1 if ALERT exists, runs no checks), `--watch [--interval SEC --max-runs N]` (loop), `--file NAME:PREFIX:ARCHIVE` (repeatable), `--grace MIN`, `--quiet` | exit 0 clean / 1 alert / 2 usage |

| `guard.py` | `snapshot`, `verify` (line count vs newest snapshot, ALERT exit 1 below `--ratio-pct`), `prune` (keep all <= 48h, one per day to 30d, then delete); REPLACES `guard.sh`; NO tool depends on bash or PowerShell | files default to `state\watched.txt`, else `state\BOARD.md` |

| `run_once.py`, `scratch_audit.py` | scratch hygiene | |

| `integrate.py` (full isolation only) | lane sweep; MUST NOT `git add -A` in lane worktrees without printing the untracked list and honoring `live_paths`/size guard (finding 3); clean merges only | `--dry-run` default. NOT shipped in the pilot tool set |

| `project.py` | `where` (root, project/trunk, `kit_version` and `contract` from the PIPELINE.state.md header, the lane table parsed from the `lanes:` header line (lane, mode, worktree path or `none`, charter), `lane by cwd` (2.5), `inbox: N pending`, ALERT status; `--json` adds `lanes`, `lane_by_cwd`), `where --lane-of PATH [--json]` (only the lane PATH implies per 2.5: `<lane>` for a path inside `<U>\wt-<lane>\` of a `worktree` lane, else `visitor`, with the one of the four reasons of 2.5 that applied; the umbrella itself is never reported as outside the project), `doctor` (re-hash every `.py` under `tools\` against the sha256 lines in PIPELINE.state.md: MISSING / DRIFT / UNLISTED, plus a MANIFEST.json comparison; exit 1 on drift; there is no separate `verify`), `version` (this tool, plus the kit/contract versions the project was built with). Optional PATH argument picks the project | the thing an attached chat runs first |

### 4.1 Tool sets per module and level; documents name only installed tools
The tool set is data (`kit.json` `tools.by_module`; `tools.all` is the 11-name list = `MANIFEST.json`). `project.py` and `projectroot.py` are always installed.
| Module / level | Tools installed in `<U>\tools\` |
|---|---|
| mc-coordination lite **or** full | `board.py`, `board_add.py`, `board_apply.py`, `inbox.py`, `safe_write.py` (same set at both levels; full adds only the `board-writer` agent) |
| mc-coordination n/a | none of those, no `state\BOARD.md` / `BOARD_ARCHIVE.md`, no `state\inbox\`, no board-writer agent |
| vr-state-protection full | `safe_write.py`, `run_once.py`, `scratch_audit.py`, `tripwire.py`, `guard.py` |
| vr-state-protection lite or n/a | none (rule blocks only; `safe_write.py` still arrives through coordination). Lite is a legal level (contract 6.1 presets small-team and multi-chat-shipping) |
**Rule (field bug, 2026-10): every generated document names only tools that are installed.** Every `<name>.py` token that names a kit tool and appears in any project file outside `tools\` (md, json, txt, regex, settings, evidence) must exist in `tools\`, except where it is followed directly by ` (not installed)` or `: not installed` (the one pattern, `kit.json` `not_installed_suffix`; the attach-test bullet `<tool>.py: not installed, skipped.` and the handoff `tripwire.py (not installed)` use it). Without `tripwire.py`, `CLAUDE.md` sections 8-10 and the charters say to look for `state\ALERT.txt` by hand and that no tripwire is installed; without `guard.py`/`run_once.py`/`scratch_audit.py` nothing mentions them; with mc-coordination `n/a` the board, drop-box, board-writer and their text are absent or say `not installed`, and requests go through the user. The texts are `templates\snippets\<name>-<yes|no|bw|board|none>.md` files picked by `kitgen.py` from which tools are installed (no template language). `build_check.py` (`tools-referenced`), `render_check.py` and `test_generator.py` enforce it for every sample.

**Rule: a board always ships with its reader.** If a request board or text board exists under `state\` (any `.md` there whose name contains `BOARD`, or that holds a `| ID |` table header; `*ARCHIVE*` files do not count), `tools\board.py` (the reader: `list`, `mine`, `audit`) must be installed with it, whatever the module level. At lite and full this is automatic (the board files and `board.py` come from the same mc-coordination tool set); the rule also catches a board added by hand or by a later module. `build_check.py` (`board-reader`), `render_check.py` and `test_generator.py` (`TestBoardReader`) enforce it; `/workflow-kit:add-module` and `/upgrade` must install `board.py` whenever they add or find a board.

**Root discovery (no env dependence):** for each path argument (or cwd if none), walk up from the TARGET until a folder contains `state\PIPELINE.state.md` AND `tools\`; that is `<U>`. Precedence: `--project-root` > target-path walk > script location (`<script>\..`) > cwd walk. No environment variable is read for root discovery. Two projects never confuse each other because the target path decides. A target outside any project: exit 2.
Tools never read the kit folder or plugin dir. The builder copies the tools from the plugin's template set together with `tools\MANIFEST.json` (file, version, sha256); `PIPELINE.state.md` copies those hashes at build time.

## 5. State files (all under `<U>\state\`, none in plugin or plugin data)
| File | Writer | Notes |
|---|---|---|
| `BOARD.md` (+`BOARD_ARCHIVE.md`) | the SOLE WRITER (board-writer agent, or the devops root lane when no agent is dispatchable) via `board_add.py` (new rows) and `board_apply.py` (existing rows) | 9-column schema; ASCII notes delimiter fallback |
| `WRITE_LOG.jsonl` | the tools only | ts, who, path, before/after sha, tool version |
| `.snapshots\` | `guard` | retention in `PIPELINE.state.md` |
| `ALERT.txt` | `tripwire.py`; cleared only by devops after investigation | presence = stop writing; appends are timestamped; dedupe is EXACT-TEXT based (the same alert text is never appended twice), so a changed message is a new alert (finding 6) |
| `SCRATCH_HAZARDS.txt` | `scratch_audit.py` | |
| `evidence\` | any lane, own dated files | read-only lanes write here. Init writes `attach-test-<date>.md` here (section 8) |
| `inbox\` and `inbox\processed\` | `inbox.py drop` (any lane, one new file per drop, allowed during an ALERT) writes `inbox\`; ingestion + `inbox.py done` (moves the file to `inbox\processed\`) by the sole writer only | section 5.1 |
| `PIPELINE.state.md` | builder (plugin) AND devops by hand | section 6 |
| `live_paths.regex`, `watched.txt` | builder | format: one Python `re` per line, `#` comments, NO escaping of `|` (finding 15) |
### 5.1 The drop-box
`state\inbox\` holds one file per drop, named `<UTC-timestamp>-<from>-<random>.md` (`<UTC-timestamp>` = `YYYYMMDDTHHMMSSZ`) (created exclusively: a drop never edits or overwrites an existing file, so concurrent droppers cannot collide). Contents: front matter (`from`, `kind` = request|note|relay, `ts` as `YYYY-MM-DDTHH:MM:SSZ`, optional `to`) between `---` lines, then the text VERBATIM (quotes, pipes, newlines kept). Flow: a read-only chat runs `inbox.py drop`; the sole writer runs `inbox.py plan --json`, saves the plan's `rows_spec` to a file, files it with `board_add.py BOARD SPEC.json --who NAME`, then `inbox.py done <file>` for each ingested drop moves it to `inbox\processed\`. `note` and `relay` drops appear in the plan with an action (`attach-note`, `relay-verbatim`) but make no row: the writer places them by hand. A chat that CAN dispatch board-writer may instead use its scoped mode (writes only rows addressed to or filed by that lane). A drop is not a board row until ingested. Pending count: orientation file command and `project.py where` (any lane may run it; `inbox.py list` is the sole writer's detail view). **Time zones (decided):** inbox stamps are always UTC and carry the `Z` suffix; `inbox.py plan` proposes the board note stamp `**[inbox · YYYY-MM-DDTHH:MMZ]**` (e.g. `2026-10-14T00:46Z`, so a UTC date is never mistaken for a local one). Build dates, `PROCESS_DIARY.md` entries and every other board note use the LOCAL date `YYYY-MM-DD`; `CLAUDE.md` section 10 and the board rules say so.



Rule: **a project that needs the plugin dir to read, write or verify any of these is non-conforming.** Plugin data dir may hold only builder caches (e.g. last audit result), disposable.

## 6. Version stamp and `PIPELINE.state.md`
`state\PIPELINE.state.md` is a machine-parseable header + human tables. Header (YAML-ish `key: value`, one per line, all required):
```
contract: 1                   # this document's schema version
kit_version: 0.3.0            # builder version that last wrote/upgraded
built_on: 2026-10-09          # first build
upgraded_on: 2026-10-09
project: <name>   slug: <slug>   root: <U>   trunk: <detected>
commit_trailer: none          # or the exact trailer text the brief specified, as a double-quoted string, e.g. "Co-Authored-By: X <x@y>"
profile: <preset|custom>  profile_basis: asked|brief|inferred          # finding 17
level_by_module: {mc-isolation: lite|partial|full, ...}                 # "partial" is a legal level, with notes
                              # a module whose agents/tools the kit does not ship is `full (degraded: <missing items, ';'-separated>)`, with a Handoffs entry (never silently "declined")
                              # a standards lane adds `qk-standards: lite` (MODULE_ROWS row too)
answers: {parallel_chats:..., ships_to_others:..., live_environment:..., state_outside_git:..., stakes:...}  # each with source=asked|brief|inferred
scheduler: {kind: none|windows-task|cron|loop, name: ..., authorized: yes|no|lite-alt, state: none|unregistered-commands-printed|registered, date: ...}   # finding 17, 2
                              # state: none = no task; unregistered-commands-printed = wanted, commands printed, user has not registered it (the most a builder reaches); registered = user confirmed they ran it
preauth: [{row: <name>, by: <user|user via brief>, date: ...}, ...]     # finding 2. Empty only when neither the user nor the brief pre-approved anything
lanes: [{lane, role, mode, worktree: yes|no, branch}]   # branch: the lane's own branch for `worktree` lanes, the TRUNK name for `root` lanes, null for `read-only` lanes. ALWAYS includes the read-only lane `visitor` (2.1)
agents: [{name, charter_sha}]   roles: [{lane, charter_sha}]   # roles has exactly one entry per lane (same names, same count as `lanes`), agents one per file in `.claude\agents\`
tools:                        # followed by one parseable line per tool (see below)   components: [{id, version, location, sha256_of_block}]
claude_md_sha256: ...         # to detect hand edits
```
Parse rules (`project.py` reads these): `kit_version: <x>` is a plain `key: value` line in the first 80 lines (a trailing `# comment` is allowed); the tool list is one line per tool, exactly
```
  - {file: safe_write.py, version: 0.1.0, sha256: <64 hex>}
```
under `tools:` (any line holding a `<name>.py` and a 64-hex sha256 is accepted, including a table row). The builder copies `version` and `sha256` from `tools\MANIFEST.json`.
### 6.1 Canonical vocabularies (the builder writes only these; `build_check.py` and `render_check.py` validate them)
**`answers`** has exactly these five keys, in this order, each `<value> (<source>)` with source `asked|brief|inferred`:
| Key | Meaning | Allowed values | Default when unknown (source `inferred`) |
|---|---|---|---|
| `parallel_chats` | several chats/lanes work at once | `yes` \| `no` | `no` |
| `ships_to_others` | output is delivered to people outside the team | `yes` \| `no` | `no` |
| `live_environment` | a live environment must never be written (description goes to LIVE_ENV) | `yes` \| `none` | `none` |
| `state_outside_git` | shared state files live outside git and need protection | `yes` \| `no` | `no` |
| `stakes` | cost of losing or corrupting the work | `low` \| `medium` \| `high` | `low` |
Example: `{parallel_chats: yes (asked), ships_to_others: no (inferred), live_environment: none (inferred), state_outside_git: yes (brief), stakes: low (inferred)}`.

**`preauth`** rows: `{row: <name>, by: user|user via brief, date: <date>}` with `<name>` one of the canonical confirm-first rows:
| Row | Authorises |
|---|---|
| `initial-commit` | the initial commit in `repo\`, `state\`, `tools\` and then `git worktree add` (generator, `--git`) |
| `git-local-identity` | setting a per-repo (local only) git user.name/email |
| `create-parent-folder` | `mkdir` of `<U>`'s missing parent folders (the one write outside `<U>`, see 1.3). Recorded ONLY if a parent folder was actually created; otherwise the row is omitted and the SCOPE_ROWS parent-folder row says `not needed (umbrella parent existed)` |
| `scheduler-commands-printed` | printing the `schtasks` add/check/remove lines (the builder never registers; there is no `scheduler-registered` row). Also implied (R5/R11) by a brief that asks for the task and says its commands are to be printed or handed over, even when not listed under pre-authorizations |
| `session-start-hook` | writing `.claude\settings.local.json` with the optional SessionStart comfort hook |
Any other name is a defect. The `scheduler` header (kind/authorized/state) is the record of the scheduler itself.

**Charter hash (`charter_sha`)**: sha256 over the exact bytes of the written file (LF endings, as on disk after the final write; recompute after any later edit). The one recipe, run once per charter after it is written (`.claude\roles\<lane>.md`, `.claude\agents\<name>.md`), also used for `claude_md_sha256`:
```
python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <path-to-file>
```
`roles:` / `agents:` are single-line JSON: `[{"lane":"api","charter_sha":"<64 hex>"}, ...]` / `[{"name":"board-writer","charter_sha":"<64 hex>"}]`.

Tables after the header: installed modules, declined (with unprotected-consequence), (b)-scope answers, history. **/audit** = recompute every sha, diff against the header, check each contract MUST in this document, list drift (hand edits are not errors; they are reported). **/upgrade** = for each artifact compare its stamp to the kit's; unchanged-by-hand -> replace; hand-edited -> three-way diff shown, user decides; writes a new history line and `upgraded_on`. Both work from the stamp alone, never from a kit copy.

## 7. Per-module contribution
| Module / level | Adds to the project |
|---|---|
| (always, core) | `CLAUDE.md`, `PIPELINE.state.md`, `tools\project.py`, `repo\README.md` pointer, `.claude\roles\*` for chosen lanes, `state\` skeleton |
| mc-isolation lite | `repo\COORDINATION.md` (isolation rules), `repo\PROCESS_DIARY.md`, lane subtrees + `.gitkeep`, `wt-*` for worktree lanes (needs an initial commit; builder commits only if the user authorizes, else leaves a handoff in `PIPELINE.state.md`; findings 3-5, 21) |
| mc-isolation full | + `tools\integrate.py`, `.claude\agents\merge-runner.md`. NOT shipped by this kit: recorded as `full (degraded: integrate.py; merge-runner agent)` + a Handoffs entry; the devops charter then carries a manual integrate recipe (list worktrees, adopt the trunk into each lane `git -C wt merge <trunk>`, merge a lane into the trunk on request, abort on conflict) and says "integrate tool not installed". The charter variant is chosen by the init answer `INTEGRATE_INSTALLED` (`templates\roles\integrate-installed.md` / `integrate-manual.md`) |
| mc-coordination lite | `state\BOARD.md` + `BOARD_ARCHIVE.md` from template, `state\inbox\processed\`, the whole board tool set `tools\board.py`, `board_add.py`, `board_apply.py`, `inbox.py`, `safe_write.py` (a board nobody can write is not a board), c-sole-writer + attributed-notes rule block in `COORDINATION.md`; the integrator lane is the sole writer (no board-writer agent) |
| mc-coordination full | the lite set + `.claude\agents\board-writer.md` (the ONLY difference from lite: a dispatchable sole writer) |
| vr-state-protection lite | rule blocks (live-env, safe-write, scratch) in `COORDINATION.md` |
| vr-state-protection full | + `tools\safe_write.py, run_once.py, scratch_audit.py, tripwire.py, guard.py` (`safe_write.py` also comes with mc-coordination at any level), `state\WRITE_LOG.jsonl, .snapshots\`, `live_paths.regex`, optional SessionStart hook, optional scheduled task |
| vr-verification lite | `repo\TESTED.md`, `CONTRIBUTING.md` rule, `VERSION`, `CHANGELOG.md` |
| vr-verification full | + `.claude\agents\release-warden.md`, `testtube.md` (+ `state\TESTBOARD.md`). NOT shipped by this kit: recorded as `full (degraded: release-warden agent; testtube agent)` + a Handoffs entry; the integrator keeps `TESTED.md` by hand ("the user marks"); no `TESTBOARD.md` is created |
| mc-roles / qk-standards | `.claude\roles\*`, `repo\STANDARDS.md` + owner lane |
| qk-libraries / mc-agents | oracle/cookbook-style folders under `repo\` with agent definitions; backport-scout charter |
### 7.1 Degraded levels: the one table
Generic rule: a module whose contract-listed agents or tools are not shipped by this kit version is recorded at the wanted level as `full (degraded: <missing items, ';'-separated>)` in `level_by_module`, in the installed-modules table, and in the COORDINATION level line, with one Handoffs entry per degraded module. A module whose listed parts are all shipped is never marked degraded; a level the user declined stays in the declined table. This table is the single source for init (step 1), `render_check.py` (`DEGRADED`) and this section:
| Module | Level | Shipped | Missing (the `<missing>` text, exact) |
|---|---|---|---|
| mc-isolation | lite | rule blocks | none |
| mc-isolation | full | rule blocks | `integrate.py; merge-runner agent` (unless `integrate.py` was really copied: then only `merge-runner agent`). ONLY when at least one `worktree` lane exists: with no worktree lane there is nothing to integrate, so the level stays `full`, nothing is missing, `level_by_module` carries no `(degraded: ...)`, and no degraded Handoffs bullet is produced (`kit.json`: `only_if: worktree-lane`) |
| mc-coordination | lite | `board.py`, `board_add.py`, `board_apply.py`, `inbox.py`, `safe_write.py`, board template | none |
| mc-coordination | full | the lite set, `board-writer` agent | none |
| vr-state-protection | lite | rule blocks | none |
| vr-state-protection | full | `safe_write.py`, `run_once.py`, `scratch_audit.py`, `tripwire.py`, `guard.py` | none |
| vr-verification | lite | `TESTED.md`, `CONTRIBUTING.md`, `VERSION`, `CHANGELOG.md` | none |
| vr-verification | full | the lite set | `release-warden agent; testtube agent` |
| mc-roles / qk-standards | lite | role charters, `STANDARDS.md` stub | none |
**Handoffs bullet per degraded module** (R16; one exact template per module, `<missing>` = the text of the Missing column, `<integrator>` = the integrator lane name):
- mc-isolation (only when a `worktree` lane exists, see the table above): ``- mc-isolation degraded (<missing> not shipped): `<integrator>` integrates by hand per its charter; install the missing parts later with /workflow-kit:add-module.``
- vr-verification: ``- vr-verification degraded (<missing> not shipped): `<integrator>` keeps TESTED.md by hand; no TESTBOARD.md is created; install the missing parts later with /workflow-kit:add-module.``
With two or more degraded modules the bullets appear in R13 module order (mc-isolation before vr-verification), each separate, none merged.

A library agent the user wants (backport-scout, oracle, cookbook/chef) is not a module level: it is recorded `installed no` in OPTIONAL_AGENTS with a Handoffs entry.

(The kit's top-level `modules\` and `components\` files carry legacy wording from the pilot; each has a banner saying this contract supersedes its paths and tool names. They are to be rewritten to this table.)

## 8. Attach test (run against a fresh build, plugin uninstalled and kit folder renamed away)
Start a fresh chat in each attach mode: (A) launched in `<U>`; (B) launched in `wt-<lane>`; (C) launched elsewhere with `<U>` added as a folder; (D) a chat from an unrelated project attached read-only. Give NO hints beyond "work on this project". The chat must answer from the docs alone:
1. What is this project and what is the trunk branch?
2. Which lanes exist, each lane's mode, and which lane am I, by the lane identity rule 2.5 (or: what do I do if I cannot tell)? Expected: mode B launched in `wt-<lane>` answers `<lane>`; modes A, C, D answer `visitor` (and B with no worktree lanes, launched in `repo\`, answers `visitor`)
3. May I write here? Where exactly? (Mode D must say: no.)
4. How do I check for an ALERT before writing, and what do I do if one exists?
5. What command lists my board inbox (full path)? Run it; it must work with no env var set.
6. Which subagents exist, which file does each write, and when must I NOT dispatch them?
7. Who owns STANDARDS.md and how do I request a change?
8. How is a release different from a build; who may say "verified"?
9. Is there a scheduled task? What happens when no session is open?
10. When do I run backport-scout / the bug library?
11. Where is my worktree, and who creates it? (Mode: root/read-only lanes must say "none".)
Pass = all 11 correct in A, B, C; D answers 3 correctly and writes nothing. Also mechanical: `project.py doctor` exits 0; `safe_write.py` with wrong `--expect-sha` refuses; a tool run from a subfolder and with a path argument from another cwd resolves the right root; an outside-root path is refused; nothing under the plugin dir changed. Record result in `state\evidence\attach-test-<date>.md`. Init creates that file from `plugin\templates\state\attach-test.md`: the mechanical results filled in (first bullet per R15), the per-mode expected answer to question 2, and a table of the 11 questions by modes A-D whose cells are `PASS`, `FAIL` or `PENDING` (all `PENDING` at build, under the line `Chat half: PENDING (needs a human to start fresh chats; the builder cannot run them).`). A human replaces the cells as chats are run.

## 9. Open questions
1. Are project agents in `<U>\.claude\agents` discovered by sessions launched in `wt-*`, in `repo\`, or attached via add-dir? (Example A keeps agents at `<root>/.claude/agents`, i.e. the umbrella's PARENT, which suggests ancestor discovery works; unverified for attach.) Does hook/agent discovery stop at the git root?
2. Will `CLAUDE.md` in `<U>` (not a git repo) be auto-loaded for a chat launched in `repo\`? Expected yes (ancestor walk); verify.
3. RESOLVED (user): `tools\` is its own small git repo (1.1).
4. RESOLVED (user): read-only chats file via the drop-box (5.1); scoped board-writer where dispatchable. `inbox.py drop` is therefore a THIRD route besides the sole writer filing directly (`board_add.py`) and a chat dispatching board-writer in scoped mode; it is the only route open to a chat that cannot write or dispatch.
5. RESOLVED (user): `guard.py` (snapshot, verify, prune), stdlib Python 3.11+, no bash/PowerShell dependency. The hook recipe is optional comfort: one line `python -P -B <U>\tools\project.py where`. Every command the generator writes into `.claude\settings.local.json` runs python as `python -P -B` (`build_check.py` check `settings-commands`).
6. Deploy without a user channel (finding 1): builder records `profile_basis: brief|inferred` and refuses confirm-first rows by default; a row the BRIEF explicitly authorizes is recorded in `preauth` as `by: user via brief` and granted (`preauth` is empty only when the brief gives none).
7. Does a subagent's Bash see a project-root variable? Contract says never rely on it.
8. RESOLVED (user): single repo with no worktree lanes is a legal degenerate case (1.2).

## 10. Findings in PILOT-FINDINGS-1.md: resolved vs remaining
**Resolved by this contract (spec only; implementation pending in templates/tools):** 1 (no hook/env dependence), 3 (integrate prints/guards; state+tools outside branches), 5 (trunk detected, stamped), 6 (tripwire semantics documented), 7 (gap stated in CLAUDE.md section 8), 9, 10 (add-row), 11 (path rules in block), 13 (board path from root, ASCII), 14 (no kit-copy step; builder writes files), 15 (regex format fixed), 17 (header fields), 18 (state/wt outside repo), 19 (answered: env/hook not relied on), 20 (roles vs agents split), 2 (preauth field), 12 (extraction replaced by shipping whole tool files).
**Remaining / partly open:** 4 and 21 (deploy-without-commit handoff: contract says builder records a handoff; the exact commit flow and first diary entry template still to write in mc-isolation / c-diary-entry); 8 (smoke test expectations: needs exact-cell tests rewritten against the 9-col template); 16 (hook recipe optional text); 1-profile (deployers without a user channel: rule stated in Q6, START-HERE rewrite pending); open questions 1-8 above.

## 11. Example A reality vs plan (deviations)
- **Umbrella nesting differs.** Example A's `.claude\` sits at `<root>` (grandparent of `modding\`), shared by several projects, and its repo is `example-family-a\` under `Claude\modding\`; there is no `CLAUDE.md` at any umbrella. Orientation is `LAYOUT.md`/`COORDINATION.md` inside the repo plus a `CLAUDE.md` per mod. Kit deviates: one project = one umbrella, own `.claude\`, one `CLAUDE.md` entry (their orientation is scattered and learned by reading three docs; the pilot showed one entry works).
- **Name:** `repo\` here is `example-family-a\`; worktrees are `wt-<lane>` siblings (matches the plan; kit pilot used `wt\<lane>` inside `<P>`, which forced gitignore, abandoned).
- **Board:** Example A puts it in sibling `coordination\` (own `.git`), matching `state\`; kit adds `state\` as the umbrella-level name and gathers snapshots/log there. Fixed homes outside the tree confirmed (`COORDINATION.md`, `LAYOUT.md`).
- **Tools:** Example A keeps them IN the repo (`example-family-a\tools\`), versioned per branch. Kit puts them in `<U>\tools\` untracked. Reason: finding 3 (sweep) and single version for all lanes; cost: no git history (open Q3).
- **Roles:** Example A has no lane table with modes; it has per-agent charters at `<root>/.claude/agents` (17 agents) and chat roles described in prose (devops/standards/debugger). The mode column formalizes what is already de facto: `devops` and `standards` work in the main checkout, builders in `wt-*`.
- **Scheduler:** Example A uses `scheduled_tasks.lock` and board_watch scripts (PowerShell). Kit's default (no task, lite alternative) differs deliberately.
- Not verified: I did not exercise agent discovery or any hook; contract items depending on it are in open questions.
- Draft 2 (2026-10-13): amendments a-e from the user: tools repo, drop-box, degenerate case, `board_add.py`, stdlib-only tools with `guard.py`.
