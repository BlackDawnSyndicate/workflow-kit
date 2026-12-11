> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-snapshot-guard
name: Snapshot, shrink guard and separate archive
version: 0.2.1
kind: script-pattern
used_by: [mc-coordination, vr-state-protection]
---

# Snapshot, shrink guard and separate archive

## What it is
Four cooperating parts that protect a shared file living OUTSIDE version control: (1) a scheduled snapshot
with tiered retention, so the worst-case loss is small; (2) a pre-write check that refuses to write when the
file has shrunk sharply versus the newest snapshot; (3) a closed-history archive kept in a SEPARATE,
git-tracked file; (4, full) a read-only **tripwire** that catches an overwrite in minutes, including the kind the
shrink guard cannot see. The key lesson: **an archive inside the same file is not a backup** - wiping the file wipes
the archive.

## The part itself

### 1. Snapshot (run by a scheduler AND on demand before big writes)
```
for each file F in WATCHED:
    copy F -> SNAPDIR/F.<YYYYMMDD-HHMMSS>
prune per file, by age of the stamp in the name:
    age <= 48h            keep all
    48h < age <= 30 days  keep only the OLDEST snapshot of each calendar day
    age > 30 days         delete
```
Cadence: every 4 hours (a wall-clock backstop that works with no session open; worst case ~4h stale).

### 2. Pre-write shrink guard (the writer runs it before AND after every write)
```
snap = newest snapshot of F ; if none: OK (first run) ; if snap is empty: skip ratio
ratio = lines(F) / lines(snap)
if ratio < 0.75: print ALERT "shrank from A to B lines - DO NOT WRITE, notify <ESCALATION>"; exit 1
else: OK; exit 0
```
**The shrink guard is blind to a stale-copy restore:** an old copy that has the same or MORE lines than the live
file passes the line-count ratio. Detect that with the tripwire's id-regression, known-bad-hash and hash-chain checks.
A non-zero exit means STOP: write nothing, do not try to restore it yourself, escalate. Running it again
after the write confirms the write landed and was not immediately clobbered. Tune 0.75 to your churn: an
archive sweep legitimately shrinks the live file, so run the guard BEFORE the sweep and take a fresh
snapshot right after it, or the next guard run will cry wolf.

### 3. Separate archive (and a verbatim companion)
Closed rows move (append-only, newest first) to `<FILE>_ARCHIVE.md`, a different file that is git-tracked.
The live file may stay untracked if its churn or multi-writer nature demands it. Move rows only when the live
file is quiet; ask first if others are filing. Verify a split is lossless by counting rows (live + archive ==
original). Because the condensed archive truncates the Ask and Notes text, and snapshots expire after 30 days,
also keep a **verbatim full-text companion** `<FILE>_ARCHIVE_FULL.md` (tracked, same append rule): the closed
row exactly as it was, so nothing is lost for good.

**Init the archive repo (once), in the directory holding the board:**
```
cd <COORD_DIR> && git init -b <TRUNK>     # <TRUNK> = your default branch name (main, master, ...); it varies
git config user.name  "<NAME>"            # set a LOCAL identity if git has none, or the commit below fails
git config user.email "<EMAIL>"
cat > .gitignore <<'EOT'    # allowlist: ignore everything else
*
!.gitignore
!REQUESTS_ARCHIVE.md
!REQUESTS_ARCHIVE_FULL.md
EOT
git add .gitignore REQUESTS_ARCHIVE*.md && git commit -m "init archive repo"
```
After every archive write, the integrator commits the archive files (the writer agent never runs git).
**A coordination repo with NO remote is local history only - it is NOT an off-machine backup.** Add a remote
or copy it elsewhere if you need that. **Lite leaves the board UNPROTECTED outside git** until the full level
is installed (or until `vr-state-protection` is adopted); say so to the user at install.

### 4. Tripwire (scheduled every ~5 minutes, read-only) - catches what the shrink guard misses
The pre-write guard only runs when an agent is about to write, so an overwrite can sit undetected for a day (it did:
~25 h). The tripwire runs on a clock, never writes the watched files, and leaves a persistent `ALERT.txt` that only a
human deletes. Checks, strongest first:
- **Known-bad hash:** after any overwrite incident, store the md5 of the stale/bad copy in `evidence/KNOWN_BAD_HASHES.txt`
  (`<md5>  <note>`); a live file byte-identical to it is an instant alert, whatever its size.
- **Id regression:** ids only increase. The highest id in the live file lower than in the newest snapshot, and absent
  from the archive file, means rows are missing even if the line count looks healthy.
- **Hash chain:** every sanctioned write (`c-safe-write`) appends the new sha256 to `WRITE_LOG.jsonl`; a live hash that
  stops matching the last logged one for longer than a grace period (default 15 min) means something wrote around the tools.
- **Shrink** (the original guard) - blind to a stale restore with more lines.
Alert response: write nothing, restore the newest good snapshot over the live file, keep the bad file in `evidence/`,
add its md5 to `KNOWN_BAD_HASHES.txt`, delete `ALERT.txt`, tell `<ESCALATION>`. Pair with a **session-start hook** that
prints `ALERT.txt` (and the scratch audit's hazard file) so every new session sees it first (a settings change:
confirm-first). Tested in a sandbox: clean = exit 0; a larger stale copy = KNOWN-BAD and id-regress alerts, shrink silent.
```python
#!/usr/bin/env python3
"""tripwire.py - READ-ONLY tripwire for shared files outside git. Run it every few minutes from a scheduler.

It never writes the watched files. It appends to <DIR>/ALERT.txt (never auto-deleted; a human removes it) and exits 1
when it finds any of:
  KNOWN-BAD   live file is byte-identical (md5) to a recorded stale copy listed in <DIR>/evidence/KNOWN_BAD_HASHES.txt
              ("<md5>  <note>" per line). Catches a stale-copy restore that is LARGER than the live file.
  ID REGRESS  the highest id (PREFIX-N in a table row's first cell) is lower than in the newest snapshot AND that id
              is not in the archive file. Ids only increase. Catches a stale restore the shrink guard cannot see.
  UNLOGGED    the live sha256 has not matched the last WRITE_LOG.jsonl entry (safe_write.py) for > GRACE minutes:
              something wrote the file without a logged tool (hash chain).
  SHRINK      live line count < 75% of the newest snapshot. NOTE: BLIND to a stale restore that has MORE lines.
usage: python -P tripwire.py [--project-root DIR] [--dir DIR] [--watch NAME:PREFIX:ARCHIVE ...] [--grace MIN] [--quiet]
PROJECT-LOCAL: root = --project-root > env KIT_PROJECT_ROOT > nearest ancestor holding .kit/. <DIR> defaults to <root>/state and must be
inside the root (else exit 2). What to watch: --watch (repeatable; PREFIX/ARCHIVE may be empty) or <root>/.kit/watched.txt, one
'NAME|PREFIX|ARCHIVE' per line (names relative to <DIR>); none configured -> exit 2. Snapshots: <DIR>/.snapshots/<name>.<YYYYMMDD-HHMMSS>.
Python >= 3.8, stdlib only.
"""
import argparse, datetime, glob, hashlib, json, os, re, sys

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

def digest(p, algo):
    with open(p, 'rb') as f: return hashlib.new(algo, f.read()).hexdigest()

def nlines(p):
    with open(p, 'rb') as f: return sum(1 for _ in f)

def max_id(p, prefix, rows_only):
    if not p or not os.path.exists(p): return 0
    rx = re.compile((r'^\|\s*%s-(\d+)\s*\|' if rows_only else r'\b%s-(\d+)\b') % re.escape(prefix))
    best = 0
    for line in open(p, encoding='utf-8', errors='replace'):
        for m in rx.finditer(line): best = max(best, int(m.group(1)))
    return best

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--project-root'); ap.add_argument('--dir'); ap.add_argument('--watch', action='append', default=[])
    ap.add_argument('--grace', type=float, default=15); ap.add_argument('--quiet', action='store_true'); a = ap.parse_args()
    root = kit_root(a.project_root); d = in_root(root, a.dir or 'state', '--dir')
    WATCHED = [tuple((x.split(':') + ['', ''])[:3]) for x in a.watch]
    wf = os.path.join(root, '.kit', 'watched.txt')
    if not WATCHED and os.path.exists(wf):
        WATCHED = [tuple(((l.strip().split('|') + ['', ''])[:3])) for l in open(wf, encoding='utf-8') if l.strip() and not l.startswith('#')]
    if not WATCHED: print('tripwire: nothing to watch - pass --watch or fill %s' % wf, file=sys.stderr); return 2
    WATCHED = [(n, pf or None, ar or None) for n, pf, ar in WATCHED]
    snapdir = os.path.join(d, '.snapshots'); statep = os.path.join(d, '.tripwire_state.json')
    state = json.load(open(statep)) if os.path.exists(statep) else {}
    bad, last = {}, {}
    bp = os.path.join(d, 'evidence', 'KNOWN_BAD_HASHES.txt')
    if os.path.exists(bp):
        for l in open(bp, encoding='utf-8'):
            m = re.match(r'^([0-9a-fA-F]{32})\s+(.*)$', l)
            if m: bad[m.group(1).lower()] = m.group(2)
    lp = os.path.join(d, 'WRITE_LOG.jsonl')
    if os.path.exists(lp):
        for l in open(lp, encoding='utf-8'):
            try: e = json.loads(l)
            except ValueError: continue
            last[e.get('file')] = e
    alerts, now = [], datetime.datetime.now(datetime.timezone.utc)
    for name, prefix, archive in WATCHED:
        live = os.path.join(d, name)
        if not os.path.exists(live): continue
        md5 = digest(live, 'md5')
        if md5 in bad: alerts.append('%s: byte-identical to a KNOWN-BAD stale copy (%s) - overwritten.' % (name, bad[md5]))
        if name in last:
            if digest(live, 'sha256') != last[name]['sha_after']:
                since = datetime.datetime.fromisoformat(state.setdefault(name, now.isoformat()))
                mins = (now - since).total_seconds() / 60
                if mins > a.grace:
                    alerts.append('%s: UNLOGGED CHANGE - hash differs from the last logged write (%s at %s) for %d min.'
                                  % (name, last[name].get('who'), last[name].get('ts'), mins))
            else: state.pop(name, None)
        snaps = sorted(glob.glob(os.path.join(snapdir, glob.escape(name) + '.[0-9]*')))
        if not snaps: continue
        snap = snaps[-1]; sl, ll = nlines(snap), nlines(live)
        if sl and ll / sl < 0.75: alerts.append('%s: SHRANK from %d lines (%s) to %d.' % (name, sl, os.path.basename(snap), ll))
        if prefix:
            sm, lm = max_id(snap, prefix, True), max_id(live, prefix, True)
            if sm > lm and max_id(os.path.join(d, archive) if archive else None, prefix, False) < sm:
                alerts.append('%s: highest id REGRESSED %s-%d (snapshot) -> %s-%d (live), not in archive - rows missing.'
                              % (name, prefix, sm, prefix, lm))
        if not a.quiet and not alerts: print('[tripwire] %s OK (%d lines)' % (name, ll))
    json.dump(state, open(statep, 'w'))
    if alerts:
        text = ['[%s] TRIPWIRE ALERT' % datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')] + ['  - ' + x for x in alerts] + \
               ['  DO NOT WRITE to the files. Restore the newest good snapshot over the live file, keep the bad file in evidence/,',
                '  then delete this ALERT.txt and tell <ESCALATION>.']
        with open(os.path.join(d, 'ALERT.txt'), 'a', encoding='utf-8') as f: f.write('\n'.join(text) + '\n')
        print('\n'.join(text)); return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
```
Schedule it like the snapshot (cron `*/5 * * * *`, or the Task Scheduler recipe with a 5-minute repetition and
`-ExecutionTimeLimit 3 min`); a scheduler is a system setting: confirm-first.

### Portable runnable skeleton (bash; tested: OK at ratio 1, ALERT exit 1 at 12/30 lines, OK after restore)
Save as `guard.sh`; `SNAPDIR` and `RATIO_PCT` are environment variables. Needs GNU `date -d` for `prune`.
```bash
#!/usr/bin/env bash
# guard.sh - snapshot + retention + shrink guard.  usage: guard.sh snapshot|verify|prune  FILE...
# PROJECT-LOCAL. Root: env KIT_PROJECT_ROOT, else nearest ancestor of the cwd holding .kit/. FILE args are relative to the root
# (or absolute inside it). env: SNAPDIR (default <root>/state/.snapshots, must be inside the root)  RATIO_PCT (default 75)
set -u
ROOT="${KIT_PROJECT_ROOT:-}"
if [ -z "$ROOT" ]; then d="$PWD"; while [ ! -d "$d/.kit" ] && [ "$d" != "/" ] && [ "$d" != "." ]; do d="$(dirname "$d")"; done; [ -d "$d/.kit" ] && ROOT="$d"; fi
[ -n "$ROOT" ] && [ -d "$ROOT" ] || { echo "[guard] no project root: no .kit/ above $PWD; set KIT_PROJECT_ROOT" >&2; exit 2; }
ROOT="$(cd "$ROOT" && pwd)"
inroot() { case "$(cd "$(dirname "$1")" 2>/dev/null && pwd)/" in "$ROOT"/*) return 0;; esac; return 1; }
SNAPDIR="${SNAPDIR:-$ROOT/state/.snapshots}"; RATIO_PCT="${RATIO_PCT:-75}"
mkdir -p "$SNAPDIR"; inroot "$SNAPDIR/x" || { echo "[guard] REFUSED: SNAPDIR $SNAPDIR is outside the project root $ROOT" >&2; exit 2; }
cmd="${1:-verify}"; shift || true
lines() { wc -l < "$1" | tr -d ' '; }
newest() { ls -1 "$SNAPDIR/$(basename "$1")".[0-9]* 2>/dev/null | sort | tail -1; }
rc=0
for f in "$@"; do
  case "$f" in /*|[A-Za-z]:*) ;; *) f="$ROOT/$f";; esac
  inroot "$f" || { echo "[guard] REFUSED: $f is outside the project root" >&2; rc=2; continue; }
  [ -f "$f" ] || { echo "[guard] $f: not found, skipping"; continue; }
  b="$(basename "$f")"
  case "$cmd" in
    snapshot)
      stamp="$(date +%Y%m%d-%H%M%S)"
      cp "$f" "$SNAPDIR/$b.$stamp"; echo "[snapshot] $b -> $b.$stamp ($(lines "$f") lines)" ;;
    prune)   # keep all <=48h; 48h-30d keep OLDEST per day; delete >30d
      date -d "2000-01-01 00:00:00" +%s >/dev/null 2>&1 || { echo "[prune] WARN: GNU 'date -d' unavailable - NOTHING pruned; use prune.py"; rc=2; continue; }
      now=$(date +%s); prev_day=""
      for s in $(ls -1 "$SNAPDIR/$b".[0-9]* 2>/dev/null | sort); do
        st="${s##*.}"; day="${st%%-*}"
        t=$(date -d "${day:0:4}-${day:4:2}-${day:6:2} ${st:9:2}:${st:11:2}:${st:13:2}" +%s 2>/dev/null) || { echo "[prune] WARN: cannot parse stamp of $s - skipped"; rc=2; continue; }
        age=$(( (now - t) / 3600 ))
        if   [ "$age" -le 48 ]; then continue
        elif [ "$age" -le 720 ]; then
          if [ "$prev_day" = "$day" ]; then rm -f "$s"; else prev_day="$day"; fi
        else rm -f "$s"; fi
      done ;;
    verify)
      snap="$(newest "$f")"
      if [ -z "$snap" ]; then echo "[guard] $b: no snapshot yet - OK"; continue; fi
      a=$(lines "$snap"); n=$(lines "$f")
      if [ "$a" -eq 0 ]; then echo "[guard] $b: snapshot empty, skipping"; continue; fi
      if [ $(( n * 100 / a )) -lt "$RATIO_PCT" ]; then
        echo "[guard] ALERT: $b shrank from $a to $n lines - DO NOT WRITE; verify this shrink was intentional (an archive sweep legitimately shrinks it - then take a fresh snapshot); else notify the integrator"; rc=1
      else echo "[guard] $b: OK ($n vs $a lines)"; fi ;;
  esac
done
exit $rc
```
Usage: `bash guard.sh snapshot|prune|verify <FILE>...` (verify exits 1 on ALERT; prune exits 2 and WARNS if it
could not parse, instead of silently skipping). **GNU `date -d` is required for `prune`** (Linux and Git-Bash have
it; stock macOS/BSD do not). Alternative for hosts without it (Python 3; same retention):
```python
import os, sys, time, glob, datetime as dt
snapdir, name = sys.argv[1], sys.argv[2]            # prune.py <SNAPDIR> <FILENAME>
now, seen_day = dt.datetime.now(), set()
for f in sorted(glob.glob(os.path.join(snapdir, name + ".[0-9]*"))):
    stamp = f.rsplit(".", 1)[1]
    try: t = dt.datetime.strptime(stamp, "%Y%m%d-%H%M%S")
    except ValueError: print("WARN: bad stamp", f); continue
    age_h = (now - t).total_seconds() / 3600
    if age_h <= 48: continue
    if age_h <= 720 and stamp[:8] not in seen_day: seen_day.add(stamp[:8]); continue   # keep OLDEST of the day
    os.remove(f)
```

**Where the files live.** If the project has no `tools/` directory, put `guard.sh` (and `board.py`, `prune.py`)
and the `.snapshots/` folder next to the board in `<COORD_DIR>`; `SNAPDIR` defaults to `./.snapshots` there.
The `.gitignore` allowlist in that directory keeps snapshots out of the archive repo.

### Scheduling (the snapshot, every 4 hours)
- **cron (Linux/macOS/Git-Bash):** `0 */4 * * * cd <PROJECT_ROOT> && bash tools/guard.sh snapshot state/REQUESTS.md && bash tools/guard.sh prune state/REQUESTS.md`
  (a crontab is a per-user, system-wide-adjacent setting: confirm-first, listed in `INSTALL-SCOPES.md`).
- **Windows Task Scheduler** - **SYSTEM-WIDE (one OS-wide task namespace): name it `<SLUG>-BoardWatch`** (`<SLUG>` = a short unique project
  slug, so two projects never collide), register only after the user confirms, and give the uninstall command
  (`Unregister-Task` line in `INSTALL-SCOPES.md`). The lite alternative needs no task: run `tripwire.py` from the project's SessionStart hook.
  The task as actually deployed (Example A `tools/SETUP.md`), 4-hourly,
  catches a missed run, 5-minute limit, ignores overlapping starts; run as the user who runs the sessions:
```powershell
$act = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument '-ExecutionPolicy Bypass -File "<PATH>\snapshot_coordination.ps1"'
$trg = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Hours 4) -RepetitionDuration (New-TimeSpan -Days 3650)
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 5) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName <SLUG>-BoardWatch -Action $act -Trigger $trg -Settings $set
```
  Verify: `Get-ScheduledTask <SLUG>-BoardWatch | Get-ScheduledTaskInfo` shows a LastRunTime within ~4h and
  LastTaskResult 0. The task runs only while the user is logged on and the machine is awake.
  (`-ExecutionPolicy Bypass` is a per-process argument of that one command, NOT a change to the machine/user policy; do not set the policy.)
  The task's script must `cd`/pass the project root explicitly (`KIT_PROJECT_ROOT`), since a task has no cwd.

### Worked example (Example A) - optional, not needed to deploy
Windows PowerShell in `example-family-a/tools/`: `snapshot_coordination.ps1` (copies REQUESTS.md and TESTBOARD.md into
`coordination/.snapshots/`, retention above), `verify_board_integrity.ps1` (line-count ratio vs the newest
snapshot, ALERT under 0.75, exit 1), `SETUP.md` (the registration above; the task `Example ACoordinationSnapshot`
exists). Both board writers' charters run the guard before every write. `coordination/` is its own local git repo
with no remote, ignoring everything except the archive files (`REQUESTS_ARCHIVE.md`, `REQUESTS_ARCHIVE_FULL.md`,
`TESTBOARD_ARCHIVE.md`).

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `WATCHED` | files outside git to protect | `REQUESTS.md`, `TESTBOARD.md` |
| `SNAPDIR` | snapshot folder (not inside the watched file) | `coordination/.snapshots/` |
| ratio | alert threshold | 0.75 (a 25% drop) |
| cadence | scheduler interval | 4h |
| `<COORD_DIR>`, `<SLUG>`, `<PATH>` | board folder (inside the project), project slug (task is `<SLUG>-BoardWatch`), script folder | `state`, `dumn1`, `tools` |
| `.kit/watched.txt` (or `--watch`) | `NAME\|PREFIX\|ARCHIVE` per line, names relative to `state/` | `BOARD.md\|R\|BOARD_ARCHIVE.md` |
| `<ESCALATION>` | who hears about an ALERT | the integrator chat |

## Verify
**Verify by a deliberate shrink.** On a throwaway copy of a watched file, delete more than 25% of its lines
and run the guard: expect `ALERT` and exit 1; restore and re-run: expect `OK`. Run the snapshot twice and
confirm two stamped files appear and pruning keeps the recent ones. Tripwire: restore an OLD copy that has more lines than the snapshot; expect `ALERT.txt` (id regression, or KNOWN-BAD
once its md5 is listed) while the shrink guard stays silent. Confirm the archive file is tracked by
version control and the live file is (or is not) as designed.

## Reasons (incidents)
- 2026-09-26 - the live board was silently overwritten by something external to every session, reverting
  ~380 rows / ~5 weeks to an old snapshot; recovered only from a browser tab still showing a ~24h-old render ->
  scheduled snapshots + pre-write shrink guard (defense in depth, the cause was unknown at the time).
- 2026-10-08 - the SAME overwrite recurred (3.5 h window lost, restored from a 4-hourly snapshot in minutes) and the
  root cause was found 2026-10-09: a leftover restore script named `copy.py` in a scratch directory shadowed
  Python's stdlib `copy` module, so any script run from that directory that FAILED (its traceback imports `copy`)
  silently re-ran the restore and overwrote the live file. Lessons: no script that writes a live shared file may
  live where agents run Python; never name a script after a stdlib module; guard one-off scripts with
  `if __name__ == "__main__":` and rename/delete them after use; a stray unexplained output line is evidence -
  search for the string. The guard turned a five-week loss into a few hours.
- 2026-10-08 - the overwrite sat undetected ~25 h because the guard only runs before a write, and the stale copy had
  MORE lines than the live file, so a shrink check could never see it -> scheduled tripwire (known-bad hash, id
  regression, hash chain) with a persistent alert surfaced at session start (2026-10-09).
- 2026-09-27 - the in-file "Closed" archive died with the file -> archive split into separate tracked files;
  the split was verified lossless (127+80=207 and 94+56=150 rows).
- 2026-09-26 - the second board had no on-disk backup at all -> every outside-git shared file is snapshotted.

## Changelog
- 0.2.1 - project-local: `tripwire.py` and `guard.sh` derive every path from the project root (`--project-root` / `KIT_PROJECT_ROOT` / nearest `.kit/`), refuse paths outside it; watch list in `.kit/watched.txt`; scheduled task named `<SLUG>-BoardWatch` and flagged system-wide.
- 0.2.0 - tripwire (known-bad hash, id regression, hash chain; python skeleton tested), shrink-guard blindness note, scheduling.
- 0.1.0 - initial.
- 0.1.2 - prune WARNs without GNU date + Python alternative, `git init -b <TRUNK>` + local identity, ALERT text asks to confirm the shrink was intentional, file locations.
- 0.1.1 - runnable bash skeleton (tested), Windows registration + cron, archive-repo init, verbatim companion, no-remote caveat.
