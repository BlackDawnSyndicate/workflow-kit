# workflow-kit plugin (builder, 0.3.0-pilot)

The plugin only BUILDS and maintains projects. A built project is self-contained (`BUILT-PROJECT-CONTRACT.md` at the kit root): delete this plugin and the project keeps working.

## How it works
- The skills are THIN. `/workflow-kit:init` decides whether the project is new, interviews the user (or takes a brief), asks each confirm-first row, writes an `ANSWERS.json`, runs the generator, runs the checks and does the one reading the generator cannot (the builder's document-only reading of the 11 attach-test questions). `audit`, `upgrade` and `add-module` work from the project's own stamp.
- The generator does ALL the deterministic work: `generator\build_project.py` validates the answers (contract 6.1), derives every missing value (contract 2.4 R1-R16, in `kitgen.py`), renders every template, copies `tools\` byte-exact, creates the git repos/worktrees, runs the mechanical self-checks for real and writes their results into `state\evidence\attach-test-<date>.md`. Shared tables live only in `generator\data\kit.json`. Exit codes: 0 built, 1 self-check/git failure, 2 bad input (nothing written), 3 `<U>` already holds a project (use `/audit`).
- The answers schema is documented in `skills\init\SKILL.md` (field table, complete and minimal example); `tests\samples\*.json` are the canonical examples.

## Layout
- `.claude-plugin\plugin.json` manifest (`name` only required field)
- `skills\init|audit|upgrade|add-module\SKILL.md` -> `/workflow-kit:init`, `:audit`, `:upgrade`, `:add-module`
- `generator\` `build_project.py` (CLI), `kitgen.py` (validate, derive, render), `render_diff.py` (upgrade report: re-renders an existing project with the current generator into a temp folder and diffs it; writes nothing into the project), `data\kit.json` (shared tables, incl. the tool lists per module and the `not installed` phrase pattern)
- `templates\` everything the generator copies into a project: `CLAUDE.md` (orientation, <= 120 lines), `roles\`, `agents\board-writer.md`, `snippets\`, `COORDINATION.md`, `PIPELINE.state.md`, `PROCESS_DIARY.md`, `state\`, `project-README.md`, `repo-docs.md`
- `templates\tools\` the stdlib-only Python tools + `MANIFEST.json` (hashes)
- `tests\` `test_tools.py`, `test_generator.py`, `test_skill_refs.py`, `render_check.py`, `build_check.py`, `make_manifest.py`, `samples\`

## Not in the plugin, by design
- Anything a project needs at run time: tools, state, charters, orientation all live in the project. Nothing depends on `${CLAUDE_PLUGIN_ROOT}` or `${CLAUDE_PLUGIN_DATA}` (data dir may hold disposable builder caches only).
- A hook or settings file: plugin `settings.json` honors only `agent`/`subagentStatusLine`; the optional project hook is written into the project by the generator only with the `session-start-hook` preauth row.
- A root `CLAUDE.md` (the orientation file belongs to each project, not the plugin).
- Scheduled tasks: plugins cannot create them; the generator only prints the `schtasks` lines for the user to run.
- A post-install step: there is no hook; the first action is the user running `/workflow-kit:init`.
- Plugin agents would be namespaced `workflow-kit:<agent>`; none is shipped because project agents must live in the project.

## Develop
`claude --plugin-dir <root>/workflow-kit/plugin` loads the plugin for one session; `/reload-plugins` after edits. Validate the manifest with `claude plugin validate` if available. It is UNVERIFIED that `${CLAUDE_PLUGIN_ROOT}` expands inside skill text; `skills\init\SKILL.md` documents the fallback (ask the user, or Glob for `.claude-plugin\plugin.json`).

### Windows desktop app: finding `claude.exe` for `--plugin-dir`
The `claude.exe` bundled with the desktop app is usually NOT on `PATH`. The MSIX-packaged app redirects writes under `AppData`, so the real binary lives under the package's own folder, not under `%APPDATA%`:
`%LOCALAPPDATA%\Packages\<Claude package>\LocalCache\Roaming\Claude\claude-code\<version>\<hash>\claude.exe`
Find it (PowerShell):
```
Get-ChildItem "$env:LOCALAPPDATA\Packages" -Directory -Filter "*Claude*" |
  ForEach-Object { Get-ChildItem (Join-Path $_.FullName "LocalCache\Roaming\Claude\claude-code") -Recurse -Filter claude.exe -ErrorAction SilentlyContinue } |
  Sort-Object LastWriteTime -Descending | Select-Object -First 3 FullName, LastWriteTime
```
Then, from a fresh empty test folder (never from a real project):
```
mkdir D:\scratch\demo-proj-test; cd D:\scratch\demo-proj-test
& "<full path printed above>" --plugin-dir <root>/workflow-kit/plugin
```
The first launch asks you to log in. The bundled copy updates itself, which changes `<version>\<hash>` and therefore the path: re-run the `Get-ChildItem` after an app update.

## Run the generator directly (testing)
`python -P -B plugin\generator\build_project.py ANSWERS.json --out <U> --git commit` (add `--dry-run` to validate and print the plan only; `--git none|init|commit`, default `init`). `<U>` must not exist or be empty of kit files. Example answers: `plugin\tests\samples\*.json`. `python -P -B plugin\generator\build_project.py --out <U> --fill-reading READING.json` fills the optional document-only reading section of an already built project (no ANSWERS.json; used by init step 7 so the skill never edits inside the project).

## Test (all stdlib, run from the kit root; every command `python -P -B`)
- `plugin\tests\test_tools.py` the shipped tools
- `plugin\tests\test_generator.py` builds every sample with `--git commit`, runs `build_check`, checks determinism, exit codes 2/3, nothing written outside the temp dir
- `plugin\tests\test_skill_refs.py` skills and contract only reference real generator flags, sample files and defined `init step N`; SKILL.md stays under 200 lines
- `plugin\tests\render_check.py plugin\tests\samples\*.json` renders each sample in memory and checks the result
- `plugin\tests\build_check.py <U>` read-only verification of a built project
- `plugin\tests\make_manifest.py --check` the tool hashes in `templates\tools\MANIFEST.json` are current (run `make_manifest.py` after editing a tool)
Manual end-to-end: `/workflow-kit:init D:\scratch\demo-proj` with a small brief; delete or rename the plugin dir and confirm the project does not mention it; run the live chat half of the attach test (`BUILT-PROJECT-CONTRACT.md` section 8: modes A-D, 11 answers, no hints); re-run `/workflow-kit:init` on the same folder: it must detect the project and offer `/audit`. Record results in `<U>\state\evidence\attach-test-<date>.md`.

## Unverified
`${CLAUDE_PLUGIN_ROOT}` expansion inside skill text; agent discovery for `<U>\.claude\agents` from worktrees and attached folders; ancestor `CLAUDE.md` auto-load for chats launched in `repo\` or `wt-*`; hooks firing inside subagents.
