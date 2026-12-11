> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-scratch-hygiene
name: Scratch-script hygiene
version: 0.1.1
kind: rule
used_by: [vr-state-protection]
---

# Scratch-script hygiene

## What it is
Throwaway scripts are the most dangerous thing in a working directory: they are written against yesterday's state,
nobody remembers them, and the language runtime can execute them *without anyone calling them*. In Python a script's
own directory is first on `sys.path`, so a file named like a stdlib module (`copy.py`, `inspect.py`, `io.py`...)
is imported in place of the real module by any other script run from that directory, and its top-level code runs.
Rule part (lite) plus three small tools (full): `run_once.py`, `scratch_audit.py`, and the `PYTHONSAFEPATH` setting.

## The part itself

### Rule (lite - paste under `Kit: c-scratch-hygiene 0.1.0`)
1. **Never name a script after a stdlib module** (`copy`, `inspect`, `json`, `re`, `io`, `random`, `test`...).
2. **A script that writes a live shared file does not live where agents run Python from** (scratch/working
   directories). Keep such scripts out of them, or delete them the same turn.
3. **One-off scripts**: top-level code under `if __name__ == "__main__":`; write only through `c-safe-write`; delete or
   rename to `*.DISABLED` right after use. Never reuse an old script: re-derive from current state.
4. Run Python as `python -P script.py` (or `python -I`) so the script's directory is not put on `sys.path`.
5. **A stray unexplained output line is evidence**: search the scratch directories for that exact string before
   assuming it is noise.

### `PYTHONSAFEPATH` (full) - confirm-first
Setting `PYTHONSAFEPATH=1` (Python 3.11+) is the same as `-P` for every run. It is an environment/settings change:
ask the user first (START-HERE rule), then set it in the project's tool/agent environment settings. Declined ->
record it and keep using `-P` by hand.

### `run_once.py` (full) - run a one-off job so it cannot outlive itself
Copies the script into a fresh private temp dir, runs it with `python -I`, deletes the dir afterwards. Warns (does
not block) when the script looks like it writes a live shared file with no expected-state check, or is stdlib-named.
Put the regex for your live paths in `<root>/.kit/live_paths.regex` (unset = no warning). Tested: a `copy.py` that raises runs harmlessly and leaves nothing.
```python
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
```

### `scratch_audit.py` (full) - find the leftovers
Read-only scan of **this project's own** Claude session scratch dirs (`<TEMP>\claude\<sanitized-project-path>\*\scratchpad`; sanitized = non-alphanumerics
to `-`) for stdlib-named `.py` files (SHADOW) and scripts that write a live file with no `__main__` guard (LIVEWRITE; needs
`.kit/live_paths.regex`). **Other projects' scratch dirs are never scanned** unless `--all-projects`; `--include-subdirs` adds sessions opened in
a worktree/subfolder of the project (the sanitizing is lossy, so it is opt-in). Exit 1 on findings. `--quarantine --older-than H` renames
findings to `*.DISABLED` (opt-in; age gate protects a live session's file); with `--all-projects` it is refused unless `--confirm-outside-project`. Run it hourly from the watcher
(`c-snapshot-guard` scheduling) and on session start.
```python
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
```

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `.kit/live_paths.regex` | one-line regex matching your live shared paths (optional; unset = LIVEWRITE check off) | `state[/\\]+(BOARD\|LEDGER)[.]md` |
| scratch dirs | derived, not configured: the harness temp folder named from the project root | - |

## Verify
Create `copy.py` containing `raise AssertionError` in a test dir inside the project: `scratch_audit.py <dir>` prints SHADOW, exit 1; the same file in a
different project's temp folder is NOT reported (only with `--all-projects`);
`run_once.py` on it runs, prints the traceback and leaves no file behind.

## Reasons (incidents)
- 2026-07-25 - a restore script `copy.py` (copies a rebuilt file over the live board, prints "restored board: N bytes")
  was written into a session scratch directory during a rebuild and forgotten.
- 2026-09-26 and 2026-10-08 - the live board silently reverted to that stale copy twice. Whenever any script run from
  that directory FAILED, Python's traceback machinery imported `copy`, found ours first and ran it (reproduced in a
  throwaway dir). The permission classifier never saw it: it gates the command a tool issues, and the overwrite was a
  side effect inside an allowed process. The stray `restored board:` output line was the clue. Undetected ~25 hours the
  second time -> this rule set, plus the tripwire in `c-snapshot-guard`.

## Changelog
- 0.1.1 - project-local: root from `--project-root` / `KIT_PROJECT_ROOT` / nearest `.kit/`; `scratch_audit` scans only the project's own session scratch dirs by default (`--all-projects` opt-in, quarantine outside the project needs `--confirm-outside-project`); `run_once` takes the live regex from `.kit/live_paths.regex`.
- 0.1.0 - initial: generalized from Example A `tools/run_once.py` and `scratch_audit.py` (2026-10-09).
