# INTERVIEW - the script /workflow-kit:init MUST follow (step 2 and 3)

Ask each question with its **Question** text and the **Options** labels and descriptions VERBATIM in the question tool (never a bare Yes/No). If the user picks "Chat about this" or asks what something means, answer from that block's **What this means**, then re-ask. Ask in small batches; never tick an option for the user. Every block ends with `**Default:**` (what you preselect/recommend) and `**Sets:**` (the ANSWERS.json field). Test-parsed: keep the field names exactly.

## Glossary (say it in these words)
- **Umbrella** (`<U>`): the one folder that holds the whole project: instructions, the git repo, lane worktrees, shared state, tools.
- **Lane**: a named job a chat can have (builder of the renderer, integrator, advisor). The lane table in `CLAUDE.md` lists them.
- **Worktree lane**: a lane with its own folder `wt-<lane>` on its own git branch, so its edits cannot overwrite anyone else's. For chats that change code in parallel.
- **Root lane**: works in the main checkout `repo\` (integrator `devops`, docs owner `standards`). No branch of its own.
- **Read-only lane / visitor**: reads and advises, writes nothing in the repo. The **visitor** lane is the default for any chat that is not told its lane (launched in `<U>`, in `repo\`, or attached from elsewhere); it must ask which lane before writing.
- **Board**: `state\BOARD.md`, the shared request list between chats. **Sole writer**: the one lane (devops, via the board-writer agent) allowed to edit it. **Inbox / drop-box**: `state\inbox\`, where any chat leaves a message for the sole writer without touching the board.
- **State outside git**: shared files git does not protect (a live database dump, a shared config, a hand-kept sheet). **Tripwire**: `tools\tripwire.py`, a read-only checker that writes `state\ALERT.txt` when a watched file shrinks or reverts. Chats stop writing while an ALERT exists.
- **Integrate**: bring each lane's branch back into the trunk branch (and the trunk into each lane). **Degraded module**: you asked for `full` but a part the kit does not ship (e.g. the merge-runner agent) is missing; the project records it and the integrator does that part by hand.

## What you get at the end
A folder `<U>` with a `CLAUDE.md` any new chat can read to learn what the project is, which lane it is, where it may write and what to run first; a git repo `repo\` (plus worktrees for builder lanes) holding the rules (`COORDINATION.md`), history notes and release files; a shared `state\` area (board, drop-box, snapshots, alerts) and small Python tools in `tools\`. Every question below only changes which of these pieces exist; delete the plugin and the project keeps working.

## Decision table: profile / module levels
Modules: **mc-isolation** = keeps parallel chats from overwriting each other (rules, branches, worktrees). **mc-coordination** = a shared board and drop-box so chats ask each other for things instead of losing requests. **vr-verification** = a known-good ledger (`TESTED.md`), `VERSION`, `CHANGELOG.md`, so you can say what was verified and roll back. **vr-state-protection** = rules and tools so a stale script cannot silently overwrite shared files outside git. **lite** = written rules plus the working tools. Coordination at any level (lite or full) installs the whole board tool set: `board.py`, `board_add.py`, `board_apply.py`, `inbox.py`, `safe_write.py` (a board nobody can write is not a board); coordination **full** adds only the board-writer agent (a dispatchable sole writer); lite has the same tools and the integrator lane writes the board itself. State protection **lite** = rule blocks only (no tripwire or guard: detection is by hand, and the text says so); state protection **full** adds `safe_write.py`, `run_once.py`, `scratch_audit.py`, `tripwire.py`, `guard.py`. Documents only ever name tools that are installed; isolation and verification full are recorded as degraded (integrate/merge-runner, release-warden/testtube are not shipped).
| Profile | isolation | coordination | verification | state-protection | Use case |
|---|---|---|---|---|---|
| solo | n/a | n/a | lite | n/a (lite if live env or state outside git) | One person, one chat at a time; you just want orientation, a version and a verified-ledger |
| small-team | lite | lite (n/a allowed) | lite | n/a or lite | Two or three chats building different parts, merging into one trunk |
| multi-chat-shipping | full | lite or full | full | lite or full | Several chats in parallel, releasing to testers or users, a live environment or shared state at risk |
| custom | any other combination | | | | You know exactly which modules you want |

## Questions

### Q1 Umbrella folder
**Question:** Where should the project folder (the umbrella) live?
**Why:** Everything is created inside it and nothing outside it, so you choose the home first.
**Options:**
| Label | Description |
|---|---|
| Use proposed path | Create the project at the path I proposed. Pick this if it is where you keep projects; parent folders are asked about separately. |
| Type another path | Give a full folder path. Pick this to put the project on another drive or inside an existing projects folder. |
**What this means:** The umbrella `<U>` becomes the folder you launch Claude in (`claude` in `<U>`). It must be empty or new: if it already holds `CLAUDE.md`, `repo`, `state` or `tools` the kit refuses and points you to audit. Inside it the kit makes `CLAUDE.md`, `.claude\roles\`, `repo\`, `state\`, `tools\` and `wt-<lane>` folders. If some parent folders do not exist, you are asked separately (C4). Moving it later means moving the folder and fixing `PIPELINE.state.md` by hand, so choose the final place now.
**Default:** your proposal; deviate if the folder is inside a synced or backed-up location you do not want git repos in.
**Sets:** `root`

### Q2 Project name
**Question:** What is the project called?
**Why:** The name titles `CLAUDE.md` and the diary, and its first word becomes the short slug used for the scheduled-task name and the git identity.
**Options:**
| Label | Description |
|---|---|
| Use folder name | Title-case the last folder name (acme-portal becomes Acme Portal). Pick this if the folder is already named for the project. |
| Type a name | Give your own name (one line). Pick this when the folder name is not what you call the project. |
**What this means:** Shown at the top of `CLAUDE.md`, `PIPELINE.state.md` and the README pointer. The slug (first word, lowercase, max 12 characters) names the git identity `<slug>-devops` and the task `<slug>-BoardWatch`. Rename later by editing those files by hand; no tool does it for you.
**Default:** use the folder name; deviate if you want a different slug.
**Sets:** `project_name`, `slug`

### Q3 Purpose
**Question:** In one sentence, what is this project for?
**Why:** Every new chat reads it first, so it knows what it is helping build.
**Options:**
| Label | Description |
|---|---|
| Type one sentence | Say what the project builds or does, e.g. "Fractal renderer with colour palettes." Shown at the top of CLAUDE.md for every chat. |
| Use generic text | Skip it; the kit writes "Workflow-kit pipeline for <name>." Pick this only if you will fill the sentence in by hand soon. |
**What this means:** The sentence lands near the top of `CLAUDE.md` and in the recorded build reason. A vague purpose makes chats guess the scope; a specific one lets a fresh chat say "this is a renderer, the trunk is master, I am the visitor". Change it later by editing `CLAUDE.md` and `PIPELINE.state.md`.
**Default:** type one sentence.
**Sets:** `purpose`

### Q4 Parallel chats
**Question:** Will several Claude chats work on this project at the same time?
**Why:** Parallel chats can overwrite each other, so this decides whether we add branch isolation and a shared board.
**Options:**
| Label | Description |
|---|---|
| Yes, several at once | Pick this if you will run two or more chats on different parts. Adds branch rules, separate worktrees and a shared request board. |
| No, one at a time | Pick this for one person with one chat. Skips worktrees and the board; you keep only orientation and a version ledger. |
| Not sure yet | Start light (isolation and board in lite form); you can add worktree lanes later with add-module. |
**What this means:** Yes raises the suggested isolation and coordination levels (Q9): chats get their own `wt-<lane>` worktrees and `COORDINATION.md` carries the isolation and board rules. No leaves out `state\BOARD.md` and the worktrees; chats then rely on the single trunk, so two chats writing the same file can clobber each other. If you later start working in parallel, run add-module.
**Default:** match reality today; deviate to "Yes" if you expect parallel chats within weeks.
**Sets:** `answers.parallel_chats`

### Q5 Ships to others
**Question:** Does this project ship to other people (testers, users, customers)?
**Why:** Shipping needs a record of what was verified, so you can say "this build works" and roll back.
**Options:**
| Label | Description |
|---|---|
| Yes, it ships | Others receive builds. Adds a verified-builds ledger (TESTED.md), VERSION, CHANGELOG.md and a rule that only you mark a build verified. |
| No, in-house only | Only you use it. Fewer release files; you still get VERSION and a changelog at lite level if you pick them. |
**What this means:** Yes suggests vr-verification full, which gives `TESTED.md` (the known-good ledger: only the user marks a build verified), `CONTRIBUTING.md` (every build bumps `VERSION` and adds a `CHANGELOG.md` entry) and a charter telling the integrator to keep the ledger by hand (release-warden/testtube agents are not shipped). The answer itself is recorded in the build reason; the files come from the verification level you confirm in Q9.
**Default:** the truth; deviate to "Yes" if others will run anything you hand over, even once.
**Sets:** `answers.ships_to_others`

### Q6 Live environment
**Question:** Is there a live environment chats must never write to (production, a real game install, a shared server)?
**Why:** If yes, we write a hard rule and a path list so no chat edits it, and ask you to name it.
**Options:**
| Label | Description |
|---|---|
| Yes, name it | A real thing (production DB, game install, shared server) must stay untouched. Records it in COORDINATION.md and asks you to list its paths. |
| No live environment | Everything lives in the project folders. COORDINATION.md says LIVE_ENV: none. |
**What this means:** Every project gets the rule "never write a live environment; deliver an artifact and the owner deploys". Yes needs a one-line description, which is stored as LIVE_ENV in `COORDINATION.md` (`PIPELINE.state.md` records only the yes/none answer). The builder also writes `state\live_paths.regex`, but it only contains comments, because it cannot invent your paths. With yes, the Handoffs ask you to add one regular expression per live path. Once you do, `run_once.py` and `scratch_audit.py` use that list to warn when a throwaway script appears to write one of those paths. Saying no records "none" and the paths list stays empty. Add or change it later by editing LIVE_ENV in `COORDINATION.md`, setting `live_environment` in `PIPELINE.state.md`, and adding patterns to `state\live_paths.regex`.
**Default:** no, unless something real outside the folder could be harmed.
**Sets:** `answers.live_environment`, `live_env`

### Q7 State outside git
**Question:** Is there important state outside git that chats share (a data file, a config, a hand-kept sheet)?
**Why:** Git cannot restore such files, so we add snapshots and a checker that raises an alarm if one shrinks or reverts.
**Options:**
| Label | Description |
|---|---|
| Yes, there is | Shared files outside git matter (a database file, config). Adds snapshots, compare-and-swap writes and a tripwire that raises ALERT.txt. |
| No, all in git | Everything important is in the repo, so git history is the safety net. No snapshot tools are added. |
**What this means:** Yes suggests vr-state-protection full: `safe_write.py` (writes only if the file still matches what you read, with a backup in `state\.snapshots\` and a line in `state\WRITE_LOG.jsonl`), `guard.py` (snapshots and shrink check), `tripwire.py` (writes `state\ALERT.txt`; chats stop writing until devops investigates), `run_once.py`, `scratch_audit.py`. No means a stale script that overwrites a shared file goes unnoticed. Add later with add-module.
**Default:** the truth; deviate to "Yes" when you have lost shared data once before.
**Sets:** `answers.state_outside_git`

### Q8 Stakes
**Question:** If a chat damages shared files or ships a bad build, how bad is that?
**Why:** It only records how careful the project was meant to be and sets the suggested defaults in Q9.
**Options:**
| Label | Description |
|---|---|
| Low: easy to redo | A hobby or experiment; mistakes are cheap. Suggests the lighter lite levels. |
| Medium: costs hours | Rework hurts but is recoverable. Suggests lite levels with the rules turned on. |
| High: real damage | Users, money or irreplaceable data. Suggests full levels everywhere the kit offers them. |
**What this means:** Stakes does not create files by itself: it is recorded as `answers.stakes` and in the build reason, and nudges the levels we propose in Q9. The levels you confirm in Q9 are what actually change the project. Change the level later with add-module or by hand-editing `PIPELINE.state.md` and `COORDINATION.md`.
**Default:** medium; deviate to high only for shipped or irreplaceable work.
**Sets:** `answers.stakes`

### Q9 Module levels (profile)
**Question:** Here is the setup I suggest for this project; do you want it as is, or change a module?
**Why:** This is where the answers become real: each module adds specific rules, files and tools to the built project.
**Options:**
| Label | Description |
|---|---|
| Solo setup | One person, one chat: orientation plus a verified-builds ledger. Pick this when nothing runs in parallel. |
| Small team setup | Several chats merge into one trunk: branch/worktree rules, a board, a ledger. Pick this for 2-3 chats on different parts. |
| Multi-chat shipping | Full rules, extra tools and a release ledger. Pick this for parallel chats shipping to testers or guarding live data. |
| Pick each module | Choose lite, full or off for the four modules yourself. Pick this if none of the three fits. |
**What this means:** Show the decision table above, then the per-module line for the chosen levels. isolation lite writes the isolation rules in `COORDINATION.md` and `PROCESS_DIARY.md` and creates `wt-<lane>` folders; coordination adds `state\BOARD.md`, the drop-box and the board tools (`board.py`, `board_add.py`, `board_apply.py`, `inbox.py`, `safe_write.py`; full also the board-writer agent); verification adds `TESTED.md`, `CONTRIBUTING.md`, `VERSION`, `CHANGELOG.md`; state-protection adds the rule blocks and, at full, the tools. Saying n/a to a module is recorded in `PIPELINE.state.md` with its consequence (e.g. "requests between chats are untracked and get lost"). Asking for full on isolation or verification is accepted but recorded as degraded (the integrator does the integrate/ledger work by hand). Change later: `/workflow-kit:add-module`, `/workflow-kit:upgrade`.
**Default:** solo if Q4=no; small-team if Q4=yes and Q5=no; multi-chat-shipping if Q4=yes and (Q5=yes or Q6=yes or Q7=yes). Never tick for the user; they confirm.
**Sets:** `levels.mc-isolation`, `levels.mc-coordination`, `levels.vr-verification`, `levels.vr-state-protection`, `profile_basis`

### Q10 Builder lanes
**Question:** Which parts of the project should each have their own builder chat?
**Why:** Each builder lane gets its own working folder and branch so builders cannot overwrite each other.
**Options:**
| Label | Description |
|---|---|
| Worktree lane per part | Name each part (e.g. renderer, palette). Each gets its own folder wt-<lane> on its own branch, so parallel edits cannot collide. |
| Builder in main checkout | A builder works in repo\ itself (root lane). Pick this only for one builder at a time; it has no branch of its own. |
| No builder lanes | Pick this if one chat does all the work or nobody builds yet. Legal; you can add lanes later. |
**What this means:** Example, a fractal-rendering project: `renderer` and `palette` are worktree lanes. Each chat launched in `wt-renderer` or `wt-palette` works on its own branch, in its own subtree (`renderer\`, `palette\` by default), and the work reaches the trunk only when the integrator merges it. Without worktrees, two builders editing render.py at once silently overwrite each other. A worktree lane needs mc-isolation lite or full and an initial commit (C1). Charter: `.claude\roles\<lane>.md`. Add lanes later with add-module or by hand-adding a row to the lane table.
**Default:** one worktree lane per independent part when Q4=yes; none when Q4=no.
**Sets:** `lanes`

### Q11 Integrator (devops)
**Question:** Do you want an integrator lane (devops) that merges lanes into the trunk and keeps the shared files?
**Why:** Someone must combine branches and own the board; a worktree lane should not merge itself.
**Options:**
| Label | Description |
|---|---|
| Yes, devops at root | One lane works in repo\, merges lane branches into the trunk, owns the board and shared docs. Pick this with 2+ lanes or shipping. |
| No, I integrate myself | Still a devops lane exists (it is required), but you plan to run it yourself. Pick this for a solo project. |
**What this means:** Exactly one `devops` root lane always exists. Its charter `.claude\roles\devops.md` says: list worktrees, adopt the trunk into each lane, merge a lane on request and abort on conflict (a manual recipe, because the integrate tool is not shipped), and be the sole board writer. It does not need a worktree: it works on the trunk and sees every branch, and giving it one would hide the others. Keeping it is cheap even for a solo project.
**Default:** yes (it is created either way); deviate only to rename it.
**Sets:** `lanes`

### Q12 Standards lane
**Question:** Should one lane own a STANDARDS.md (shared conventions: naming, style, rules)?
**Why:** When many chats follow different habits the code drifts; one owner keeps one document.
**Options:**
| Label | Description |
|---|---|
| Yes, standards owner | One root lane owns repo\STANDARDS.md and others request changes through the board. Pick this for 3+ lanes or long-lived work. |
| No standards lane | No owned conventions document. Pick this for small or short projects; conventions live in the README or your head. |
**What this means:** Adds the `standards` root lane (charter `.claude\roles\standards.md`) and a `STANDARDS.md` stub in `repo\`. Other lanes follow it and ask for changes via the board or drop-box; they do not edit it. Skipping it records the consequence "conventions are not written in one owned document and drift between lanes". Add it later with add-module (qk-standards).
**Default:** no for solo/small, yes for multi-chat-shipping.
**Sets:** `lanes`, `declined`

### Q13 Read-only lanes
**Question:** Do you want named read-only advisor lanes (for example a debugger)?
**Why:** A named advisor can investigate without any chance of changing the code.
**Options:**
| Label | Description |
|---|---|
| Add a read-only lane | Name it (e.g. debugger). It reads, triages and files requests but never writes the repo. Pick this for bug-hunting or review chats. |
| Only the visitor | No named advisor. Any chat not told its lane is the read-only visitor anyway; the visitor lane is always created. |
**What this means:** A read-only lane writes only dated notes under `state\evidence\` and leaves requests through `inbox.py drop`. The `visitor` lane is the default for any unnamed or attached chat: a chat launched in `<U>`, in `repo\`, or attached from another project is the visitor and must ask which lane before writing. Named read-only lanes (role "triage / advisory") add `.claude\roles\<lane>.md`. Add one later by hand or with add-module.
**Default:** only the visitor, plus a `debugger` when you have a bug-heavy project.
**Sets:** `lanes`

### Q14 Commit trailer
**Question:** Should commits end with a fixed line such as a Co-Authored-By trailer?
**Why:** Some people want an attribution line on every commit; the default is none, so we only add it when you name one.
**Options:**
| Label | Description |
|---|---|
| No trailer | Commits carry no extra line. Pick this unless you have a rule or want credit lines. |
| Use this trailer | Type the exact line. It is written into the builder and devops charters so every commit repeats it. |
**What this means:** The text is stored as `commit_trailer` in `PIPELINE.state.md` and quoted in the builder and devops charters (`.claude\roles\builder.md`, `devops.md`), which otherwise tell chats to add no Co-Authored-By trailer. It changes no git setting; it is a rule chats follow. Edit the charters to change it later.
**Default:** no trailer.
**Sets:** `commit_trailer`

## Confirm-first items (step 3): ask each on its own; default no
Say plainly: these touch git or your machine beyond writing files, and the kit does nothing here without a yes. Each is recorded in `PIPELINE.state.md` and the Handoffs list.

### C1 Initial commit
**Question:** May I make the first git commit and set a local git identity in the new repos?
**Why:** Worktree lanes need at least one commit to branch from.
**Options:**
| Label | Description |
|---|---|
| Yes, commit now | Makes the first commit in repo\, state\ and tools\ and creates the wt-<lane> worktrees. Needed before worktree lanes can exist. |
| No, I will commit | Nothing is committed; the exact git commands are printed in the Handoffs so you or devops run them. Worktrees wait. |
**What this means:** Yes sets a project-only git identity (`<slug>-devops`, `--local` only, never global) in `repo\`, `state\` and `tools\`, commits explicit file paths (never `git add -A`) and runs `git worktree add` for each worktree lane. No leaves the repos initialised with no commit and no worktree folders; the commands are printed so nothing is lost. You can run them later.
**Default:** yes when there are worktree lanes; otherwise your call.
**Sets:** `preauth:initial-commit`

### C2 Scheduled task
**Question:** Do you want the commands to set up a scheduled task that runs the tripwire every 5 minutes?
**Why:** The tripwire only protects files while something runs it; the task runs it even when no chat is open.
**Options:**
| Label | Description |
|---|---|
| Print the commands | The kit only PRINTS schtasks commands for <slug>-BoardWatch; you run them yourself. Pick this if shared files outside git must be watched around the clock. |
| No scheduled task | Nothing is scheduled. The tripwire runs only when a chat runs it. Pick this if no session-free watching is needed. |
**What this means:** The builder never registers a task, in any case: it prints three lines (create, check, remove) with `schtasks /Create /SC MINUTE /MO 5` running `python -P <U>\tools\tripwire.py --quiet`, and records "commands printed, not registered". Only offered when vr-state-protection is full; at lite the project relies on chats running tripwire themselves. You can create or delete the task any time with the printed `schtasks` lines.
**Default:** no, unless state outside git is shared and long-lived.
**Sets:** `scheduler`, `preauth:scheduler-commands-printed`

### C3 SessionStart hook
**Question:** May I add a SessionStart hook so each session in this project starts by printing the project status?
**Why:** It is a convenience so a chat sees the lane table and any ALERT immediately; the project works without it.
**Options:**
| Label | Description |
|---|---|
| Yes, add the hook | Writes <U>\.claude\settings.local.json so every session started here runs project.py where. Local to this project only. |
| No hook | Nothing written. Chats read CLAUDE.md and run project.py where themselves, as the instructions already say. |
**What this means:** The hook is one command, `python -P <U>\tools\project.py where`, run when a session starts in this project: it prints the root, trunk, lane table, which lane the folder implies, pending inbox count and ALERT status. It touches only the project's `.claude\settings.local.json`, never global settings. Nothing depends on it; delete the file to remove it.
**Default:** no; yes if you want the status printed every session.
**Sets:** `preauth:session-start-hook`

### C4 Parent folders
**Question:** The parent folder of the umbrella does not exist; may I create it?
**Why:** Creating folders above the project folder is outside what the kit normally touches, so it asks.
**Options:**
| Label | Description |
|---|---|
| Yes, create them | Creates only the missing parent folders of the umbrella path, then the project inside. Pick this if the path is what you want. |
| No, pick another path | Nothing is created; choose an existing parent folder instead (back to the umbrella question). |
**What this means:** Only missing folders on the path to `<U>` are created, nothing else outside `<U>`; they are listed in the summary. Skip this question when the parent exists.
**Default:** ask only if needed; no otherwise.
**Sets:** `preauth:create-parent-folder`

Never done under any answer: `~\.claude`, plugin enablement, cross-project hub (print the text if wanted). Write each `preauth` row with `by: user`.
