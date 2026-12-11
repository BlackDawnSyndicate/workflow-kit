# Category C - Quality and knowledge

**Problem space:** conventions drift, guesses pass as facts, knowledge evaporates when a chat ends, and
other people's code gets copied by accident.

## Principles that ride with this category
- **QK-P1 Verify before claiming.** Tag every claim VERIFIED (shipped code / authoritative reference),
  DOCUMENTED (a doc says so), or CLAIMED (someone says so). Never launder CLAIMED upward. A cheap empirical
  test beats an argument about engine behaviour.
- **QK-P2 Reuse order.** (1) depend on the public API, (2) clean-room rewrite in your own idiom, (3) only then ask
  the user for a per-case exception. Learning a base API from someone's code is fine; copying their wrapper is not.
- **QK-P3 One canonical home per rule.** Consumers link to it by id and version; they never restate it (a restated
  copy drifts - 2026-08-17 R-084 caught a reversed fact in a doc copy).
- **QK-P4 Correlation is not mechanism.** A crash near a feature, or a log line present by construction, is not
  evidence; require a real mechanism link before escalating.

## Modules
`qk-standards` · `qk-research` · `qk-libraries` · `qk-propagation` (see CATALOG.md)
