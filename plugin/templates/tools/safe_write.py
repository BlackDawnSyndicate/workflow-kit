"""Kit: safe_write 0.1.0  built-from kit 0.3.0
safe_write.py - the ONLY sanctioned way for a script to overwrite a live shared file (compare-and-swap + write log).

A script freezes the assumptions of the moment it was written; run later against changed state it destroys data.
So every write is CONDITIONAL (caller passes the sha256 it was written against; a differing live file is REFUSED,
exit 3), BACKED UP (state\\.snapshots\\<name>.prewrite.<stamp>), ATOMIC (temp file + os.replace), READ-BACK verified,
and LOGGED (one JSON line in state\\WRITE_LOG.jsonl: ts, who, path, before/after sha, tool version). A lock file stops
two writers interleaving. The tripwire alerts when a file's hash stops matching the last logged hash.

usage (example, from anywhere):
  python -P <U>\\tools\\safe_write.py sha     <U>\\state\\BOARD.md
  python -P <U>\\tools\\safe_write.py replace <U>\\state\\BOARD.md --from NEW.md --expect-sha <sha>|ABSENT --who NAME [--note T]
  python -P <U>\\tools\\safe_write.py append  <U>\\state\\X.md --from MORE.txt --expect-sha <sha> --who NAME
  python -P <U>\\tools\\safe_write.py attest  <U>\\state\\BOARD.md --who NAME   # after a hand/editor edit: log the new hash
  python -P <U>\\tools\\safe_write.py log     [PATH] [-n 5]
--from - reads the new content from stdin. --who defaults to env CLAUDE_WHO; for writes one of them is required.
Root is found from PATH (never from an env var); a path outside the project root is refused (exit 2).
Relative PATH resolves against the project root. Exit: 0 ok | 2 usage/outside root | 3 precondition failed | 4 verify failed | 5 locked
Python >= 3.11, standard library only.
"""
import argparse, json, os, sys, time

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
TOOL, VERSION = 'safe_write', '0.1.0'

def sha_of(path):
    return pr.sha256_file(path) if os.path.exists(path) else 'ABSENT'

def log_file(root): return os.path.join(pr.state_dir(root), 'WRITE_LOG.jsonl')

def read_log(root):
    out = []
    lp = log_file(root)
    if os.path.exists(lp):
        for l in open(lp, encoding='utf-8'):
            try: out.append(json.loads(l))
            except ValueError: pass
    return out

def append_log(root, path, op, who, before, after, nbytes, note):
    entry = {'ts': pr.now_iso(), 'op': op, 'who': who, 'path': os.path.abspath(path), 'rel': pr.rel(root, path),
             'file': os.path.basename(path), 'sha_before': before, 'sha_after': after, 'bytes': nbytes,
             'note': note or '', 'tool': '%s %s' % (TOOL, VERSION)}
    os.makedirs(pr.state_dir(root), exist_ok=True)
    with open(log_file(root), 'a', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    return entry

class Lock:
    def __init__(self, path):
        self.p = os.path.join(os.path.dirname(os.path.abspath(path)), '.' + os.path.basename(path) + '.lock')
    def __enter__(self):
        for _ in range(60):
            try:
                fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd); return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.p) > 60: os.remove(self.p)
                except OSError: pass
                time.sleep(0.5)
        pr.die(5, 'LOCKED (%s) - another writer is active' % self.p, TOOL)
    def __exit__(self, *a):
        try: os.remove(self.p)
        except OSError: pass

def cas_write(root, path, new, expect, who, note='', op='replace', quiet=False):
    """Compare-and-swap write of bytes `new` to `path` (absolute, inside root). Returns an exit code."""
    expect = (expect or '').strip()
    if not expect: pr.die(2, 'an expected sha256 (or ABSENT) is required', TOOL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with Lock(path):
        before = sha_of(path)
        if expect.upper() == 'ABSENT':
            if before != 'ABSENT':
                print('%s: REFUSED - file exists but ABSENT was expected' % TOOL, file=sys.stderr); return 3
        elif expect.lower() != before:
            print('%s: REFUSED - precondition failed.\n  expected sha256 %s\n  live     sha256 %s\n'
                  '  The live file changed since this write was prepared. Re-derive from CURRENT state; do not force.'
                  % (TOOL, expect.lower(), before), file=sys.stderr); return 3
        if before != 'ABSENT':
            bdir = os.path.join(pr.state_dir(root), '.snapshots'); os.makedirs(bdir, exist_ok=True)
            bk = os.path.join(bdir, '%s.prewrite.%s-%06d' % (os.path.basename(path), time.strftime('%Y%m%d-%H%M%S'), time.time_ns() // 1000 % 1000000))
            with open(path, 'rb') as f, open(bk, 'wb') as g: g.write(f.read())
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = os.path.join(os.path.dirname(path), '.%s.tmp.%d' % (os.path.basename(path), os.getpid()))
        with open(tmp, 'wb') as f: f.write(new)
        for i in range(10):
            try: os.replace(tmp, path); break
            except PermissionError:
                if i == 9: raise
                time.sleep(0.3)
        after = sha_of(path)
        if after != pr.sha256_bytes(new):
            print('%s: VERIFY FAILED - read-back hash differs from what was written' % TOOL, file=sys.stderr); return 4
        append_log(root, path, op, who, before, after, len(new), note)
    if not quiet: print('%s: wrote %s (%d bytes) sha256 %s' % (TOOL, path, len(new), after))
    return 0

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='safe_write.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    ap.add_argument('op', choices=['sha', 'replace', 'append', 'attest', 'log']); ap.add_argument('path', nargs='?')
    ap.add_argument('--from', dest='newfile', help='file holding the new content (- = stdin)'); ap.add_argument('--expect-sha')
    ap.add_argument('--who'); ap.add_argument('--note'); ap.add_argument('-n', type=int, default=5)
    a = ap.parse_args(argv)
    if a.op != 'log' and not a.path: pr.die(2, '%s needs a PATH' % a.op, TOOL)
    root = pr.find_root(a.path, a.project_root, __file__, TOOL)
    path = pr.in_root(root, a.path, 'path', TOOL) if a.path else None
    if a.op == 'sha': print(sha_of(path)); return 0
    if a.op == 'log':
        rows = read_log(root)
        if path: rows = [r for r in rows if r.get('rel') == pr.rel(root, path)]
        for r in rows[-a.n:]: print(json.dumps(r, ensure_ascii=False))
        return 0
    who = pr.get_who(a.who, TOOL)
    if a.op == 'attest':
        if not os.path.exists(path): pr.die(2, 'cannot attest a missing file', TOOL)
        b = open(path, 'rb').read(); sh = pr.sha256_bytes(b)
        last = [r for r in read_log(root) if r.get('rel') == pr.rel(root, path)]
        append_log(root, path, 'attest', who, last[-1]['sha_after'] if last else 'UNKNOWN', sh, len(b), a.note)
        print('%s: attested %s sha256 %s' % (TOOL, os.path.basename(path), sh)); return 0
    if not a.newfile or not a.expect_sha: pr.die(2, '%s needs --from and --expect-sha' % a.op, TOOL)
    data = sys.stdin.buffer.read() if a.newfile == '-' else open(a.newfile, 'rb').read()
    if a.op == 'append':
        if not os.path.exists(path): pr.die(2, 'append needs an existing file', TOOL)
        data = open(path, 'rb').read() + data
    return cas_write(root, path, data, a.expect_sha, who, a.note, a.op)

if __name__ == '__main__':
    sys.exit(main())
