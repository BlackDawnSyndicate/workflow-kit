"""Tests for plugin/templates/tools. Run:  python -P test_tools.py   (standard library only, builds throwaway projects in a temp dir)."""
import json, os, re, shutil, subprocess, sys, tempfile, unittest, hashlib, warnings
warnings.simplefilter('ignore', ResourceWarning)

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', 'templates', 'tools'))
PY = [sys.executable, '-P']
BOARD_HEAD = ('# BOARD\n\nlegend row below is not the board\n\n| Glyph | Word |\n|---|---|\n| x | OPEN |\n\n'
              '| ID | Name | From | To | Urgency | Ask | Why | Status | Notes |\n|---|---|---|---|---|---|---|---|---|\n')
def row(n, status='\U0001F7E1 OPEN'):
    return '| R-%03d | name-%d | alice | devops | \U0001F7E9 STANDARD | ask %d | why | %s | - |\n' % (n, n, n, status)
def board_text(n=3, tail='\n## after\ntext after the table\n'): return BOARD_HEAD + ''.join(row(i) for i in range(1, n + 1)) + tail

def sha(b): return hashlib.sha256(b).hexdigest()
def clean_env(**extra):
    e = {k: v for k, v in os.environ.items() if k not in ('CLAUDE_WHO', 'KIT_PROJECT_ROOT', 'PYTHONSAFEPATH')}
    e['PYTHONIOENCODING'] = 'utf-8'; e.update(extra); return e

class R:
    def __init__(s, cp): s.rc, s.out, s.err = cp.returncode, cp.stdout, cp.stderr
    def __repr__(s): return 'rc=%s\nOUT:%s\nERR:%s' % (s.rc, s.out, s.err)

def run(script, *args, cwd=None, env=None, tools=None, input=None):
    cp = subprocess.run(PY + [os.path.join(tools or TOOLS, script)] + [str(a) for a in args], cwd=cwd, env=env or clean_env(),
                        capture_output=True, input=input, encoding='utf-8', errors='replace')
    return R(cp)

def make_project(tmp, name='proj', board=None, crlf=False):
    U = os.path.join(tmp, name)
    for d in ('state', 'tools', 'repo'): os.makedirs(os.path.join(U, d))
    for f in os.listdir(TOOLS):
        if f.endswith('.py'): shutil.copy(os.path.join(TOOLS, f), os.path.join(U, 'tools', f))
    tl = ''.join('  - {file: %s, version: 0.1.0, sha256: %s}\n' % (f, sha(open(os.path.join(U, 'tools', f), 'rb').read()))
                 for f in sorted(os.listdir(os.path.join(U, 'tools'))) if f.endswith('.py'))
    open(os.path.join(U, 'state', 'PIPELINE.state.md'), 'w', encoding='utf-8').write(
        '# PIPELINE.state.md\n\n```\ncontract: 1\nkit_version: 0.3.0   # comment\nproject: %s\ntrunk: main\ntools:\n%s```\n' % (name, tl))
    if board is not None:
        b = board.replace('\n', '\r\n') if crlf else board
        open(os.path.join(U, 'state', 'BOARD.md'), 'wb').write(b.encode('utf-8'))
    return U

def T(U, name): return os.path.join(U, 'tools', name)
def S(U, *p): return os.path.join(U, 'state', *p)
def rb(p): return open(p, 'rb').read()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='kit_tools_test_')
        self.elsewhere = os.path.join(self.tmp, 'elsewhere'); os.makedirs(self.elsewhere)
    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)


class TestBasics(Base):
    def test_help_and_version_everywhere(self):
        for f in sorted(os.listdir(TOOLS)):
            if not f.endswith('.py'): continue
            v = run(f, '--version'); self.assertEqual(v.rc, 0, (f, v)); self.assertIn('0.1.0', v.out)
            if f != 'projectroot.py':
                h = run(f, '--help'); self.assertEqual(h.rc, 0, (f, h)); self.assertIn('usage', h.out.lower())
            self.assertTrue(rb(os.path.join(TOOLS, f)).decode('utf-8').startswith(('"""Kit: ', 'r"""Kit: ')), f)

    def test_stale_expect_sha_refused_3(self):
        U = make_project(self.tmp, board=board_text())
        b = S(U, 'BOARD.md'); new = os.path.join(self.elsewhere, 'new.md'); open(new, 'wb').write(b'new content\n')
        before = rb(b)
        r = run('safe_write.py', 'replace', b, '--from', new, '--expect-sha', 'deadbeef' * 8, '--who', 't', cwd=self.elsewhere)
        self.assertEqual(r.rc, 3, r); self.assertEqual(rb(b), before)
        ok = run('safe_write.py', 'replace', b, '--from', new, '--expect-sha', sha(before), '--who', 't', cwd=self.elsewhere)
        self.assertEqual(ok.rc, 0, ok); self.assertEqual(rb(b), b'new content\n')
        log = [json.loads(l) for l in open(S(U, 'WRITE_LOG.jsonl'), encoding='utf-8')]
        self.assertEqual(log[-1]['who'], 't'); self.assertEqual(log[-1]['sha_after'], sha(b'new content\n'))
        self.assertTrue([f for f in os.listdir(S(U, '.snapshots')) if 'prewrite' in f])
        # ABSENT semantics
        r2 = run('safe_write.py', 'replace', b, '--from', new, '--expect-sha', 'ABSENT', '--who', 't'); self.assertEqual(r2.rc, 3)
        # who required for writes
        r3 = run('safe_write.py', 'replace', b, '--from', new, '--expect-sha', sha(rb(b))); self.assertEqual(r3.rc, 2, r3)
        r4 = run('safe_write.py', 'replace', b, '--from', new, '--expect-sha', sha(rb(b)), env=clean_env(CLAUDE_WHO='envwho')); self.assertEqual(r4.rc, 0, r4)
        self.assertEqual(json.loads(open(S(U, 'WRITE_LOG.jsonl'), encoding='utf-8').readlines()[-1])['who'], 'envwho')

    def test_path_outside_root_refused_2(self):
        U = make_project(self.tmp)
        outside = os.path.join(self.elsewhere, 'x.txt'); open(outside, 'w').write('x')
        r = run('safe_write.py', 'sha', outside, cwd=self.elsewhere, tools=os.path.join(U, 'tools'))
        self.assertEqual(r.rc, 2, r); self.assertIn('outside', r.err)
        r = run('safe_write.py', 'sha', '..\\..\\x.txt' if os.name == 'nt' else '../../x.txt', cwd=S(U), tools=os.path.join(U, 'tools'))
        self.assertEqual(r.rc, 2, r)
        # no project anywhere: exit 2 too (tool run from the templates dir)
        r = run('safe_write.py', 'sha', outside, cwd=self.elsewhere); self.assertEqual(r.rc, 2, r)

    def test_root_found_from_nested_target_without_env(self):
        U = make_project(self.tmp)
        nested = os.path.join(U, 'state', 'a', 'b', 'c.txt')
        r = run('safe_write.py', 'sha', nested, cwd=self.elsewhere)            # templates copy of the tool, cwd outside any project
        self.assertEqual((r.rc, r.out.strip()), (0, 'ABSENT'), r)
        w = os.path.join(U, 'repo', 'deep', 'dir', 'f.txt'); src = os.path.join(self.elsewhere, 's.txt'); open(src, 'w').write('hi')
        r = run('safe_write.py', 'replace', w, '--from', src, '--expect-sha', 'ABSENT', '--who', 'x', cwd=self.elsewhere); self.assertEqual(r.rc, 0, r)
        self.assertTrue(os.path.isfile(w)); self.assertTrue(os.path.isfile(S(U, 'WRITE_LOG.jsonl')))
        # two projects never confuse each other: B's tool, target in A -> A's log
        B = make_project(self.tmp, 'projB')
        w2 = os.path.join(U, 'repo', 'g.txt')
        r = run('safe_write.py', 'replace', w2, '--from', src, '--expect-sha', 'ABSENT', '--who', 'x', cwd=B, tools=os.path.join(B, 'tools')); self.assertEqual(r.rc, 0, r)
        self.assertFalse(os.path.exists(S(B, 'WRITE_LOG.jsonl'))); self.assertIn('g.txt', rb(S(U, 'WRITE_LOG.jsonl')).decode())
        # relative path resolves against the script's project root, not the cwd
        r = run('safe_write.py', 'sha', 'repo\\g.txt' if os.name == 'nt' else 'repo/g.txt', cwd=self.elsewhere, tools=os.path.join(U, 'tools'))
        self.assertEqual(r.out.strip(), sha(b'hi'), r)


class TestBoard(Base):
    def _check_add(self, crlf):
        U = make_project(self.tmp, board=board_text(3), crlf=crlf); b = S(U, 'BOARD.md')
        open(S(U, 'BOARD_ARCHIVE.md'), 'w').write('| R-020 | old | a | b | x | y | z | DONE | - |\n')
        spec = os.path.join(self.elsewhere, 'spec.json')
        json.dump({'name': 'new-thing', 'from': 'bob', 'to': 'devops', 'ask': 'Fix a | b and "quotes" \\ back', 'why': 'because'},
                  open(spec, 'w'))
        before = rb(b)
        r = run('board_add.py', b, spec, '--who', 'tester', cwd=self.elsewhere); self.assertEqual(r.rc, 0, r)
        after = rb(b); eol = b'\r\n' if crlf else b'\n'
        self.assertIn('R-021', r.out)                                                  # archive max (20) + 1
        lines = after.split(eol); old = before.split(eol)
        newrow = [l for l in lines if l.startswith(b'| R-021')]; self.assertEqual(len(newrow), 1)
        self.assertEqual([l for l in lines if l != newrow[0]], old, 'other bytes changed')   # everything else byte-identical
        if crlf: self.assertNotIn(b'\n', after.replace(b'\r\n', b''))
        cells = re.split(r'(?<!\\)\|', newrow[0].decode('utf-8').rstrip('\r'))[1:-1]
        self.assertEqual(len(cells), 9, cells)
        self.assertIn('Fix a \\| b', newrow[0].decode()); self.assertIn('\U0001F7E1 OPEN', newrow[0].decode())
        # inserted directly after the last table row (before "## after")
        self.assertLess(lines.index(newrow[0]), lines.index(b'## after'))
        self.assertEqual(lines[lines.index(newrow[0]) - 1].split(b' | ')[0], b'| R-003')
        # logged with real who
        self.assertEqual(json.loads(open(S(U, 'WRITE_LOG.jsonl'), encoding='utf-8').readlines()[-1])['who'], 'tester')
        # second add: next id again; required key missing -> 2
        r = run('board_add.py', b, spec, '--who', 'tester'); self.assertIn('R-022', r.out, r)
        json.dump({'name': 'x', 'from': 'a'}, open(spec, 'w')); self.assertEqual(run('board_add.py', b, spec, '--who', 't').rc, 2)
        json.dump({'name': 'x', 'from': 'a', 'to': 'b', 'ask': 'c', 'bogus': 1}, open(spec, 'w')); self.assertEqual(run('board_add.py', b, spec, '--who', 't').rc, 2)
        self.assertEqual(run('board_add.py', b, spec).rc, 2)                         # no --who
    def test_board_add_lf(self): self._check_add(False)
    def test_board_add_crlf(self): self._check_add(True)

    def test_board_add_table_at_eof_no_newline(self):
        U = make_project(self.tmp, board=(BOARD_HEAD + row(1).rstrip('\n')), crlf=True); b = S(U, 'BOARD.md')
        spec = os.path.join(self.elsewhere, 's.json'); json.dump({'rows': [dict(name='n1', to='d', ask='a', **{'from': 'x'}), dict(name='n2', to='d', ask='b', **{'from': 'x'})]}, open(spec, 'w'))
        r = run('board_add.py', b, spec, '--who', 't'); self.assertEqual(r.rc, 0, r)
        t = rb(b).decode(); self.assertTrue(t.endswith('| - |')); self.assertNotIn('\n', t.replace('\r\n', '')); self.assertIn('R-002', t); self.assertIn('R-003', t)

    def test_board_apply_stale_expect_refused_and_ok(self):
        U = make_project(self.tmp, board=board_text(3), crlf=True); b = S(U, 'BOARD.md')
        spec = os.path.join(self.elsewhere, 'spec.json'); before = rb(b)
        json.dump({'changes': [{'id': 'R-002', 'expect': {'Status': '\U0001F535 ACCEPTED'}, 'set': {'Status': '✅ DONE'}}]}, open(spec, 'w', encoding='utf-8'))
        r = run('board_apply.py', b, spec, '--who', 't'); self.assertEqual(r.rc, 3, r); self.assertEqual(rb(b), before)
        json.dump({'changes': [{'id': 'R-002', 'expect': {'Status': '\U0001F7E1 OPEN'}, 'set': {'Status': '✅ DONE', 'Ask': 'a|b'},
                                'append_note': '**[x]** n'}, {'id': 'R-001', 'append_note': 'first'}]}, open(spec, 'w', encoding='utf-8'))
        r = run('board_apply.py', b, spec, '--who', 'real-who'); self.assertEqual(r.rc, 0, r)
        after = rb(b).decode('utf-8'); lines = after.split('\r\n'); self.assertIn('✅ DONE', lines[[i for i, l in enumerate(lines) if l.startswith('| R-002')][0]])
        self.assertIn('a\\|b', after); self.assertNotIn('\n', after.replace('\r\n', ''))
        self.assertEqual([l for l in lines if l.startswith('| R-003')], [l for l in before.decode().split('\r\n') if l.startswith('| R-003')])
        self.assertEqual(json.loads(open(S(U, 'WRITE_LOG.jsonl'), encoding='utf-8').readlines()[-1])['who'], 'real-who')
        self.assertEqual(run('board_apply.py', b, spec).rc, 2)     # who required


class TestTripwire(Base):
    def _logged_board(self, n=5):
        U = make_project(self.tmp, board=None); b = S(U, 'BOARD.md'); src = os.path.join(self.elsewhere, 'b.md')
        open(src, 'w', encoding='utf-8', newline='\n').write(board_text(n))
        self.assertEqual(run('safe_write.py', 'replace', b, '--from', src, '--expect-sha', 'ABSENT', '--who', 'setup').rc, 0)
        return U, b

    def test_clean_is_0_and_check(self):
        U, b = self._logged_board()
        self.assertEqual(run('guard.py', 'snapshot', 'BOARD.md', tools=os.path.join(U, 'tools'), cwd=self.elsewhere).rc, 0)
        r = run('tripwire.py', cwd=self.elsewhere, tools=os.path.join(U, 'tools')); self.assertEqual(r.rc, 0, r)
        c = run('tripwire.py', '--check', tools=os.path.join(U, 'tools')); self.assertEqual(c.rc, 0); self.assertEqual(len(c.out.strip().splitlines()), 1)
        self.assertFalse(os.path.exists(S(U, 'ALERT.txt')))

    def test_stale_larger_copy_id_regression_and_no_duplicate_alert(self):
        U, b = self._logged_board(5); tl = os.path.join(U, 'tools')
        run('guard.py', 'snapshot', 'BOARD.md', tools=tl)
        stale = board_text(3) + ''.join('filler line %d\n' % i for i in range(30))          # larger, lower ids
        self.assertGreater(len(stale.splitlines()), len(rb(b).decode().splitlines()))
        open(b, 'wb').write(stale.encode('utf-8'))
        r = run('tripwire.py', tools=tl); self.assertEqual(r.rc, 1, r)
        a = open(S(U, 'ALERT.txt'), encoding='utf-8').read()
        self.assertIn('REGRESSED R-5', a); self.assertNotIn('SHRANK', a)
        size = len(a)
        r = run('tripwire.py', tools=tl); self.assertEqual(r.rc, 1, r)
        r = run('tripwire.py', '--grace', '0', tools=tl); self.assertEqual(r.rc, 1, r)        # adds UNLOGGED once
        a2 = open(S(U, 'ALERT.txt'), encoding='utf-8').read(); self.assertIn('UNLOGGED', a2); self.assertEqual(a2.count('REGRESSED'), 1)
        run('tripwire.py', '--grace', '0', tools=tl); a3 = open(S(U, 'ALERT.txt'), encoding='utf-8').read()
        self.assertEqual(a3, a2, 'ALERT.txt must not grow on repeats')
        c = run('tripwire.py', '--check', tools=tl); self.assertEqual(c.rc, 1)

    def test_known_bad_hash(self):
        U, b = self._logged_board(); tl = os.path.join(U, 'tools')
        os.makedirs(S(U, 'evidence')); open(S(U, 'evidence', 'KNOWN_BAD_HASHES.txt'), 'w').write('%s  stale copy\n' % hashlib.md5(rb(b)).hexdigest())
        r = run('tripwire.py', tools=tl); self.assertEqual(r.rc, 1, r); self.assertIn('KNOWN-BAD', open(S(U, 'ALERT.txt')).read())

    def test_unlogged_change_alerts_only_after_grace(self):
        U, b = self._logged_board(); tl = os.path.join(U, 'tools')
        run('guard.py', 'snapshot', 'BOARD.md', tools=tl)
        open(b, 'ab').write(row(6).encode('utf-8'))                    # unlogged edit; ids go UP so no regression
        self.assertEqual(run('tripwire.py', tools=tl).rc, 0)           # first sighting: inside the default 15 min grace
        self.assertFalse(os.path.exists(S(U, 'ALERT.txt')))
        r = run('tripwire.py', '--grace', '0', tools=tl); self.assertEqual(r.rc, 1, r)
        self.assertIn('UNLOGGED', open(S(U, 'ALERT.txt'), encoding='utf-8').read())
        # attesting makes the chain whole again
        self.assertEqual(run('safe_write.py', 'attest', b, '--who', 'me', tools=tl).rc, 0)
        os.remove(S(U, 'ALERT.txt')); self.assertEqual(run('tripwire.py', '--grace', '0', tools=tl).rc, 0)

    def test_shrink_and_watch_mode(self):
        U, b = self._logged_board(5); tl = os.path.join(U, 'tools')
        run('guard.py', 'snapshot', 'BOARD.md', tools=tl)
        self.assertEqual(run('guard.py', 'verify', 'BOARD.md', tools=tl).rc, 0)
        open(b, 'wb').write(b'| R-001 | x |\n'); open(S(U, 'WRITE_LOG.jsonl'), 'a').close()
        self.assertEqual(run('guard.py', 'verify', 'BOARD.md', tools=tl).rc, 1)
        r = run('tripwire.py', '--watch', '--interval', '0.1', '--max-runs', '2', tools=tl); self.assertEqual(r.rc, 1, r)
        self.assertIn('SHRANK', open(S(U, 'ALERT.txt'), encoding='utf-8').read())

    def test_guard_prune(self):
        U, b = self._logged_board(); tl = os.path.join(U, 'tools'); sd = S(U, '.snapshots')
        os.makedirs(sd, exist_ok=True)
        for st in ('20260101-010101', '20260101-020202', '20260102-010101', '20260110-010101', '20260110-020202'):
            open(os.path.join(sd, 'BOARD.md.' + st), 'w').write('x\n')
        r = run('guard.py', 'prune', 'BOARD.md', '--now', '20260111000000', tools=tl); self.assertEqual(r.rc, 0, r)
        left = sorted(f for f in os.listdir(sd) if f.startswith('BOARD.md.2026'))
        self.assertEqual(left, ['BOARD.md.20260101-010101', 'BOARD.md.20260102-010101', 'BOARD.md.20260110-010101', 'BOARD.md.20260110-020202'])
        self.assertNotIn('BOARD.md.20260101-020202', left)          # same-day duplicate beyond 48h removed
        self.assertIn('BOARD.md.20260110-020202', left)             # within 48h kept
        self.assertEqual(run('guard.py', 'snapshot', os.path.join(self.elsewhere, 'nope.md'), tools=tl).rc, 2)


class TestScratchAndRunOnce(Base):
    def test_scratch_audit_project_scoped(self):
        U = make_project(self.tmp, 'mine'); O = make_project(self.tmp, 'other'); base = os.path.join(self.tmp, 'tempbase')
        san = lambda p: re.sub(r'[^A-Za-z0-9]', '-', p)
        mine = os.path.join(base, 'claude', san(U), 'sess1', 'scratchpad'); oth = os.path.join(base, 'claude', san(O), 'sess9', 'scratchpad')
        os.makedirs(mine); os.makedirs(oth)
        open(os.path.join(oth, 'copy.py'), 'w').write('raise SystemExit\n')
        tl = os.path.join(U, 'tools')
        r = run('scratch_audit.py', '--temp-base', base, tools=tl); self.assertEqual(r.rc, 0, r); self.assertNotIn('copy.py', r.out)
        open(os.path.join(mine, 'inspect.py'), 'w').write('x=1\n')
        r = run('scratch_audit.py', '--temp-base', base, tools=tl); self.assertEqual(r.rc, 1, r)
        self.assertIn('SHADOW', r.out); self.assertIn('inspect.py', r.out); self.assertNotIn('copy.py', r.out)
        self.assertTrue(os.path.isfile(S(U, 'SCRATCH_HAZARDS.txt')))
        r = run('scratch_audit.py', '--temp-base', base, '--all-projects', tools=tl); self.assertIn('copy.py', r.out)
        self.assertEqual(run('scratch_audit.py', '--temp-base', base, '--all-projects', '--quarantine', '--older-than', '1', tools=tl).rc, 2)
        os.utime(os.path.join(mine, 'inspect.py'), (1, 1))
        r = run('scratch_audit.py', '--temp-base', base, '--quarantine', '--older-than', '1', tools=tl)
        self.assertTrue(os.path.exists(os.path.join(mine, 'inspect.py.DISABLED'))); self.assertTrue(os.path.exists(os.path.join(oth, 'copy.py')))
        r = run('scratch_audit.py', '--temp-base', base, tools=tl); self.assertEqual(r.rc, 0, r); self.assertFalse(os.path.exists(S(U, 'SCRATCH_HAZARDS.txt')))

    def test_run_once_leaves_nothing(self):
        U = make_project(self.tmp); tl = os.path.join(U, 'tools')
        sd = os.path.join(self.elsewhere, 'copy.py')
        open(sd, 'w').write('import sys\nprint("ran", sys.argv[1:])\nraise AssertionError("boom")\n')
        before = set(os.listdir(tempfile.gettempdir()))
        r = run('run_once.py', sd, 'a1', tools=tl); self.assertNotEqual(r.rc, 0); self.assertIn("ran ['a1']", r.out); self.assertIn('stdlib', r.err)
        self.assertFalse([d for d in set(os.listdir(tempfile.gettempdir())) - before if d.startswith('run_once_')])
        open(S(U, 'live_paths.regex'), 'w').write('# c\nstate[\\\\/]BOARD\n')
        w = os.path.join(self.elsewhere, 'wr.py'); open(w, 'w').write('open("state/BOARD.md", "w").write("x")\n')
        r = run('run_once.py', w, tools=tl); self.assertIn('WARNING', r.err)


class TestInbox(Base):
    def test_drop_twice_verbatim_and_flow(self):
        U = make_project(self.tmp, board=board_text(2)); tl = os.path.join(U, 'tools'); b = S(U, 'BOARD.md')
        txt = 'He said "hi" and \'bye\' | pipe \\ back $HOME `tick` é中\nline two  \n\n  indented'
        # any chat, regardless of attach: absolute script path, cwd in an unrelated place
        r1 = run('inbox.py', 'drop', '--from', 'visitor one', '--kind', 'request', '--text', txt, cwd=self.elsewhere, tools=tl)
        r2 = run('inbox.py', 'drop', '--from', 'visitor one', '--kind', 'request', '--text', txt, cwd=self.elsewhere, tools=tl)
        r3 = run('inbox.py', 'drop', '--from', 'dbg', '--kind', 'note', '--text', '-', input='note via stdin "q"', cwd=self.elsewhere, tools=tl)
        self.assertEqual((r1.rc, r2.rc, r3.rc), (0, 0, 0), (r1, r2, r3))
        files = sorted(os.listdir(S(U, 'inbox'))); files = [f for f in files if f.endswith('.md')]
        self.assertEqual(len(files), 3); self.assertEqual(len(set(files)), 3)
        self.assertTrue(re.match(r'^\d{8}T\d{6}Z-visitor_one-[0-9a-f]{6}\.md$', files[0]) or re.match(r'^\d{8}T\d{6}Z-', files[0]), files)
        raw = rb(os.path.join(S(U, 'inbox'), [f for f in files if 'visitor_one' in f][0])).decode('utf-8')
        self.assertTrue(raw.startswith('---\nfrom: visitor one\nkind: request\nts: ')); self.assertTrue(raw.endswith('---\n' + txt + '\n') or raw.split('\n---\n', 1)[1] == txt + '\n')
        self.assertEqual(run('inbox.py', 'drop', '--from', 'x', '--text', '', tools=tl).rc, 2)
        lst = run('inbox.py', 'list', '--json', tools=tl); self.assertEqual(json.loads(lst.out)['pending'], 3)
        plan = json.loads(run('inbox.py', 'plan', '--json', tools=tl).out)
        self.assertEqual(plan['count'], 3); reqs = [i for i in plan['items'] if i['kind'] == 'request']
        self.assertEqual(len(reqs), 2); self.assertEqual(reqs[0]['text'], txt); self.assertEqual(len(plan['rows_spec']['rows']), 2)
        self.assertEqual([i['action'] for i in plan['items'] if i['kind'] == 'note'], ['attach-note'])
        for it in plan['items']:    # D11: inbox stamps are UTC and say so: ts ends in Z, the proposed note stamp is YYYY-MM-DDTHH:MMZ
            self.assertRegex(it['ts'], r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$')
        for spec_row in plan['rows_spec']['rows']:
            self.assertRegex(spec_row['notes'], r'^\*\*\[inbox · \d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z\]\*\* filed from ')
        spec = os.path.join(self.elsewhere, 'plan_rows.json'); json.dump(plan['rows_spec'], open(spec, 'w', encoding='utf-8'), ensure_ascii=False)
        before_cols = None
        r = run('board_add.py', b, spec, '--who', 'sole-writer', '--json', tools=tl); self.assertEqual(r.rc, 0, r)
        self.assertEqual([x['id'] for x in json.loads(r.out)['added']], ['R-003', 'R-004'])
        board = rb(b).decode('utf-8'); self.assertIn('\\|', board); self.assertIn('"hi"', board)
        for l in board.split('\n'):
            if l.startswith('| R-003') or l.startswith('| R-004'): self.assertEqual(len(re.split(r'(?<!\\)\|', l.rstrip()))-2, 9, l)
        for it in plan['items']:
            self.assertEqual(run('inbox.py', 'done', it['file'], tools=tl).rc, 0)
        self.assertEqual(json.loads(run('inbox.py', 'list', '--json', tools=tl).out)['pending'], 0)
        self.assertEqual(len(os.listdir(S(U, 'inbox', 'processed'))), 3)
        self.assertEqual(run('inbox.py', 'done', 'nonexistent.md', tools=tl).rc, 2)

    def test_drop_allowed_during_alert_and_requires_root(self):
        U = make_project(self.tmp); open(S(U, 'ALERT.txt'), 'w').write('x')
        self.assertEqual(run('inbox.py', 'drop', '--from', 'a', '--kind', 'note', '--text', 'hello', tools=os.path.join(U, 'tools'), cwd=self.elsewhere).rc, 0)
        self.assertEqual(run('inbox.py', 'drop', '--from', 'a', '--kind', 'note', '--text', 'hello', cwd=self.elsewhere).rc, 2)   # templates copy, no project


class TestBoardReader(Base):
    def _proj(self, extra_rows='', name='proj'):
        b = BOARD_HEAD + row(1) + row(2, '\U0001F535 ACCEPTED') + row(3, '✅ DONE') + extra_rows + '\n## after\n'
        return make_project(self.tmp, board=b, name=name)

    def test_list_and_mine(self):
        U = self._proj(); tl = os.path.join(U, 'tools')
        extra = '| R-004 | mine-filed | devops | alice | \U0001F7E9 STANDARD | a | w | \U0001F535 ACCEPTED | - |\n'
        txt = rb(S(U, 'BOARD.md')).decode('utf-8').replace('\n## after\n', extra + '\n## after\n')
        open(S(U, 'BOARD.md'), 'wb').write(txt.encode('utf-8'))
        r = run('board.py', 'list', '--status', 'open', '--json', cwd=self.elsewhere, tools=tl); self.assertEqual(r.rc, 0, r)
        self.assertEqual([d['ID'] for d in json.loads(r.out)['rows']], ['R-001'])
        r = run('board.py', 'list', '--to', 'DEVOPS', '--json', tools=tl); self.assertEqual(len(json.loads(r.out)['rows']), 3)
        r = run('board.py', 'list', '--from', 'devops', '--json', tools=tl); self.assertEqual([d['ID'] for d in json.loads(r.out)['rows']], ['R-004'])
        m = json.loads(run('board.py', 'mine', 'devops', '--json', tools=tl).out)
        self.assertEqual([d['ID'] for d in m['addressed_open']], ['R-001', 'R-002']); self.assertEqual(m['needs_triage'], ['R-001'])
        m = json.loads(run('board.py', 'mine', 'alice', '--json', tools=tl).out)       # alice filed R-001..3; R-001 still OPEN
        self.assertEqual([d['ID'] for d in m['filed_changed']], ['R-002', 'R-003'])
        self.assertIn('NEEDS TRIAGE', run('board.py', 'mine', 'devops', tools=tl).out)

    def test_audit_clean_and_escaped_pipe(self):
        esc = '| R-004 | pipe-row | bob | devops | \U0001F7E9 STANDARD | fix a \\| b | why \\| x | \U0001F7E1 OPEN | - |\n'
        U = self._proj(esc); tl = os.path.join(U, 'tools')
        r = run('board.py', 'audit', cwd=self.elsewhere, tools=tl); self.assertEqual(r.rc, 0, r); self.assertIn('0 must-fix', r.out)

    def test_audit_flags_bad_rows(self):
        seven = '| R-004 | short | bob | devops | \U0001F7E9 STANDARD | ask | \U0001F7E1 OPEN |\n'
        dup = '| R-003 | dup | bob | devops | \U0001F7E9 STANDARD | ask | why | \U0001F7E1 OPEN | - |\n'
        badst = '| R-005 | badst | bob | devops | \U0001F7E9 STANDARD | ask | why | waiting for the thing | - |\n'
        badurg = '| R-006 | badurg | bob | devops | URGENT | ask | why | \U0001F7E1 OPEN | - |\n'
        U = self._proj(seven + dup + badst + badurg); tl = os.path.join(U, 'tools')
        r = run('board.py', 'audit', '--json', tools=tl); self.assertEqual(r.rc, 1, r)
        msgs = ' || '.join(x['msg'] for x in json.loads(r.out)['must_fix'])
        for needle in ('7 cells', 'duplicate id R-003', 'known glyph', 'not EMERGENCY'): self.assertIn(needle, msgs)
        ten = '| R-007 | tenc | bob | devops | \U0001F7E9 STANDARD | a | b | c | \U0001F7E1 OPEN | - |\n'     # unescaped extra pipe = 10 cells
        U2 = self._proj(ten, name='proj2'); self.assertEqual(run('board.py', 'audit', tools=os.path.join(U2, 'tools')).rc, 1)

    def test_audit_header_decreasing_id_and_readonly(self):
        U = make_project(self.tmp, board=board_text(2).replace('| Notes |', '|'), name='hdr'); tl = os.path.join(U, 'tools')
        self.assertEqual(run('board.py', 'audit', tools=tl).rc, 1)
        bad = row(2).replace('R-002', 'R-001').replace('name-2', 'x')                   # id goes backwards / repeats
        U = self._proj(bad, name='dec'); tl = os.path.join(U, 'tools')
        before = rb(S(U, 'BOARD.md')); self.assertEqual(run('board.py', 'audit', tools=tl).rc, 1)
        self.assertEqual(rb(S(U, 'BOARD.md')), before)                                  # read-only
        self.assertEqual(run('board.py', 'audit', cwd=self.elsewhere).rc, 2)           # templates copy, no project


class TestManifest(unittest.TestCase):
    def test_manifest_is_current(self):
        r = subprocess.run(PY + [os.path.join(HERE, 'make_manifest.py'), '--check'], capture_output=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, 'run make_manifest.py after editing tools: ' + r.stdout)


class TestWhereLanes(Base):
    LANES = [{'lane': 'devops', 'role': 'integrator/publisher', 'mode': 'root', 'worktree': 'no', 'branch': 'main'},
             {'lane': 'api', 'role': 'builder of `api\\`', 'mode': 'worktree', 'worktree': 'yes', 'branch': 'api'},
             {'lane': 'visitor', 'role': 'default for unnamed or attached chats', 'mode': 'read-only', 'worktree': 'no', 'branch': None}]

    def _proj(self):
        U = make_project(self.tmp, 'lanes')
        p = S(U, 'PIPELINE.state.md'); t = open(p, encoding='utf-8').read()
        open(p, 'w', encoding='utf-8', newline='\n').write(t.replace('trunk: main\n', 'trunk: main\nlanes: %s\n' % json.dumps(self.LANES)))
        for d in ('wt-api', 'wt-stray', os.path.join('repo', 'api')): os.makedirs(os.path.join(U, d))
        return U

    def test_where_prints_lane_table_and_cwd_lane(self):
        U = self._proj(); tl = os.path.join(U, 'tools')
        w = run('project.py', 'where', cwd=os.path.join(U, 'wt-api'), tools=tl); self.assertEqual(w.rc, 0, w)
        self.assertIn('lanes:', w.out)
        for lane, mode in (('devops', 'root'), ('api', 'worktree'), ('visitor', 'read-only')): self.assertRegex(w.out, r'\n  %s +%s ' % (lane, mode))
        self.assertIn(os.path.join(U, 'wt-api'), w.out); self.assertIn('.claude\\roles\\api.md', w.out)
        self.assertIn('lane by cwd: api', w.out)
        self.assertIn('lane by cwd: visitor', run('project.py', 'where', cwd=U, tools=tl).out)
        self.assertIn('lane by cwd: visitor', run('project.py', 'where', cwd=os.path.join(U, 'repo'), tools=tl).out)
        j = json.loads(run('project.py', 'where', '--json', cwd=os.path.join(U, 'wt-api'), tools=tl).out)
        self.assertEqual([l['lane'] for l in j['lanes']], ['devops', 'api', 'visitor']); self.assertEqual(j['lane_by_cwd'], 'api')
        self.assertEqual(j['lanes'][1]['worktree_path'], os.path.join(U, 'wt-api')); self.assertIsNone(j['lanes'][0]['worktree_path'])

    def test_lane_of_path(self):
        U = self._proj(); tl = os.path.join(U, 'tools')
        os.makedirs(os.path.join(U, 'wt-api', 'api', 'deep'))
        def lane(path, **kw):
            r = run('project.py', 'where', '--lane-of', path, '--json', tools=tl, cwd=self.elsewhere, **kw); self.assertEqual(r.rc, 0, r); return json.loads(r.out)['lane']
        self.assertEqual(lane(os.path.join(U, 'wt-api')), 'api')
        self.assertEqual(lane(os.path.join(U, 'wt-api', 'api', 'deep')), 'api')
        self.assertEqual(lane(os.path.join(U, 'repo')), 'visitor')            # root lanes are never implied by location
        self.assertEqual(lane(os.path.join(U, 'repo', 'api')), 'visitor')
        self.assertEqual(lane(U), 'visitor')
        self.assertEqual(lane(os.path.join(U, 'wt-stray')), 'visitor')       # not a lane's worktree
        self.assertEqual(lane(self.elsewhere), 'visitor')                     # outside the project
        r = run('project.py', 'where', '--lane-of', os.path.join(U, 'wt-api'), tools=tl, cwd=self.elsewhere)
        self.assertEqual(r.rc, 0, r); self.assertTrue(r.out.startswith('api   ('), r.out)
        self.assertEqual(run('project.py', 'doctor', '--lane-of', U, tools=tl).rc, 2)     # only valid with `where`

    def test_lane_of_reasons_are_distinct(self):
        """D1: the umbrella itself ('.', trailing slash) is NOT 'outside the project root'; each case has its own reason."""
        U = self._proj(); tl = os.path.join(U, 'tools')
        os.makedirs(os.path.join(U, 'wt-api', 'api'), exist_ok=True)
        UMB = 'launched in the umbrella or repo: no lane named, read-only visitor until the user names a lane'
        def info(path, cwd=None):
            r = run('project.py', 'where', '--lane-of', path, '--json', tools=tl, cwd=cwd or self.elsewhere); self.assertEqual(r.rc, 0, r)
            j = json.loads(r.out); return j['lane'], j['rule']
        for label, path, cwd in (('umbrella', U, None), ('umbrella trailing slash', U + os.sep, None), ('dot', '.', U),
                                 ('repo', os.path.join(U, 'repo'), None), ('repo subfolder', os.path.join(U, 'repo', 'api'), None),
                                 ('repo trailing slash', os.path.join(U, 'repo') + os.sep, None)):
            lane, rule = info(path, cwd); self.assertEqual(lane, 'visitor', label); self.assertEqual(rule, UMB, label)
            self.assertNotIn('outside', rule, label)
        lane, rule = info(os.path.join(U, 'wt-api', 'api')); self.assertEqual(lane, 'api'); self.assertIn('worktree of lane api', rule)
        lane, rule = info(os.path.join(U, 'wt-stray')); self.assertEqual(lane, 'visitor')
        self.assertIn('wt-stray', rule); self.assertIn('not the worktree of a lane', rule); self.assertNotIn('outside', rule)
        lane, rule = info(self.elsewhere); self.assertEqual(lane, 'visitor')
        self.assertIn('outside the project root: attached from elsewhere', rule)
        # plain text form and the `lane by cwd` line of `where` use the same reasons
        t = run('project.py', 'where', '--lane-of', U, tools=tl, cwd=self.elsewhere); self.assertEqual(t.out.strip(), 'visitor   (%s)' % UMB)
        for cwd in (U, os.path.join(U, 'repo')):
            w = run('project.py', 'where', tools=tl, cwd=cwd); self.assertIn('lane by cwd: visitor   (%s;' % UMB, w.out)
            self.assertEqual(json.loads(run('project.py', 'where', '--json', tools=tl, cwd=cwd).out)['lane_by_cwd_rule'], UMB)
        w = run('project.py', 'where', '--project-root', U, tools=tl, cwd=self.elsewhere)
        self.assertIn('lane by cwd: visitor   (path is outside the project root', w.out)

    def test_where_without_lanes_header(self):
        U = make_project(self.tmp, 'nolanes'); tl = os.path.join(U, 'tools')
        w = run('project.py', 'where', tools=tl, cwd=U); self.assertEqual(w.rc, 0, w); self.assertIn('lanes: (none recorded', w.out)
        self.assertEqual(json.loads(run('project.py', 'where', '--json', tools=tl).out)['lanes'], [])


class TestProject(Base):
    def test_where_and_doctor(self):
        U = make_project(self.tmp); tl = os.path.join(U, 'tools')
        run('inbox.py', 'drop', '--from', 'a', '--kind', 'note', '--text', 'hi', tools=tl)
        w = run('project.py', 'where', cwd=self.elsewhere, tools=tl); self.assertEqual(w.rc, 0, w)
        self.assertIn(U, w.out); self.assertIn('kit_version: 0.3.0', w.out); self.assertIn('contract: 1', w.out)
        self.assertIn('inbox: 1 pending', w.out); self.assertIn('ALERT: none', w.out)
        open(S(U, 'ALERT.txt'), 'w').write('a'); self.assertIn('PRESENT', run('project.py', 'where', tools=tl).out)
        j = json.loads(run('project.py', 'where', '--json', tools=tl).out); self.assertTrue(j['alert']); self.assertEqual(j['inbox_pending'], 1)
        self.assertIn('0.1.0', run('project.py', 'version', tools=tl).out)
        d = run('project.py', 'doctor', tools=tl); self.assertEqual(d.rc, 0, d); self.assertIn('all tool hashes match', d.out)
        with open(os.path.join(tl, 'run_once.py'), 'a') as f: f.write('\n# hand edit\n')
        os.remove(os.path.join(tl, 'guard.py'))
        d = run('project.py', 'doctor', tools=tl); self.assertEqual(d.rc, 1, d)
        self.assertIn('DRIFT    run_once.py', d.out); self.assertIn('MISSING  guard.py', d.out)
        # no project from the templates dir without a path
        self.assertEqual(run('project.py', 'where', cwd=self.elsewhere).rc, 2)


if __name__ == '__main__':
    unittest.main(verbosity=2, warnings='ignore')
