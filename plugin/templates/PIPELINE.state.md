# PIPELINE.state.md - {{PROJECT_NAME}}

Machine-readable header (one `key: value` per line; keep the keys). `kit_version:` must stay a plain `key: value` line near the top. The tool list is one line per tool, exactly `  - {file: <name>.py, version: 0.1.0, sha256: <64 hex>}` (listed under `tools:`); `project.py doctor` parses it. Read by `project.py`, `/audit`, `/upgrade`. The project owns this file; the integrator updates it by hand when tools, charters or lanes change. JSON values are single-line. `scheduler.state` is `none`, `unregistered-commands-printed` or `registered`; `level_by_module` may say `full (degraded: <missing items>)`; `lanes[].branch` is the trunk for root lanes and `null` for read-only lanes; `lanes` always holds a read-only `visitor` row, and every lane (and only a lane) has a charter in `roles`. `commit_trailer` is `none` or the exact trailer text the brief specified. `answers` has exactly the keys parallel_chats, ships_to_others, live_environment, state_outside_git, stakes, each `<value> (asked|brief|inferred)`; `preauth` rows are named initial-commit, git-local-identity, create-parent-folder, scheduler-commands-printed or session-start-hook.

```
contract: 1
kit_version: {{KIT_VERSION}}
built_on: {{DATE}}
upgraded_on: {{DATE}}
project: {{PROJECT_NAME}}
slug: {{SLUG}}
root: {{ROOT}}
trunk: {{TRUNK}}
commit_trailer: {{COMMIT_TRAILER_VALUE}}
profile: {{PROFILE}}
profile_basis: {{PROFILE_BASIS}}
level_by_module: {{LEVEL_BY_MODULE}}
answers: {{ANSWERS}}
scheduler: {{SCHEDULER}}
preauth: {{PREAUTH}}
lanes: {{LANES_JSON}}
agents: {{AGENTS_JSON}}
roles: {{ROLES_JSON}}
tools:
{{TOOLS_LINES}}
components: {{COMPONENTS_JSON}}
claude_md_sha256: {{CLAUDE_MD_SHA}}
```

## Installed modules
| Module | Level | Kit version | Date | Notes |
|---|---|---|---|---|
{{MODULE_ROWS}}

## Declined / not-now (add later with /add-module; never delete a row - mark it installed)
| Module | Date | Unprotected consequence |
|---|---|---|
{{DECLINED_ROWS}}

## System-wide answers (confirm-first rows)
| Row | Answer (yes / no / lite-alternative) | Who | Date |
|---|---|---|---|
{{SCOPE_ROWS}}

Files written outside the umbrella: none unless a row above says yes. Uninstall: {{UNINSTALL_NOTE}}

## Handoffs (open items the builder could not finish)
{{HANDOFFS}}

## History
- {{DATE}} - built by workflow-kit {{KIT_VERSION}} ({{PROFILE}}, basis {{PROFILE_BASIS}}).
