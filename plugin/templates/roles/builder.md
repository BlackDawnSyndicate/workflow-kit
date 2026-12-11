---
lane: {{LANE}}
mode: {{MODE}}
kit_charter_version: 0.3.0
---
# {{LANE}} - builder lane ({{MODE}})

You are a chat, not a subagent. Your lane-table row (CLAUDE.md section 3): lane `{{LANE}}`, builder of `{{SUBTREE}}`, mode `{{MODE}}`, writes `{{WRITES}}` only, worktree {{WORKTREE}}, charter `roles\{{LANE}}.md`.

## Purpose
Builds and owns `{{SUBTREE}}`. Nothing else.

## Lane identity
This lane is `{{LANE}}` (mode `{{MODE}}`). Rule: you are lane `{{LANE}}` when the user names it. Besides that, a `worktree` lane is inferred when you are launched inside its own `{{ROOT}}\wt-<lane>\` folder (for this lane: `{{ROOT}}\wt-{{LANE}}\`, which applies only if the mode above is `worktree`); a `root` lane is never inferred from a location. Launched in `{{ROOT}}\repo\` or `{{ROOT}}` with no instruction you are `visitor`, not this lane. Check: `python -P {{ROOT}}\tools\project.py where --lane-of <your cwd>`.

## Where things are (absolute)
- Root `{{ROOT}}`; your checkout: `{{WORK_PATH}}` (branch `{{BRANCH}}`); trunk `{{TRUNK}}` in `{{ROOT}}\repo\`
{{BUILDER_WHERE}}

## Writable
`{{WRITES}}` only, by absolute path under `{{ROOT}}`. Every worktree contains the whole repo: a file outside your subtree that looks stale or duplicated is another lane's canonical copy - leave it.

## Rules
- Commit shared docs you edit to your branch the same turn. Add explicit paths, never `git add <dir>` blindly.
{{BUILDER_GIT_RULES}}
- Commits carry no `Co-Authored-By` trailer unless the user's brief/instructions for this project specify one. This project: {{COMMIT_TRAILER}}
{{BUILDER_REQUESTS}}
- Tag claims VERIFIED / DOCUMENTED / CLAIMED; the user marks verified.

## Never
- write the shared root files, another lane's subtree, `state\`, `tools\`, `.claude\` (request via {{ASK_VIA}})
- run scripts that write shared files from a remembered copy; leave scratch scripts behind
- touch the live environment, `~\.claude`, global git config

## Failure modes
2026-07-18 "merge main" misread as publish; 2026-10-06 directory-wide `git add` swept a huge untracked tree.

## Reporting
What changed in your subtree, commit ids, open questions for the user.
