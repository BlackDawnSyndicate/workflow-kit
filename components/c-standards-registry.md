---
id: c-standards-registry
name: Standards registry (process + ratified conventions)
version: 0.1.0
kind: rule + format
used_by: [qk-standards]
source_examples:                   # EXAMPLES only - not needed to deploy
  - <root>/example-family-b/STANDARDS.md   (§A process, §B registry, §C drift, import map)
---

# Standards registry

## What it is
One file, owned by one role, that is the only home for shared conventions: a shape that two or more parts of a
project implement, a cross-cutting principle, or a rule that more than one doc would otherwise restate. It has three
sections: **§A the process** (how a convention is found, ratified, applied, and enforced), **§B the registry** (the
ratified `C-NNN` rules themselves), and **§C the drift backlog** (`D-NNN` items spotted but not yet ratified). The
scaffold is `templates/STANDARDS.template.md`.

## Rules
1. **One home.** A rule lives in the registry. Every other doc (agent charter, README, module docs) links to its id
   and MAY summarize it in one line, but MUST NEVER contradict it. If they disagree, the registry wins and the copy
   is fixed. (QK-P3.)
2. **Process in order.** DETECT (anyone flags a contract done N ways, or a principle broken) -> INTAKE (becomes a
   `D-NNN` row) -> RATIFY (one shape picked, written as `C-NNN`) -> APPLY (the owning chat changes its code, never the
   steward) -> PROPAGATE (docs and charters that must point at the rule get a request) -> ENFORCE (sweeps find
   violations; commit review catches the rest).
3. **Each entry carries:** Contract (what is covered), Rule (what must hold), Why (the dated incident or user ruling
   that produced it), Apply (who changes what), Status (`RATIFIED yyyy-mm-dd` or `DRAFT` or `SUPERSEDED`).
4. **Ratify small and often.** Three real conventions beat a style guide nobody applies. A convention that changes how
   chats work day to day, or that the user may dispute, goes to the user before it is ratified.
5. **The steward edits only the registry.** No code, no git, no other docs. It files requests to the owners.
6. **Record what was already practised.** When a rule has been in force in the board or in code, ratify it with the
   date it was first applied, and say where it was already written. Do not invent new law to match past behaviour.
7. **A supersession is an entry, not an edit.** Mark the old entry SUPERSEDED with the new id; keep its text so a
   reader can see why the rule changed.

## Format of one entry
```
### C-NNN - <rule in one line> [RATIFIED yyyy-mm-dd] (origin, if imported)
- **Contract:** what is covered, and what is NOT.
- **Rule:** the thing that must hold, stated so a violation is checkable.
- **Why:** the dated incident or ruling that produced it.
- **Apply:** which owner changes what, and whether an existing shape is grandfathered.
- **Status:** RATIFIED yyyy-mm-dd | DRAFT | SUPERSEDED by C-NNN
```

## Scope boundary (what is NOT a standards question)
- One module's private internals: its owner's business.
- Domain knowledge (how the product works, what the users see): belongs in the library (`c-library-charter`).
- Bugs: the bug library. Packaging and release mechanics: the release role's runbook.

## Why each rule exists
- **Rule 1.** Copies drift silently until they contradict each other. Example B imported the Example A family's
  standards on 2026-10-23 and renumbered them; the origin tag (`CP C-NNN`) was kept so provenance survives, but the
  registry is the only law in the new family.
- **Rule 2 and the drift backlog.** A `D-NNN` item keeps a drift finding from being lost before anyone ratifies it.
  Example B opened `D-001` (first conformance sweep of the imported conventions) on 2026-10-23 for exactly this.
- **Rule 6.** The board closure rules were in force in Example B' warden charter and root `CLAUDE.md` before they were
  written into the registry (C-002, recorded 2026-11-03 at the user's direction). Recording them as law was a
  bookkeeping fix, not a new policy.
- **Rule 7.** Superseding in place would erase why a rule changed. Example B C-014 is marked REVISED 2026-11-02, citing
  the user rulings of 2026-10-20 and 2026-11-01 that caused the change; its history stays readable.

## Used by
`qk-standards` (module). Its steward charter is in the module's section 5.
