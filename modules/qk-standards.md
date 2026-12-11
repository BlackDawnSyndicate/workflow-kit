---
id: qk-standards
name: Standards and ratification
category: Quality and knowledge
version: 0.1.0
status: pilot
levels: [lite, full]
components_lite: [c-standards-registry]
components_full: [c-charter-template, c-attributed-notes]
pairs_with: [mc-coordination, qk-propagation]
principles: [QK-P1, QK-P3]
source_examples:                   # all optional - not needed to deploy
  - <root>/example-family-b/STANDARDS.md        (§A process, §B registry C-001..C-038, §C drift D-001..D-003)
  - <root>/example-family-b/CLAUDE.md          (the pointer to the registry; the one-home rule)
  - <root>/example-family-b/.claude/agents/    (the steward's write scope)
---

# Standards and ratification

## 1. Trigger - the pain
Two or more parts of a project implement the same contract in different ways, and nobody can say which way is the rule.
The same rule gets restated in three docs with three slightly different wordings, and a chat that follows one copy breaks
the other. People end up arguing from memory about what "we always do".

## 2. Decision test
- **You need this if:** two or more parts (modules, chats, people) implement a shared shape, or the same rule lives in
  more than one doc.
- **Skip it if:** one author, one codebase, and every convention fits in the head of the person who wrote it.
- **Start at lite if:** a single steward is enough and you have fewer than about ten conventions.
  **Go full if:** several chats or agents write code against the registry and you want it enforced by sweeps and the
  steward charter below.

## 3. Install
Mechanism ladder: **rule -> script -> agent.** Lite is a rule and a file; full adds a steward agent that sweeps.

### Lite
**Lite needs:** `c-standards-registry` (the process, the entry format, the one-home rule).
1. Copy `templates/STANDARDS.template.md` to the project root as `STANDARDS.md`. Skip if it exists. - verify: the file has §A, §B and §C.
2. Name ONE steward (a person or a chat) in the header. Nobody else edits the file. - verify: the header names an owner.
3. Add one line to the root `CLAUDE.md` (or equivalent): "Conventions: see `STANDARDS.md`. Do not restate them." - verify: `grep -n STANDARDS CLAUDE.md` finds it.
4. Enter D-001 ("first conformance sweep of the conventions you already have") and ratify the first three conventions
   you already practise, with the date each was first applied. - verify: §B has three `RATIFIED` entries, each with a date.

### Full
Everything in lite, then:
1. Give the steward a charter from `c-charter-template`: one writable file (`STANDARDS.md`), a never-do list (no code, no
   git, no other docs), and its failure modes (ratifying a convention nobody applies; restating a rule instead of linking).
   - verify: the charter exists and names `STANDARDS.md` as its only writable file.
2. Turn §A ENFORCE into a sweep: the steward reads the code read-only and files each violation as a request to its owner.
   - verify: one sweep run produces a list of findings, each naming a file and a convention id.
3. Add a commit-time check: the committer compares changes against §B before landing. - verify: a deliberate
   violation is caught before commit.

## 4. Artifacts (templates)
- `STANDARDS.md` in the project root - written and owned by the steward. Template: `templates/STANDARDS.template.md`.
  Entries use the format in `c-standards-registry`.
- Worked example (Example B): `STANDARDS.md` with ratified entries C-001 to C-038, a drift backlog D-001 to D-003, and an
  import map from the Example A family's standards. Reference only.

## 5. Role / charter essentials
**Steward charter (the standards role).**
- **Writes:** `STANDARDS.md` only. Its requests to owners go through the project's request board, not through edits.
- **Never:** edits code, runs git, edits another doc, ratifies a convention the user would dispute without asking,
  or closes a request it filed (the owner closes it when the change lands).
- **Failure modes it guards:** a convention ratified that nobody applies; a rule restated in another doc; a supersession
  that erases why the old rule existed.
- **Sensors (who may flag a drift):** any chat, the library role (`qk-libraries`), and the commit review.

## 6. Verify (how do I know it is installed and working?)
- [ ] `STANDARDS.md` exists with §A, §B, §C.
- [ ] One steward is named, and only that role edits the file.
- [ ] The root doc points here and restates nothing.
- [ ] At least one entry has `Why` with a dated origin (an incident or a ruling).

**Smoke, LITE:** a chat that wants to add a shared shape proposes it to the steward; the steward ratifies it as `C-NNN`
with a date and a Why. Expect: an entry with all five fields and a pointer from the root doc.
**Smoke, FULL:** a deliberate violation of a ratified rule in one module; the sweep files a request naming the file and
the rule id. Expect: a request to the owner, and no edit by the steward. `N/A at deploy (needs history)` for any check
that needs a sweep history.

## 7. Incidents and anti-patterns (the reasons)
- 2026-10-23 - Example B imported the Example A family's standards and renumbered them from C-001, keeping origin tags
  (`CP C-NNN`) -> the registry is the single law for that family; origin tags preserve provenance without restating rules.
- 2026-10-23 - the first conformance sweep of the imported conventions was filed as drift item D-001 on the import date
  -> intake and ratification are separate steps; a finding becomes a `D-` item before it becomes a `C-` rule.
- 2026-11-03 - the board's closure rules were already in force in the warden charter and root `CLAUDE.md`, but were not
  in the registry -> rule 6: record what was already practised, with the date it was first applied, rather than invent
  new law.
- 2026-11-02 - C-014 was revised after user rulings and marked REVISED instead of being overwritten -> rule 7: supersede
  by entry, keep the old text.

**Anti-patterns:** a style guide with no owner; a rule copied into every agent charter; a registry that only grows and
never supersedes; a steward that edits code "just this once".

## 8. Upgrade path and pairings
- lite -> full: add the steward charter, the sweep, and the commit-time check. Costs one agent and a weekly sweep.
- Pairs with: `mc-coordination` because a steward files its findings to owners through the board; `qk-propagation`
  because a ratified rule that changes code must reach every consumer.
- Portable: the process, the entry format, and rules 1-7 are generic. The example entries (C-002 onward) are Example B
  rules and must be replaced by the project's own.

## Changelog
- 0.1.0 - initial. Process and entry format from Example B `STANDARDS.md` (2026-10-23 import, with later revisions to
  C-002 closure rules on 2026-11-03 and C-014 on 2026-11-02).
