---
id: c-library-charter
name: Institutional library charter (capture and consult)
version: 0.1.0
kind: charter
used_by: [qk-libraries, qk-standards]
source_examples:                   # EXAMPLES only - not needed to deploy
  - <root>/example-family-b/.claude/agents/example-b-oracle.md   (bug library)
  - <root>/example-family-b/.claude/agents/example-b-chef.md     (shape library)
---

# Institutional library charter

## What it is
A charter for a single role that keeps one greppable library of knowledge the project keeps re-deriving. Two shapes
are in use in the Example B family: the **bug library** (what breaks: symptom, trigger, root cause, fix, blast radius,
prevention) and the **shape library** (what works: a recipe, method, or concept, with provenance and reuse-safety).
Either one follows this charter. The role is the library's single writer, and it has two jobs: **CAPTURE** (record
what a chat just learned) and **CONSULT** (answer "have we seen this?"). Every reply names which job it is doing.

## The library layout (same for both kinds)
- `<library>/INDEX.md` - one line per entry (slug, owner or kind, area tags, status or reuse-safety, hook). Grep here first.
- `<library>/<kind>/<slug>.md` - the full entry, following `<library>/TEMPLATE.md`.
- One file per entry: many chats contribute, and per-entry files never collide in git.

## Required fields
Every entry carries these, beyond its own content:
- **OWNER / KIND.** Bug libraries: whose defect it is (`ours:<part>`, `vendor`, `ours+vendor` (our change exposes a
  vendor assumption), `tooling`, `by-design`). Shape libraries: its category (how-it-works, hook, technique, method,
  build, gotcha).
- **STATUS.** Bug libraries: `OPEN`, `FIXED (fixed-in: <part> <version>)`, `RECURRING-PATTERN`, `WONTFIX`, `VANILLA`.
  Shape libraries: `PROVEN`, `PROVEN-ELSEWHERE`, `DRAFT`, `SUPERSEDED`.
- **CONFIDENCE** (use `c-evidence-tags`). `verified-in-use` (someone saw it work), `reproduced`, `read-in-source`,
  `hypothesis`. A fix that only builds is `fix-built-untested`, never "fixed and verified".
- **BUILD / VERSION FINGERPRINT.** The version of the thing it was seen on. After an upstream change, OPEN and
  RECURRING entries need a re-check.
- **BLAST RADIUS and PREVENTION** (bugs) / **REUSE-SAFETY and WHEN NOT** (shapes). What makes the entry prevent the next
  occurrence, or stops someone copying a shape where it does not fit.

## Rules
1. **Born at observation.** A bug is recorded the moment it is seen: `OPEN`, symptom and trigger filled in, root cause
   left blank until known. A shape is recorded when a chat has verified it works, not when it is a guess.
2. **"No match" is a real answer.** Never force a match. Rank the matches you have, cite slug, status and confidence.
3. **Ownership needs a mechanism.** Before calling a symptom ours or the vendor's, require a mechanism link (our code on
   the failing path, a changed default, a data change). Appearing near a test is not evidence (QK-P4).
4. **Verify against current code before confirming.** A bug may already be fixed; a shape may have moved.
5. **Cross-link, never duplicate.** A bug that became a reusable shape points to the shape; the shape does not restate
   the bug's story.
6. **The library never edits project code.** Owners fix code. The library records, answers, and files requests.
7. **Advisory, not a gate.** Consulting the library informs a change; it does not block one.

## The two modes, in brief
- **CAPTURE** - a chat hands over an observation or a verified shape. Write the entry, update INDEX, reply with the slug.
- **CONSULT** - a chat asks "have we seen this?", "is this ours or the vendor's?", "what should we watch for if we change X?"
  Grep INDEX and the entries' symptoms and root causes; cite what matched; say when nothing matched.

## Used by
`qk-libraries` (module): the bug library and the shape library, each run by this charter. The bug and shape roles
should be separate agents (their write sets differ) even though they share this charter.
