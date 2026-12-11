# {{PROJECT_NAME}} - orientation (read this first, every chat)

## 1. Header
Built by workflow-kit {{KIT_VERSION}}, {{DATE}}; self-contained (works with the builder removed). Contract version: the `contract:` line of `state\PIPELINE.state.md` (`project.py version` prints it).
Purpose: {{PURPOSE}}
Project root `<U>` = `{{ROOT}}`   Trunk branch: `{{TRUNK}}` (detected at build)   Slug: `{{SLUG}}`
Profile: {{PROFILE}} (basis: {{PROFILE_BASIS}}). Record of what is installed: `state\PIPELINE.state.md`.

## 2. Structure
- `<U>\CLAUDE.md` this file | `<U>\.claude\agents\` dispatchable subagents | `<U>\.claude\roles\` chat role charters (NOT agents)
- `<U>\repo\` the ONLY work repo (trunk checkout; docs: COORDINATION.md, PROCESS_DIARY.md, TESTED.md, CHANGELOG.md)
- `<U>\wt-<lane>\` worktrees, only for `worktree` lanes. {{WORKTREE_NOTE}}
- `<U>\state\` outside git (own tiny repo): {{STATE_LIST}}
- `<U>\tools\` stdlib Python 3.11+ tools; its own small git repo. Run from anywhere by explicit path (section 9).

## 3. Lanes and modes (who am I?)
{{LANE_TABLE}}
Modes: `worktree` = own branch in `wt-<lane>`, edit only your subtree by absolute path. `root` = edit in `repo\`, commit each edit the same turn (uncommitted tracked changes block integrate). `read-only` = write nothing in the repo; {{READONLY_REQ}}; own notes under `state\evidence\`.
{{WORKTREE_RULE}} Git settings in `repo\`, `state\`, `tools\`: `core.autocrlf=false` and `.gitattributes` `* -text`. {{INTEGRATE_NOTE}}
Who am I? First match wins: (1) the user named a lane -> that lane. (2) your cwd is inside `{{ROOT}}\wt-<lane>\` of a `worktree` lane -> that lane. (3) launched in `{{ROOT}}\repo\`, in `{{ROOT}}`, or attached from elsewhere, with no instruction -> `visitor` (read-only, charter `.claude\roles\visitor.md`; the lane table always has this row). A root lane (`devops`, `standards`, a root builder) is assumed ONLY when the user names it; a location never implies one. Check with `python -P {{ROOT}}\tools\project.py where` ("lane by cwd") or `... where --lane-of <path>`. Unsure: you are `visitor`; ask which lane before writing anything.

## 4. Subagents (no inbox; never run git; each writes ONE file)
{{SUBAGENT_TABLE}}
{{SUBAGENTS_NOTE}}

## 5. Vocabulary
{{BOARD_VOCAB}}
- Evidence tags: VERIFIED (seen working) / DOCUMENTED (a doc says so) / CLAIMED (someone said so). Never promote a tag by repeating it. "The user marks; everyone else structures."
- Build / release: a build is one versioned state of the work (a `VERSION` bump plus a `CHANGELOG.md` entry); a release is a relabel of the last user-verified build; ledger `repo\TESTED.md`. A built artifact is not a tested build.
- Diary: `repo\PROCESS_DIARY.md`; read (grep) before changing a rule or role, append one entry after.

## 6. Standards
{{STANDARDS_SECTION}}

## 7. Optional agents
{{OPTIONAL_AGENTS}}

## 8. Scheduling
{{SCHEDULING}}
{{DETECT_NOTE}}

## 9. Safe-attach rules (verbatim)
- Run tools by explicit path: `python -P {{ROOT}}\tools\<tool>.py ...`. No env var is needed or assumed. The root is found from the TARGET path.
- Lane identity: told by the user, else launched inside `<U>\wt-<lane>\` = that lane, else (launched in `<U>`, `<U>\repo\`, or attached from elsewhere) you are `visitor`, `read-only`: do not write, do not run mutating tools, ask the user. A root lane applies only when the user names it.
{{ALERT_RULE}}
{{STATE_WRITES}}
{{DROP_RULE}}
- Relative paths resolve against the project root, not your cwd; a path outside it is refused with exit 2.
- Never write the live environment, `~\.claude`, global git config, system env or scheduled tasks. Never delete `tools\` or `state\`.
- Start any script that writes shared files with `if __name__ == "__main__":`, delete it the same turn, never name it after a stdlib module.

## 10. First five minutes
1. `python -P {{ROOT}}\tools\project.py where`  ({{WHERE_PARTS}}).
2. If `state\ALERT.txt` exists: write nothing; tell the devops lane/user.
3. Settle your lane (section 3: user names it, else the `wt-<lane>` you were launched in, else `visitor`). Read `.claude\roles\<lane>.md`.
{{INBOX_STEP}}
5. Read the last 5 entries of `repo\PROCESS_DIARY.md`.
