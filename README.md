# workflow-kit

A portable, opt-in **development-pipeline kit** distilled from how the Example A 2077 modding monorepo
grew its practice (git worktrees, a cross-chat request board, standards, testing, rollback, backporting,
clean-room research). Hand it to a new chat; the chat asks which capabilities you want and deploys only those.

Think of it as a Linux distro bundle:

| Kit | Distro analogy |
|---|---|
| **Module** (`modules/*.md`) | a package - the unit you toggle on or off |
| **Category** (`categories/*.md`) | a package group / meta-package; selects its members, you can untick any |
| **Component** (`components/*.md`) | a shared library, written once, auto-installed by the modules that use it (one level deep) |
| **Profile** (`profiles/*.md`) | a task preset (solo / small team / multi-chat shipping) that preselects boxes |
| **State file** (`PIPELINE.state.md` in the *target project*) | the installed-packages database |
| **Kit version + upgrade diff** | repo release + upgrade |
| **Capability intake** | contributing a new package upstream |

## How to use it (30 seconds)

Tell a new chat: **"Read `<root>/workflow-kit/START-HERE.md` and set up a dev pipeline for this project."**
Later: **"I need a testing pipeline now"** - the chat reads the project's `PIPELINE.state.md`, finds the module, installs it.

## Layout

```
tools/project_builder.py   build a new project from a brief on the command line (no Claude needed)
START-HERE.md        the instructions a new chat follows (profile -> questions -> install -> record)
INSTALL-SCOPES.md    what is project-local, what is system-wide (confirm-first), what is never touched
CATALOG.md           every category + module: the pain question, the skip test, levels, components, status
categories/          the four groups and the principles that ride with each
modules/             one file per module (8 sections, lite + full levels)
components/          reusable parts (charters, scripts' patterns, formats)
profiles/            presets
templates/           MODULE / COMPONENT / PIPELINE.state templates
KIT_VERSION          the kit's own semver
CHANGELOG.md
```

## Design rules (why it is shaped this way)

1. **Modules never *require* modules.** They compose *components*; two modules may be strong *pairings* (a board pairs with an isolation model) and the kit says so, but ticking one never forces the other. This killed the dependency chains the first
   draft had (a board "needing" testing and rollback). A module lists the components it uses; ticking it installs them.
2. **Principles ride with the category that needs them**, they are not a global law. Single-writer binds you
   once you have shared files or several chats; snapshot-and-shrink binds you once state lives outside git.
3. **Mechanism ladder:** every role can be a written rule -> a script -> an agent. Start at the lightest rung;
   promote only when a recurring failure justifies the cost. (Our own 17-agent fleet is the *top* rung, not the start.)
4. **Lite and full levels** per module. Minimum-viable is first-class; upgrading is a prompt, not a rewrite.
5. **Pain-first questions.** Modules are chosen by the pain they remove, with a one-line skip test.
6. **The kit grows.** New capabilities built inside a project are exported back in through the
   *Kit evolution* category (intake -> generalize -> version -> changelog).
7. **Every rule carries its reason** - the dated incident that produced it, so a reader can judge whether it applies.

Status: **0.4.0-pilot** - skeleton + four pilot modules (isolation, coordination, verification, state protection) + standards and libraries (drafted 0.4.0-pilot, qk-standards and qk-libraries). See CHANGELOG.md.

## License
MIT - see [LICENSE](LICENSE).
