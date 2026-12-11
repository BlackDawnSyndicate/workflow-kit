"""Kit: run_once 0.1.0  built-from kit 0.3.0
run_once.py - run a ONE-OFF script so it cannot outlive its job or shadow anything.

The script is copied into a brand-new private temp directory, run with `python -I` (isolated: no script dir or cwd on
sys.path, no env vars, no user site) and the directory is deleted afterwards, success or failure. Nothing is left
behind to be re-run, imported or mistaken for a tool later (a leftover scratch script named after a stdlib module
once overwrote a shared board this way). It WARNS (never blocks) when the script looks like it writes a live shared
file directly instead of through safe_write.py / board_apply.py / board_add.py, or is named like a stdlib module.
Live paths come from state\\live_paths.regex (one Python re per line, # comments, no escaping of |).

usage: python -P <U>\\tools\\run_once.py [--project-root DIR] SCRIPT.py [args...]
SCRIPT may live anywhere readable (scratch dirs are usually outside the project; it is only COPIED, never run in place).
The isolated run has no CLAUDE_WHO: pass --who explicitly to any tool the job calls.
Exit: the script's own exit code | 2 usage / no such script.   Python >= 3.11, standard library only.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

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
TOOL, VERSION = 'run_once', '0.1.0'
WRITES = r'open\([^)]*["\']w|write_text|shutil\.(copy|move)|os\.(replace|rename)'

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='run_once.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    ap.add_argument('script'); ap.add_argument('args', nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    src = os.path.abspath(a.script)
    if not os.path.isfile(src): print('run_once: no such script %s' % src, file=sys.stderr); return 2
    try: root = pr.find_root(None, a.project_root, __file__, TOOL)
    except SystemExit: root = None
    stem = os.path.splitext(os.path.basename(src))[0]
    text = open(src, encoding='utf-8', errors='replace').read()
    if stem in sys.stdlib_module_names:
        print('run_once: NOTE - "%s" is a stdlib module name; safe here (private dir + -I) but never leave it anywhere else' % stem, file=sys.stderr)
    live = pr.load_regex(root) if root else None
    if live and live.search(text) and re.search(WRITES, text) and 'safe_write' not in text and 'expect' not in text.lower():
        print('run_once: WARNING - this script appears to WRITE a live shared file directly with no expected-state check.\n'
              '          Use board_apply.py / board_add.py (specs) or safe_write.py (compare-and-swap) instead.', file=sys.stderr)
    td = tempfile.mkdtemp(prefix='run_once_')
    try:
        dst = os.path.join(td, 'job_%d.py' % os.getpid())
        shutil.copyfile(src, dst)
        return subprocess.call([sys.executable, '-I', dst] + a.args, cwd=td)
    finally:
        shutil.rmtree(td, ignore_errors=True)

if __name__ == '__main__':
    sys.exit(main())
