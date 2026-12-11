> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-integrate-sweep
name: Integrate sweep script
version: 0.1.1
kind: script-pattern
used_by: [mc-isolation]
---

# Integrate sweep script

## What it is
A reference bash skeleton that integrates every lane (branch + worktree) into the trunk in one safe pass: WIP-commit
each lane, adopt the trunk into it, contribute it to the trunk, push once, fast-forward every clean worktree.
Clean merges only; any conflict aborts that one lane and is reported; nothing is ever auto-resolved or forced.
It is the one place in the project where "add everything" is sanctioned, so it carries a size guard.

## The part itself
Requires git >= 2.38 (`merge-tree --write-tree --name-only`) and bash >= 4.4 (`declare -A`; macOS ships 3.2 - install a newer bash). `core.autocrlf` line-ending warnings from git are noise. Run from the trunk worktree. Fill the `<PLACEHOLDERS>`.
```bash
#!/usr/bin/env bash
# integrate.sh - sweep all lanes into <TRUNK>. Flags: --dry-run  --no-commit  --no-adopt ; args = lanes to include.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
TRUNK="${TRUNK:-<TRUNK>}"; FRAMEWORK_LANE="<FRAMEWORK_LANE_OR_EMPTY>"; BIGFILE_MB="${BIGFILE_MB:-25}"
NO_COMMIT=0; DRY=0; NO_ADOPT=0; ONLY=()
for a in "$@"; do case "$a" in
  --no-commit) NO_COMMIT=1;; --dry-run) DRY=1;; --no-adopt) NO_ADOPT=1;;
  -*) echo "unknown flag $a"; exit 2;; *) ONLY+=("$a");; esac; done

# 1. preconditions: on trunk; no uncommitted TRACKED changes (untracked is fine)
[ "$(git rev-parse --abbrev-ref HEAD)" = "$TRUNK" ] || { echo "!! run from the $TRUNK worktree"; exit 1; }
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then echo "!! trunk has uncommitted tracked changes"; exit 1; fi
# 2. ledger flush (commits AND pushes) - NEVER in a dry run
if [ "$DRY" = 1 ]; then echo "(dry-run: skipping ledger flush and push)"; elif [ -x tools/flush-ledgers.sh ]; then bash tools/flush-ledgers.sh || echo "!! flush issue - continuing"; fi
HAVE_ORIGIN=0; git remote get-url origin >/dev/null 2>&1 && HAVE_ORIGIN=1
[ "$HAVE_ORIGIN" = 1 ] && git fetch origin -q || true   # updates remote-tracking refs only; skipped when no origin

# 3. lane -> worktree map (the trunk's own worktree is skipped)
declare -A WT; ALL=(); b=""; p=""
while IFS= read -r l; do case "$l" in
  worktree\ *) p="${l#worktree }";;
  branch\ refs/heads/*) b="${l#branch refs/heads/}"; [ "$b" != "$TRUNK" ] && { WT[$b]="$p"; ALL+=("$b"); };;
  "") b=""; p="";; esac; done < <(git worktree list --porcelain)
if [ ${#ONLY[@]} -gt 0 ]; then want=("${ONLY[@]}"); else want=("${ALL[@]}"); fi; targets=()
for w in "${want[@]}"; do [ "$w" = "$FRAMEWORK_LANE" ] && [ -n "${WT[$w]:-}" ] && targets+=("$w"); done   # framework first
for w in $(printf '%s\n' "${want[@]}" | grep -v "^$FRAMEWORK_LANE\$" | sort); do [ -n "${WT[$w]:-}" ] && targets+=("$w"); done

declare -A RESULT FILES; integrated=()
for br in "${targets[@]}"; do
  wt="${WT[$br]}"
  # 4. WIP checkpoint, with SIZE GUARD (add -A also sweeps UNTRACKED files). The scan runs in dry-run too.
  WILLCKPT=0
  if [ "$NO_COMMIT" = 0 ] && [ -n "$(git -C "$wt" status --porcelain)" ]; then
    big="$(git -C "$wt" ls-files --others --exclude-standard -z | while IFS= read -r -d '' f; do
             sz=$(wc -c < "$wt/$f" 2>/dev/null || echo 0)          # portable (GNU stat -c fails on BSD/macOS)
             [ "$sz" -gt $((BIGFILE_MB*1048576)) ] && echo "$f ($((sz/1048576)) MB)"; done)"
    if [ -n "$big" ]; then echo "!! $br: NOT checkpointing - untracked file(s) over ${BIGFILE_MB} MB (gitignore/move, re-run):"; echo "$big" | sed 's/^/     /'
    elif [ "$DRY" = 1 ]; then WILLCKPT=1
    else git -C "$wt" add -A && git -C "$wt" commit -q -m "WIP auto-checkpoint ($(date +%Y-%m-%d))"; fi
  fi
  behind="$(git rev-list --count "$br".."$TRUNK")"
  # 5. ADOPT trunk into lane (skipped with --no-adopt)
  if [ "$behind" -gt 0 ] && [ "$NO_ADOPT" = 0 ]; then
    if [ "$DRY" = 1 ]; then   # conflict pre-check without touching anything (sees COMMITTED state only)
      out="$(git merge-tree --write-tree --name-only "$TRUNK" "$br" 2>&1)" || { FILES[$br]="$(echo "$out" | sed -n '2,/^$/p' | head -6 | tr '\n' ' ')"; RESULT[$br]="CONFLICT on adopt (dry-run) files: ${FILES[$br]}"; continue; }
    elif ! git -C "$wt" merge --no-edit "$TRUNK" >/dev/null 2>&1; then
      FILES[$br]="$(git -C "$wt" diff --name-only --diff-filter=U | head -6 | tr '\n' ' ')"   # capture BEFORE abort
      git -C "$wt" merge --abort 2>/dev/null; RESULT[$br]="CONFLICT adopting $TRUNK"; continue
    fi
  fi
  # 6. CONTRIBUTE lane -> trunk (only if the lane now contains the trunk, i.e. fast-forwards)
  ahead="$(git rev-list --count "$TRUNK".."$br")"
  if [ "$DRY" = 1 ]; then
    if [ "$WILLCKPT" = 1 ]; then RESULT[$br]="would checkpoint, adopt and merge"
    elif [ "$ahead" -gt 0 ]; then RESULT[$br]="would merge (+$ahead)"; else RESULT[$br]="no-op"; fi
    continue
  fi
  if [ "$ahead" -eq 0 ]; then if [ "$behind" -gt 0 ] && [ "$NO_ADOPT" = 0 ]; then RESULT[$br]="adopted"; else RESULT[$br]="no-op"; fi; continue; fi
  if git merge --no-edit "$br" >/dev/null 2>&1; then RESULT[$br]="integrated -> $(git rev-parse --short "$TRUNK")"; integrated+=("$br")
  else FILES[$br]="$(git diff --name-only --diff-filter=U | head -6 | tr '\n' ' ')"; git merge --abort 2>/dev/null; RESULT[$br]="CONFLICT contributing"; fi
done

# 7. push ONLY if something integrated; then fast-forward ONLY clean worktrees
if [ "$DRY" = 0 ] && [ ${#integrated[@]} -gt 0 ]; then
  if [ "$HAVE_ORIGIN" = 0 ]; then echo "[push] no origin: skipped push"
  else git push origin "$TRUNK" >/dev/null 2>&1 && echo "[push] ok" || echo "!! push FAILED (resolve, re-push)"; fi
  for br in "${ALL[@]}"; do wt="${WT[$br]}"
    [ -z "$(git -C "$wt" status --porcelain --untracked-files=no)" ] && git -C "$wt" merge --ff-only "$TRUNK" >/dev/null 2>&1 && { [ "$HAVE_ORIGIN" = 1 ] && git push origin "$br" >/dev/null 2>&1; } || true
  done
fi
# 8. report; warn on worktrees still carrying uncommitted tracked work
for br in "${targets[@]}"; do printf "  %-12s %s\n" "$br" "${RESULT[$br]:-skipped}"; done
for br in "${ALL[@]}"; do d="$(git -C "${WT[$br]}" status --porcelain --untracked-files=no)"
  [ -n "$d" ] && echo ">> WARNING: $br (${WT[$br]}) still has uncommitted tracked work"; done
# 9. conflicts: print a NOTICE, never write the request file. Tag it so the next sweep can see it is already open.
for br in "${targets[@]}"; do case "${RESULT[$br]:-}" in *CONFLICT*)
  echo "!! file a reconcile request for '$br' (files: ${FILES[$br]:-?}); tag its note (AUTO-RECONCILE:$br) so it is not duplicated";; esac; done
```
**Companion `flush-ledgers.sh`** (only if agents write ledgers but cannot run git): on the trunk, `git status --porcelain
-- <ALLOWLIST>`; if empty exit 0; else `git add -- <ALLOWLIST>` (explicit paths), one commit naming the flush, `git push origin
<TRUNK>`. Exclude anything that deserves its own message (e.g. a certificate file).

**Rules baked in**
- *Dry run makes no commits, merges or pushes:* it skips the flush and the push, WIP-commits nothing, merges nothing.
  It runs the same size-guard scan as a real run and prints "would checkpoint, adopt and merge" for a dirty lane. The
  conflict pre-check (`merge-tree --write-tree --name-only`, which writes only objects) tests EACH lane against the
  CURRENT trunk and sees COMMITTED state only. Tested 2026-10-08: two lanes committing edits to the same line both printed
  `would merge`; the second conflicts only after the first has merged into the trunk, so the real run reports it. The
  dry-run cannot predict cross-lane conflicts or uncommitted edits. `git fetch` updates remote-tracking refs, so with a remote the repo is
  not byte-identical afterwards.
- *No origin:* fetch and push are skipped; "no origin: skipped push" is not a failure.
- *Size guard:* `add -A` sweeps UNTRACKED files. A lane holding an untracked, non-ignored file over `BIGFILE_MB` is NOT
  checkpointed; the files are listed. The sweep is the one sanctioned add-all; every human/agent uses explicit paths.
- *`--no-adopt` is recommended* and lane arguments are an include list: after a revert-based release cut, leave the
  affected lane out and merge the trunk into it by hand (module mc-isolation, "Release-cut hazard").
- *Capture the conflicting file list before `merge --abort`;* afterwards it is gone.
- *Conflict is a skip, not a stop:* one lane's conflict never blocks the others.
- *Reports* should say what is IN each newly integrated version (changelog lines), not only version numbers.

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `<TRUNK>` | trunk branch name | `main` |
| `<FRAMEWORK_LANE_OR_EMPTY>` | lane that integrates first, or empty | `core` |
| `BIGFILE_MB` | untracked-file size guard | `25` |
| `<ALLOWLIST>` | ledger paths the flush may commit | `oracle cookbook` |

## Verify
- `bash tools/integrate.sh --dry-run` prints per-lane results (including a size-guard refusal) and `git status`/`git log` show no new commits or merges.
- A seeded 30 MB untracked file in a lane produces the "NOT checkpointing" message in dry-run and real runs; a seeded same-line conflict
  produces CONFLICT with file names and leaves that worktree clean.

## Reasons (incidents)
2026-10-06 - an add-all with untracked crash dumps present put 3.7 GB into history -> never add a directory by hand; the sweep is the sole add-all and (since 2026-10-08) refuses files over the size guard.
2026-10-08 - the real sweep ran its ledger flush (which commits AND pushes) before the dry-run branch, so a "dry run" wrote -> dry run skips flush and push; fixed same day.
2026-08-21 - a git "dubious ownership" fatal in a fresh worktree was reported as a merge CONFLICT -> distinguish by ahead/behind counts; warn on worktrees still dirty at the end.
2026-09-22 - an earlier version hand-wrote request-board rows from the script and produced a malformed row -> the script prints a notice only; the board's single writer files it.

**Worked example (Example A, optional):** `<root>/example-family-a/tools/integrate.sh` and `tools\flush-ledgers.sh` (framework lane `gigcore`, trunk `main`).

## Changelog
- 0.1.1 - dry-run runs the size guard and reports files/labels; no-origin guard; portable size check (`wc -c`); bash >= 4.4 note.
- 0.1.0 - initial.
