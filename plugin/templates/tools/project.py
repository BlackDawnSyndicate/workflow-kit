"""Kit: project 0.1.0  built-from kit 0.3.0
project.py - the thing an attached chat runs first. Subcommands:
  where     project root, project/trunk, kit_version and contract from the PIPELINE.state.md header, the lane table
            (lane, mode, worktree path, charter; parsed from the `lanes:` header line), the lane implied by the cwd,
            pending inbox count, ALERT present?   `where --lane-of PATH` prints only the lane PATH implies
  version  this tool's version plus the kit/contract versions the project was built with
  doctor    re-hash every tool under tools\\ against the sha256 list in state\\PIPELINE.state.md and report drift
            (missing, changed = hand edit or upgrade pending, unlisted extra tools); also compares tools\\MANIFEST.json
            if present. Drift is reported, not an error in itself, but doctor exits 1 so a script notices.
usage: python -P <U>\\tools\\project.py where|version|doctor [--json] [--project-root DIR] [--lane-of PATH] [PATH]
PATH (optional) picks the project by a path inside it; otherwise the script location, then the cwd. No env var is read.
Lane identity (contract 2.5): a path inside <U>\\wt-<lane>\\ (a `worktree` lane of the lane table) implies lane <lane>;
anything else (<U>, <U>\\repo\\, a wt- folder that is no lane's worktree, outside the project) implies `visitor`,
with a distinct reason for each. A root lane is never implied by a location: it
applies only when the user names it.
Tool hashes are found in PIPELINE.state.md on any line holding a <name>.py and a 64-hex sha256, e.g.
  - {file: safe_write.py, version: 0.1.0, sha256: <64 hex>}     or a table row | safe_write.py | 0.1.0 | <64 hex> |
Exit: 0 ok | 1 doctor found drift / ALERT present for `where` is not an error | 2 usage / no project.
Python >= 3.11, standard library only.
"""
import argparse, json, os, re, sys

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
TOOL, VERSION = 'project', '0.1.0'

def header(root):
    h = {}
    try: text = open(os.path.join(root, 'state', 'PIPELINE.state.md'), encoding='utf-8', errors='replace').read()
    except OSError: return h
    for l in text.split('\n')[:80]:
        m = re.match(r'^\s*([a-z_][a-z0-9_]*)\s*:\s*(.*?)\s*(?:#.*)?$', l)
        if m and m.group(1) not in h and m.group(2): h[m.group(1)] = re.split(r'\s{2,}[a-z_]+:', m.group(2))[0].strip()
    return h

def listed_tools(root):
    out = {}
    cur = None
    for l in open(os.path.join(root, 'state', 'PIPELINE.state.md'), encoding='utf-8', errors='replace'):
        sha = re.search(r'\b([0-9a-fA-F]{64})\b', l); fn = re.search(r'\b([A-Za-z0-9_]+\.py)\b', l)
        if fn and sha: out[fn.group(1)] = sha.group(1).lower(); cur = None
        elif fn and re.search(r'\bfile\s*:', l): cur = fn.group(1)
        elif sha and cur and re.search(r'sha256\s*:', l): out[cur] = sha.group(1).lower(); cur = None
    return out

def lane_table(root):
    """Lane rows from the `lanes:` header line (single-line JSON): [{lane, role, mode, worktree_path, charter, branch}]."""
    try: text = open(os.path.join(root, 'state', 'PIPELINE.state.md'), encoding='utf-8', errors='replace').read()
    except OSError: return []
    m = re.search(r'^lanes:\s*(\[.*\])\s*(?:#.*)?$', text, flags=re.M)
    try: raw = json.loads(m.group(1)) if m else []
    except ValueError: return []
    out = []
    for l in raw:
        if not isinstance(l, dict) or not l.get('lane'): continue
        wt = os.path.join(root, 'wt-' + l['lane']) if l.get('worktree') == 'yes' else None
        out.append({'lane': l['lane'], 'role': l.get('role'), 'mode': l.get('mode'), 'worktree_path': wt,
                    'charter': '.claude\\roles\\%s.md' % l['lane'], 'branch': l.get('branch')})
    return out

def lane_of(root, path, lanes):
    """(lane, rule) implied by PATH: inside <root>\\wt-<lane>\\ of a worktree lane -> that lane, else `visitor`
    with a reason that tells the umbrella/repo case, a stray wt- folder and a truly outside path apart."""
    p = os.path.normcase(os.path.abspath(path)); r = os.path.normcase(os.path.abspath(root)).rstrip(os.sep)
    if p.rstrip(os.sep) == r:
        return 'visitor', 'launched in the umbrella or repo: no lane named, read-only visitor until the user names a lane'
    if not p.startswith(r + os.sep):
        return 'visitor', 'path is outside the project root: attached from elsewhere, read-only until the user names a lane'
    first = p[len(r) + 1:].split(os.sep)[0]
    for l in lanes:
        if l['worktree_path'] and os.path.normcase(os.path.basename(l['worktree_path'])) == first:
            return l['lane'], 'inside %s\\ (worktree of lane %s)' % (os.path.basename(l['worktree_path']), l['lane'])
    if first.startswith('wt-'):
        return 'visitor', '%s\\ is not the worktree of a lane in the lane table: read-only visitor until the user names a lane' % first
    return 'visitor', 'launched in the umbrella or repo: no lane named, read-only visitor until the user names a lane'

def pending_count(root):
    d = os.path.join(root, 'state', 'inbox')
    return len([n for n in os.listdir(d) if n.endswith('.md') and os.path.isfile(os.path.join(d, n))]) if os.path.isdir(d) else 0

def main(argv=None):
    pr.setup_console()
    ap = argparse.ArgumentParser(prog='project.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pr.add_common(ap, TOOL, VERSION)
    ap.add_argument('cmd', choices=['where', 'version', 'doctor']); ap.add_argument('path', nargs='?'); ap.add_argument('--json', action='store_true')
    ap.add_argument('--lane-of', metavar='PATH', help='where only: print the lane PATH implies (wt-<lane> checkout -> that lane, else visitor)')
    a = ap.parse_args(argv)
    if a.lane_of and a.cmd != 'where': ap.error('--lane-of is only valid with `where`')
    root = pr.find_root(os.path.abspath(a.lane_of) if a.lane_of else a.path, a.project_root, __file__, TOOL)
    h = header(root)
    alert = os.path.join(root, 'state', 'ALERT.txt')
    if a.cmd == 'version':
        info = {'project_tool': VERSION, 'kit_tools_built_from': pr.KIT, 'kit_version': h.get('kit_version'), 'contract': h.get('contract')}
        print(json.dumps(info) if a.json else 'project.py %s (kit %s); project built by kit %s, contract %s' % (VERSION, pr.KIT, h.get('kit_version', '?'), h.get('contract', '?'))); return 0
    if a.cmd == 'where':
        lanes = lane_table(root)
        if a.lane_of:
            lane, rule = lane_of(root, a.lane_of, lanes)
            if a.json: print(json.dumps({'path': os.path.abspath(a.lane_of), 'lane': lane, 'rule': rule}))
            else: print('%s   (%s)' % (lane, rule))
            return 0
        cwd_lane, cwd_rule = lane_of(root, os.getcwd(), lanes)
        info = {'root': root, 'project': h.get('project'), 'kit_version': h.get('kit_version'), 'contract': h.get('contract'),
                'inbox_pending': pending_count(root), 'alert': os.path.exists(alert), 'alert_path': alert, 'trunk': h.get('trunk'),
                'lanes': lanes, 'lane_by_cwd': cwd_lane, 'lane_by_cwd_rule': cwd_rule}
        if a.json: print(json.dumps(info)); return 0
        print('root: %s' % root)
        print('project: %s   trunk: %s' % (h.get('project', '?'), h.get('trunk', '?')))
        print('kit_version: %s   contract: %s' % (h.get('kit_version', '?'), h.get('contract', '?')))
        print('lanes:' if lanes else 'lanes: (none recorded in the PIPELINE.state.md header)')
        for l in lanes:
            print('  %-12s %-10s worktree: %-40s charter: %s' % (l['lane'], l['mode'], l['worktree_path'] or 'none', l['charter']))
        print('lane by cwd: %s   (%s; the user naming a lane overrides)' % (cwd_lane, cwd_rule))
        print('inbox: %d pending' % info['inbox_pending'])
        print('ALERT: %s' % ('PRESENT - write nothing, tell the devops lane/user (%s)' % alert if info['alert'] else 'none'))
        return 0
    # doctor
    tools = os.path.join(root, 'tools'); listed = listed_tools(root); problems, lines = 0, []
    if not listed:
        lines.append('NO TOOL HASHES found in state\\PIPELINE.state.md - nothing to verify against'); problems += 1
    for fn, sha in sorted(listed.items()):
        p = os.path.join(tools, fn)
        if not os.path.isfile(p): lines.append('MISSING  %s (listed, not in tools\\)' % fn); problems += 1
        elif pr.sha256_file(p) != sha:
            lines.append('DRIFT    %s  listed %s.. live %s..  (hand edit, or upgrade not yet recorded)' % (fn, sha[:12], pr.sha256_file(p)[:12])); problems += 1
        else: lines.append('ok       %s' % fn)
    on_disk = sorted(n for n in os.listdir(tools) if n.endswith('.py')) if os.path.isdir(tools) else []
    for fn in on_disk:
        if listed and fn not in listed: lines.append('UNLISTED %s (in tools\\, not in PIPELINE.state.md)' % fn); problems += 1
    mp = os.path.join(tools, 'MANIFEST.json')
    if os.path.isfile(mp):
        try:
            man = json.load(open(mp, encoding='utf-8'))
            for t in man.get('tools', []):
                p = os.path.join(tools, t['file'])
                if os.path.isfile(p) and pr.sha256_file(p) != t.get('sha256'): lines.append('MANIFEST differs from shipped hash: %s' % t['file'])
        except (ValueError, KeyError, OSError) as e: lines.append('MANIFEST.json unreadable: %s' % e)
    if sys.version_info < (3, 11): lines.append('WARN     python %d.%d < 3.11' % sys.version_info[:2])
    if a.json: print(json.dumps({'root': root, 'problems': problems, 'lines': lines}))
    else:
        print('doctor: project %s' % root)
        for x in lines: print('  ' + x)
        print('doctor: %s' % ('OK, all tool hashes match' if not problems else '%d problem(s)' % problems))
    return 1 if problems else 0

if __name__ == '__main__':
    sys.exit(main())
