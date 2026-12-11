#!/usr/bin/env python3
"""run_once.py - run a ONE-OFF script so it cannot outlive its job or shadow anything.

The script is copied into a brand-new private temp directory, run with `python -I` (isolated: no script-dir/cwd on
sys.path, no env vars, no user site) and the directory is deleted afterwards - success or failure. Nothing is left
behind to be re-run, imported, or mistaken for a tool later. (A leftover scratch script named after a stdlib module once overwrote a shared file this way.)

usage: python -P run_once.py [--project-root DIR] SCRIPT.py [args...]   (script path relative to the project root, or absolute inside it)

It also WARNS (does not block) when the script appears to write a live shared board directly instead of going through
safe_write.py or board_apply.py, and when its filename is a stdlib module name.
"""
import os, re, shutil, subprocess, sys, tempfile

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

def main():
    argv = sys.argv[1:]; pr = None
    if argv[:1] == ['--project-root'] and len(argv) >= 2: pr = argv[1]; argv = argv[2:]
    if not argv: print(__doc__); return 2
    root = kit_root(pr); LIVE_PATH_REGEX = live_regex(root)
    src = in_root(root, argv[0], 'script'); args = argv[1:]
    if not os.path.isfile(src): print('run_once: no such script %s' % src, file=sys.stderr); return 2
    stem = os.path.splitext(os.path.basename(src))[0]
    text = open(src, encoding='utf-8', errors='replace').read()
    if stem in sys.stdlib_module_names:
        print('run_once: NOTE - "%s" is a stdlib module name; it is safe here (private dir + -I) but never leave it anywhere else' % stem, file=sys.stderr)
    if LIVE_PATH_REGEX and re.search(LIVE_PATH_REGEX, text) and re.search(r'open\([^)]*["\']w|write_text|shutil\.(copy|move)|os\.(replace|rename)', text) \
            and 'safe_write' not in text and 'expect' not in text.lower():
        print('run_once: WARNING - this script appears to WRITE a live shared file directly with no expected-state check.\n'
              '          Use board_apply.py (edit spec) or safe_write.py (compare-and-swap) instead.', file=sys.stderr)
    td = tempfile.mkdtemp(prefix='run_once_')
    try:
        dst = os.path.join(td, 'job_%d.py' % os.getpid())
        shutil.copyfile(src, dst)
        return subprocess.call([sys.executable, '-I', dst] + args, cwd=td)
    finally:
        shutil.rmtree(td, ignore_errors=True)

if __name__ == '__main__':
    sys.exit(main())
