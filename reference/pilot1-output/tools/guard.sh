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
