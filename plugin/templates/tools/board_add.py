"""Kit: board_add 0.1.0  built-from kit 0.3.0
board_add.py - append NEW rows to the open table of a board from a JSON spec (the sanctioned new-row path).

Reads the live board, assigns the next free id (highest id in the board AND its *_ARCHIVE*.md files, plus 1, same
prefix and zero-padding), escapes pipes, keeps the column count, inserts the row(s) after the last row of the open
table, leaves every other byte untouched (CRLF preserved) and writes through safe_write (compare-and-swap, logged).

spec (JSON): one row object, a list of them, or {"rows": [ ... ]}. Keys are the board's column names (any case,
ID excluded). Required: Name, From, To, Ask. Defaults: Urgency=STANDARD, Status=OPEN, any other column "-".
Status/Urgency glyph style follows the board (emoji if the board uses them, else [WORD]). Optional key "prefix".
  {"name": "fix-login", "from": "alice", "to": "devops", "ask": "Fix the login page", "why": "users blocked"}
usage: python -P <U>\\tools\\board_add.py BOARD SPEC.json --who NAME [--dry-run] [--prefix R] [--json]
BOARD may be relative to the project root (state\\BOARD.md or BOARD.md). --who defaults to env CLAUDE_WHO.
Exit: 0 ok | 2 bad spec/outside root | 3 board changed underneath (nothing written) | 4 verify failed | 5 locked.
Python >= 3.11, standard library only.
"""
import argparse, glob, json, os, re, sys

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
TOOL, VERSION = 'board_add', '0.1.0'
REQUIRED = ('name', 'from', 'to', 'ask')

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='board_add.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    ap.add_argument('board'); ap.add_argument('spec'); ap.add_argument('--who'); ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--prefix'); ap.add_argument('--json', action='store_true'); ap.add_argument('--note', default='board_add')
    a = ap.parse_args(argv)
    root = pr.find_root(a.board, a.project_root, __file__, TOOL)
    board = pr.in_root(root, a.board, 'board', TOOL, search_state=True)
    ba = pr.load_sibling('board_apply'); sw = pr.load_sibling('safe_write')
    if not os.path.isfile(board): pr.die(2, 'no such board %s' % board, TOOL)
    who = pr.get_who(a.who, TOOL, required=not a.dry_run)
    try: spec = json.load(open(pr.resolve(root, a.spec), encoding='utf-8'))
    except (OSError, ValueError) as e: pr.die(2, 'bad spec: %s' % e, TOOL)
    rows = spec.get('rows') if isinstance(spec, dict) and 'rows' in spec else (spec if isinstance(spec, list) else [spec])
    if not rows or not all(isinstance(r, dict) for r in rows): pr.die(2, 'spec has no row objects', TOOL)
    raw = open(board, 'rb').read(); live_sha = pr.sha256_bytes(raw)
    lines = raw.decode('utf-8').split('\n')
    h = ba.find_header(lines)
    if h is None: pr.die(2, 'no header row starting "| ID |"', TOOL)
    cols = ba.split_cells(lines[h].rstrip('\r'))
    crlf = lines[h].endswith('\r')
    end = h + 1                                         # skip the separator row, then walk the contiguous table rows
    if end < len(lines) and re.match(r'^\|[\s:|-]*-[\s:|-]*$', lines[end].rstrip('\r')): end += 1
    while end < len(lines) and lines[end].rstrip('\r').startswith('|'): end += 1
    # ids: highest number for the prefix in the board and its archive files; zero-padding follows the board
    prefix_seen = None
    for l in lines:
        m = re.match(r'^\|\s*([A-Z]+)-(\d+)\s*\|', l)
        if m: prefix_seen = prefix_seen or m.group(1)
    prefix = a.prefix or (rows[0].get('prefix') if rows else None) or prefix_seen or 'R'
    rx_live = re.compile(r'^\|\s*%s-(\d+)\s*\|' % re.escape(prefix))
    maxn, width, emoji, ascii_style = 0, 0, False, False
    si = ba.col_index(cols, 'Status')
    for l in lines:
        m = rx_live.match(l)
        if not m: continue
        maxn = max(maxn, int(m.group(1))); width = max(width, len(m.group(1)))
        sc = ba.split_cells(l.rstrip('\r'))
        if si is not None and len(sc) == len(cols):
            if sc[si].startswith('['): ascii_style = True
            elif sc[si] and not sc[si][0].isascii(): emoji = True
    base = os.path.splitext(os.path.basename(board))[0] + '_ARCHIVE'
    for ap_ in glob.glob(glob.escape(os.path.join(os.path.dirname(board), base)) + '*'):
        for l in open(ap_, encoding='utf-8', errors='replace'):
            for m in re.finditer(r'\b%s-(\d+)\b' % re.escape(prefix), l): maxn = max(maxn, int(m.group(1)))
    width = width or 3
    use_ascii = ascii_style and not emoji
    default_status = '[OPEN]' if use_ascii else '\U0001F7E1 OPEN'
    default_urg = '[STANDARD]' if use_ascii else '\U0001F7E9 STANDARD'
    new_lines, added = [], []
    for r in rows:
        low = {str(k).lower(): v for k, v in r.items()}
        low.pop('prefix', None)
        miss = [k for k in REQUIRED if not str(low.get(k, '')).strip()]
        if miss: pr.die(2, 'row spec missing required key(s): %s' % ', '.join(miss), TOOL)
        for k in low:
            i = ba.col_index(cols, k)
            if i is None or i == 0: pr.die(2, 'row spec key "%s" is not a board column (columns: %s)' % (k, ', '.join(cols)), TOOL)
        maxn += 1
        rid = '%s-%s' % (prefix, str(maxn).zfill(width))
        cells = []
        for i, c in enumerate(cols):
            if i == 0: cells.append(rid); continue
            v = low.get(c.lower())
            if v is None or str(v).strip() == '':
                v = {'urgency': default_urg, 'status': default_status}.get(c.lower(), '-')
            cells.append(ba.esc(v).strip())
        if len(cells) != len(cols): pr.die(2, 'internal: column count mismatch', TOOL)
        new_lines.append('| ' + ' | '.join(cells) + ' |')
        added.append({'id': rid, 'name': cells[ba.col_index(cols, 'Name') or 1]})
    tail = '\r' if crlf else ''
    if end >= len(lines):                               # table ends the file with no trailing newline
        if crlf: lines[end - 1] += '\r'
        lines[end:end] = [nl + tail for nl in new_lines[:-1]] + new_lines[-1:]
    else:
        lines[end:end] = [nl + tail for nl in new_lines]
    out = '\n'.join(lines).encode('utf-8')
    if a.dry_run:
        msg = {'added': added, 'dry_run': True, 'live_sha256': live_sha}
        print(json.dumps(msg) if a.json else 'board_add: dry-run OK; would add %s' % ', '.join(x['id'] for x in added)); return 0
    rc = sw.cas_write(root, board, out, live_sha, who, '%s: %s' % (a.note, ','.join(x['id'] for x in added)), 'board_add', quiet=True)
    if rc == 0:
        print(json.dumps({'added': added}) if a.json else '\n'.join('board_add: added %s %s' % (x['id'], x['name']) for x in added))
    return rc

if __name__ == '__main__':
    sys.exit(main())
