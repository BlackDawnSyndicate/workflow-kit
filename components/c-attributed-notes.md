> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-attributed-notes
name: Attributed append-only notes
version: 0.1.2
kind: format
used_by: [mc-coordination, qk-standards]
---

# Attributed append-only notes

## What it is
A format for the running discussion kept inside one table cell (or one section): each contribution is its
own block, prefixed with who wrote it and when, appended and never rewritten. It keeps the structured
fields (status, owner) clean while preserving the back-and-forth that explains them.

## The part itself
Block: `**[<Author><SEP><YYYY-MM-DD>]** <text>`
Blocks are joined by a delimiter that cannot occur in prose: `<DELIM>`.
- **Live form (Example A board):** `<SEP>` = ` · `, `<DELIM>` = ` ↳ `, e.g. `**[Cab · 2026-07-22]** text`.
- **ASCII fallback:** `<SEP>` = ` - `, `<DELIM>` = ` // `, e.g. `[Cab - 2026-07-22] text` (avoid a bare ` -> `,
  which prose uses constantly). Pick one form per project and never mix.

```
**[Cab · 2026-07-22]** filed: config bleeds career state <DELIM> **[Trauma · 2026-07-22]** triaged; waiting
on R-106 `kebab-name` <DELIM> **[Integrator · 2026-07-23]** blocked, must-fix before release
```
Rules:
1. **Every block is attributed.** Author = the real handle of the chat/agent/person writing it.
2. **Append-only.** Never edit or delete an existing block; correct it with a new block that says so.
3. **Status is classification, notes are explanation.** The status cell stays a glyph + one word + at most a
   short qualifier; all history, reasons and evidence go in notes. Changing a status almost always adds a
   note saying why.
4. **Escape the table delimiter.** A literal `|` inside a cell is written `\|`. Use `<DELIM>` between blocks.
5. **Empty is a dash, not blank.** A row with no discussion has a notes cell of `-`; a whitespace-only cell
   is trimmed by parsers and the row miscounts as having fewer columns.
6. **Quote, don't paraphrase,** when relaying a person's request into a note or an ask; add context around
   the quote, not instead of it.
7. **Phrase outcomes as state, not drama:** "landed in X 0.4.1 (commit abc)" over a narrated git sequence.

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `<DELIM>` | block separator, must not occur in prose | ` ↳ ` (ASCII: ` // `) |
| `<SEP>` | author/date separator inside the brackets | ` · ` (ASCII: ` - `) |
| date format | ISO date | `2026-10-08` |
| author handles | canonical names per chat/agent | `Cab`, `DevOps`, `testtube` |

## Verify
Pick any row with 2+ blocks: each starts with `**[` and a date, none contains a bare `|`, and the column
count is unchanged after the note was added.

## Reasons (incidents)
- 2026-07-22 - status cells ballooned into prose and bare pipes split columns -> status/notes split,
  blocks attributed and delimited, pipes escaped.
- 2026-07-23 - a whitespace-only notes cell was trimmed away and the row read as 6 columns -> the dash rule.
- 2026-09-27 - a paraphrased user bug report drifted by the time it reached the owning chat -> quote verbatim.

## Changelog
- 0.1.0 - initial.
- 0.1.2 - frontmatter version aligned.
- 0.1.1 - `<SEP>` and `<DELIM>` both parameters, with live and ASCII forms.
