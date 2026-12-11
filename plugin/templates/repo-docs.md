# Small repo docs the builder writes (lite verification module). Each block = one file; substitute placeholders. `.gitattributes` is written byte-identical into repo\, state\ and tools\ (before any commit); also set `core.autocrlf=false` locally in each.

=== TESTED.md ===
# TESTED - known-good ledger
Writer: {{INTEGRATOR}}. A row is added only when the user says "I tested version X and it works". Released code == a tested dev build.

| Version | Date | Verified by | What was exercised | Notes |
|---|---|---|---|---|

=== CONTRIBUTING.md ===
# Contributing to {{PROJECT_NAME}}
Read `..\CLAUDE.md` first. Every build bumps `VERSION` and adds a `CHANGELOG.md` entry. Only the user marks a build verified (`TESTED.md`). Edit only your lane's subtree; commit shared docs the same turn.

=== CHANGELOG.md ===
# CHANGELOG
## 0.0.1-dev.1 - {{DATE}}
- Project scaffolded by workflow-kit {{KIT_VERSION}}.

=== VERSION ===
0.0.1-dev.1

=== STANDARDS.md ===
# STANDARDS - ratified conventions
Owner: {{STANDARDS_OWNER}}. Edit only through the owner; append conventions as: id, rule, reason (dated), lanes bound.

=== .gitattributes ===
* -text

=== .gitignore (repo\) ===
__pycache__/
*.pyc
dist/

=== .gitignore (state\) allowlist ===
*
!.gitignore
!.gitattributes
!BOARD_ARCHIVE.md
!BOARD_ARCHIVE_FULL.md

=== .gitignore (tools\) allowlist ===
*
!.gitignore
!.gitattributes
!*.py
!MANIFEST.json
__pycache__/
