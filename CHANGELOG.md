# workflow-kit changelog

## 0.4.0-pilot, standards, libraries and board closure rules (2026-12-11)
- Source: the Example Family B family (`modding/example-family-b`): its `STANDARDS.md` process and registry, the `oracle/` and `cookbook/` libraries, and the board charter closure rules.
- New `modules/qk-standards.md` 0.1.0 (pilot): the standards process and ratification. Lite = `c-standards-registry` only; full adds a steward charter, a read-only sweep and a commit-time check.
- New `components/c-standards-registry.md` 0.1.0: process DETECT -> INTAKE -> RATIFY -> APPLY -> PROPAGATE -> ENFORCE, the `C-NNN` entry format, the one-home rule, and the `D-NNN` drift backlog. Rules 6-7: record what was already practised; supersede by entry.
- New `templates/STANDARDS.template.md`: scaffold with the process, a format example and five generic example conventions taken from Example B (C-001 one home, C-002 tiered versions, C-003 public API doc, C-004 bounded side files, C-005 adversarial vetting, C-006 released-id changes). The examples are Example B rules to be replaced.
- New `modules/qk-libraries.md` 0.1.0 (pilot) and `components/c-library-charter.md` 0.1.0: the capture and consult charter for a bug or shape library (layout, required fields, rules 1-7). Lite = charter + `c-evidence-tags`; full adds the sole-writer role per library.
- Board: rules 13-15 added to `templates/REQUESTS.template.md` and `plugin/templates/state/BOARD.md` (questions close from the asker, other chats' rows are never closed by others, interlinking both ways). Source: Example B C-002 closure rules, recorded 2026-11-03 and 2026-11-05.
- CATALOG: `qk-standards` and `qk-libraries` planned -> pilot; components INDEX lists the two new components.
- `plugin` version 0.4.0-pilot to match KIT_VERSION. The generator is NOT changed: it does not yet install the new modules or the library and steward charters; those are installed by hand from `modules/`.
- New `tools/project_builder.py` (stdlib): `list` shows the sample briefs; `build BRIEF.json --out <U>` or `build --sample NAME --out <U>` runs the generator (`plugin/generator/build_project.py`) with the generator's own exit codes. It is a front only; validation and building stay in the generator. Verified: list, dry-run (writes nothing), a real build with `--git none`, and an unknown sample refused with exit 2.
- Not ported (candidates for later): Example B `board_links.py` (interlink checker), `board_viewer.py`, the changelog writer and the domain ledgers (history man, quartermaster, layout master, art director, omen keeper), which are game-specific and fail the generalize-before-store test (KE-P2).

## 0.3.0-pilot, project generator (2026-10-13)
- `/workflow-kit:init` is now a THIN skill (8 steps, under 100 lines): decide new vs existing, interview or brief, confirm-first, write ANSWERS.json (schema documented in the skill), run `build_project.py`, run `build_check.py`, fill the builder document-only reading, print Handoffs. The old hand-execution steps 3-8 and its placeholder table are gone (the generator is the single source). New `tests/test_skill_refs.py` keeps skills, contract and generator `--help` in agreement. Contract 2.8 states the skill is thin.
- New `plugin/generator/` (`build_project.py`, `kitgen.py`, `data/kit.json`): init steps 3-8 as one deterministic program; `render_check.py` is now a thin harness over its render function and `build_check.py` reads the same `kit.json` (the duplicated degraded/vocabulary/tool tables are gone). New `plugin/tests/test_generator.py`; samples `declined-isolation-single-repo`, `many-lane-degraded-registered`, `minimal-no-preauth`.
- Contract 2.4 R9/R10 changed (finding 4): `parallel_chats` is derived yes only when mc-isolation is full, or lite with a worktree lane, or more than one WRITING lane exists (mc-coordination full alone no longer implies it; read-only lanes do not count); `state_outside_git` is derived yes whenever the board is installed or vr-state-protection is full. BUILD_REASON is built from the final answers.
- Findings 1-3 and 5 fixed in the templates: isolation text chosen by kind (declined / single / worktrees, snippet files under `templates/snippets`), no `degraded` integrate note and no "chats coordinate through <trunk>" without worktree lanes; CLAUDE.md section 8 states that nothing is watching until the user registers the task (new `registered` form); section 6 without a standards lane no longer points at the builder-side add-module; MECHANICAL_RESULTS bullet when no worktree lane exists; declined modules listed as `n/a` in `level_by_module`; document-only-reading cells may read `yes (section 2, 3)`; PROCESS_DIARY no longer says "no commit yet" after a commit; root builder charters no longer talk about branches.

## 0.2.1-pilot (2026-10-09) - project-local install
- New `INSTALL-SCOPES.md`: project-local default; system-wide rows (scheduled task `<SLUG>-BoardWatch`, `~\.claude` never, plugin scope, coordination hub) confirm-first; NEVER list (env/PATH/registry/execution policy/git --global/pip/other projects' files).
- Tools in `c-safe-write` 0.1.1, `c-scratch-hygiene` 0.1.1, `c-snapshot-guard` 0.2.1: all paths derive from `--project-root` / env `KIT_PROJECT_ROOT` / nearest `.kit/`; paths outside the root refused; no hardcoded paths. `scratch_audit` scans only the project's own session scratch dirs (`--all-projects` opt-in; `--quarantine` outside the project needs `--confirm-outside-project`). `tripwire` watch list in `.kit/watched.txt`; `run_once`/`scratch_audit` live regex in `.kit/live_paths.regex`.
- `mc-coordination` 0.3.0: Topology section (lanes within one project; optional coordination hub for coupled projects, what does not work across projects) + two-lane smoke scenario. `vr-state-protection` 0.1.1.
- Sandbox-tested 2026-10-09: stale expect-sha refused (3); outside-root refused (2); scratch_audit flags the project's shadow `copy.py`, ignores another project's; quarantine+all-projects refused; tripwire id-regression fires; two-lane board exchange with tripwire quiet. UNTESTED: live agents/SendMessage/verbatim relay, worktree agent discovery, scheduled task, SessionStart hook.

## 0.2.0-pilot (2026-10-09) - safety seeds
- New module `vr-state-protection` 0.1.0 (Versioning): lite = live-environment rule + compare-and-swap writes + scratch-script hygiene (rules);
  full = snapshot/shrink guard + tripwire + `safe_write` + edit specs + `run_once` + scratch audit + session alert hook + `PYTHONSAFEPATH`.
- New components `c-safe-write`, `c-scratch-hygiene`, `c-live-env-rule` (0.1.0); `c-snapshot-guard` 0.2.0 adds the tripwire (known-bad hash,
  id regression, hash chain) and records that the line-count shrink guard is blind to a stale-copy restore.
- Source: the 2026-09-26 / 2026-10-08 board overwrites, root cause 2026-10-09 (a leftover `copy.py` shadowing the stdlib, undetected ~25 h).
  Code generalized from the tested Example A tools; `tripwire.py` is a new Python port of the PowerShell tripwire, sandbox-tested.
- Pairings/profiles: `mc-coordination` 0.2.2 and `vr-verification` 0.2.2 point at it; profiles preselect it (solo/small-team conditionally, multi-chat-shipping yes).

## 0.1.0-pilot (2026-10-08)
- Skeleton: README, START-HERE, CATALOG, 4 category files, 3 profiles, MODULE / COMPONENT / PIPELINE.state templates, components index.
- Structure decisions (user, 2026-10-08): modules are the toggles, categories are groups; modules compose
  components and never depend on modules; principles ride with the category that needs them; lite/full levels;
  mechanism ladder (rule -> script -> agent); the kit grows via the Kit evolution category.
- Pilot modules: `mc-isolation` 0.2.0, `mc-coordination` 0.2.0, `vr-verification` 0.2.0 + 10 components (c-integrate-sweep and templates/REQUESTS.template.md added after acceptance round 1).
- Acceptance round 1 (2026-10-08): fidelity review = 0 blockers, ~20 should-fix, all 27 spot-checked incident dates accurate; dry-run deploy = WITH-FIXES (28 friction items). Fixes applied: modules split `components` into `components_lite` / `components_full`; Lite-needs lines; two smoke scenarios per module; exact glyphs + ASCII fallbacks; runnable parser (board.py) and snapshot guard (guard.sh) skeletons; profile-fit / planned-module / confirm-first-global-settings / N/A-at-deploy rules in START-HERE.
- Real-tool fixes found by the review (Example A monorepo, not kit): integrate.sh --dry-run no longer flushes/pushes; integrate.sh size guard for untracked files over 25 MB; tools/SETUP.md created; board-warden charter: testtube is a reporter, not a caller.

## 0.1.0-pilot, acceptance round 2 (2026-10-09)
- Fresh dry-run (full-level isolation + coordination, lite verification, trunk named `trunk`): every smoke scenario passed; ~30 polish items found.
- Polish applied: modules 0.2.1 (mc-isolation, mc-coordination, vr-verification); components c-integrate-sweep 0.1.1, others 0.1.2.
  Sweep skeleton: dry-run runs the size guard and prints 'would checkpoint, adopt and merge'; no-origin is quiet; `wc -c` instead of GNU `stat`;
  dry-run conflict line lists files. Tested by hand on a throwaway repo (clean sweep, same-line conflict abort, dirty-trunk refusal,
  size guard in dry-run and real, no fatal noise). KNOWN LIMIT (documented): dry-run tests each lane against the CURRENT trunk, so cross-lane conflicts surface only in a real run.
  Coordination: template `Board owner:`/`Board path:` lines, KEEP the comment block, snapshot scheduling is confirm-first, no-agent-runtime = written role description,
  board.py validates Urgency + whitespace-only last cell + SUBAGENTS TODO, guard.sh warns when GNU date is missing (+ python prune alt), archive repo `git init -b`.
- START-HERE: paste blocks are headed `Kit: <module> <version>`; no-agent-system rule; `tools/extract_blocks.py` helper added.
