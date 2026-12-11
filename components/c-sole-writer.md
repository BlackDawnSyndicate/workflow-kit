> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-sole-writer
name: Sole writer (rule + owner charter)
version: 0.1.3
kind: rule
used_by: [mc-coordination, vr-verification, qk-libraries, vr-state-protection]
---

# Sole writer (rule + owner charter)

## What it is
Every shared file that two parties could edit has exactly ONE writer: a person, a role, or one designated
agent. Everyone else *asks* the writer in plain words and the writer validates and writes. The rule removes
"many hands at the wheel" as a failure cause; the charter body below is what you paste into the writer
agent (or into the written agreement, at the lite rung).

## The part itself

### The rule (lite - works as a written agreement, no agent needed)
Two flavours; pick by file type. For an append-style board (`mc-coordination` lite) use flavour B.
- **A. Strict sole writer** (the file is edited rarely or must be perfect): `<SHARED_FILE>` has one owner,
  `<OWNER>`; nobody else edits it, not even for a typo; others send the change in plain words.
- **B. Append-by-anyone, edit-by-owner** (early practice, 2026-07-18..23): ANYONE appends their own NEW row;
  only `<OWNER>` (or the addressee, for rows addressed to them) edits or closes EXISTING rows. A message
  sent to the owner is not durable filing; the row is. The full level moves to strict A (2026-07-23 mandate,
  after hand-edits malformed the file).
1. `<SHARED_FILE>` has one owner: `<OWNER>`. The owner may equal the person who publishes/integrates.
2. Under flavour A you send `<OWNER>` the change in plain English and the owner writes it to schema.
3. Reads are free and need no owner: use a script (see `c-parser-read`), never ask the owner to read for you.
4. A mass mechanical change (re-schema, find/replace across rows) is written as a SCRIPT, run once, then
   validated by the parser's audit. Judgement cases are hand-fixed afterwards.
5. At most one human tool may write besides the owner, and only if it writes to schema (escaped delimiters,
   fixed column count) and re-reads the row immediately before writing. Declare it by name, or have none.

### The charter body (full - for the writer agent; extend with `c-charter-template`)
```
You are the SOLE WRITER of <SHARED_FILE>. It is the only file you may edit.
You may READ anything you need (the parser, source, logs); "write-only" describes the one file you EDIT.

MAY WRITE   file / update / status-flip / append-note / ACK / close rows in <SHARED_FILE>, to schema.
NEVER       run git; edit code, docs or other charters; invent content the user owns; close a row that
            needs a human judgement (declined, scope dispute, "by design") - record the user's reasoning
            on the row instead; rename a filed row; rewrite someone else's note block.

HOW YOU WRITE
- FIRST locate the file and its parser by ABSOLUTE path (your cwd is not guaranteed; a relative path that
  misses does not mean the file is absent). If genuinely absent, search parents before reporting a blocker.
- Run <SNAPSHOT_GUARD> before every write; on ALERT stop, write nothing, report to <ESCALATION>.
- Re-read the target row immediately before writing (ids and statuses move fast).
- ONE row or a few rows -> the Edit tool with an exact-string replacement. NEVER a read-modify-write
  script over the whole file for a single changed row.
- A genuine bulk mechanical transform -> write a script FILE (not an inline one-liner), run it once,
  then run the parser's audit; hand-fix only the leftovers.
- After every write re-run the audit: no duplicate ids, no encoding damage, columns intact.
- If a write is DENIED by the environment: stop. Do not retry by another route (script, shell,
  other tool). Report the denial text to your caller VERBATIM and let the user re-approve.
- Never delete a table row with an empty replacement string - it can eat the newline and glue the
  next row on. Replace the row with its corrected text, or archive it as a separate step.

REPORTING  say what changed, row ids with names, and the audit result. If a harness "security
warning" is attached to your result and you know it is a false positive for your role, say so in one line.
```

### No agent runtime
Without an agent system, `<OWNER>` is a person or a chat that follows this charter body as a written role
description (see `c-charter-template`); the rules are identical, only the dispatch step disappears.

### Who may dispatch the writer
A chat (or the integrator) dispatches the writer. **Subagents REPORT a payload** (the row to file, the fact to
record) to their caller and stop; they do not dispatch the writer unless their tool grant really includes a
dispatch tool (check - see `c-charter-template`). A row may *originate* from a subagent's payload (From =
the subagent, attributed in Notes), but it is never *addressed to* a subagent: subagents have no inbox.

### Dispatch discipline for callers
- **Dispatch the writer for WRITES only** (and write-adjacent judgement: dedupe, renumber, vet a claim).
- **Reads go to the parser script directly.** An agent read pulls the whole file into a fresh context.
- A read that turns out to need a write: parser first, then dispatch the writer for just the write.
- A SECURITY-WARNING / classifier stamp on the writer's result is **environment-specific**. In our setup it
  was a known false positive for the sanctioned board editor (it edits one file and runs no git), but the
  *same* stamp on an agent that really runs git (a merge runner) is real. Judge by the agent's actual
  powers, never by a blanket "ignore warnings" habit. Phrase closing notes as board-state outcomes
  ("landed in X 0.4.1") rather than dramatized git narration - same facts, fewer trigger words. Never
  soften a genuine finding to dodge a classifier.

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `<SHARED_FILE>` | the file with a single writer | `coordination/REQUESTS.md` |
| `<OWNER>` | the person/role/agent that writes it | `board-warden` agent |
| `<SNAPSHOT_GUARD>` | pre-write shrink check (see `c-snapshot-guard`), or "none" at lite | `verify_board_integrity` script |
| `<ESCALATION>` | who is told when the guard alerts or a write is denied | the integrator chat |

## Verify
- Ask for one trivial change through the owner; confirm the file changed and the parser audit is clean.
- Read the owner's charter: it names exactly one writable path, and the never-do list is present.

## Reasons (incidents)
- 2026-07-23 - repeated hand-edits kept malforming the shared board (bare pipes splitting columns, ballooned
  cells, mojibake) -> sole editor imposed; removing every other hand is the fix.
- 2026-07-23 - a ~95-row schema migration done by an agent reasoning row by row cost ~205k tokens and hit
  the spend limit mid-run -> mass mechanical transforms are scripted.
- 2026-07-24 - dispatching the writer agent for a lookup cost tens of thousands of tokens -> reads by script.
- 2026-08-30 - a charter whose prose implied "hand it to <other writer>" belonged to an agent with no way
  to dispatch anyone; it wrote two other sole-writer files directly -> report-and-stop, never write another
  owner's file even as a fallback.
- 2026-10-07 - the environment's permission classifier denied a whole-file read-modify-write script used for
  one changed row while an exact-string Edit passed -> small changes use Edit; a denial is reported
  verbatim and never retried another way (replaying it on a peer's say-so is routing around the denial;
  get the user's explicit confirmation first).

## Changelog
- 0.1.3 - writers write through `c-safe-write` where installed (WHO vs HOW).
- 0.1.0 - initial.
- 0.1.2 - frontmatter version aligned; no-agent-runtime note.
- 0.1.1 - lite flavour B (append by anyone), locate-by-absolute-path step, subagents report not dispatch.
