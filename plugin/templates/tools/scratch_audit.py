"""Kit: scratch_audit 0.1.0  built-from kit 0.3.0
scratch_audit.py - find the hazard that lets a leftover script overwrite a shared file. PROJECT-SCOPED by default.

Scans THIS project's own Claude session scratch dirs - the harness temp folder named from the project path:
  <TEMP>\\claude\\<sanitized-project-path>\\*\\scratchpad   (sanitized = every non-alphanumeric char -> '-', <root> -> <drive>--<root>)
plus any extra dirs you name that lie INSIDE the project root. Looks for:
  1. SHADOW    a .py file named like a Python stdlib module (copy.py, inspect.py ...): any script run from that directory
               imports IT instead of the stdlib module and runs its top-level code.
  2. LIVEWRITE a .py that writes a live shared file (state\\live_paths.regex) and has no __main__ guard.
Read-only except: it (re)writes state\\SCRATCH_HAZARDS.txt with the current findings (removed when clean; --no-hazards-file
skips this), and --quarantine renames findings to <name>.DISABLED. Exit 1 if anything is found, 2 on refusal/usage.

usage: python -P <U>\\tools\\scratch_audit.py [--project-root DIR] [--include-subdirs] [--older-than H] [--quarantine]
                                             [--all-projects [--confirm-outside-project]] [--temp-base DIR] [extra_dir ...]
  --include-subdirs  also scan temp folders of sessions opened in a subfolder/worktree of the project (name starts with
                     sanitized(root)+'-'); opt-in because the sanitizing is lossy.
  --all-projects     scan EVERY project's scratch dirs under <TEMP>\\claude (opt-in system-wide read).
  --quarantine       rename findings to .DISABLED; needs --older-than H (H>0) so a live session's file is not yanked; with
                     --all-projects it is REFUSED (exit 2) unless --confirm-outside-project.
  --older-than H     only report/act on files not modified for H hours (default 0 = all)
  --temp-base DIR    temp base to look in for DIR\\claude (default: the system temp dir and %LOCALAPPDATA%\\Temp)
Python >= 3.10 (sys.stdlib_module_names), standard library only.
"""
import argparse, glob, os, re, sys, tempfile, time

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
TOOL, VERSION = 'scratch_audit', '0.1.0'
WRITES = r'open\([^)]*["\']w|write_text|shutil\.(copy|move)|os\.(replace|rename)'

def sanitize(p): return re.sub(r'[^A-Za-z0-9]', '-', os.path.abspath(p))

def temp_claude_dirs(bases):
    out, seen = [], set()
    for base in bases:
        d = os.path.join(base, 'claude'); k = os.path.normcase(os.path.realpath(d))
        if os.path.isdir(d) and k not in seen: seen.add(k); out.append(d)
    return out

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='scratch_audit.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    ap.add_argument('--include-subdirs', action='store_true'); ap.add_argument('--older-than', type=float, default=0.0)
    ap.add_argument('--quarantine', action='store_true'); ap.add_argument('--all-projects', action='store_true')
    ap.add_argument('--confirm-outside-project', action='store_true'); ap.add_argument('--temp-base')
    ap.add_argument('--no-hazards-file', action='store_true'); ap.add_argument('extra', nargs='*')
    a = ap.parse_args(argv)
    if a.quarantine and a.all_projects and not a.confirm_outside_project:
        print('scratch_audit: REFUSED - --quarantine with --all-projects would rename files of OTHER projects.\n'
              '  Re-run with --confirm-outside-project if you really mean that (or drop --all-projects).', file=sys.stderr); return 2
    if a.quarantine and a.older_than <= 0:
        print('scratch_audit: REFUSED - --quarantine needs --older-than H (H > 0)', file=sys.stderr); return 2
    root = pr.find_root(a.extra[0] if a.extra else None, a.project_root, __file__, TOOL)
    std = set(sys.stdlib_module_names); rx = pr.load_regex(root)
    mine = {sanitize(root), sanitize(os.path.realpath(root))}
    bases = [a.temp_base] if a.temp_base else [tempfile.gettempdir()] + ([os.path.join(os.environ['LOCALAPPDATA'], 'Temp')] if os.environ.get('LOCALAPPDATA') else [])
    roots = []
    for base in temp_claude_dirs(bases):
        for name in sorted(os.listdir(base)):
            if a.all_projects or name in mine or (a.include_subdirs and any(name.startswith(m + '-') for m in mine)):
                roots += glob.glob(os.path.join(glob.escape(base), glob.escape(name), '*', 'scratchpad'))
    for e in a.extra:
        q = os.path.abspath(e)
        if not a.all_projects and not pr.inside(root, q):
            print('scratch_audit: REFUSED - extra dir %s is outside the project root (use --all-projects)' % q, file=sys.stderr); return 2
        roots.append(q)
    print('scratch_audit: scope = %s; %d scratch dir(s)' % ('ALL PROJECTS' if a.all_projects else 'project ' + root, len(roots)))
    allowed = [os.path.realpath(r) for r in roots]
    def old_enough(p): return (time.time() - os.path.getmtime(p)) / 3600.0 >= a.older_than
    def disable(p):
        if a.quarantine and old_enough(p) and any(pr.inside(r, p) for r in allowed):
            os.replace(p, p + '.DISABLED'); print('  quarantined -> %s.DISABLED' % p)
    findings = []
    for r in roots:
        for p in glob.glob(os.path.join(glob.escape(r), '**', '*.py'), recursive=True):
            stem = os.path.splitext(os.path.basename(p))[0]
            try: s = open(p, encoding='utf-8', errors='replace').read()
            except OSError: continue
            if not old_enough(p): continue
            if stem in std:
                findings.append('SHADOW    %s  (stdlib module "%s")' % (p, stem)); disable(p); continue
            if rx.search(s) and re.search(WRITES, s) and '__main__' not in s:
                findings.append('LIVEWRITE %s  (writes a live file, no __main__ guard)' % p); disable(p)
    for f in findings: print(f)
    print('scratch_audit: %d finding(s)' % len(findings))
    if not a.no_hazards_file:
        hz = os.path.join(pr.state_dir(root), 'SCRATCH_HAZARDS.txt')
        try:
            if findings:
                os.makedirs(os.path.dirname(hz), exist_ok=True)
                with open(hz, 'w', encoding='utf-8', newline='\n') as f:
                    f.write('[%s] scratch_audit findings (remove the files, then re-run scratch_audit.py):\n' % pr.now_iso() + '\n'.join('  ' + x for x in findings) + '\n')
            elif os.path.exists(hz): os.remove(hz)
        except OSError as e: print('scratch_audit: could not update SCRATCH_HAZARDS.txt: %s' % e, file=sys.stderr)
    return 1 if findings else 0

if __name__ == '__main__':
    sys.exit(main())
