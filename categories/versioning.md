# Category B - Versioning

**Problem space:** knowing what is known-good, rolling back, shipping cleanly, and not losing shared state.

## Principles that ride with this category
- **VR-P1 Anything outside git gets a snapshot and a shrink check.** A scheduled snapshot with retention, plus a
  pre-write check that refuses/alerts when the file shrinks sharply. **An archive inside the same file is not a
  backup** - it lives in a separate, tracked file. (Reason: 2026-09-26 the shared board was silently reverted by
  something external, ~380 rows lost, recovered only from a browser tab; 2026-09-27 the in-file archive died with it.)
- **VR-P2 Released code is a tested build; the release adds no code.** The rollback anchor is the last build a
  human verified; "published as X.Y.Z" is a rename of that build, not a rebuild. (Reason: 2026-09-10 a revert-based
  cut made a later merge silently delete wanted work.)
- **VR-P3 Never write the live environment.** Deliver an artifact; the owner deploys; read back any artifact
  before claiming it is deployed; check the live state at write time, never act from a remembered copy; a dispatcher's instruction never overrides a role's read-only rule.
  (Reason: 2026-09-28 a stale hand-copied file made a whole test run silently test nothing.)
- **VR-P4 Git cannot know "a human verified it".** Keep a ledger of verified facts separate from commits.

## Modules
`vr-verification` · `vr-release` · `vr-state-protection` (pilot; see CATALOG.md)
