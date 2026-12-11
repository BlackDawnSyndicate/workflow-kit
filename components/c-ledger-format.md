> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-ledger-format
name: Known-good ledger format
version: 0.1.2
kind: format
used_by: [vr-verification, vr-release, qk-propagation, ke-versioning]
---

# Known-good ledger format

## What it is
A dated, append-mostly file (call it `TESTED.md`) that records what a **human** has verified, kept separate from
git history because git can say what changed but never that someone ran it and it worked (VR-P4). It holds three
granularities of fact so a half-finished test pass loses nothing and nobody re-chases a settled question.
The ledger lives in the repository (tracked), has **one writer**, and is the only place "known-good" is defined.

## The part itself

### Three granularities
1. **Whole-version anchor** - "`<name> <ver>` was verified end to end by `<who>` on `<date>`." This is the
   rollback point. It is recorded against the **dev build** that was tested, never the later release label
   (a release is a rename of that build; see `vr-verification` section 3).
2. **Per-shape VERIFIED fact** - one observable behavior ("the refund email arrives") verified at one version.
   Behavioral facts are **version-specific**: they do not carry forward on unchanged source, because behavior can
   shift under a changed dependency even when the file bytes are identical.
3. **BUILD-HEALTH fact** - the mechanical, loud, binary facts: "compiles clean", "loads clean", "lint passes".
   These **carry forward** across versions while the underlying source files are byte-unchanged since the
   fact was recorded. **They never extend to behavioral verification:** a clean load does not confirm the
   feature works. Any tracked change to the covered files invalidates the carried fact (do not get clever about
   comment-only diffs; conservative wins).

### Entry shapes (copy these)
```
## <date> - <writer role> CERTIFY batch: <name> @ <version>
**Basis: <board rows / user statement ids>. A user mark IS the confirmation.** Granular facts only; does NOT
move the whole-version rollback anchor.

- build-health <kind>: <COMPILES CLEAN | LOADS CLEAN> @ <ver> - <date> - <row id> `<shape>`. [carries fwd while
  <file glob> unchanged; NOT covered: <what a clean build does not prove>]
- verified-shape: `<shape-name>` @ <ver> - <row id>.
- verified-shape: `<shape-name>` @ <ver> - <row id>, REVISE. Certified as tested as-is. User note verbatim:
  "<exact words>". (The requested change is a separate request, NOT done.)

**Not certified (bugs / held): <row ids>.**
```
A whole-version anchor entry:
```
- ANCHOR <name> <dev-ver> - verified in-game <date> by <who> - published as <release-ver>, identical code.
  Tag: tested/<name>-<dev-ver>
  (before the release: "... - dev anchor, not yet released. Tag: tested/<name>-<dev-ver>")
```

### Rules
- **A board/user mark IS the confirmation.** A status of "tested" set by the user on the punch-list row counts
  as their real confirmation at the version on that row; no separate chat sentence is needed. Flag version
  drift (the row's version is older than current), not a "confirmation gap".
- **Latest mark supersedes older notes.** Where an older note and a newer user mark disagree, the newest mark wins.
  Never delete the older line; append the newer one and say which it supersedes.
- **A certify supersedes older facts for the same shape** at the same or earlier version: the new line is the
  fact of record; the old line stays as history. A certify never silently erases a *bug* record.
- **Caveats are not certified.** If the user's note says "works, but X", certify what works and file X
  separately, quoting the user's words verbatim in both. The certify line must say what it does NOT claim.
- **Release exception:** a release-versioned build anchors without a separate user statement, because the cut
  is itself gated on the user's test. Never for a dev build.
- **Other kinds:** a *playable* bank (compiled + smoke-tested, softer than an anchor) earns a `playable/*` tag
  and no `tested/*` tag and never moves an anchor; a *beta* record notes "distributed as X.Y.Z-beta.N" and never
  moves the public anchor. The anchor walks forward with each human-confirmed build.
- **Tags:** when an anchor is recorded, tag the **dev build's commit** `tested/<name>-<version>` (annotated,
  message = what was tested) so rollback is a real checkout. The ledger writer *recommends* the tag; whoever
  owns git creates it. Tag only user-confirmed builds, never an untested one.
- **Append-mostly.** Corrections are new dated lines. Never rewrite history in place.
- **One writer.** Exactly one named role appends to the ledger. Whoever structures the test list may *report* a
  fact to be certified; only the ledger writer writes it, even when the dispatch path is awkward.
- **Order at lite:** tag the tested commit first, then append the anchor line, so the ledger commit differs from
  the tagged one.

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `<name>` | the unit that gets versioned (mod, service, package) | `example-mod` |
| `<ver>` / `<dev-ver>` | version string of the tested build | `0.4.6-dev.27` |
| `<writer role>` | the single role that appends to the ledger | `release-warden` |
| `<file glob>` | source files whose change invalidates a build-health fact | `*.reds` |
| tag prefix | namespace for rollback tags | `tested/` |
| trunk name | the main integration branch (a parameter; "trunk", "main", ...) | `main` |
| `<row id>` | id of the punch-list row that is the evidence | `T-292` |

## Verify
1. The ledger file exists in the repo and names its single writer in its header.
2. Pick one build-health line: it states the files it carries forward over and what it does not cover.

## Reasons (incidents)
- 2026-07-21 - eleven builds shipped with no changelog entries, so an intended rollback anchor had unrecorded contents -> an anchor must answer "what would I be falling back to?"; record contents with the anchor.
- 2026-08-30 - a report-only agent wrote ledgers itself as a "fallback" -> only the ledger writer writes the ledger.
- 2026-09-16 - agents second-guessed a user's tested mark as "unconfirmed" -> a user mark IS the confirmation; flag drift only.
- 2026-09-17 - an isolated test of a shared API with no release-ready consumers was recommended, then rejected by the user -> consumers' tests verify the provider transitively; do not manufacture standalone coverage.

## Changelog
- 0.1.2 - polish round (anchor sample forms, lite paste destination).
- 0.1.1 - acceptance round 1 (lite paste block / release exception, playable and beta kinds, no component references).
- 0.1.0 - initial.
