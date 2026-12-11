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
