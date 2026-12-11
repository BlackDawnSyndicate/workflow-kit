---
id: qk-libraries
name: Institutional libraries (bugs, shapes)
category: Quality and knowledge
version: 0.1.0
status: pilot
levels: [lite, full]
components_lite: [c-library-charter, c-evidence-tags]
components_full: [c-sole-writer]
pairs_with: [vr-verification, qk-standards, qk-propagation]
principles: [QK-P1, QK-P4]
source_examples:                   # all optional - not needed to deploy
  - <root>/example-family-b/oracle/          (bug library: INDEX.md, bugs/, TEMPLATE.md)
  - <root>/example-family-b/cookbook/        (shape library: INDEX.md, shapes/, TEMPLATE.md)
  - <root>/example-family-b/.claude/agents/example-b-oracle.md, example-b-chef.md
  - <root>/example-family-a/.../the-oracle and the-chef charters (the Example A family's originals)
---

# Institutional libraries (bugs, shapes)

## 1. Trigger - the pain
The same bug gets re-diagnosed by every new chat, and the same working technique gets re-derived from scratch. The
knowledge lived in one chat's context and died when the chat ended. A question like "is this error ours or the
vendor's?" gets a different answer each time it is asked.

## 2. Decision test
- **You need this if:** you keep re-discovering the same bugs or techniques, or the knowledge sits only in chat history.
- **Skip it if:** the project is short-lived, or the whole team fits in one room and talks.
- **Start at lite if:** one library (bugs or shapes) and one writer. **Go full if:** the library has several contributing
  chats and a separate role per library.

## 3. Install
Mechanism ladder: **rule -> script -> agent.** Lite is a folder with an index and a template; full adds a sole-writer role.

### Lite
**Lite needs:** `c-library-charter` (layout, required fields, rules), `c-evidence-tags` (CONFIDENCE values).
1. Create `<library>/` in the project root with `INDEX.md` (one header line), `TEMPLATE.md` (the entry schema from the
   charter), and `<kind>/` (`bugs/` or `shapes/`). Skip what exists. - verify: the three paths exist.
2. Add one line to the root `CLAUDE.md`: "Known bugs: `<library>/INDEX.md`. Grep it before diagnosing." - verify: the line is there.
3. Record the first entry by hand from a bug you already know. - verify: the entry has an INDEX line and every required field.

### Full
Everything in lite, then:
1. Give the library role a charter from `c-sole-writer` (one writer per library; the others file requests or drop files).
   - verify: only that role writes under `<library>/`.
2. Split the bug library and the shape library into two roles (their write sets differ), each carrying `c-library-charter`.
   - verify: two charters exist, each names its own `<kind>/` folder as its only writable area.
3. Add a rule to the root doc: a bug that becomes a reusable shape cross-links it; it is not restated. - verify: a sample
   entry has a `see:` link and no duplicated story.

## 4. Artifacts (templates)
- `<library>/INDEX.md` - one line per entry. Owner: the library role. Format: `slug - owner-or-kind - area-tags - status - symptom or hook`.
- `<library>/<kind>/<slug>.md` - one file per entry. Owner: the library role (chats submit through it).
- `<library>/TEMPLATE.md` - the entry schema. Owner: the library role, changed only by request.
- Worked example (Example B): `oracle/` and `cookbook/` in the Example B repo. Reference only.

## 5. Role / charter essentials
**Bug-library role.** Writes: `bugs/` and the bug `INDEX.md`. Never: edits project code, closes another chat's bug as "fixed"
without a fixed-in version, or calls a symptom vendor-side without a mechanism link.
**Shape-library role.** Writes: `shapes/` and the shape `INDEX.md`. Never: publishes a shape it has not seen work, copies
another author's wrapper code into the project (QK-P2: depend on the public API, then clean-room, then ask), or restates a bug.
Both follow `c-library-charter`. Both are advisory: consulting them informs a change and never blocks one.

## 6. Verify (how do I know it is installed and working?)
- [ ] `<library>/INDEX.md`, `TEMPLATE.md` and `<kind>/` exist.
- [ ] Every entry has OWNER/KIND, STATUS, CONFIDENCE, BUILD fingerprint, and BLAST RADIUS or REUSE-SAFETY.
- [ ] The root doc points to the library and restates no entries.

**Smoke, LITE:** observe a bug and record it with status OPEN before fixing it. Expect: a new file, an INDEX line, and a
CONSULT that finds it by symptom the next time.
**Smoke, FULL:** a new chat asks "have we seen this?" with a log line. Expect: the bug library returns the matching slug
with status and confidence, or says "no match" without forcing one. `N/A at deploy (needs history)` for matches.

## 7. Incidents and anti-patterns (the reasons)
- Example B: IL2CPP facts (which class owns a value, which call re-enables a renderer) were re-derived by each chat because
  they lived only in chat history -> the library exists so a fact is found by symptom, not re-discovered. (Charter wording:
  "lives in one chat's context and is re-derived by the next.")
- Anti-pattern: a bug entry written after the fix, so the symptom that led to the fix is missing and the next person
  cannot match it -> capture at observation, root cause later.
- Anti-pattern: one catch-all library for bugs and shapes -> a bug's story and a shape's recipe are restated in each other;
  split by kind, cross-link instead.

## 8. Upgrade path and pairings
- lite -> full: add the sole-writer role per library and the commit-time cross-link check. Costs two agents at most.
- Pairs with: `vr-verification` (a fix-built-untested bug stays visible until it is verified); `qk-standards` (a bug that
  shows a convention drifting becomes a standards finding); `qk-propagation` (a fixed bug in one module is a propagation check).
- Portable: the layout, the required fields, and the two modes are generic. The example bug and shape entries are Example B
  and are not copied in.

## Changelog
- 0.1.0 - initial. Layout and charter from the Example B `oracle/` and `cookbook/` libraries (charters read 2026-12).
