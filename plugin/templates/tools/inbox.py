"""Kit: inbox 0.1.0  built-from kit 0.3.0
inbox.py - the drop-box: any chat, however it is attached, leaves a message for the sole board writer.

A chat that cannot (or may not) write the board drops a file; the sole writer lists, plans and ingests them. Drop never
overwrites (exclusive create), stores the text VERBATIM (quotes, pipes, newlines kept), and is allowed even while
state\\ALERT.txt exists (it touches no watched file). Files live in state\\inbox\\<UTC-ts>-<from>-<rand>.md.
All inbox stamps are UTC and end in Z (the file name, `ts:`, and the `[inbox · 2026-10-14T00:46Z]` note stamp that `plan`
proposes); build, diary and board dates elsewhere in a project are local dates. File layout:
  ---
  from: NAME
  kind: request|note|relay
  ts: 2026-10-13T12:00:00Z
  ---
  <text exactly as given>

usage (run by explicit path from anywhere; the root is found from the script location, no env var):
  python -P <U>\\tools\\inbox.py drop --from NAME --kind request --text "..."     (--text - reads stdin; --text-file F)
  python -P <U>\\tools\\inbox.py list [--json]                  pending drops
  python -P <U>\\tools\\inbox.py plan [--to LANE] [--json]       JSON ingest plan for the sole writer (changes nothing). Its
        "rows_spec" is a ready board_add spec for the request-kind items; note/relay items are returned for the writer to
        place by hand (note: attach to a row; relay: pass on verbatim, see c-verbatim-relay).
  python -P <U>\\tools\\inbox.py done FILE [FILE ...]            move to state\\inbox\\processed\\ (never overwrites)
drop also accepts --to NAME (recorded in front-matter; plan uses it as the row's To) and --ask as an alias of --text.
Exit: 0 ok | 2 usage / outside root / no such file.   Python >= 3.11, standard library only.
"""
import argparse, json, os, re, secrets, sys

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
TOOL, VERSION = 'inbox', '0.1.0'
KINDS = ('request', 'note', 'relay')

def inbox_dir(root): return os.path.join(pr.state_dir(root), 'inbox')

def parse(path):
    b = open(path, 'rb').read().decode('utf-8', errors='replace')
    meta, text = {}, b
    if b.startswith('---\n'):
        end = b.find('\n---\n', 3)
        if end >= 0:
            for l in b[4:end].split('\n'):
                k, _, v = l.partition(':')
                if k.strip(): meta[k.strip()] = v.strip()
            text = b[end + 5:]
            if text.endswith('\n'): text = text[:-1]
    return meta, text

def pending(root):
    d = inbox_dir(root)
    if not os.path.isdir(d): return []
    return sorted(os.path.join(d, n) for n in os.listdir(d) if n.endswith('.md') and os.path.isfile(os.path.join(d, n)))

def drop(root, sender, kind, text, to=None):
    d = inbox_dir(root); os.makedirs(d, exist_ok=True)
    now = pr.utc_now(); tsf = now.strftime('%Y%m%dT%H%M%SZ'); tsi = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    safe = re.sub(r'[^A-Za-z0-9._-]', '_', sender)[:40] or 'unknown'
    head = '---\nfrom: %s\nkind: %s\nts: %s\n%s---\n' % (sender, kind, tsi, ('to: %s\n' % to) if to else '')
    data = (head + text + '\n').encode('utf-8')
    for _ in range(50):
        path = os.path.join(d, '%s-%s-%s.md' % (tsf, safe, secrets.token_hex(3)))
        try: fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0))
        except FileExistsError: continue
        with os.fdopen(fd, 'wb') as f: f.write(data)
        return path
    pr.die(2, 'could not create a unique inbox file', TOOL)

def note_stamp(ts):
    """Board-note stamp for an ingested drop: UTC to the minute, e.g. 2026-10-14T00:46Z (the Z marks UTC; every other
    date in a project is a local date). A missing or odd ts falls back to its date part."""
    m = re.match(r'^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})', ts or '')
    return '%sT%sZ' % m.groups() if m else (ts or '')[:10]

def kebab(text, n=24):
    words = re.findall(r'[a-z0-9]+', text.lower())[:3]
    s = '-'.join(words)[:n].strip('-')
    return s or 'inbox-item'

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='inbox.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('drop'); d.add_argument('--from', dest='sender'); d.add_argument('--kind', choices=KINDS, default='request')
    d.add_argument('--text', '--ask', dest='text'); d.add_argument('--text-file'); d.add_argument('--to')
    l = sub.add_parser('list'); l.add_argument('--json', action='store_true')
    p = sub.add_parser('plan'); p.add_argument('--to', default='devops'); p.add_argument('--json', action='store_true')
    n = sub.add_parser('done'); n.add_argument('files', nargs='+')
    a = ap.parse_args(argv)
    target = a.files[0] if a.cmd == 'done' and os.path.isabs(a.files[0]) else None
    root = pr.find_root(target, a.project_root, __file__, TOOL)
    if a.cmd == 'drop':
        sender = a.sender or os.environ.get('CLAUDE_WHO')
        if not sender or '\n' in sender: pr.die(2, '--from NAME is required (single line)', TOOL)
        if a.text_file: text = open(a.text_file, 'rb').read().decode('utf-8')
        elif a.text == '-': text = sys.stdin.buffer.read().decode('utf-8')
        else: text = a.text
        if text is None or not text.strip(): pr.die(2, '--text (or --text-file) is required and must not be empty', TOOL)
        path = drop(root, sender, a.kind, text, a.to)
        print('inbox: dropped %s' % path); return 0
    if a.cmd == 'list':
        rows = []
        for f in pending(root):
            m, t = parse(f); rows.append({'file': os.path.basename(f), 'from': m.get('from'), 'kind': m.get('kind'), 'ts': m.get('ts')})
        if a.json: print(json.dumps({'pending': len(rows), 'items': rows}, ensure_ascii=False))
        else:
            print('inbox: %d pending' % len(rows))
            for r in rows: print('  %s  [%s] from %s at %s' % (r['file'], r['kind'], r['from'], r['ts']))
        return 0
    if a.cmd == 'plan':
        items, rows = [], []
        for f in pending(root):
            m, t = parse(f); kind = m.get('kind') or 'note'; sender = m.get('from') or 'unknown'
            it = {'file': os.path.basename(f), 'from': sender, 'kind': kind, 'ts': m.get('ts'), 'text': t}
            if kind == 'request':
                spec = {'name': kebab(t), 'from': sender, 'to': m.get('to') or a.to, 'ask': t, 'why': 'Filed through the inbox drop-box.',
                        'notes': '**[inbox · %s]** filed from %s' % (note_stamp(m.get('ts')), os.path.basename(f))}
                it['action'] = 'board_add'; it['row'] = spec; rows.append(spec)
            elif kind == 'relay': it['action'] = 'relay-verbatim'
            else: it['action'] = 'attach-note'
            items.append(it)
        plan = {'project_root': root, 'count': len(items), 'rows_spec': {'rows': rows}, 'items': items,
                'then': 'board_add.py BOARD <spec-from-rows_spec> --who NAME ; then inbox.py done <each file>'}
        print(json.dumps(plan, ensure_ascii=False, indent=None if a.json else 2)); return 0
    # done
    dest_dir = os.path.join(inbox_dir(root), 'processed'); rc = 0
    for f in a.files:
        src = f if os.path.isabs(f) else (os.path.join(inbox_dir(root), f) if os.path.exists(os.path.join(inbox_dir(root), f)) else os.path.abspath(f))
        if not pr.inside(inbox_dir(root), src) or os.path.dirname(os.path.realpath(src)) != os.path.realpath(inbox_dir(root)):
            print('inbox: REFUSED - %s is not a pending file in %s' % (src, inbox_dir(root)), file=sys.stderr); rc = 2; continue
        if not os.path.isfile(src): print('inbox: no such pending file %s' % src, file=sys.stderr); rc = 2; continue
        os.makedirs(dest_dir, exist_ok=True)
        dst = os.path.join(dest_dir, os.path.basename(src)); k = 1
        while os.path.exists(dst): k += 1; dst = os.path.join(dest_dir, '%s.%d' % (os.path.basename(src), k))
        os.rename(src, dst); print('inbox: processed %s' % os.path.basename(dst))
    return rc

if __name__ == '__main__':
    sys.exit(main())
