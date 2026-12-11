> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-diary-entry
name: Process diary entry
version: 0.1.0
kind: format
used_by: [mc-isolation, vr-release, mc-agents, qk-standards, ke-intake]
---

# Process diary entry

## What it is
A one-file, append-only ledger of changes to *how the team works* (roles, rules, scripts, release flow) - not
to the product. Each entry answers five questions so a chat that was not there can tell what changed, why, what
it touches, and what not to redo. It exists because process changes are invisible across parallel chats: without
a timeline, chats fight each other or reinvent a process that already exists. Git says *what* changed; the diary
says *why*. The current rule lives in its canonical doc; the diary holds the timeline and rationale.

## The part itself

**File:** `<PROCESS_DIARY_PATH>` (one per project, tracked in git, beside the layout/coordination docs).
Header = a short Protocol block (the three rules below), then entries.

**Protocol header (paste at the top of a new diary):**
```
# PROCESS_DIARY - how-we-work change log
Append-only, <newest-first|oldest-first>. Records changes to roles, cross-cutting rules, git/release flow and tooling.
- READ (grep a keyword) before changing a role, script or cross-cutting rule - do not undo or duplicate a prior decision.
- APPEND one entry after you create/remove/change a role, change a cross-cutting rule, change tooling, or learn from a process incident.
- One entry per decision, max 8 lines; link to the canonical doc instead of restating the rule. Re-read the file just before appending.
```

**Entry template** (one heading, five labelled lines; 3-8 lines total):
```
## YYYY-MM-DD - <short imperative or noun title>   [INCIDENT | RULE | TOOL | CHARTER]
WHAT: <what changed, in one or two sentences; name the files/scripts/roles touched>
WHY: <the incident or pain that caused it - dated, honest, including your own mistake if it was one>
BLAST RADIUS: <who/what must now behave differently; which docs, agents, scripts, worktrees are affected>
DON'T RE-DO: <the tempting wrong move this entry exists to prevent, and where the canonical rule now lives>
```

**Rules**
1. **Read before you change.** Before editing a role, script or cross-cutting rule, scan the diary for the
   topic (grep a keyword). Do not undo or duplicate a prior decision.
2. **Append after you change.** Append when you create/remove/materially change a role, establish or change a
   cross-cutting rule, change build/release/git tooling, or learn something from a process incident.
   Not for product code or routine work.
3. **One home per rule.** The entry links to the canonical doc (`see <DOC> section X`); it does not restate
   the whole rule. If the rule is a standing behaviour, state it once in its doc and put only the timeline here.
4. **Who appends:** the chat that made the change (it has the reason). If your project has a keeper role, the
   keeper appends on request. Re-read the file immediately before appending - concurrent chats collide here too.
5. **Commit the diary the same turn** you edit it (shared doc; see module mc-isolation).
6. **Anti-bloat:** (a) 8 lines per entry, hard; link out for detail. (b) One entry per decision, not per
   edit - amend your own same-day entry instead of adding a second. (c) Every `<ARCHIVE_EVERY>` months or
   `<MAX_LINES>` lines, move entries older than the cutoff to `PROCESS_DIARY.archive.md` verbatim (tracked
   in git; never deleted) and leave a one-line pointer. (d) A diary that must be read end-to-end to be useful
   is failing - the header Protocol and a grep must be enough.
7. **Ordering:** pick one (newest-first recommended) and say so in the header; check it matches reality.

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `<PROCESS_DIARY_PATH>` | where the ledger lives | `docs/PROCESS_DIARY.md` |
| `<ARCHIVE_EVERY>` | archive cadence | 6 |
| `<MAX_LINES>` | size ceiling that forces an archive pass | 600 |
| tags | optional entry tags | INCIDENT / RULE / TOOL / CHARTER |

## Verify
- The file exists, has the Protocol header, and the latest entry has all four labelled fields.
- Pick a recent process change in git log: a matching entry exists, and its DON'T RE-DO line is specific.

## Reasons (incidents)
2026-07-09 - agent and process changes had no timeline; forked chats fought each other or reinvented existing
processes -> a single process diary was created and every change must read it first and append after.
2026-07-09 - two chats edited the diary itself in the same window and it changed between read and write ->
re-read immediately before appending.
2026-10-08 - (kit authoring observation) the worked-example diary says "newest-first" but its entries are not
strictly in that order (some appended at the end) -> state the ordering in the header and check it in Verify.

**Worked example (Example A):** `<root>/example-family-a/PROCESS_DIARY.md` (about 1.9k lines; its
size is the cautionary tale for rule 6 - it has no archive pass).

## Changelog
- 0.1.0 - initial.
