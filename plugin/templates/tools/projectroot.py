r"""Kit: projectroot 0.1.0  built-from kit 0.3.0
projectroot.py - shared helper for the project tools; imported by the sibling tools BY FILE PATH (not site-packages).

Finds the project root <U>: the first folder, walking UP, that contains both state\PIPELINE.state.md and tools\.
Root precedence: --project-root > ABSOLUTE target path walk-up > this script's own location (<script>\..) >
(relative target / cwd walk-up). No environment variable is ever read for root discovery. A path outside the
root is refused with exit 2. Relative paths resolve against the root (then the cwd if that file exists there).

Usage: not run directly (python -P projectroot.py --version prints the version).
Exit codes used by the tools: 0 ok, 1 finding/alert, 2 usage or outside root, 3 precondition failed, 4 verify failed, 5 locked.
"""
import datetime, hashlib, importlib.util, os, re, sys

TOOL_VERSION = '0.1.0'
KIT = '0.3.0'
HERE = os.path.dirname(os.path.abspath(__file__))


def setup_console():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'):
            try: s.reconfigure(encoding='utf-8', errors='replace')
            except Exception: pass


def die(code, msg, tool='kit'):
    print('%s: %s' % (tool, msg), file=sys.stderr)
    sys.exit(code)


def add_common(ap, tool, version):
    ap.add_argument('--version', action='version', version='%s %s (kit %s)' % (tool, version, KIT))
    ap.add_argument('--project-root', metavar='DIR', help='project root (the folder holding state/PIPELINE.state.md and tools/); '
                    'normally discovered from the target path')


def is_root(d):
    return os.path.isfile(os.path.join(d, 'state', 'PIPELINE.state.md')) and os.path.isdir(os.path.join(d, 'tools'))


def walk_up(start):
    d = os.path.abspath(start)
    while True:
        if is_root(d): return d
        p = os.path.dirname(d)
        if p == d: return None
        d = p


def find_root(target=None, explicit=None, script=None, tool='kit'):
    if explicit:
        r = os.path.abspath(explicit)
        if not is_root(r): die(2, 'not a project root (needs state/PIPELINE.state.md and tools/): %s' % r, tool)
        return r
    if target and os.path.isabs(target):
        r = walk_up(target)
        if r: return r
    sd = os.path.dirname(os.path.abspath(script or __file__))
    cand = os.path.dirname(sd)
    if is_root(cand): return cand
    if target and not os.path.isabs(target):
        r = walk_up(target)
        if r: return r
    r = walk_up(os.getcwd())
    if r: return r
    die(2, 'no project root found (no folder with state/PIPELINE.state.md and tools/ above %s, the tool, or the cwd); '
           'pass --project-root' % (target or os.getcwd()), tool)


def inside(root, p):
    r = os.path.normcase(os.path.realpath(root)); q = os.path.normcase(os.path.realpath(p))
    return q == r or q.startswith(r.rstrip(os.sep) + os.sep)


def resolve(root, p, search_state=False):
    if os.path.isabs(p): return os.path.abspath(p)
    a = os.path.join(root, p)
    if os.path.exists(a): return os.path.abspath(a)
    if search_state and os.path.exists(os.path.join(root, 'state', p)): return os.path.abspath(os.path.join(root, 'state', p))
    c = os.path.abspath(p)
    if os.path.exists(c) and inside(root, c): return c
    return os.path.abspath(a)


def in_root(root, p, what='path', tool='kit', search_state=False):
    q = resolve(root, p, search_state)
    if not inside(root, q):
        die(2, 'REFUSED - %s %s is outside the project root %s' % (what, q, root), tool)
    return q


def state_dir(root): return os.path.join(root, 'state')
def rel(root, p): return os.path.relpath(p, root).replace(os.sep, '/')
def sha256_bytes(b): return hashlib.sha256(b).hexdigest()
def sha256_file(p):
    with open(p, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()
def now_iso(): return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def utc_now(): return datetime.datetime.now(datetime.timezone.utc)


def get_who(arg, tool='kit', required=True):
    w = arg or os.environ.get('CLAUDE_WHO')
    if not w and required: die(2, '--who NAME is required for writes (or set CLAUDE_WHO)', tool)
    return w or 'unknown'


def load_regex(root):
    r"""state\live_paths.regex: one Python re per line, # comments, NO escaping of |. Missing file -> default."""
    f = os.path.join(root, 'state', 'live_paths.regex')
    pats = []
    if os.path.isfile(f):
        for l in open(f, encoding='utf-8', errors='replace'):
            l = l.strip()
            if l and not l.startswith('#'): pats.append(l)
    if not pats: pats = [r'[\/]state[\/]']
    return re.compile('|'.join('(?:%s)' % p for p in pats))


def read_watched(root):
    r"""state\watched.txt: NAME|PREFIX|ARCHIVE per line (names relative to state\), # comments."""
    f = os.path.join(root, 'state', 'watched.txt'); out = []
    if os.path.isfile(f):
        for l in open(f, encoding='utf-8', errors='replace'):
            l = l.strip()
            if l and not l.startswith('#'):
                p = (l.split('|') + ['', ''])[:3]
                out.append((p[0].strip(), p[1].strip() or None, p[2].strip() or None))
    return out


def load_sibling(name):
    p = os.path.join(HERE, name + '.py')
    if not os.path.isfile(p): die(2, 'missing sibling tool file %s' % p)
    old = sys.dont_write_bytecode; sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location('kit_' + name, p)
        m = importlib.util.module_from_spec(spec); sys.modules['kit_' + name] = m; spec.loader.exec_module(m)
    finally:
        sys.dont_write_bytecode = old
    return m


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--version', action='version', version='projectroot %s (kit %s)' % (TOOL_VERSION, KIT))
    ap.parse_args()
    print('projectroot.py is a library; run project.py where.')
