r"""Kit: board 0.1.0  built-from kit 0.3.0
board.py - READ-ONLY parser for the request board (state\BOARD.md): list, mine, audit. Never writes anything.

The board is the first markdown table whose header row starts "| ID |" (9 columns: ID Name From To Urgency Ask Why Status
Notes). Cells are split on UNESCAPED pipes only (a literal pipe is written \| inside a cell). Writes go through board_add.py
(new rows) and board_apply.py (existing rows); this tool only reads.

usage: python -P <U>\tools\board.py list  [--status S] [--to NAME] [--from NAME] [--json] [BOARD]
       python -P <U>\tools\board.py mine  NAME [--json] [BOARD]
       python -P <U>\tools\board.py audit [--json] [BOARD]
  list   rows, filtered: --status matches the status WORD (OPEN, ACCEPTED, BLOCKED, ... case-insensitive, glyph ignored);
         --to / --from match a name case-insensitively (a To cell may list several names separated by , / & or "and").
  mine   rows addressed TO NAME that are not terminal (DONE / DECLINED / CONSOLIDATED); those still OPEN are marked
         NEEDS TRIAGE. Plus rows NAME filed whose status has moved on from OPEN (the answer to your own request).
  audit  structure check. MUST-FIX (exit 1): header is not the 9 expected columns; a row without exactly 9 cells (only
         unescaped pipes count); duplicate id; id not increasing down the table; Status cell does not start with a known
         glyph/word or is over 120 chars; Urgency not EMERGENCY/STANDARD/LOW. WARN (exit 0): Status over 64 chars; empty
         Name/To/Ask; a name used by two rows; Notes holding a raw newline marker.
BOARD defaults to state\BOARD.md; it may be relative to the project root. The root is found from the board path or the script
location; no environment variable is read. Exit: 0 ok | 1 audit found must-fix | 2 usage / no board / outside root.
Python >= 3.11, standard library only.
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
TOOL, VERSION = 'board', '0.1.0'
COLS = ['ID', 'Name', 'From', 'To', 'Urgency', 'Ask', 'Why', 'Status', 'Notes']
LIVE = ('OPEN', 'ACCEPTED', 'BLOCKED', 'PAUSED', 'ADVISORY')
TERMINAL = ('DONE', 'DECLINED', 'CONSOLIDATED')
URG = ('EMERGENCY', 'STANDARD', 'LOW')

def split_cells(line):
    """Cells of a table row, split on UNESCAPED pipes only; outer empties dropped; cells stripped."""
    out, cur, i, bs = [], [], 0, chr(92)
    line = line.rstrip('\r')
    while i < len(line):
        c = line[i]
        if c == bs and i + 1 < len(line) and line[i + 1] == '|': cur.append(bs + '|'); i += 2; continue
        if c == '|': out.append(''.join(cur)); cur = []
        else: cur.append(c)
        i += 1
    out.append(''.join(cur))
    if out and out[0].strip() == '': out = out[1:]
    if out and out[-1].strip() == '': out = out[:-1]
    return [x.strip() for x in out]

def word_of(cell):
    """First ASCII word of a Status/Urgency cell if only glyphs/brackets/backticks precede it (upper-cased), else ''."""
    cell = cell or ''
    m = re.search(r'[A-Za-z]+', cell)
    if m and re.fullmatch(r'[^A-Za-z0-9]*', cell[:m.start()]): return m.group(0).upper()
    return ''

def load(board):
    lines = open(board, 'rb').read().decode('utf-8', errors='replace').split('\n')
    h = next((n for n, l in enumerate(lines) if re.match(r'^\|\s*ID\s*\|', l.rstrip('\r'))), None)
    if h is None: return None, []
    header = split_cells(lines[h]); rows = []
    n = h + 1
    if n < len(lines) and re.match(r'^\|[\s:|-]*-[\s:|-]*$', lines[n].rstrip('\r')): n += 1
    while n < len(lines) and lines[n].rstrip('\r').startswith('|'):
        rows.append((n + 1, split_cells(lines[n]))); n += 1
    return header, rows

def row_dict(cells):
    d = {c: (cells[i] if i < len(cells) else '') for i, c in enumerate(COLS)}
    d['status_word'] = word_of(d['Status']); d['urgency_word'] = word_of(d['Urgency']); return d

def names(cell): return [x for x in re.split(r'\s*(?:,|/|&|\band\b)\s*', cell.lower().strip('` ')) if x]

def fmt(d):
    return '%s  %s  [%s]  %s -> %s  | %s' % (d['ID'], d['Name'], d['status_word'] or d['Status'], d['From'], d['To'], d['Ask'][:80])

def audit(header, rows):
    must, warn = [], []
    if header is None: return [{'line': 0, 'msg': 'no board table found (header row "| ID |")'}], []
    if [h.lower() for h in header] != [c.lower() for c in COLS]:
        must.append({'line': 0, 'msg': 'header has %d columns %r, expected 9: %s' % (len(header), header, ' | '.join(COLS))})
    seen, last, names_seen = {}, 0, {}
    for ln, cells in rows:
        if len(cells) != 9:
            must.append({'line': ln, 'msg': 'row has %d cells (counting unescaped pipes only), expected 9: %s' % (len(cells), (cells[0] if cells else '?'))}); continue
        d = row_dict(cells); rid = d['ID']
        m = re.fullmatch(r'([A-Z]+)-(\d+)', rid)
        if not m: must.append({'line': ln, 'msg': 'bad id %r' % rid})
        else:
            num = int(m.group(2))
            if rid in seen: must.append({'line': ln, 'msg': 'duplicate id %s (first at line %d)' % (rid, seen[rid])})
            elif num <= last: must.append({'line': ln, 'msg': 'id %s does not increase (previous highest %d)' % (rid, last)})
            seen.setdefault(rid, ln); last = max(last, num)
        st = d['Status']
        if d['status_word'] not in LIVE + TERMINAL: must.append({'line': ln, 'msg': '%s: Status %r does not start with a known glyph/word' % (rid, st[:40])})
        if len(st) > 120: must.append({'line': ln, 'msg': '%s: Status is %d chars (prose belongs in Notes)' % (rid, len(st))})
        elif len(st) > 64: warn.append({'line': ln, 'msg': '%s: Status is %d chars (keep it short)' % (rid, len(st))})
        if d['urgency_word'] not in URG: must.append({'line': ln, 'msg': '%s: Urgency %r is not EMERGENCY/STANDARD/LOW' % (rid, d['Urgency'][:30])})
        for k in ('Name', 'To', 'Ask'):
            if d[k] in ('', '-'): warn.append({'line': ln, 'msg': '%s: empty %s' % (rid, k)})
        if d['Name'] and d['Name'] != '-':
            if d['Name'] in names_seen: warn.append({'line': ln, 'msg': '%s: name %r also used by %s' % (rid, d['Name'], names_seen[d['Name']])})
            names_seen.setdefault(d['Name'], rid)
        if re.search(r'\\n|<br\s*/?>\s*<br', d['Notes']): warn.append({'line': ln, 'msg': '%s: Notes holds a raw newline marker' % rid})
    return must, warn

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='board.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    sub = ap.add_subparsers(dest='cmd', required=True)
    l = sub.add_parser('list'); l.add_argument('--status'); l.add_argument('--to'); l.add_argument('--from', dest='frm')
    l.add_argument('--json', action='store_true'); l.add_argument('board', nargs='?')
    m = sub.add_parser('mine'); m.add_argument('name'); m.add_argument('--json', action='store_true'); m.add_argument('board', nargs='?')
    u = sub.add_parser('audit'); u.add_argument('--json', action='store_true'); u.add_argument('board', nargs='?')
    a = ap.parse_args(argv)
    bpath = a.board or 'state/BOARD.md'
    root = pr.find_root(a.board if a.board and os.path.isabs(a.board) else None, a.project_root, __file__, TOOL)
    board = pr.in_root(root, bpath, 'board', TOOL, search_state=True)
    if not os.path.isfile(board): pr.die(2, 'no such board %s' % board, TOOL)
    header, rows = load(board)
    if a.cmd == 'audit':
        must, warn = audit(header, rows)
        if a.json: print(json.dumps({'board': board, 'rows': len(rows), 'must_fix': must, 'warn': warn}, ensure_ascii=False))
        else:
            print('board audit: %s - %d rows, %d must-fix, %d warn' % (pr.rel(root, board), len(rows), len(must), len(warn)))
            for x in must: print('  MUST-FIX line %d: %s' % (x['line'], x['msg']))
            for x in warn: print('  warn     line %d: %s' % (x['line'], x['msg']))
        return 1 if must else 0
    if header is None: pr.die(2, 'no board table (header row "| ID |") in %s' % board, TOOL)
    ds = [row_dict(c) for _, c in rows if len(c) == 9]
    if a.cmd == 'list':
        out = [d for d in ds if (not a.status or d['status_word'] == a.status.strip().upper())
               and (not a.to or a.to.lower() in names(d['To'])) and (not a.frm or a.frm.lower() in names(d['From']))]
        if a.json: print(json.dumps({'count': len(out), 'rows': out}, ensure_ascii=False))
        else:
            print('board: %d rows' % len(out))
            for d in out: print('  ' + fmt(d))
        return 0
    me = a.name.lower()
    addressed = [d for d in ds if me in names(d['To']) and d['status_word'] not in TERMINAL]
    answers = [d for d in ds if me in names(d['From']) and d['status_word'] not in ('OPEN', '')]
    if a.json:
        print(json.dumps({'name': a.name, 'addressed_open': addressed, 'needs_triage': [d['ID'] for d in addressed if d['status_word'] == 'OPEN'],
                          'filed_changed': answers}, ensure_ascii=False)); return 0
    print('board: %d open row(s) addressed to %s, %d need triage; %d row(s) filed by %s have moved on' % (
        len(addressed), a.name, sum(1 for d in addressed if d['status_word'] == 'OPEN'), len(answers), a.name))
    for d in addressed: print('  %s%s' % ('NEEDS TRIAGE  ' if d['status_word'] == 'OPEN' else '', fmt(d)))
    for d in answers: print('  FILED BY YOU  ' + fmt(d))
    return 0

if __name__ == '__main__':
    sys.exit(main())
