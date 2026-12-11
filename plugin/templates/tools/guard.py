"""Kit: guard 0.1.0  built-from kit 0.3.0
guard.py - snapshot + retention + shrink guard for shared files outside git (replaces guard.sh; no bash needed).

  snapshot  copy each FILE to state\\.snapshots\\<name>.<YYYYMMDD-HHMMSS> (a -NN suffix if that second is taken)
  verify    compare each FILE's line count with its newest snapshot; shrank below --ratio-pct (default 75) -> ALERT, exit 1
  prune     per file: keep all snapshots <= 48h old; 48h-30d keep only the OLDEST of each calendar day; older: delete
Run verify before AND after a write; an archive sweep legitimately shrinks a file, so verify first and snapshot right after.
Verify is blind to a stale restore with MORE lines: that is what tripwire.py is for.

usage: python -P <U>\\tools\\guard.py snapshot|verify|prune [FILE ...] [--ratio-pct N] [--snapdir DIR]
FILE: relative to the project root (or to state\\, e.g. BOARD.md) or absolute inside it; none given -> state\\watched.txt, else
state\\BOARD.md. SNAPDIR defaults to state\\.snapshots and must be inside the root. Root: --project-root or the target path
or the script location (no env var); outside the root is refused (exit 2).
Exit: 0 ok | 1 verify ALERT | 2 usage/outside root.   Python >= 3.11, standard library only.
"""
import argparse, datetime, glob, os, re, shutil, sys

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
TOOL, VERSION = 'guard', '0.1.0'

def nlines(p):
    with open(p, 'rb') as f: return sum(1 for _ in f)

def snaps_of(snapdir, name):
    return sorted(glob.glob(os.path.join(glob.escape(snapdir), glob.escape(name) + '.[0-9]*')))

def stamp_of(path):
    m = re.search(r'\.(\d{8})-(\d{6})(?:-\d+)?$', path)
    return datetime.datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M%S') if m else None

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='guard.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    ap.add_argument('cmd', choices=['snapshot', 'verify', 'prune']); ap.add_argument('files', nargs='*')
    ap.add_argument('--ratio-pct', type=int, default=75); ap.add_argument('--snapdir'); ap.add_argument('--now', help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    root = pr.find_root(a.files[0] if a.files else None, a.project_root, __file__, TOOL)
    snapdir = pr.in_root(root, a.snapdir or os.path.join('state', '.snapshots'), '--snapdir', TOOL)
    files = [pr.in_root(root, f, 'file', TOOL, search_state=True) for f in a.files]
    if not files:
        w = pr.read_watched(root)
        files = [os.path.join(pr.state_dir(root), n) for n, _, _ in w] or [os.path.join(pr.state_dir(root), 'BOARD.md')]
    now = datetime.datetime.strptime(a.now, '%Y%m%d%H%M%S') if a.now else datetime.datetime.now()
    rc = 0
    for f in files:
        b = os.path.basename(f)
        if not os.path.isfile(f): print('[guard] %s: not found, skipping' % f); continue
        if a.cmd == 'snapshot':
            os.makedirs(snapdir, exist_ok=True)
            st = now.strftime('%Y%m%d-%H%M%S'); dst = os.path.join(snapdir, '%s.%s' % (b, st)); n = 1
            while os.path.exists(dst): n += 1; dst = os.path.join(snapdir, '%s.%s-%02d' % (b, st, n))
            shutil.copyfile(f, dst); print('[snapshot] %s -> %s (%d lines)' % (b, os.path.basename(dst), nlines(f)))
        elif a.cmd == 'verify':
            sn = snaps_of(snapdir, b)
            if not sn: print('[guard] %s: no snapshot yet - OK' % b); continue
            x, n = nlines(sn[-1]), nlines(f)
            if x == 0: print('[guard] %s: snapshot empty, skipping' % b); continue
            if n * 100 // x < a.ratio_pct:
                print('[guard] ALERT: %s shrank from %d to %d lines - DO NOT WRITE; verify the shrink was intentional (an archive sweep '
                      'legitimately shrinks it: then take a fresh snapshot); else tell the devops lane/user' % (b, x, n)); rc = 1
            else: print('[guard] %s: OK (%d vs %d lines)' % (b, n, x))
        else:
            prev_day, kept, deleted = None, 0, 0
            for s in snaps_of(snapdir, b):
                t = stamp_of(s)
                if t is None: print('[prune] WARN: cannot parse stamp of %s - skipped' % s); continue
                age = (now - t).total_seconds() / 3600
                if age <= 48: kept += 1; continue
                if age <= 720:
                    day = t.date()
                    if prev_day == day: os.remove(s); deleted += 1
                    else: prev_day = day; kept += 1
                else: os.remove(s); deleted += 1
            print('[prune] %s: kept %d, deleted %d' % (b, kept, deleted))
    return rc

if __name__ == '__main__':
    sys.exit(main())
