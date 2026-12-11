# START-HERE - how a chat deploys the dev pipeline

You are a chat that has been pointed at this kit. Your job: find out what this project needs, deploy
**only** what the user ticks, and leave a record. Do not install anything that was not chosen.

## 0. Ground rules for you (the deploying chat)
- Ask in **small batches** (one category at a time). Use the question tool if you have one; otherwise a short checklist the user can answer inline.
- **Never tick for the user.** Profiles *preselect*; the user confirms or edits. A blank box means "not now", not "no" - it is recorded and can be added later.
- Before installing a module, **read its whole file**. Follow the install steps for the chosen **level** (lite or full) literally and in order; each step ends with a verify line. If a step does not fit this project, say so and propose the smallest adaptation - do not silently skip.
- The mechanism ladder applies: prefer a written rule, then a script, then an agent. Only build an agent when the module's *full* level says so AND the user wants it.
- **Never change global or system settings** (global git config, scheduled tasks, environment, installed software) without the user's explicit yes in this chat; a module step that does so is a *confirm-first* step - ask, then record the answer.
- If **no profile fits**, use the closest as a starting point and record `profile: custom (closest: <name>)`. A profile only preselects; it never overrides the user.
- Record everything in the project's `PIPELINE.state.md` (format: `templates/PIPELINE.state.template.md`). The state file is how a later chat knows what exists.
- **Pasting is fine; passing it off as local authority is not.** Where a module gives a *paste block* (rules text for COORDINATION.md, a charter, a template), paste it, but **head the block with `Kit: <module-id> <version>`** so a later chat can tell what upstream it came from and check for drift. Project files hold the project-specific parts (names, paths, owners) and point at the kit module for the reasons.
- **No agent system in this project?** A module's agent or charter then becomes a **written role description** (a doc the owning chat follows). Steps that need an agent runtime are `N/A at deploy (no agent runtime)`; simulate the check by hand if you can.
- **Need the code from a component?** `python <kit>/tools/extract_blocks.py <component.md> --list` shows its fenced blocks; `--lang bash --index 1` prints one. Review before running; scripts are skeletons with `<PLACEHOLDERS>` to fill.

- **Scope: project-local by default.** Before installing, read `INSTALL-SCOPES.md`. Resolve `<P>` (the target project folder) and a `<SLUG>`; create `<P>\.kit\` (vendored kit copy + version stamp = the project-root marker the tools look for). Ask about each *system-wide* row (scheduled task `<SLUG>-BoardWatch`, plugin scope, coordination hub) one by one; never touch the *NEVER* list (env vars, PATH, registry, execution policy, `git --global`, pip, `~\.claude`, other projects' files).

## 1. First visit (no `PIPELINE.state.md` exists)

1. **Profile (5 questions, plain answers):**
   1. Is this solo (one chat/person) or will several chats/people work in parallel?
   2. Do you ship to other people (users, testers, a team), or is it for you only?
   3. Is there a *live environment* you must not break or write into (a game install, a prod system, a user's disk)?
   4. Does state live **outside git** (shared files, boards, ledgers, a database)?
   5. Roughly how long-lived is the project, and how bad is it to lose work or ship something broken?
2. **Preselect** from `profiles/` (solo / small-team / multi-chat-shipping). Show the user the preselected list; they edit it.
3. **Walk the catalog** (`CATALOG.md`) one **category** at a time, in this order: Multi-chat, Versioning, Quality and knowledge, Kit evolution. For each module: show the *pain question* and the one-line *skip test*, say whether the profile preselected it, offer **lite** or **full**, and take the answer (tick / not now). Ticking a category = offering all its modules ticked; the user may untick any. **An explicit tick or decline by the user always wins over the profile.**
   - If a module is `planned` (listed but has no file yet): do not improvise. Tell the user plainly what protection or capability is therefore missing (e.g. *releases have no cut checklist until `vr-release` exists*), record it in not-now with that warning, and offer to note it for the kit (Kit evolution).
4. **Resolve components:** for every ticked module install ONLY what its chosen level needs: `components_lite` at lite; `components_lite` + `components_full` at full. Install each component once; modules sharing a component do not duplicate it. In the state file mark a component `lite-subset` when only part of it was installed.
5. **Install** each ticked module (lite/full as chosen). Run its verify steps. Fix or report any failure before moving on.
6. **Write the state file** (modules + level + versions + components + the *declined / not-now* list with the date and the reason if the user gave one; grouping several declined modules on one line is fine).
7. **Report**: what is now installed, where the artifacts are, what the user should do next, and the "not-now" list so they know what they can add later.

## 2. Return visit - "I need X now" (state file exists)
1. Read `PIPELINE.state.md`. Find the module in `CATALOG.md`. If it is listed as not-now, say so and proceed.
2. Check the kit version recorded vs the current `KIT_VERSION`; mention differences that matter for this module.
3. Install as in step 5 above; update the state file (move it from not-now to installed; add the level and date).

## 3. Upgrade ("what changed in the kit since I deployed?")
Compare each installed module's recorded version to its current version (`CATALOG.md` + `CHANGELOG.md`). Show the diff in plain terms, apply only the changes the user approves, update the state file.

## 4. Export - "we built something new here, put it in the kit"
Use the **Kit evolution -> Capability intake** module (`modules/ke-intake.md`, planned). Until it exists: do not edit the kit from a project chat; hand the user a short write-up (what it is, the pain it removes, the incident, the artifact paths) to intake.

## 5. What "done" looks like for a deployment
- `PIPELINE.state.md` exists and is accurate.
- Every installed module's verify steps pass, or are marked `N/A at deploy (needs history)` (e.g. checks that need a past report or a second chat). A step you cannot run is reported, never silently skipped.
- The user knows how to add or remove a module later.
- Nothing was installed that the user did not tick.
