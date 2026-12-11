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
