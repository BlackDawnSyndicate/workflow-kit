#!/usr/bin/env python3
r"""scratch_audit.py - find the hazard that lets a leftover script overwrite a shared file. PROJECT-SCOPED by default.

Scans THIS project's own Claude session scratch dirs - the harness temp folder named from the project path:
  <TEMP>\claude\<sanitized-project-path>\*\scratchpad     (sanitized = every non-alphanumeric char -> '-',
  e.g. <root> -> <drive>--<root>)  - plus any extra dirs you name that lie INSIDE the project root. For:
  1. SHADOW    a .py file named like a Python stdlib module (copy.py, inspect.py ...): any script run from that
               directory imports IT instead of the stdlib module and executes its top-level code.
  2. LIVEWRITE a .py whose top level writes a live shared file (regex: --live-regex or <root>/.kit/live_paths.regex;
               unset = check off) and has no __main__ guard.
Read-only unless --quarantine. Exit 1 if anything is found, 2 on refusal/usage.
usage: python -P scratch_audit.py [--project-root DIR] [--include-subdirs] [--live-regex RX] [--older-than H]
                                  [--quarantine] [--all-projects [--confirm-outside-project]] [extra_dir ...]
  --include-subdirs  also scan harness temp folders of sessions opened in a subfolder/worktree of the project
                     (name starts with sanitized(root)+'-'). The sanitizing is LOSSY, so a sibling project literally
                     named '<project>-x' would match; hence opt-in.
  --all-projects     scan EVERY project's scratch dirs under <TEMP>\claude (system-wide read; opt-in).
  --quarantine       rename findings to <name>.DISABLED. Needs --older-than H (H > 0) so a live session's file is not yanked.
                     With --all-projects it is REFUSED (exit 2) unless --confirm-outside-project is also given, because
                     it would then rename files that belong to OTHER projects. Files outside every scanned root are never touched.
  --older-than H     only report/act on files not modified for H hours (default 0 = all)
Python >= 3.10 (sys.stdlib_module_names), stdlib only.
"""
import os, re, sys, glob, time, argparse, tempfile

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

def sanitize(p): return re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(p))

def temp_claude_dirs():
    out = []
    bases = [tempfile.gettempdir()]
    if os.environ.get('LOCALAPPDATA'): bases.append(os.path.join(os.environ['LOCALAPPDATA'], 'Temp'))
    for base in bases:
        d = os.path.join(base, 'claude')
        if os.path.isdir(d) and os.path.normcase(os.path.realpath(d)) not in [os.path.normcase(os.path.realpath(x)) for x in out]: out.append(d)
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root'); ap.add_argument('--include-subdirs', action='store_true')
    ap.add_argument('--live-regex'); ap.add_argument('--older-than', type=float, default=0.0); ap.add_argument('--quarantine', action='store_true')
    ap.add_argument('--all-projects', action='store_true'); ap.add_argument('--confirm-outside-project', action='store_true')
    ap.add_argument('extra', nargs='*'); a = ap.parse_args()
    if a.quarantine and a.all_projects and not a.confirm_outside_project:
        print('scratch_audit: REFUSED - --quarantine with --all-projects would rename files of OTHER projects.\n'
              '  Re-run with --confirm-outside-project if you really mean that (or drop --all-projects).', file=sys.stderr); return 2
    if a.quarantine and a.older_than <= 0:
        print('scratch_audit: REFUSED - --quarantine needs --older-than H (H > 0)', file=sys.stderr); return 2
    root = kit_root(a.project_root); std = set(sys.stdlib_module_names); rx = live_regex(root, a.live_regex)
    mine = {sanitize(root), sanitize(os.path.realpath(root))}; roots = []   # short/long Windows path forms
    for base in temp_claude_dirs():
        for name in sorted(os.listdir(base)):
            if a.all_projects or name in mine or (a.include_subdirs and any(name.startswith(m + '-') for m in mine)):
                roots += glob.glob(os.path.join(glob.escape(base), glob.escape(name), '*', 'scratchpad'))
    for e in a.extra:
        q = os.path.abspath(e)
        if not a.all_projects and not inside(root, q):
            print('scratch_audit: REFUSED - extra dir %s is outside the project root (use --all-projects)' % q, file=sys.stderr); return 2
        roots.append(q)
    print('scratch_audit: scope = %s; %d scratch dir(s)' % ('ALL PROJECTS' if a.all_projects else 'project ' + root, len(roots)))
    allowed = [os.path.realpath(r) for r in roots]
    def old_enough(p): return (time.time() - os.path.getmtime(p)) / 3600.0 >= a.older_than
    def disable(p):
        if a.quarantine and old_enough(p) and any(inside(r, p) for r in allowed):
            os.replace(p, p + '.DISABLED'); print('  quarantined -> %s.DISABLED' % p)
    found = 0
    for r in roots:
        for p in glob.glob(os.path.join(glob.escape(r), '**', '*.py'), recursive=True):
            stem = os.path.splitext(os.path.basename(p))[0]
            try: s = open(p, encoding='utf-8', errors='replace').read()
            except OSError: continue
            if not old_enough(p): continue
            if stem in std:
                found += 1; print('SHADOW    %s  (stdlib module "%s")' % (p, stem)); disable(p); continue
            if rx and re.search(rx, s) and re.search(r'open\([^)]*["\']w|write_text|shutil\.(copy|move)|os\.(replace|rename)', s) and '__main__' not in s:
                found += 1; print('LIVEWRITE %s  (writes a live file, no __main__ guard)' % p); disable(p)
    print('scratch_audit: %d finding(s)' % found)
    return 1 if found else 0

if __name__ == '__main__':
    sys.exit(main())
