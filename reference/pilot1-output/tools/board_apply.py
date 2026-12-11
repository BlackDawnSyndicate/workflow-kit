#!/usr/bin/env python3
"""board_apply.py - apply a small, explicit EDIT SPEC to a markdown table file (a board, a ledger).

"Scripts become data": instead of writing a throwaway script that rewrites the file, write a JSON spec. This tool
re-reads the live file at call time, checks every `expect`, touches ONLY the named rows (all other lines stay
byte-identical, including line endings), and writes through safe_write (backup, compare-and-swap, atomic, logged).

spec (JSON):  {"changes": [
    {"id": "R-123",
     "expect": {"Status": "<exact current cell text>"},        # optional but recommended: abort if the row moved on
     "set":    {"Status": "<new text>", "Ask": "<new text>"},   # replace named cells (pipes are escaped for you)
     "append_note": "**[Who . 2026-01-01]** text"}           # appended to Notes with the delimiter (default ' | ' style delim)
  ]}
usage: python -P board_apply.py [--project-root DIR] BOARD SPEC.json [--dry-run] [--who NAME] [--delim " X "] [--note TEXT]
BOARD is resolved against the project root (see safe_write.py) and must be inside it.
exit: 0 ok | 3 an expect/precondition failed (nothing written) | 2 bad spec/row | others from safe_write
"""
import argparse, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# --- kit project-root resolution (identical block in every kit tool) ---
def kit_root(arg=None):
    """--project-root > env KIT_PROJECT_ROOT > nearest ancestor of cwd (then of this script) containing .kit/"""
    r = arg or os.environ.get('KIT_PROJECT_ROOT')
    if r:
        r = os.path.abspath(r)
        if not os.path.isdir(r): print('kit: project root not found: %s' % r, file=sys.stderr); sys.exit(2)
        return r
    for start in (os.getcwd(), os.path.dirname(os.path.abspath(__file__))):
        d = start
        while True:
            if os.path.isdir(os.path.join(d, '.kit')): return d
            p = os.path.dirname(d)
            if p == d: break
            d = p
    print('kit: no project root - no .kit/ folder above %s; pass --project-root or set KIT_PROJECT_ROOT' % os.getcwd(), file=sys.stderr); sys.exit(2)

def inside(root, p):
    r = os.path.normcase(os.path.realpath(root)); q = os.path.normcase(os.path.realpath(p))
    return q == r or q.startswith(r.rstrip(os.sep) + os.sep)

def in_root(root, p, what='path'):
    """resolve p against the project root; refuse anything outside it"""
    q = p if os.path.isabs(p) else os.path.join(root, p)
    if not inside(root, q): print('kit: REFUSED - %s %s is outside the project root %s' % (what, q, root), file=sys.stderr); sys.exit(2)
    return os.path.abspath(q)

def live_regex(root, cli=None):
    """regex of live shared paths: --live-regex > <root>/.kit/live_paths.regex (one line) > None (check disabled)"""
    if cli: return cli
    f = os.path.join(root, '.kit', 'live_paths.regex')
    return open(f, encoding='utf-8').read().strip() if os.path.exists(f) else None
# --- end kit block ---
DEFAULT_DELIM = ' ↳ '          # the delimiter between attributed notes
BS = chr(92)                         # backslash, built this way so no tool in the chain can eat it

def split_cells(line):
    """Split a table row on UNESCAPED pipes. Returns the cell texts (outer empties removed)."""
    out, cur, i = [], [], 0
    while i < len(line):
        c = line[i]
        if c == BS and i + 1 < len(line) and line[i + 1] == '|':
            cur.append(BS + '|'); i += 2; continue
        if c == '|': out.append(''.join(cur)); cur = []
        else: cur.append(c)
        i += 1
    out.append(''.join(cur))
    return [x.strip() for x in out[1:-1]] if len(out) >= 2 else []

def esc(s): return s.replace('|', BS + '|') if (BS + '|') not in s else s

def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root'); ap.add_argument('board'); ap.add_argument('spec')
    ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--who', default='board_apply')
    ap.add_argument('--delim', default=DEFAULT_DELIM); ap.add_argument('--note', default='board_apply')
    a = ap.parse_args()
    root = kit_root(a.project_root); a.board = in_root(root, a.board)
    raw = open(a.board, 'rb').read()
    live_sha = subprocess.check_output([sys.executable, '-P', os.path.join(HERE, 'safe_write.py'), '--project-root', root, 'sha', a.board]).decode().strip()
    text = raw.decode('utf-8')
    lines = text.split('\n')                       # keeps any trailing '\r' on each line, so CRLF survives untouched
    header = next((l for l in lines if l.startswith('| ID ')), None)
    if not header: print('board_apply: no header row starting "| ID "', file=sys.stderr); return 2
    cols = split_cells(header.rstrip('\r'))
    spec = json.load(open(a.spec, encoding='utf-8'))
    idx = {}
    for n, l in enumerate(lines):
        m = re.match(r'^\|\s*([A-Z]+-\d+)\s*\|', l)
        if m: idx[m.group(1)] = n
    report = []
    for ch in spec['changes']:
        rid = ch['id']
        if rid not in idx: print('board_apply: row %s not found (archived or renamed?)' % rid, file=sys.stderr); return 2
        n = idx[rid]; tail = '\r' if lines[n].endswith('\r') else ''
        cells = split_cells(lines[n].rstrip('\r'))
        if len(cells) != len(cols): print('board_apply: %s has %d cells, header has %d - refusing' % (rid, len(cells), len(cols)), file=sys.stderr); return 2
        for k, v in ch.get('expect', {}).items():
            if k not in cols: print('board_apply: no column %s' % k, file=sys.stderr); return 2
            if cells[cols.index(k)] != v:
                print('board_apply: EXPECT FAILED on %s.%s\n  expected: %s\n  live:     %s' % (rid, k, v, cells[cols.index(k)]), file=sys.stderr); return 3
        for k, v in ch.get('set', {}).items():
            if k not in cols: print('board_apply: no column %s' % k, file=sys.stderr); return 2
            if k == cols[0]: print('board_apply: refusing to change the ID column', file=sys.stderr); return 2
            cells[cols.index(k)] = esc(v)
        if ch.get('append_note'):
            j = cols.index('Notes'); cur = cells[j]
            cells[j] = esc(ch['append_note']) if cur in ('', '-') else cur + a.delim + esc(ch['append_note'])
        new = '| ' + ' | '.join(cells) + ' |' + tail
        if new != lines[n]: report.append(rid)
        lines[n] = new
    out = '\n'.join(lines).encode('utf-8')
    if a.dry_run:
        print('board_apply: dry-run OK; would change rows: %s (live sha256 %s)' % (', '.join(report) or 'none', live_sha)); return 0
    if not report: print('board_apply: nothing to change'); return 0
    with tempfile.TemporaryDirectory() as td:
        nf = os.path.join(td, 'new.md'); open(nf, 'wb').write(out)
        rc = subprocess.call([sys.executable, '-P', os.path.join(HERE, 'safe_write.py'), '--project-root', root, 'replace', a.board, '--from', nf,
                              '--expect-sha', live_sha, '--who', a.who, '--note', '%s rows: %s' % (a.note, ','.join(report))])
    if rc == 0: print('board_apply: changed %s' % ', '.join(report))
    return rc

if __name__ == '__main__':
    sys.exit(main())
