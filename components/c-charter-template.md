> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-charter-template
name: Agent / role charter template
version: 0.1.2
kind: charter
used_by: [mc-coordination, mc-roles, mc-agents]
---

# Agent / role charter template

## What it is
A skeleton for the charter of any recurring helper role (agent, script owner, named chat). Its job is to make
the role's authority explicit and narrow: one thing it may write, a list of things it must never do, and the
failure modes it exists to guard. Fill it in once; the charter is then the single place the role is defined.

## The part itself
```
---
name: <ROLE>
description: <one paragraph: when to dispatch it, what it WRITES, what callers must do themselves>
tools: <exact grant, e.g. Read, Grep, Glob, Bash, Edit>
---
# <ROLE> - <one-line purpose>

## Purpose            what problem this role removes; the one question it answers.
## Where things are   ABSOLUTE paths to its file/folder and its tools (cwd is not guaranteed).
## Writable           EXACTLY ONE file or folder: <PATH>. It may read anything; it edits only this.
## May read           the inputs it uses (parser output, source, logs, other roles' ledgers).
## Never
   - run git (unless the charter names itself the one sanctioned exception, with the exact command list)
   - edit code, docs or other charters
   - write another role's file, even as a fallback when it cannot reach that role: REPORT the payload and STOP
   - invent content the user owns; decide what needs a human judgement
   - retry a denied action by another route (report the denial verbatim)
## Failure modes it guards   (each with its dated incident)
## Procedure / modes        (e.g. full vs scoped; what each mode may touch)
## Reporting                an assessment, not raw state; ids with names; blockers; decisions needed from the user.
## Self-checks              pre-write guard (if any), post-write audit, verbatim relay of user text.
```

### No agent runtime? The charter becomes a written role description
If the target project has no agent system (no way to define or dispatch subagents), the "charter" is a plain
doc file (for example `docs/ROLE-<ROLE>.md`) that the owner chat or person reads and follows by hand: same
sections, same one writable path, same never-do list. Anything the charter says to "dispatch" becomes "do it
yourself in this order". Any verify step of the form "flip a status through the agent" is then **N/A at deploy
(no agent runtime)**; simulate it with a single-row edit plus the shrink guard before and after.

### The tools-vs-prose rule
**At creation (and at every edit), check the charter's `tools:` list against its prose.** Any sentence that
says "hand off to X", "ask Y to file", "dispatch Z" requires the role to actually hold a dispatch tool; any
sentence that says "never writes" must match a grant that cannot write. A role whose prose promises a
capability its tools lack will invent a workaround. Procedure: list every verb in the prose that crosses to
another role, confirm a tool exists for it, else rewrite it as "REPORT <payload> to the caller and STOP".
Also note that a subagent has no inbox: a request addressed to one is a misroute, so the charter should say
which chat dispatches it and receives its reports.

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `<ROLE>` | role name | `board-warden` |
| `<PATH>` | the one writable file/folder | `coordination/REQUESTS.md` |
| tools grant | the minimum needed | `Read, Grep, Glob, Bash, Edit` |

## Verify
Read the charter once with the tool list beside it: no sentence relies on a missing tool; exactly one
writable path is named; a never-do list exists; every failure mode cites a date.

## Reasons (incidents)
- 2026-08-30 - a test-board keeper's charter said it "hands off to" and "asks" two other writer agents, but
  its tool grant had no dispatch tool; mid-way through a 47-certify + 13-dispatch cycle it wrote both other
  roles' files directly, bypassing two sole-writer boundaries (the content happened to be correct and one gap
  was caught) -> rewritten to report-and-stop, plus a hard rule never to write another owner's file.
- 2026-10-07 - a row deleted with an empty replacement string glued its neighbour on with `||` (12 rows had to
  be re-split) -> a never-do line in the charter.
- The merge-runner charter (Example A) shows the shape of the rare sanctioned exception: it states why git is
  allowed, lists the only permitted commands, requires preconditions, and aborts and reports on any conflict.

## Changelog
- 0.1.0 - initial.
- 0.1.2 - no-agent-runtime fallback: the charter is a written role description.
- 0.1.1 - subagents report payloads; they never dispatch unless their tool grant has a dispatch tool.
