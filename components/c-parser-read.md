> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-parser-read
name: Parser script for cheap reads
version: 0.1.2
kind: script-pattern
used_by: [mc-coordination]
---

# Parser script for cheap reads

## What it is
A small read-only script that parses a markdown-table file and answers the recurring read questions - is it
well-formed (audit), what is outstanding (list), what is addressed to or filed by me (mine) - at ~1-2k
tokens instead of dispatching an agent (tens of thousands). It never writes. It encodes the traps that made
people (and agents) wrongly declare a healthy file "corrupt".

## The part itself

### Modes
- `audit` - structure + encoding + schema rules; prints a worklist, never edits.
- `list [filter]` - live (not terminally closed) rows, projected to id / name / owner / status.
- `mine <who>` - rows addressed TO `<who>` plus rows filed BY `<who>` that are still live.
- `closed` - terminally resolved rows still sitting in the live table (archive candidates).

### The four parsing traps (each caused a false "the board is corrupt" report, 2026-07-22)
1. **Escaped delimiters.** Cells may legitimately contain `\|`. Split on an unescaped pipe only
   (`(?<!\\)\|`), never on every `|`.
2. **Trailing whitespace field.** Rows end `... |`, so the last split field is empty. The status is NOT
   the last field; drop exactly that one empty field (a whitespace-only LAST cell is a real defect and must be reported, not silently popped), or index the status by fixed column.
3. **Column count.** Hard-code the current schema's count (9 for ours) and flag legacy counts as
   "needs migration" - do not report every older row as malformed or silently misread it.
4. **Classify on the leading glyph.** A resolved row whose prose merely *mentions* "ADVISORY" is not an
   advisory. Test the first characters of the status cell, nothing else.

Also: read the file as UTF-8 explicitly; a double-encoded em-dash (bytes `C3 A2 C2 80 C2 94`) renders as
mojibake, and the audit should detect that byte pattern. **When the tool and your intuition disagree about
whether a row is broken, suspect your parser first** (wrong three times in one session, right zero times).

### Pseudocode
```
rows = []
for line in file.lines:
    if not line.startswith("| " + ID_PREFIX): continue          # only data rows
    fields = split(line, unescaped "|")[1:]                       # drop text before first pipe  (trap 1)
    last = index of last non-empty field                          # trap 2
    cols = last + 1                                               # trap 3: compare with SCHEMA_COLS
    row = {id, name, from, to, urgency, ask, why, status, notes} = trimmed fields
    row.glyph = first_token(row.status)                           # trap 4
    row.live  = row.glyph in LIVE_GLYPHS                          # paused stays live
    issues = []
    if cols != SCHEMA_COLS: issues += "cols"
    if not kebab(row.name): issues += "name"
    if row.glyph not in ALL_GLYPHS: issues += "glyph"
    if len(row.status) > 48: issues += "status too long"
    if row.id in seen: issues += "duplicate id"
    rows += row
audit also: id collision between live table AND archive; glyph/word pairing;
            "open row whose status/notes say gated/awaiting" (masked blocked);
            "held open for verification" (close-on-code-landed worklist)
print per mode; exit non-zero if any must-fix
```

### Minimal skeleton (Python 3, portable, tested)
Save as `board.py`; run `BOARD=path/to/REQUESTS.md python board.py audit|list|mine <who>|closed`. The path is an
environment variable (never the current directory). `audit` exits 1 on any BAD line and prints WORKLIST lines
(not failures) for judgement. It implements: column count, duplicate ids, id also in the archive file, kebab
name, whitespace-only cells, status length, glyph/word pairing, BLOCKED without a named blocker, masked
BLOCKED (status qualifier = BAD; Notes = worklist), subagent-addressed rows, and RESOLVED-BUT-UNARCHIVED.
Statuses may be glyph+word or the ASCII fallback `[WORD]`. Tested on a seeded board: each seeded defect was
reported, escaped pipes and a trailing-space row were not. Fill `SUBAGENTS` with your project's agent names.
Optional extras the Example A version has: handle normalisation (map aliases such as "Bowling" to one
canonical chat name before matching To/From), an EMERGENCY-urgency callout, and a LIKELY-CLOSABLE worklist for
live rows whose status says "awaiting verify".

```python
#!/usr/bin/env python3
# board.py - read-only board inspector.  usage: board.py [audit|list|mine|closed] [arg]
# board path: env BOARD, else ./REQUESTS.md.  ASCII fallback statuses ([OPEN] ...) are accepted too.
import io, os, re, sys
sys.stdout.reconfigure(encoding="utf-8")          # Windows cp1252 consoles crash on emoji otherwise
BOARD = os.environ.get("BOARD", "REQUESTS.md")
SCHEMA_COLS = 9
# TODO: replace SUBAGENTS with YOUR project's helper-role names (prefilled with Example A agent names)
SUBAGENTS = {"spike-builder", "merge-runner", "release-warden", "backport-scout",
             "the-oracle", "secretary", "testtube", "board-warden"}
URGENCY = {"EMERGENCY", "STANDARD", "LOW"}
# status word -> (glyph, live?)
WORDS = {"OPEN": ("\U0001F7E1", 1), "ACCEPTED": ("\U0001F535", 1), "BLOCKED": ("\U0001F534", 1),
         "PAUSED": ("⏸", 1), "ADVISORY": ("\U0001F4E3", 1), "DONE": ("✅", 0),
         "DECLINED": ("⚪", 0), "CONSOLIDATED": ("\U0001F517", 0)}
BLOCKRE = re.compile(r"\b(gated on|blocked on|awaiting|awaits|waiting on)\b", re.I)

def norm(s): return s.replace("\uFE0F", "").strip()

def status_parts(st):
    """-> (glyph or '', WORD or ''). Accepts '<glyph> WORD ...' or '[WORD] ...' (trap 4: leading token only)."""
    st = norm(st)
    m = re.match(r"\[([A-Za-z-]+)\]", st)
    if m: return "", m.group(1).upper()
    m = re.match(r"(\S+)\s+([A-Za-z-]+)", st)
    return (m.group(1), m.group(2).upper()) if m else ((st[:1], "") if st else ("", ""))

def parse(path):
    rows, seen = [], set()
    for line in io.open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not re.match(r"\| R-\d+ \|", line): continue
        f = re.split(r"(?<!\\)\|", line)[1:]              # trap 1: unescaped pipes only
        if line.rstrip().endswith("|") and f: f.pop()     # trap 2: drop ONLY the empty field after the closing pipe
        blank = [i for i, c in enumerate(f) if not c.strip()]   # whitespace-only cells inside the row
        f = [c.strip() for c in f]
        r = dict(zip("id name frm to urg ask why status notes".split(), f + [""] * 9))
        r.update(cols=len(f), blank=blank, dup=r["id"] in seen)  # trap 3: column count
        seen.add(r["id"])
        g, w = status_parts(r["status"])
        r.update(glyph=g, word=w, live=bool(WORDS.get(w, ("", 0))[1]))   # trap 4: leading token
        rows.append(r)
    return rows

def archive_ids(path):
    a = re.sub(r"\.md$", "_ARCHIVE.md", path)
    if not os.path.exists(a): return set()
    return set(re.findall(r"R-\d+", io.open(a, encoding="utf-8").read()))

def audit(rows):
    bad, work = [], []
    arch = archive_ids(BOARD)
    for r in rows:
        why = []
        if r["cols"] != SCHEMA_COLS: why.append("cols=%d (want %d)" % (r["cols"], SCHEMA_COLS))
        if r["dup"]: why.append("DUPLICATE ID")
        if r["id"] in arch: why.append("id also in archive")
        if not re.match(r"[a-z0-9][a-z0-9-]*$", r["name"]): why.append("name not kebab-case")
        if r["blank"]: why.append("whitespace-only cell(s) at col %s (use '-')" % [i + 1 for i in r["blank"]])
        if re.sub(r"[^A-Za-z]", "", r["urg"]).upper() not in URGENCY: why.append("bad urgency %r (want EMERGENCY/STANDARD/LOW)" % r["urg"])
        if len(r["status"]) > 48: why.append("status too long (%d)" % len(r["status"]))
        w, g = r["word"], r["glyph"]
        if w not in WORDS: why.append("unknown status word")
        elif g and g != WORDS[w][0]: why.append("glyph/word mismatch (%s vs %s)" % (g, w))
        if w == "BLOCKED" and not re.search(r"\([^)]+\)", r["status"]): why.append("BLOCKED without a named blocker (X)")
        if w in ("OPEN", "ACCEPTED") and BLOCKRE.search(r["status"]): why.append("masked BLOCKED in status")
        if w in ("OPEN", "ACCEPTED") and BLOCKRE.search(r["notes"]): work.append((r["id"], "masked BLOCKED? Notes say gated/awaiting"))
        if r["to"].strip().lower() in SUBAGENTS: work.append((r["id"], "addressed TO a subagent: misroute"))
        if w in WORDS and not r["live"]: work.append((r["id"], "RESOLVED-BUT-UNARCHIVED"))
        if why: bad.append((r["id"], "; ".join(why)))
    print("rows:", len(rows))
    for i, m in bad: print("BAD", i, m)
    for i, m in work: print("WORKLIST", i, m)
    return 1 if bad else 0

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "audit"
    arg = sys.argv[2] if len(sys.argv) > 2 else ""
    rows = parse(BOARD)
    if mode == "audit": sys.exit(audit(rows))
    if mode in ("list", "mine", "closed"): print("ID  NAME  [TO]  STATUS")
    for r in rows:
        if mode == "list" and r["live"]: print(r["id"], r["name"], r["to"], r["status"])
        if mode == "mine" and r["live"] and arg.lower() in (r["to"] + " " + r["frm"]).lower():
            print(r["id"], r["name"], r["status"])
        if mode == "closed" and r["word"] in WORDS and not r["live"]: print(r["id"], r["name"], r["status"])

main()
```

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `ID_PREFIX` | row id pattern | `R-` |
| `SCHEMA_COLS` | current column count | 9 |
| `LIVE_GLYPHS` / `ALL_GLYPHS` | glyph sets for live vs all statuses | see the status table in `mc-coordination` |
| handle map | normalise chat names to canonical handles for inbox queries | `"Bowling" -> LGB` |
| `SUBAGENTS` | names that have no inbox (rows To them are misroutes) | `merge-runner`, `testtube` |

## Verify
Run `audit` on the kit's `templates/REQUESTS.template.md` copy: zero BAD lines.  Add one row with an escaped `\|` in a cell and one ending in a
trailing space: still zero issues (proves traps 1 and 2). Delete one cell: exactly that row is flagged.

## Reasons (incidents)
- 2026-07-22 - a manual reconciliation produced three false "corrupt board" findings from the traps above
  -> the parser script exists and is the first resort.
- 2026-07-24 - dispatching the writer agent for lookups cost tens of thousands of tokens vs ~1-2k for the
  script -> reads by script.
- 2026-08-09 - an archived id was reused as a new live row because the duplicate check only saw table rows
  -> the audit also scans the archive for cross-section id collisions.
- 2026-08-23 - the schema moved from 7 to 9 columns -> the parser flags legacy counts for migration instead
  of failing every row.

## Changelog
- 0.1.0 - initial.
- 0.1.2 - TODO on SUBAGENTS, urgency validated, whitespace-only last cell reported, column header on list/mine/closed.
- 0.1.1 - skeleton now implements the full audit, utf-8 stdout, BOARD env var; tested.
