"""Kit: tripwire 0.1.0  built-from kit 0.3.0
tripwire.py - READ-ONLY tripwire for shared files outside git. One-shot, or --watch to keep running.

It never writes the watched files. It appends to state\\ALERT.txt (never auto-deleted; a human removes it after
investigating; the same alert text is never appended twice) and exits 1 when it finds any of:
  KNOWN-BAD   live file is byte-identical (md5) to a recorded stale copy listed in state\\evidence\\KNOWN_BAD_HASHES.txt
              ("<md5>  <note>" per line). Catches a stale restore LARGER than the live file.
  ID REGRESS  the highest id (PREFIX-N in a table row's first cell) is lower than in the newest snapshot AND absent from
              the archive file. Ids only increase.
  UNLOGGED    the live sha256 has not matched the last WRITE_LOG.jsonl entry for that file for longer than --grace
              minutes: something wrote it without a logged tool. NEEDS TWO RUNS at least --grace apart (the first run only
              records when the mismatch was first seen; --grace 0 alerts on the second run).
  SHRINK      live line count < 75% of the newest snapshot. BLIND to a stale restore with MORE lines (see the others).

usage: python -P <U>\\tools\\tripwire.py [--check] [--file NAME:PREFIX:ARCHIVE ...] [--grace MIN] [--quiet]
                                       [--watch [--interval SEC] [--max-runs N]]
  --check    read-only, prints ONE line: whether state\\ALERT.txt exists (exit 1 if so, else 0); runs no checks.
  --file     what to watch (repeatable); default state\\watched.txt ('NAME|PREFIX|ARCHIVE' per line, # comments, names relative
             to state\\), else state\\BOARD.md (prefix auto-detected, archive BOARD_ARCHIVE.md). PREFIX/ARCHIVE may be empty.
  --watch    loop forever (Ctrl-C to stop); --interval seconds between runs (default 300). Exit 1 if any run alerted.
Snapshots (state\\.snapshots\\<name>.<YYYYMMDD-HHMMSS>) are made by guard.py. Root is found from the script location or
--project-root; no env var. Exit: 0 clean | 1 alert | 2 usage.   Python >= 3.11, standard library only.
"""
import argparse, datetime, glob, hashlib, json, os, re, sys, time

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
TOOL, VERSION = 'tripwire', '0.1.0'

def digest(p, algo):
    with open(p, 'rb') as f: return hashlib.new(algo, f.read()).hexdigest()

def nlines(p):
    with open(p, 'rb') as f: return sum(1 for _ in f)

def max_id(p, prefix, rows_only):
    if not p or not os.path.exists(p): return 0
    rx = re.compile((r'^\|\s*%s-(\d+)\s*\|' if rows_only else r'\b%s-(\d+)\b') % re.escape(prefix))
    best = 0
    for line in open(p, encoding='utf-8', errors='replace'):
        for m in rx.finditer(line): best = max(best, int(m.group(1)))
    return best

def detect_prefix(p):
    for line in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'^\|\s*([A-Z]+)-\d+\s*\|', line)
        if m: return m.group(1)
    return None

def run_once(root, d, watched, grace, quiet):
    snapdir = os.path.join(d, '.snapshots'); statep = os.path.join(d, '.tripwire_state.json')
    try: state = json.load(open(statep, encoding='utf-8')) if os.path.exists(statep) else {}
    except ValueError: state = {}
    bad, last = {}, {}
    bp = os.path.join(d, 'evidence', 'KNOWN_BAD_HASHES.txt')
    if os.path.exists(bp):
        for l in open(bp, encoding='utf-8', errors='replace'):
            m = re.match(r'^([0-9a-fA-F]{32})\s+(.*)$', l)
            if m: bad[m.group(1).lower()] = m.group(2)
    lp = os.path.join(d, 'WRITE_LOG.jsonl')
    if os.path.exists(lp):
        for l in open(lp, encoding='utf-8', errors='replace'):
            try: e = json.loads(l)
            except ValueError: continue
            k = e.get('rel') or e.get('file')
            if k: last[k.replace('\\', '/')] = e
    alerts, now = [], pr.utc_now()
    for name, prefix, archive in watched:
        live = os.path.join(d, name)
        if not os.path.exists(live): continue
        key = pr.rel(root, live)
        md5 = digest(live, 'md5')
        if md5 in bad: alerts.append('%s: byte-identical to a KNOWN-BAD stale copy (%s) - overwritten.' % (name, bad[md5]))
        e = last.get(key)
        if e:
            lsha = digest(live, 'sha256')
            if lsha != e.get('sha_after'):
                since = datetime.datetime.fromisoformat(state.setdefault(name, now.isoformat()))
                mins = (now - since).total_seconds() / 60
                if mins > grace:
                    alerts.append('%s: UNLOGGED CHANGE - live sha256 %s differs from the last logged write (%s by %s at %s, sha256 %s); '
                                  'something wrote it without a logged tool.' % (name, lsha[:12], e.get('op'), e.get('who'), e.get('ts'), str(e.get('sha_after'))[:12]))
            else: state.pop(name, None)
        snaps = sorted(glob.glob(os.path.join(glob.escape(snapdir), glob.escape(name) + '.[0-9]*')))
        if not snaps: continue
        snap = snaps[-1]; sl, ll = nlines(snap), nlines(live)
        if sl and ll / sl < 0.75: alerts.append('%s: SHRANK from %d lines (%s) to %d.' % (name, sl, os.path.basename(snap), ll))
        pfx = prefix or detect_prefix(snap)
        if pfx:
            sm, lm = max_id(snap, pfx, True), max_id(live, pfx, True)
            if sm > lm and max_id(os.path.join(d, archive) if archive else None, pfx, False) < sm:
                alerts.append('%s: highest id REGRESSED %s-%d (snapshot) -> %s-%d (live), not in archive - rows missing.' % (name, pfx, sm, pfx, lm))
        if not quiet and not alerts: print('[tripwire] %s OK (%d lines)' % (name, ll))
    with open(statep, 'w', encoding='utf-8') as f: json.dump(state, f)
    if not alerts: return 0
    ap_ = os.path.join(d, 'ALERT.txt')
    existing = open(ap_, encoding='utf-8', errors='replace').read() if os.path.exists(ap_) else ''
    new = [x for x in alerts if '  - ' + x not in existing]
    if new:
        text = ['[%s] TRIPWIRE ALERT' % datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')] + ['  - ' + x for x in new] + \
               ['  DO NOT WRITE to the watched files. Restore the newest good snapshot over the live file, keep the bad file in evidence\\,',
                '  add its md5 to evidence\\KNOWN_BAD_HASHES.txt, then delete this ALERT.txt and tell the devops lane/user.']
        with open(ap_, 'a', encoding='utf-8', newline='\n') as f: f.write('\n'.join(text) + '\n')
        print('\n'.join(text))
    else:
        print('[tripwire] ALERT (already recorded in ALERT.txt, not appended again):\n' + '\n'.join('  - ' + x for x in alerts))
    return 1

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='tripwire.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    ap.add_argument('--check', action='store_true'); ap.add_argument('--file', action='append', default=[])
    ap.add_argument('--grace', type=float, default=15); ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--watch', action='store_true'); ap.add_argument('--interval', type=float, default=300)
    ap.add_argument('--max-runs', type=int, default=0, help='with --watch: stop after N runs (0 = forever)')
    a = ap.parse_args(argv)
    root = pr.find_root(None, a.project_root, __file__, TOOL)
    d = pr.state_dir(root)
    alert = os.path.join(d, 'ALERT.txt')
    if a.check:
        if os.path.exists(alert):
            print('ALERT PRESENT: %s - write nothing; tell the devops lane/user' % alert); return 1
        print('no ALERT (%s absent)' % alert); return 0
    watched = []
    for x in a.file:
        p = (x.split(':') + ['', ''])[:3]; watched.append((p[0], p[1] or None, p[2] or None))
    if not watched: watched = pr.read_watched(root)
    if not watched and os.path.exists(os.path.join(d, 'BOARD.md')): watched = [('BOARD.md', None, 'BOARD_ARCHIVE.md')]
    if not watched: print('tripwire: nothing to watch - pass --file or fill state\\watched.txt', file=sys.stderr); return 2
    if not a.watch: return run_once(root, d, watched, a.grace, a.quiet)
    rc, n = 0, 0
    try:
        while True:
            rc = max(rc, run_once(root, d, watched, a.grace, a.quiet)); n += 1
            if a.max_runs and n >= a.max_runs: return rc
            time.sleep(a.interval)
    except KeyboardInterrupt:
        return rc

if __name__ == '__main__':
    sys.exit(main())
