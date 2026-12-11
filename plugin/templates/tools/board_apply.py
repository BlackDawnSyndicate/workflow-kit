"""Kit: board_apply 0.1.0  built-from kit 0.3.0
board_apply.py - apply a small, explicit EDIT SPEC to a markdown board (BOARD.md / TESTBOARD.md); scripts become data.

Instead of a throwaway script that rewrites the board, write a JSON spec. This tool re-reads the live board at call
time, checks every `expect`, touches ONLY the named rows (all other bytes stay identical, CRLF included) and writes
through safe_write (backup, compare-and-swap, atomic, logged with the real --who). New rows: use board_add.py.

spec (JSON): {"changes": [
    {"id": "R-123",
     "expect": {"Status": "<exact current cell text>"},       # recommended: abort if the row moved on
     "set":    {"Status": "<new text>", "Ask": "<new text>"},  # replace named cells (pipes are escaped for you)
     "append_note": "**[DevOps . 2026-10-09]** text"}]}        # appended to Notes with the delimiter
usage: python -P <U>\\tools\\board_apply.py BOARD SPEC.json --who NAME [--dry-run] [--delim " X "] [--note TEXT] [--expect-sha SHA]
BOARD may be given relative to the project root (state\\BOARD.md or just BOARD.md). --who defaults to env CLAUDE_WHO
(required unless --dry-run). Exit: 0 ok | 2 bad spec/row/outside root | 3 an expect/precondition failed (nothing written)
| 4 verify failed | 5 locked.   Python >= 3.11, standard library only.
"""
import argparse, json, os, re, sys

def _pr():
    import importlib.util
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'projectroot.py')
    old = sys.dont_write_bytecode; sys.dont_write_bytecode = True
    try:
        s = importlib.util.spec_from_file_location('kit_projectroot', p); m = importlib.util.module_from_spec(s)
        sys.modules['kit_projectroot'] = m; s.loader.exec_module(m)
    finally: sys.dont_write_bytecode = old
    return m
pr = _pr()
TOOL, VERSION = 'board_apply', '0.1.0'
DEFAULT_DELIM = ' ↳ '        # the notes delimiter (down-right arrow)
BS = chr(92)

def split_cells(line):
    """Split a table row on UNESCAPED pipes -> stripped cell texts (outer empties removed)."""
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

def esc(s):
    """escape unescaped pipes; flatten newlines (a cell is one line)"""
    s = re.sub(r'\r?\n', '<br>', str(s))
    return re.sub(r'(?<!\\)\|', BS + '|', s)

def find_header(lines):
    for n, l in enumerate(lines):
        if re.match(r'^\|\s*ID\s*\|', l.rstrip('\r')): return n
    return None

def col_index(cols, name):
    for i, c in enumerate(cols):
        if c.lower() == str(name).strip().lower(): return i
    return None

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='board_apply.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    ap.add_argument('board'); ap.add_argument('spec'); ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--who'); ap.add_argument('--delim', default=DEFAULT_DELIM); ap.add_argument('--note', default='board_apply')
    ap.add_argument('--expect-sha', help='also require the whole board to have this sha256')
    a = ap.parse_args(argv)
    root = pr.find_root(a.board, a.project_root, __file__, TOOL)
    board = pr.in_root(root, a.board, 'board', TOOL, search_state=True)
    sw = pr.load_sibling('safe_write')
    if not os.path.isfile(board): pr.die(2, 'no such board %s' % board, TOOL)
    who = pr.get_who(a.who, TOOL, required=not a.dry_run)
    raw = open(board, 'rb').read(); live_sha = pr.sha256_bytes(raw)
    if a.expect_sha and a.expect_sha.lower() != live_sha:
        print('board_apply: EXPECT-SHA FAILED (live %s)' % live_sha, file=sys.stderr); return 3
    lines = raw.decode('utf-8').split('\n')          # trailing '\r' stays on each line, so CRLF survives
    h = find_header(lines)
    if h is None: pr.die(2, 'no header row starting "| ID |"', TOOL)
    cols = split_cells(lines[h].rstrip('\r'))
    try: spec = json.load(open(pr.resolve(root, a.spec), encoding='utf-8'))
    except (OSError, ValueError) as e: pr.die(2, 'bad spec: %s' % e, TOOL)
    idx, dup = {}, set()
    for n, l in enumerate(lines):
        m = re.match(r'^\|\s*([A-Z]+-\d+)\s*\|', l)
        if m:
            if m.group(1) in idx: dup.add(m.group(1))
            idx[m.group(1)] = n
    report = []
    for ch in spec.get('changes', []):
        rid = ch.get('id')
        if rid not in idx: print('board_apply: row %s not found (archived or renamed?)' % rid, file=sys.stderr); return 2
        if rid in dup: print('board_apply: id %s appears more than once - refusing' % rid, file=sys.stderr); return 2
        n = idx[rid]; tail = '\r' if lines[n].endswith('\r') else ''
        cells = split_cells(lines[n].rstrip('\r'))
        if len(cells) != len(cols): print('board_apply: %s has %d cells, header has %d - refusing' % (rid, len(cells), len(cols)), file=sys.stderr); return 2
        for k, v in ch.get('expect', {}).items():
            i = col_index(cols, k)
            if i is None: print('board_apply: no column %s' % k, file=sys.stderr); return 2
            if cells[i] != v:
                print('board_apply: EXPECT FAILED on %s.%s\n  expected: %s\n  live:     %s' % (rid, k, v, cells[i]), file=sys.stderr); return 3
        for k, v in ch.get('set', {}).items():
            i = col_index(cols, k)
            if i is None: print('board_apply: no column %s' % k, file=sys.stderr); return 2
            if i == 0: print('board_apply: refusing to change the ID column', file=sys.stderr); return 2
            cells[i] = esc(v)
        if ch.get('append_note'):
            j = col_index(cols, 'Notes')
            if j is None: print('board_apply: no Notes column', file=sys.stderr); return 2
            cur = cells[j]
            cells[j] = esc(ch['append_note']) if cur in ('', '-') else cur + a.delim + esc(ch['append_note'])
        new = '| ' + ' | '.join(cells) + ' |' + tail
        if new != lines[n]: report.append(rid)
        lines[n] = new
    out = '\n'.join(lines).encode('utf-8')
    if a.dry_run:
        print('board_apply: dry-run OK; would change rows: %s (live sha256 %s)' % (', '.join(report) or 'none', live_sha)); return 0
    if not report: print('board_apply: nothing to change'); return 0
    rc = sw.cas_write(root, board, out, live_sha, who, '%s rows: %s' % (a.note, ','.join(report)), 'board_apply', quiet=True)
    if rc == 0: print('board_apply: changed %s' % ', '.join(report))
    return rc

if __name__ == '__main__':
    sys.exit(main())
