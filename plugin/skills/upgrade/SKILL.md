---
name: upgrade
description: Compare an existing project's tools, charters and orientation file with this plugin's current templates and propose per-file patches; the project owns its files, so locally edited files are never overwritten without confirmation. Use when the plugin has a newer version than the project's kit_version.
argument-hint: "[umbrella folder path]"
---

# /workflow-kit:upgrade - diff and propose, never clobber

The project owns every file in it. You work from the stamp in `<U>\state\PIPELINE.state.md` (`kit_version`, `tools`, `agents`, `roles`, `claude_md_sha256`, `components`) and the plugin's `${CLAUDE_PLUGIN_ROOT}\templates\` + `templates\tools\MANIFEST.json`. No `.kit\` copy exists or is needed. Start with a full `/workflow-kit:audit` pass (steps 1-3 of that skill) and stop if `state\ALERT.txt` exists.

1. **Compare versions.** Plugin version (`${CLAUDE_PLUGIN_ROOT}\.claude-plugin\plugin.json`) vs `kit_version`. Equal and all hashes match: "up to date", stop. Otherwise list the plugin's `CHANGELOG`/manifest differences in plain words.
2. **Classify each artifact** (tools, agent charters, role charters, `CLAUDE.md`, `COORDINATION.md` rule blocks headed `Kit: <id> <version>`):
   - UNCHANGED-UPSTREAM (template == stamped version): skip.
   - UNCHANGED-BY-HAND (project file hash == stamped hash, upstream changed): proposed replacement is safe; show the diff.
   - HAND-EDITED (project hash != stamped hash) and upstream changed: three-way situation (stamped base is not stored, so show project file vs new template as a diff and highlight the kit-versioned lines); the user decides per hunk. Never overwrite silently.
   - NEW upstream file: propose adding it (only if its module is installed).
   - BOARD WITHOUT ITS READER: if any request or text board exists under `<U>\state\` (a `*BOARD*.md`, or any `.md` with a `| ID |` table header; archives excluded) and `<U>\tools\board.py` is missing, propose installing `board.py` (byte-exact, hash-listed in `PIPELINE.state.md`) whatever the module level; `build_check`'s `board-reader` flags it.
   Template files with `{{PLACEHOLDERS}}`: render the new template with the project's own values (from the header and lane table) before diffing, so only real differences show. Do it with the generator: `python -P -B ${CLAUDE_PLUGIN_ROOT}\generator\render_diff.py <U>` rebuilds the answers from `PIPELINE.state.md`, re-renders into a temporary folder (never into the project) and prints per file identical / differs (trimmed diff) / only-in-new / only-in-project, and whether the project file still matches its recorded sha (`unedited locally`) or is `LOCALLY EDITED`. Exit 2 means the state could not be read.
3. **Present a plan** (table: file, class, action, risk) and ask for approval per group. Tool replacements: copy from `templates\tools\` byte-exact via Read + Write, verify against `MANIFEST.json`, then **commit in `<U>\tools\.git`** (explicit paths, per-repo identity) and update the `tools:` header hashes. Charters/CLAUDE.md: apply the approved hunks with Edit; re-run substitution check (`{{` absent); `CLAUDE.md` still <= 120 lines; update `claude_md_sha256`, `agents`/`roles` hashes.
4. **Record.** Set `kit_version` and `upgraded_on`, add a History line listing what changed and what was declined (declined items stay listed so the next upgrade re-offers them). Append a `PROCESS_DIARY.md` entry (do not commit it yourself unless the user allows; say what is uncommitted).
5. **Verify.** `project.py doctor` and `board.py audit` exit 0; `python -P -B <plugin>\tests\build_check.py <U>` (the same mechanical checks the init generator ran) still passes. Report files changed, files skipped, anything the user must commit.

Never: write outside `<U>`, touch `~\.claude` or global git config, change lane modes or add worktrees (that is `/workflow-kit:add-module` or a user decision), delete project files, or force past a stale hash.
