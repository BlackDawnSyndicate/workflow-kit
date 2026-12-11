---
name: init
description: Build a new self-contained multi-chat project (umbrella folder, orientation CLAUDE.md, lane roles, board, state tools) by interviewing the user, writing an ANSWERS.json and running the deterministic generator. Use when the user wants a dev pipeline set up for a project. On an existing project it redirects to /workflow-kit:audit.
argument-hint: "[umbrella folder path] [brief]"
---

# /workflow-kit:init - thin builder skill

The generator (`build_project.py`) does ALL deterministic work: validates the answers, derives every value you cannot ask for (contract 2.4 R1-R16), renders every template, copies `tools\` byte-exact, creates the git repos/worktrees, runs the mechanical self-checks and writes the attach-test evidence file. You only decide, ask, write ANSWERS.json, run it, and do the one reading it cannot. Never redo its work by hand. `<U>` = the umbrella folder. The built project works with this plugin deleted; nothing in it refers to the plugin.

Hard rules: nothing is written outside `<U>` except (a) the throwaway ANSWERS.json in the session scratch/temp dir (never inside `<U>`; list it in the summary) and (b) missing parent folders of `<U>`, which the generator creates only with a `create-parent-folder` preauth row. No global git/settings/env changes, nothing under `~\.claude`, no PATH/registry, no pip/npm, no scheduled task (you never register one). Always `python -P -B`. Files you write yourself: the Write/Edit tool, never shell redirects. Never hand-patch a generated file to make a check pass.

## 1. New project?
If `<U>\state\PIPELINE.state.md` exists: say it is already a workflow-kit project, offer `/workflow-kit:audit` (drift), `/workflow-kit:upgrade`, `/workflow-kit:add-module`, and stop. If `<U>` exists, is non-empty and has kit folders (`CLAUDE.md`, `.claude`, `repo`, `state`, `tools`, `wt-*`), same: audit. Any other non-empty `<U>`: list it and ask. (The generator also refuses with exit 3.)

## 2. Interview, or the brief
**Read `skills\init\INTERVIEW.md` (next to this file) first and follow it.** Ask each question (Q1-Q14) with its exact **Question** text and its option labels and descriptions VERBATIM in the question tool (inline checklist if none): never shorter, never paraphrased, never a bare Yes/No. Always offer "Chat about this"; when the user picks it or asks what an option means, answer from that question's **What this means** block, then re-ask. Say the glossary terms in the file's words. Use each block's **Sets** line for the ANSWERS.json field. Ask in small batches: `<U>` (a proposal needs the user's yes), name, purpose, the five profile questions, then the module levels, lanes, trailer. Preselect the four module levels per Q9, then let the user confirm or edit (never tick for them): solo = vr-verification lite (+ vr-state-protection lite if live env or state outside git), others n/a; small-team = mc-isolation lite, mc-coordination lite, vr-verification lite; multi-chat-shipping = mc-isolation full, mc-coordination full, vr-verification full, vr-state-protection full. Lanes: name, mode (`worktree` | `root` | `read-only`), optional subtree; ask who integrates (the one `devops` root lane), whether a `standards` owner lane is wanted, any read-only lanes (`debugger`...). Do not ask for the `visitor` lane: the generator adds it. No worktree lanes is legal; do not push isolation. Commit trailer: none unless the user names one. Asking for `full` on mc-isolation or vr-verification is fine: the generator records the degraded level itself (integrate/merge-runner/release-warden/testtube agents are not shipped); tell the user. Optional agents (backport-scout, oracle, cookbook) are not shipped: say "not installed".
**No user channel** (subagent/non-interactive): ask nothing and invent nothing. Write only what the brief states (answers keep source `brief`), set `profile_basis` to `brief` only if the brief names a profile, treat every confirm-first row as `no` unless the brief grants it, and pass a minimal answers file: the generator derives the rest and prints a `Please confirm (derived without a user channel)` bullet. A brief that asks for scheduled-task commands to be printed means `scheduler: {"authorized": "yes"}` (the generator derives the preauth row); silence means no scheduler.

## 3. Confirm-first (INSTALL-SCOPES (b)): each is asked on its own; default no
Ask C1-C4 of `INTERVIEW.md` with their exact text and option descriptions verbatim; answer "what does this mean" from the **What this means** block (the builder never registers a task; the hook only runs `project.py where`). The bullets below are the ANSWERS.json mapping:
- Initial commit (+ per-repo git identity + `git worktree add` for worktree lanes): yes -> preauth row `initial-commit`. No -> no commit; the exact commands land in Handoffs.
- Scheduled task `<slug>-BoardWatch` (needs vr-state-protection full): yes -> `scheduler: {"authorized": "yes"}`; the generator only PRINTS the `schtasks` lines, the user runs them. No -> omit (lite-alt: detection only while a session runs tripwire).
- SessionStart comfort hook in `<U>\.claude\settings.local.json`: yes -> preauth row `session-start-hook`; no -> nothing written.
- Creating missing parent folders of `<U>`: yes -> preauth row `create-parent-folder`; no -> pick an existing parent.
- `~\.claude`, plugin enablement, cross-project hub: never done; print the text if wanted.
Row `by`: `user` (said yes in chat) or `user via brief`. Default `by` is `user via brief`, so always write it explicitly.

## 4. Write ANSWERS.json (Write tool, scratch/temp dir). Samples are the canonical examples: `plugin\tests\samples\*.json`
Unknown keys are rejected (exit 2) unless they start with `_`. Required: `levels`, `lanes`. Everything else is optional.
| Field | Type / allowed values | Default when absent |
|---|---|---|
| `project_name`, `purpose`, `build_reason`, `commit_trailer` | single-line string | name: last folder of `<U>` title-cased; purpose `Workflow-kit pipeline for <name>.`; reason built from the answers; trailer none |
| `slug` | `[a-z0-9-]{1,32}` | first word of the name, lowercase, max 12 |
| `root` | string; `--out` always wins | `--out` |
| `trunk` | plain branch name | detected after git init (init.defaultBranch, else master) |
| `date` | `YYYY-MM-DD` | today |
| `profile` | must equal the profile computed from `levels` or exit 2; omit it | computed (`solo`, `small-team`, `multi-chat-shipping`, else `custom`) |
| `profile_basis` | `asked`, `brief`, `inferred` | `inferred` |
| `live_env` | single-line string; REQUIRED when `answers.live_environment` is `yes ...` | `none` |
| `levels` | object, exactly the 4 keys `mc-isolation`, `mc-coordination`, `vr-verification`, `vr-state-protection`; each `lite`, `full` or `n/a` | none (required) |
| `lanes` | non-empty list of `{name, mode, kind?, subtree?, role?}`; `name` `[a-z][a-z0-9-]{0,30}` unique, not `repo`/`state`/`tools`; `mode` `worktree`, `root`, `read-only`; `kind` `devops`, `standards`, `builder`, `readonly`, `visitor`; `subtree` builder lanes only, relative folder, no `..`; `role` single line, no `\|` or backtick | `kind` from the name (`devops`/`standards`/`visitor`), else `readonly` for read-only, else `builder`; subtree `<name>\`; role `triage / advisory`; `visitor` added if missing. Exactly one `devops` lane (root); at most one `standards` (root); a `worktree` lane needs mc-isolation lite/full |
| `integrate_installed` | `false` (`true` is rejected: the kit ships no `integrate.py`) | `false` |
| `declined` | list from the 4 modules + `qk-standards`; a declined module must have level `n/a` | `[]` (modules at `n/a` are listed anyway) |
| `scheduler` | `{authorized: yes\|no\|lite-alt, state?: unregistered-commands-printed\|registered}`; `state` only with `yes` | `lite-alt`; `yes` without vr-state-protection full is dropped with a Handoffs bullet |
| `answers` | object, keys `parallel_chats` (yes\|no), `ships_to_others` (yes\|no), `live_environment` (yes\|none), `state_outside_git` (yes\|no), `stakes` (low\|medium\|high); each string `<value> (asked\|brief\|inferred)` | `no`, `no`, `none`, `no`, `low`, source `inferred`; parallel_chats / state_outside_git derived from levels and lanes (R10) |
| `preauth` | list of `{row, by}`; `row` `initial-commit`, `git-local-identity`, `create-parent-folder`, `scheduler-commands-printed`, `session-start-hook`, each once; `by` `user` or `user via brief` | `[]` |
| `parents_created` | do not write; the generator computes it | computed |
Complete example (every user-facing field; `three-lane-standards.json` and the other samples are fuller):
```json
{"project_name": "Acme Portal", "purpose": "Customer portal for Acme.", "slug": "acme", "trunk": "master", "date": "2026-10-13",
 "profile_basis": "asked", "live_env": "production Acme database", "commit_trailer": "Co-Authored-By: X <x@y>",
 "levels": {"mc-isolation": "full", "mc-coordination": "full", "vr-verification": "full", "vr-state-protection": "full"},
 "lanes": [{"name": "devops", "mode": "root"}, {"name": "standards", "mode": "root"},
           {"name": "api", "mode": "worktree", "subtree": "api\\"}, {"name": "debugger", "mode": "read-only", "role": "triage / advisory"}],
 "integrate_installed": false, "declined": [], "scheduler": {"authorized": "yes"},
 "answers": {"parallel_chats": "yes (asked)", "ships_to_others": "yes (asked)", "live_environment": "yes (asked)",
             "state_outside_git": "yes (asked)", "stakes": "high (asked)"},
 "preauth": [{"row": "initial-commit", "by": "user"}, {"row": "create-parent-folder", "by": "user"}]}
```
Minimal (`minimal-brief.json`; JSON `\\` is one backslash):
```json
{"levels": {"mc-isolation": "lite", "mc-coordination": "lite", "vr-verification": "lite", "vr-state-protection": "lite"},
 "lanes": [{"name": "devops", "mode": "root"}, {"name": "web", "mode": "worktree"}, {"name": "debugger", "mode": "read-only"}]}
```

## 5. Run the generator
`python -P -B "${CLAUDE_PLUGIN_ROOT}\generator\build_project.py" ANSWERS.json --out <U> [--git none|init|commit] [--dry-run]`. Flags: `--out` (required, the umbrella), `--git` (default `init`: repos + settings, commit only with the `initial-commit` row; `commit` forces it, `by: user`, use only if the user said yes; `none` no git), `--dry-run` (validate and print the plan, writes nothing; run it first when unsure), `--plugin-root DIR` (rarely needed).
**Locating it.** It is UNVERIFIED that `${CLAUDE_PLUGIN_ROOT}` expands inside skill text. If that string shows up literally, or the file does not exist: ask the user for the plugin folder, or Glob (read-only) for `.claude-plugin\plugin.json` under `~\.claude\plugins\cache` and under the `--plugin-dir` path the session was started with; use the folder whose plugin.json has `"name": "workflow-kit"` (several versions: ask which). Never guess a path. The folder holds `generator\`, `templates\`, `tests\`. Python must be 3.11+.
**Exit codes (read stderr; show the user the relevant lines):**
- 0 built, all self-checks PASS: go to step 6.
- 1 a self-check or git step FAILED: show the FAIL line(s) (also written into the attach-test file) and stop. Do not patch generated files, do not re-run into the same folder (it is non-empty), do not continue to steps 6-7. Tell the user the folder may be partial; they delete it (you never delete) or pick a new path after the cause is fixed.
- 2 bad input, nothing written: show every listed problem, fix ANSWERS.json (or ask the user, e.g. a missing parent folder needs their yes), re-run. Never loosen an answer just to pass.
- 3 `<U>` already holds a project or kit files: say so, offer `/workflow-kit:audit`, stop. Never re-run, never delete.

## 6. Independent check
`python -P -B <plugin>\tests\build_check.py <U>` (read-only; never copy it into the project). If `tests\` is unreachable, the generator's own self-check output is the evidence; say so. Any FAIL: report, stop, same rules as exit 1.

## 7. Cold document-only reading (the judgement is yours; the write is the generator's)
Read `<U>\CLAUDE.md` and nothing else (not the contract, not this skill's knowledge). Answer the 11 questions of the table in `<U>\state\evidence\attach-test-<date>.md` from it alone. NEVER use Edit (or any write) inside the project for this: with the Write tool, write `READING.json` to the session scratch/temp dir (never inside `<U>`; list it in the summary): `{"Q1": {"answer": "yes", "where": "section 1"}, ..., "Q11": {"answer": "no: <what is missing from CLAUDE.md>"}}`. Exactly the keys `Q1`..`Q11`; `answer` is `yes` or `no: <gap>` (one line, no `|`); `where` is `section N` or `section N, M` (required for `yes`). Then run `python -P -B "<plugin>\generator\build_project.py" --out <U> --fill-reading READING.json` (no ANSWERS.json). The generator rewrites only the marked section of the evidence file (compare-and-swap through the project's own `safe_write.py`, or an equivalent), keeps the `Reader: builder, document-only` line (this is a builder document-only reading, NOT a chat result) and every PENDING cell, and re-checks it. Exit 0: re-run `build_check.py`. Exit 2 (bad READING.json or a damaged section): fix the file and retry once. Exit 1 or any other failure: leave the section as `NOT RUN`, do not retry in a loop, do not fall back to Edit inside the project, and say in the summary that the reading was NOT RUN. A `no:` row is a gap in the templates: report it, do not edit CLAUDE.md.

## 8. Summary (always print)
Where the project is; lanes and modes; installed vs declined/degraded with the unprotected consequence; the generator's `Handoffs` block verbatim (scheduler lines to run, initial commit/worktree commands if not authorized, `Please confirm` values); files written outside `<U>` (expected: the ANSWERS.json, plus created parents). What the user must do: run the printed `schtasks` lines if they wanted the task, run the live chat half of the attach test (fresh chats in modes A-D, fill the cells), confirm the derived values, launch chats with `claude` in `<U>` or `<U>\wt-<lane>`. Next command: `python -P -B <U>\tools\project.py where`. Delete the plugin and the project keeps working.
