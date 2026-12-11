> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-safe-write
name: Safe write (compare-and-swap, write log, edit specs)
version: 0.1.1
kind: script-pattern
used_by: [vr-state-protection, mc-coordination]
---

# Safe write (compare-and-swap, write log, edit specs)

## What it is
The one sanctioned way for a script to change a live shared file. A script freezes the assumptions of the moment it
was written; run later against changed state it destroys data. So every overwrite is **conditional** (the caller
passes the sha256 of the content it was written against; if the live file differs the write is refused), **traceable**
(every write appends the resulting hash to a write log) and **recoverable** (backup first, atomic replace, read-back
verify). Pairs with `c-sole-writer`: the sole writer decides *who* may write; safe-write makes *how* safe.
Three parts: the rule (lite), `safe_write.py` (full), and edit-specs-as-data `board_apply.py` (full).

## The part itself

### Rule (lite - paste under `Kit: c-safe-write 0.1.0`)
1. A write to `<SHARED_FILE>` states the state it expects. Before writing, **re-read the live file** and compare
   (hash, or the exact text being replaced). Differs -> stop, re-derive from the current state, never force.
2. Prefer a surgical edit (exact-string replace of the named row) to rewriting the whole file from a copy held in
   memory or in an older script.
3. A whole-file rewrite is only written *from* the current live content plus the intended change, never from a
   remembered, regenerated or "rebuilt" copy (`c-live-env-rule`).
4. After any edit made by a tool that does not log (a hand edit, an editor tool), record it: `attest` (full).

### `safe_write.py` (full) - compare-and-swap replace + write log
`replace` needs `--expect-sha` (or `ABSENT`); exit 3 = precondition failed (nothing written), 4 = read-back
mismatch, 5 = locked. `sha` prints the current hash; `attest` logs an edit made elsewhere; `log` shows the tail.
Log: `<dir>/WRITE_LOG.jsonl`, one JSON line per write (`ts, op, who, file, sha_before, sha_after, bytes, note`).
Backups: `<dir>/.snapshots/<name>.prewrite.<stamp>`. Tested: stale hash refused (3), fresh hash writes (0).
Run it as `python -P` (see `c-scratch-hygiene`). **Project-local:** every path derives from the project root (`--project-root`,
env `KIT_PROJECT_ROOT`, else the nearest ancestor holding `.kit/`); paths outside it are refused. See `INSTALL-SCOPES.md`.
```python
#!/usr/bin/env python3
"""safe_write.py - the ONLY sanctioned way for a script to overwrite a live shared file.

Why: a leftover script can silently overwrite a shared file. A script freezes assumptions; run later
against changed state it destroys data. This tool makes every overwrite conditional and traceable:
  * COMPARE-AND-SWAP: the caller passes the sha256 of the content it was written against; if the live file differs the
    write is REFUSED (exit 3). A stale script rerun months later therefore fails loudly and harmlessly.
  * BACKUP first (<dir>/.snapshots/<name>.prewrite.<stamp>), ATOMIC replace (temp file + os.replace), READ-BACK verify.
  * WRITE LOG: every write (and every `attest` of an edit made by another tool) appends one JSON line to
    <dir>/WRITE_LOG.jsonl. The tripwire (tripwire.py) alerts when the live file's hash stops matching the last logged
    hash for longer than a grace period: an UNLOGGED change means something went around the sanctioned tools.
  * single-writer LOCK file so two tools can't interleave.

usage:
  safe_write.py [--project-root DIR] sha     PATH
  safe_write.py [--project-root DIR] replace PATH --from NEWFILE --expect-sha SHA|ABSENT [--who WHO] [--note TEXT] [--log LOG] [--backup-dir DIR]
  safe_write.py [--project-root DIR] attest  PATH --who WHO [--note TEXT] [--log LOG]   # after an Edit-tool/hand edit: record the new hash
  safe_write.py [--project-root DIR] log     PATH [-n 5]
PROJECT ROOT: --project-root > env KIT_PROJECT_ROOT > nearest ancestor of the cwd containing a .kit/ folder. A relative PATH is resolved
against the root; PATH, --log and --backup-dir that fall OUTSIDE the root are REFUSED (exit 2). Nothing is hardcoded.
exit codes: 0 ok | 2 usage / no project root / path outside root | 3 precondition failed (live file differs) | 4 verify failed | 5 locked
Python >= 3.8 (3.11+ for -P), stdlib only.  Run it as `python -P safe_write.py ...` (or -I).
"""
import argparse, hashlib, json, os, sys, time, datetime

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

def sha256_bytes(b): return hashlib.sha256(b).hexdigest()

def sha_of(path):
    return sha256_bytes(open(path, 'rb').read()) if os.path.exists(path) else 'ABSENT'

def now_iso(): return datetime.datetime.now().astimezone().isoformat(timespec='seconds')

def log_path_for(path, log): return log or os.path.join(os.path.dirname(os.path.abspath(path)), 'WRITE_LOG.jsonl')

def append_log(path, log, op, who, before, after, nbytes, note):
    entry = {'ts': now_iso(), 'op': op, 'who': who or os.environ.get('CLAUDE_WHO', 'unknown'),
             'path': os.path.abspath(path), 'file': os.path.basename(path),
             'sha_before': before, 'sha_after': after, 'bytes': nbytes, 'note': note or ''}
    with open(log_path_for(path, log), 'a', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    return entry

class Lock:
    def __init__(self, path): self.p = os.path.join(os.path.dirname(os.path.abspath(path)), '.' + os.path.basename(path) + '.lock')
    def __enter__(self):
        for _ in range(60):
            try:
                fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd); return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.p) > 60: os.remove(self.p)   # stale lock
                except OSError: pass
                time.sleep(0.5)
        print('safe_write: LOCKED (%s) - another writer is active' % self.p, file=sys.stderr); sys.exit(5)
    def __exit__(self, *a):
        try: os.remove(self.p)
        except OSError: pass

def replace(path, newfile, expect, who, note, log, backup_dir):
    new = open(newfile, 'rb').read()
    with Lock(path):
        before = sha_of(path)
        if expect.upper() != 'ABSENT' and expect.lower() != before:
            print('safe_write: REFUSED - precondition failed.\n  expected sha256 %s\n  live     sha256 %s\n'
                  '  The live file changed since this script was written. Re-derive from CURRENT state; do not force.'
                  % (expect.lower(), before), file=sys.stderr); return 3
        if expect.upper() == 'ABSENT' and before != 'ABSENT':
            print('safe_write: REFUSED - file exists but ABSENT was expected', file=sys.stderr); return 3
        bdir = backup_dir or os.path.join(os.path.dirname(os.path.abspath(path)), '.snapshots')
        if before != 'ABSENT':
            os.makedirs(bdir, exist_ok=True)
            bk = os.path.join(bdir, '%s.prewrite.%s' % (os.path.basename(path), time.strftime('%Y%m%d-%H%M%S')))
            open(bk, 'wb').write(open(path, 'rb').read())
        tmp = os.path.join(os.path.dirname(os.path.abspath(path)), '.%s.tmp.%d' % (os.path.basename(path), os.getpid()))
        open(tmp, 'wb').write(new)
        for i in range(10):                      # Windows: the target may be briefly held open by a reader
            try: os.replace(tmp, path); break
            except PermissionError:
                if i == 9: raise
                time.sleep(0.3)
        after = sha_of(path)
        if after != sha256_bytes(new):
            print('safe_write: VERIFY FAILED - read-back hash differs from what was written', file=sys.stderr); return 4
        append_log(path, log, 'replace', who, before, after, len(new), note)
    print('safe_write: wrote %s (%d bytes) sha256 %s' % (path, len(new), after)); return 0

def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project-root'); ap.add_argument('op', choices=['sha', 'replace', 'attest', 'log']); ap.add_argument('path')
    ap.add_argument('--from', dest='newfile'); ap.add_argument('--expect-sha'); ap.add_argument('--who'); ap.add_argument('--note')
    ap.add_argument('--log'); ap.add_argument('--backup-dir'); ap.add_argument('-n', type=int, default=5)
    a = ap.parse_args()
    root = kit_root(a.project_root)
    a.path = in_root(root, a.path)
    if a.log: a.log = in_root(root, a.log, '--log')
    if a.backup_dir: a.backup_dir = in_root(root, a.backup_dir, '--backup-dir')
    if a.op == 'sha': print(sha_of(a.path)); return 0
    if a.op == 'replace':
        if not a.newfile or not a.expect_sha: print('replace needs --from and --expect-sha', file=sys.stderr); return 2
        return replace(a.path, a.newfile, a.expect_sha, a.who, a.note, a.log, a.backup_dir)
    if a.op == 'attest':
        if not a.who: print('attest needs --who', file=sys.stderr); return 2
        b = open(a.path, 'rb').read(); sh = sha256_bytes(b)
        last = None
        lp = log_path_for(a.path, a.log)
        if os.path.exists(lp):
            for l in open(lp, encoding='utf-8'):
                try: e = json.loads(l)
                except ValueError: continue
                if e.get('file') == os.path.basename(a.path): last = e
        append_log(a.path, a.log, 'attest', a.who, last['sha_after'] if last else 'UNKNOWN', sh, len(b), a.note)
        print('safe_write: attested %s sha256 %s' % (os.path.basename(a.path), sh)); return 0
    if a.op == 'log':
        lp = log_path_for(a.path, a.log)
        rows = [l for l in open(lp, encoding='utf-8')] if os.path.exists(lp) else []
        for l in rows[-a.n:]: print(l.rstrip())
        return 0

if __name__ == '__main__':
    sys.exit(main())
```

### `board_apply.py` (full) - edit specs as data ("scripts become data")
Instead of a throwaway script that rewrites a table file, write a small JSON spec; the tool re-reads the live file
at call time, checks every `expect`, touches ONLY the named rows (all other lines stay byte-identical, CRLF
included) and writes through `safe_write.py`. A stale spec fails its `expect` (exit 3) instead of reverting a row.
Spec: `{"changes":[{"id":"R-123","expect":{"Status":"OPEN"},"set":{"Status":"DONE"},"append_note":"**[Who . date]** text"}]}`.
Assumes a markdown table whose header starts `| ID ` and whose rows start `| <PREFIX>-<n> |`; keep both files in one folder.
```python
#!/usr/bin/env python3
"""board_apply.py - apply a small, explicit EDIT SPEC to a markdown table file (a board, a ledger).

"Scripts become data": instead of writing a throwaway script that rewrites the file, write a JSON spec. This tool
re-reads the live file at call time, checks every `expect`, touches ONLY the named rows (all other lines stay
byte-identical, including line endings), and writes through safe_write (backup, compare-and-swap, atomic, logged).

spec (JSON):  {"changes": [
    {"id": "R-123",
     "expect": {"Status": "<exact current cell text>"},        # optional but recommended: abort if the row moved on
     "set":    {"Status": "<new text>", "Ask": "<new text>"},   # replace named cells (pipes are escaped for you)
     "append_note": "**[Who . 2026-01-01]** text"}           # appended to Notes with the delimiter (default ' | ' style delim)
  ]}
usage: python -P board_apply.py [--project-root DIR] BOARD SPEC.json [--dry-run] [--who NAME] [--delim " X "] [--note TEXT]
BOARD is resolved against the project root (see safe_write.py) and must be inside it.
exit: 0 ok | 3 an expect/precondition failed (nothing written) | 2 bad spec/row | others from safe_write
"""
import argparse, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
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
DEFAULT_DELIM = ' ↳ '          # the delimiter between attributed notes
BS = chr(92)                         # backslash, built this way so no tool in the chain can eat it

def split_cells(line):
    """Split a table row on UNESCAPED pipes. Returns the cell texts (outer empties removed)."""
    out, cur, i = [], [], 0
    while i < len(line):
        c = line[i]
        if c == BS and i + 1 < len(line) and line[i + 1] == '|':
            cur.append(BS + '|'); i += 2; continue
        if c == '|': out.append(''.join(cur)); cur = []
        else: cur.append(c)
        i += 1
    out.append(''.join(cur))
    return [x.strip() for x in out[1:-1]] if len(out) >= 2 else []

def esc(s): return s.replace('|', BS + '|') if (BS + '|') not in s else s

def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root'); ap.add_argument('board'); ap.add_argument('spec')
    ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--who', default='board_apply')
    ap.add_argument('--delim', default=DEFAULT_DELIM); ap.add_argument('--note', default='board_apply')
    a = ap.parse_args()
    root = kit_root(a.project_root); a.board = in_root(root, a.board)
    raw = open(a.board, 'rb').read()
    live_sha = subprocess.check_output([sys.executable, '-P', os.path.join(HERE, 'safe_write.py'), '--project-root', root, 'sha', a.board]).decode().strip()
    text = raw.decode('utf-8')
    lines = text.split('\n')                       # keeps any trailing '\r' on each line, so CRLF survives untouched
    header = next((l for l in lines if l.startswith('| ID ')), None)
    if not header: print('board_apply: no header row starting "| ID "', file=sys.stderr); return 2
    cols = split_cells(header.rstrip('\r'))
    spec = json.load(open(a.spec, encoding='utf-8'))
    idx = {}
    for n, l in enumerate(lines):
        m = re.match(r'^\|\s*([A-Z]+-\d+)\s*\|', l)
        if m: idx[m.group(1)] = n
    report = []
    for ch in spec['changes']:
        rid = ch['id']
        if rid not in idx: print('board_apply: row %s not found (archived or renamed?)' % rid, file=sys.stderr); return 2
        n = idx[rid]; tail = '\r' if lines[n].endswith('\r') else ''
        cells = split_cells(lines[n].rstrip('\r'))
        if len(cells) != len(cols): print('board_apply: %s has %d cells, header has %d - refusing' % (rid, len(cells), len(cols)), file=sys.stderr); return 2
        for k, v in ch.get('expect', {}).items():
            if k not in cols: print('board_apply: no column %s' % k, file=sys.stderr); return 2
            if cells[cols.index(k)] != v:
                print('board_apply: EXPECT FAILED on %s.%s\n  expected: %s\n  live:     %s' % (rid, k, v, cells[cols.index(k)]), file=sys.stderr); return 3
        for k, v in ch.get('set', {}).items():
            if k not in cols: print('board_apply: no column %s' % k, file=sys.stderr); return 2
            if k == cols[0]: print('board_apply: refusing to change the ID column', file=sys.stderr); return 2
            cells[cols.index(k)] = esc(v)
        if ch.get('append_note'):
            j = cols.index('Notes'); cur = cells[j]
            cells[j] = esc(ch['append_note']) if cur in ('', '-') else cur + a.delim + esc(ch['append_note'])
        new = '| ' + ' | '.join(cells) + ' |' + tail
        if new != lines[n]: report.append(rid)
        lines[n] = new
    out = '\n'.join(lines).encode('utf-8')
    if a.dry_run:
        print('board_apply: dry-run OK; would change rows: %s (live sha256 %s)' % (', '.join(report) or 'none', live_sha)); return 0
    if not report: print('board_apply: nothing to change'); return 0
    with tempfile.TemporaryDirectory() as td:
        nf = os.path.join(td, 'new.md'); open(nf, 'wb').write(out)
        rc = subprocess.call([sys.executable, '-P', os.path.join(HERE, 'safe_write.py'), '--project-root', root, 'replace', a.board, '--from', nf,
                              '--expect-sha', live_sha, '--who', a.who, '--note', '%s rows: %s' % (a.note, ','.join(report))])
    if rc == 0: print('board_apply: changed %s' % ', '.join(report))
    return rc

if __name__ == '__main__':
    sys.exit(main())
```

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `<SHARED_FILE>` | the live shared file(s) outside git, relative to the project root | `state/BOARD.md` |
| `--who` / `CLAUDE_WHO` | writer identity recorded in the log | `devops` |
| `--delim` | notes delimiter for `append_note` | the board's note delimiter |

## Verify
Run `safe_write.py replace F --from X --expect-sha deadbeef`: expect exit 3 and F unchanged. Then with the real
`sha`: expect exit 0, a `.prewrite.` backup and one new log line. Re-apply a `board_apply` spec twice: the second run
exits 3 on its `expect`.

## Reasons (incidents)
- 2026-09-26 and 2026-10-08 - a leftover script overwrote the shared board with a stale copy, unconditionally (see
  `c-scratch-hygiene`) -> every overwrite is compare-and-swap; the log's hash chain lets a tripwire spot any write that
  bypassed the tools (`c-snapshot-guard`).
- 2026-10-07 - whole-file read-modify-write scripts for one-row changes were denied by the permission classifier while
  an exact-string edit passed -> single-row changes are specs or surgical edits, not rewrites.

## Changelog
- 0.1.1 - project-local: all paths from `--project-root` / `KIT_PROJECT_ROOT` / nearest `.kit/`; paths outside the root refused; Python >= 3.8 (`-P` 3.11+).
- 0.1.0 - initial: generalized from the tested Example A `tools/safe_write.py` and `board_apply.py` (2026-10-09).
