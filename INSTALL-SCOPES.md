# INSTALL-SCOPES - what the kit touches, and where

Rule: **the kit installs fully project-local by default.** Anything outside the project folder is listed here, is
**confirm-first** (ask the user, wait for a yes, record the answer in `PIPELINE.state.md`), and has an uninstall step.
`<P>` = the project root (the folder holding `.kit\`); `<SLUG>` = a short unique project slug (e.g. `dumn1`).

## How tools find the project (no hardcoded paths)
Every kit tool resolves `<P>` as: `--project-root` > env `KIT_PROJECT_ROOT` > nearest ancestor of the cwd (then of the
script) that contains a `.kit\` folder. A relative path is resolved against `<P>`; a path **outside** `<P>` is refused
(exit 2). The env var is set only per project (see (a), `settings.local.json`), never globally.

## (a) PROJECT-LOCAL - the default, no confirmation beyond the normal install questions
| What | Where | Notes |
|---|---|---|
| Tools (`safe_write.py`, `board_apply.py`, `run_once.py`, `scratch_audit.py`, `tripwire.py`, `guard.sh`, parsers) | `<P>\tools\` | stdlib-only Python |
| Shared state: boards, archives, ledgers, snapshots, `WRITE_LOG.jsonl`, `ALERT.txt`, `evidence\` | `<P>\state\` (or the board folder you name inside `<P>`) | outside git by design; archive files in a tiny local git repo inside it |
| Agents / charters | `<P>\.claude\agents\` | project-level agents are visible only to sessions rooted in this project |
| Project settings | `<P>\.claude\settings.local.json` - `env` (`KIT_PROJECT_ROOT`, `CLAUDE_WHO`, `PYTHONSAFEPATH=1`) and a `SessionStart` hook that prints `state\ALERT.txt` / runs `tripwire.py` | per-project file; **confirm-first** only because it is a settings change (START-HERE) |
| Vendored kit copy + version stamp | `<P>\.kit\` : `KIT_VERSION` (the version copied), `VERSION-STAMP` (date, profile), `watched.txt`, `live_paths.regex`, `hub.md` (only if a hub is configured) | the project never reads `<root>/workflow-kit` at run time; upgrade = diff `.kit` against the kit |
| Project state record | `<P>\PIPELINE.state.md` | what is installed |
| Git config | **per-repo only**: `git -C <repo> config ...` (identity for the archive repo, `safe.directory <that repo path>` if git complains about ownership) | never `--global` |
| Worktrees | inside `<P>` (e.g. `<P>\wt\<lane>`) | see `mc-coordination` Topology |

## (b) SYSTEM-WIDE - each one needs an explicit yes, recorded, with its uninstall
| What | Why it is system-wide | Lite alternative (no confirmation needed) | Install / uninstall |
|---|---|---|---|
| **Windows scheduled task `<SLUG>-BoardWatch`** (snapshot every 4 h, tripwire every ~5 min) | the Task Scheduler namespace is one per user/OS: two projects using the same task name overwrite each other; it runs outside any session | run `tripwire.py` and `guard.sh snapshot` from the project's SessionStart hook (and by hand before big writes); detection then happens only while a session is open | register per `c-snapshot-guard` (task action sets `KIT_PROJECT_ROOT=<P>` explicitly); remove: `Unregister-ScheduledTask -TaskName <SLUG>-BoardWatch -Confirm:$false`. Verify the name is unused first: `Get-ScheduledTask <SLUG>-BoardWatch` should fail. A cron entry on Linux/macOS is the same class. |
| **Anything under `~\.claude`** (user-level agents, settings, `CLAUDE.md`, memory) | shared by every project and every session of this user | - | **The kit NEVER writes there.** If a user-level change is wanted, the chat prints the exact text and the user applies it. |
| **Plugin enablement** | plugins can be enabled at user, project or local scope | - | enable at **project scope only** (`<P>\.claude\settings.json`), never user scope; list any plugin in the state file |
| **Cross-project coordination hub** (a shared directory two or more projects point at; see `mc-coordination` Topology) | a folder outside `<P>` that several projects read and write; the one place a project's writes can land outside it | skip the hub: each project keeps its own board and the user relays between projects | choose the hub path, write it in each project's `.kit\hub.md`, hub board writes run the same tools with an explicit `--project-root <hub>` (the tools stay confined to whichever root they are given; there is no "outside" escape hatch); uninstall = delete `.kit\hub.md`, the hub folder is left untouched |

## (c) NEVER - the kit does not do these, even if a module step seems to need it
- Set **system or user environment variables**, edit **PATH**, or touch the **registry**.
- Change the PowerShell **execution policy** (the `-ExecutionPolicy Bypass` in the task recipe is a one-process argument of that command only).
- Write **`git config --global`** (or `--system`). Note: the Example A project set a global `safe.directory '*'` once as a fix for fresh worktrees; that is a security weakening, a past project decision. **Do not copy it** - use `git config --local safe.directory <repo>` in that repo.
- **pip / npm installs.** Tools are Python **stdlib only**. Python >= 3.11 recommended (`python -P` and `PYTHONSAFEPATH`); on Python 3.8-3.10 use `python -I` instead. `scratch_audit.py` needs >= 3.10.
- Write **another project's files** (any path outside `<P>`, except an approved hub): the tools enforce this by refusing paths outside the project root.
- Scan other projects' scratch folders: `scratch_audit.py` is project-scoped unless `--all-projects` is passed explicitly, and it will not rename (`--quarantine`) outside the project without `--all-projects --confirm-outside-project`.

## Install-time checklist (the deploying chat runs this and records the answers)
1. Resolve `<P>` and `<SLUG>`; check no `<P>\.kit` conflicts with an existing install.
2. Install everything in (a). Verify: a tool run from a subfolder finds the root; `safe_write.py sha ..\..\elsewhere\x` is refused.
3. For each row of (b): ask, record `yes / no / lite-alternative` in `PIPELINE.state.md` with the date.
4. Confirm nothing in (c) was needed. If a module step demands one, stop and ask.
5. Report: files written outside `<P>` (expected: none unless (b) rows were approved), and the uninstall commands.
