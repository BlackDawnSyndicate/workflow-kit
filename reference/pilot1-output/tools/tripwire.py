#!/usr/bin/env python3
"""tripwire.py - READ-ONLY tripwire for shared files outside git. Run it every few minutes from a scheduler.

It never writes the watched files. It appends to <DIR>/ALERT.txt (never auto-deleted; a human removes it) and exits 1
when it finds any of:
  KNOWN-BAD   live file is byte-identical (md5) to a recorded stale copy listed in <DIR>/evidence/KNOWN_BAD_HASHES.txt
              ("<md5>  <note>" per line). Catches a stale-copy restore that is LARGER than the live file.
  ID REGRESS  the highest id (PREFIX-N in a table row's first cell) is lower than in the newest snapshot AND that id
              is not in the archive file. Ids only increase. Catches a stale restore the shrink guard cannot see.
  UNLOGGED    the live sha256 has not matched the last WRITE_LOG.jsonl entry (safe_write.py) for > GRACE minutes:
              something wrote the file without a logged tool (hash chain).
  SHRINK      live line count < 75% of the newest snapshot. NOTE: BLIND to a stale restore that has MORE lines.
usage: python -P tripwire.py [--project-root DIR] [--dir DIR] [--watch NAME:PREFIX:ARCHIVE ...] [--grace MIN] [--quiet]
PROJECT-LOCAL: root = --project-root > env KIT_PROJECT_ROOT > nearest ancestor holding .kit/. <DIR> defaults to <root>/state and must be
inside the root (else exit 2). What to watch: --watch (repeatable; PREFIX/ARCHIVE may be empty) or <root>/.kit/watched.txt, one
'NAME|PREFIX|ARCHIVE' per line (names relative to <DIR>); none configured -> exit 2. Snapshots: <DIR>/.snapshots/<name>.<YYYYMMDD-HHMMSS>.
Python >= 3.8, stdlib only.
"""
import argparse, datetime, glob, hashlib, json, os, re, sys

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

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root'); ap.add_argument('--dir'); ap.add_argument('--watch', action='append', default=[])
    ap.add_argument('--grace', type=float, default=15); ap.add_argument('--quiet', action='store_true'); a = ap.parse_args()
    root = kit_root(a.project_root); d = in_root(root, a.dir or 'state', '--dir')
    WATCHED = [tuple((x.split(':') + ['', ''])[:3]) for x in a.watch]
    wf = os.path.join(root, '.kit', 'watched.txt')
    if not WATCHED and os.path.exists(wf):
        WATCHED = [tuple(((l.strip().split('|') + ['', ''])[:3])) for l in open(wf, encoding='utf-8') if l.strip() and not l.startswith('#')]
    if not WATCHED: print('tripwire: nothing to watch - pass --watch or fill %s' % wf, file=sys.stderr); return 2
    WATCHED = [(n, pf or None, ar or None) for n, pf, ar in WATCHED]
    snapdir = os.path.join(d, '.snapshots'); statep = os.path.join(d, '.tripwire_state.json')
    state = json.load(open(statep)) if os.path.exists(statep) else {}
    bad, last = {}, {}
    bp = os.path.join(d, 'evidence', 'KNOWN_BAD_HASHES.txt')
    if os.path.exists(bp):
        for l in open(bp, encoding='utf-8'):
            m = re.match(r'^([0-9a-fA-F]{32})\s+(.*)$', l)
            if m: bad[m.group(1).lower()] = m.group(2)
    lp = os.path.join(d, 'WRITE_LOG.jsonl')
    if os.path.exists(lp):
        for l in open(lp, encoding='utf-8'):
            try: e = json.loads(l)
            except ValueError: continue
            last[e.get('file')] = e
    alerts, now = [], datetime.datetime.now(datetime.timezone.utc)
    for name, prefix, archive in WATCHED:
        live = os.path.join(d, name)
        if not os.path.exists(live): continue
        md5 = digest(live, 'md5')
        if md5 in bad: alerts.append('%s: byte-identical to a KNOWN-BAD stale copy (%s) - overwritten.' % (name, bad[md5]))
        if name in last:
            if digest(live, 'sha256') != last[name]['sha_after']:
                since = datetime.datetime.fromisoformat(state.setdefault(name, now.isoformat()))
                mins = (now - since).total_seconds() / 60
                if mins > a.grace:
                    alerts.append('%s: UNLOGGED CHANGE - hash differs from the last logged write (%s at %s) for %d min.'
                                  % (name, last[name].get('who'), last[name].get('ts'), mins))
            else: state.pop(name, None)
        snaps = sorted(glob.glob(os.path.join(snapdir, glob.escape(name) + '.[0-9]*')))
        if not snaps: continue
        snap = snaps[-1]; sl, ll = nlines(snap), nlines(live)
        if sl and ll / sl < 0.75: alerts.append('%s: SHRANK from %d lines (%s) to %d.' % (name, sl, os.path.basename(snap), ll))
        if prefix:
            sm, lm = max_id(snap, prefix, True), max_id(live, prefix, True)
            if sm > lm and max_id(os.path.join(d, archive) if archive else None, prefix, False) < sm:
                alerts.append('%s: highest id REGRESSED %s-%d (snapshot) -> %s-%d (live), not in archive - rows missing.'
                              % (name, prefix, sm, prefix, lm))
        if not a.quiet and not alerts: print('[tripwire] %s OK (%d lines)' % (name, ll))
    json.dump(state, open(statep, 'w'))
    if alerts:
        text = ['[%s] TRIPWIRE ALERT' % datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')] + ['  - ' + x for x in alerts] + \
               ['  DO NOT WRITE to the files. Restore the newest good snapshot over the live file, keep the bad file in evidence/,',
                '  then delete this ALERT.txt and tell <ESCALATION>.']
        with open(os.path.join(d, 'ALERT.txt'), 'a', encoding='utf-8') as f: f.write('\n'.join(text) + '\n')
        print('\n'.join(text)); return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
