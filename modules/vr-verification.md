> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: vr-verification
name: Verification and rollback
category: Versioning
version: 0.2.2
status: pilot
levels: [lite, full]
components_lite: [c-ledger-format, c-evidence-tags, c-verbatim-relay]
components_full: [c-sole-writer, c-attributed-notes, c-snapshot-guard]
pairs_with: [vr-release, mc-coordination, vr-state-protection]
principles: [VR-P1, VR-P2, VR-P3, VR-P4, QK-P1, QK-P4]
source_examples:                   # all optional - not needed to deploy
  - <root>/example-family-a/RELEASE_DISCIPLINE.md
  - <root>/example-family-a/COORDINATION.md (development cadence section)
  - <root>/example-family-a/STANDARDS.md (C-020)
  - <root>/example-family-a/PROCESS_DIARY.md
  - <root>/example-family-a/spikes/SPIKE_LOG.md
  - <root>/example-family-a/tools/testboard.pl
  - <root>/example-family-a/gig-mods/TESTED.md
  - <root>/.claude/agents/release-warden.md, testtube.md, spike-builder.md
---

# Verification and rollback

## 1. Trigger - the pain
You cannot say which build was last known to work, so when something breaks you cannot go back to it. "Tested" means
different things to different people, an agent's guess gets repeated until it sounds like a fact, and a release turns
out to contain code nobody ever ran.

## 2. Decision test
- **You need this if:** can you name the last version a human actually ran and confirmed good, and check it out right now?
- **Skip it if:** the project is throwaway and nobody relies on it.
- **Start at lite if:** one or two people, a handful of builds, no list of behaviors to check.  **Go full if:** you have
  dozens of observable behaviors across several units, a person doing hands-on testing passes, or questions about the
  environment that only an experiment can answer.

## 3. Install
Mechanism ladder: **rule -> script -> agent.** The rule (a ledger, tags, "who may say verified") removes most of the pain.
Add a parser script when reading the punch-list gets tedious; add agents only when structuring and certifying recurs.

Spine of both levels: **released code is a tested dev build; the release adds no code** (VR-P2). The rollback anchor is
the last dev build a human verified; a release is a relabel of it.

### Lite
**Lite needs:** (the trunk branch name is a parameter: "main", "trunk" or whatever the project uses; every "main/trunk" mention below means yours) a git repository (for tags), a version string per build, and one person who is the "user" (the one who runs builds and says they work). Installs components `c-ledger-format`, `c-evidence-tags`, `c-verbatim-relay` only; record the other full-level components in the state file as `lite-subset` / not installed.
1. Create `TESTED.md` in the repo root with the header from section 4 naming its single writer. **Default ledger writer: the publisher chat (whoever cuts builds) unless the project names another.** - verify: file exists, header names the writer.
2. Write the rule "**the user marks; everyone else structures**" (only the person testing may declare a build or behavior verified; others propose, tabulate, record) with its date and reason, in the project's contributing file: use `CONTRIBUTING.md`, else `README.md`, else `COORDINATION.md`, whichever exists; if none exists, create `CONTRIBUTING.md`. - verify: grep for the rule in that file.
3. After each human-confirmed build, **in this order:** (a) create the annotated tag `tested/<name>-<version>` on the **tested commit** (the dev build); (b) then append the anchor line to `TESTED.md` (a later commit, so the ledger commit differs from the tagged one). **Who tags:** whoever owns git, default the publisher; the ledger writer only *recommends* the tag. - verify: `git tag -l "tested/*"` lists it and the tag's commit is the one that was tested, not the ledger commit.
4. Write the rule **released code == a tested dev build.** The release step is a version rename plus player-facing notes, never new code. A fix after the last tested dev build becomes a new dev build, is tested, and the release is cut from that. - verify: diff the anchor tag against the release **source tree**: only version files, notes and the ledger file differ. (The staged zip may differ, because a release scrub can strip internal comments.) *N/A at deploy (needs history) until the first release.*
5. **Per-build gate:** every build bumps the version AND adds a changelog entry. A build with no entry is an anchor with unknown contents (see 2026-07-21). At phase boundaries, ask whoever owns release readiness before bumping the version. - create `VERSION` and `CHANGELOG` if absent - verify: both exist and the version file matches the top changelog entry.
6. Name **version tiers** only if you have outside testers: `X.Y.Z-dev.N` (internal, untested, never distributed), `X.Y.Z-beta.N` (testing group, less rigorous, may be incomplete, still gets the full release hygiene), `X.Y.Z` (public, complete, anchored). Without testers use dev and release. - verify: a build's tier is readable from its version string.
7. Install `c-evidence-tags` and `c-verbatim-relay` by pasting their "Lite paste" blocks into the same rules section (the contributing/README/COORDINATION file) as step 2. - verify: a report tags its claims; a bug report opens with the reporter's quote.

### Full
Everything in lite, plus components `c-sole-writer`, `c-attributed-notes`, `c-snapshot-guard` (the punch-list is shared and outside git, so it needs attributed notes and a snapshot with a shrink check, VR-P1).
1. **Punch-list** (section 4): one row per observable shape, with a plain-language action to do and watch for, a kind, a status. - verify: someone who did not write the code can perform a row.
2. **Roles:** the user marks rows; a *structurer* builds and refreshes rows; the *ledger writer* writes `TESTED.md`; a *request-board writer* files bugs. Four writers, four files (`c-sole-writer`). - verify: each file's header names exactly one writer.
3. **Certify vs dispatch.** Certify moves a user-passed row into the ledger as a VERIFIED fact; dispatch turns a flagged bug or query into a request to the owner. Both quote the user verbatim. The structurer **reports** the payload and waits, even as a fallback. - verify: a dry run yields both payloads without touching the ledger.
4. **Carry-forward and invalidation:** build-health rows are minted only when covered source changed since the last clean fact; behavioral facts never auto-carry. - verify: touch a covered file; its build-health row returns as TODO.
5. **Certify before refresh,** every cycle. A refresh may reopen rows whose code moved; unlocked passes would be overwritten. - verify: no TESTED row remains uncertified when refresh runs.
6. **Staleness trigger:** when a unit moves past the version a row tests, a signal (integrate step or scheduled check) says the list is stale; refresh bumps versions, adds shapes, flips fixed rows to FIXED-RETEST, invalidates moved certs. - verify: bump a version; the stale check names the old rows.
7. **Durable archive:** certified rows go to a **separate tracked file**, never deleted; an archive inside the live file dies with it. - verify: a certified row is in the archive and gone from the live list.
8. **Minimal punch-list audit** (script or pattern; `c-parser-read` does not supply it, since it is board-specific): every row has 6 cells, a status from the vocabulary, a non-blank notes cell, unique ids, escaped pipes; a `BLOCKED` row names its request id; report counts per status and rows whose version is behind. - verify: audit passes on a clean list and flags a hand-broken row. Validate statuses, glyphs and their ASCII fallbacks the same way `c-parser-read` validates the request board (fixed word per glyph, leading-glyph classification, UTF-8 safe).
9. **Spikes, spike log, run ledger,** and the **cadence** (below). - verify: a built spike has a log entry, a `PENDING` ledger row and a punch-list row.

**No agent runtime?** Steps that name an agent (structurer, ledger writer, spike builder) are *N/A at deploy (no agent runtime)*; the role then follows a written role description (section 5) and a human or script performs it.

#### Dev cadence (so roles calibrate to the phase)
1. **Sprint** - heavy building; untested builds piling up is correct. Track drift quietly; do not nag.
2. **Shape-Test** - broad, not exhaustive: does it work, is it heading the right way? Wrong direction -> Sprint; crashes -> Debugging.
3. **Debugging** - fix what was observed, back to Shape-Test. Skipped if nothing was observed.
4. **Parity** - standardize and spread good practice across siblings. Issues -> Debugging.
5. **Pre-release** - last catch, weighted to polish; anything unverified is named now. Issues -> Debugging.
6. **Docs** - next cycle's requests and parity candidates.
7. **Release** - the cut: hygiene gate, notes current, anchor recorded and tagged.

Phases **loop backward** (3 -> 2, 4 -> 3, 5 -> 3), so "we tested" does not mean the cycle advanced. Warn at **phase boundaries**, not every build; a "verify before stacking another build" prompt fired each build teaches everyone to ignore it. Scope each cycle (which units ride this release); a defect in a unit deferred to the next sprint does not block this one. **While the user tests, agents only log observations;** fixes are proposed after the user declares the pass done, then batched.

## 4. Artifacts (templates)
**Worked-example paths below are optional - not needed to deploy.**

### `TESTED.md` (lite and full) - the known-good ledger
Path: repo root (or one per unit). Single writer: the ledger writer. Format: `c-ledger-format`.
```
# TESTED - what a human verified (single writer: <ledger writer>)
Anchors newest first. Facts dated, append-mostly. A user mark IS the confirmation.
## Anchors
- ANCHOR <name> <dev-ver> - verified <date> by <who> - published as <release-ver>, identical code (or "dev anchor, not yet released" before the cut). Tag: tested/<name>-<dev-ver>
## Facts
(certify blocks, see c-ledger-format)
```
**Worked example (Example A):** `gig-mods/TESTED.md` (about 2900 lines; each mod repo keeps its own). It has no single-writer header at the top; the header above is an improvement.

**Confirmation exception:** a *release* version anchors automatically without a separate user statement, because the cut is itself gated on the user's test. Never so for a dev build (only the ledger or an explicit user statement makes a dev build tested).

**Other known-good kinds:**
- **Playable tier (softer than an anchor):** a "compiled + smoke-tested, playable, not anchor-tested" bank, taken before risky work. Ref = a `playable/<date>-<label>` tag on the source commit plus a `banked/<date>-<label>/` folder of the zips (the installable ref); it is a **matched set** (roll the whole stack together). It earns **no `tested/*` tag**, never moves or replaces an anchor, and does not clear granular facts. For a unit with no anchor it is its first rollback reference, still softer than an anchor. **Worked example:** the 2026-08-23 bank in `gig-mods/TESTED.md` (tag `playable/2026-08-23-pre-bigwork`).
- **Beta state:** a build given to the testing group records "distributed as `X.Y.Z-beta.N`", with the verified dev twin it was cut from as its anchor of record. A beta does **not** walk the public anchor; that moves only on a clean `X.Y.Z` cut.
- **The anchor walks forward:** each new human-confirmed build replaces the previous as the rollback of record; older anchors stay in the ledger as history.
- **Legacy note:** the invariant applies going forward. In the Example A repo 27 of 50 real `tested/*` tags are release-label names from before the rule.

**Folders (not git-tracked):** `testpass/` = mirror of the latest build of each unit; `beta/` = current tester zip per unit; `release/` = one current public zip per unit plus a loose changelog file; `banked/` = playable-tier zips.

### Punch-list (full) - the live test list
Path: outside git if several chats edit it (no history; the ledger is the durable copy, so install the snapshot guard). Marker: **the user** flips Status and appends notes; the **structurer** owns rows, ids, archiving. Columns `| ID | Unit | Shape | Version | Status | Notes |`; ids minted once, never reused; notes are append-only attributed blocks (`c-attributed-notes`); escape `|` as `\|`; blank notes = `-`.

| Status (glyph, codepoint, ASCII fallback) | Meaning | Flows to |
|---|---|---|
| TODO (U+2B1C, `[ ]`) | untested, awaiting the user | - |
| TESTED (U+2705, `[x]`) | works | certify -> ledger -> archive |
| BUG (U+274C, `[!]`) | defect | dispatch -> request board |
| FIXED-RETEST (U+1F6E0, `[R]`) | owner fixed it; user re-verifies | back to the user |
| BLOCKED (U+23F8, `[B]`; add `(R-NNN)` once dispatched) | cannot test yet, say why | - |
| NEEDS-DEP (U+1F50C, `[D]`) | needs a third-party thing installed first | user installs it |
| QUERY (U+2753, `[?]`) | bug or by design, user unsure | reported, not certified |
| REVISE (U+1F504, `[~]`) | worked AND certifies; user wants it changed | certify + change request (verbatim) |
| SPARK (U+2728, `[+]`) | worked AND certifies; test sparked a new idea | certify + idea request (verbatim) |
| DEFERRED (U+1F4A4, `[z]`) | user chose not to test (not release-blocking, cannot be reliably tested, or no consumer yet) | nothing; never blocks a release; only the user reopens it |

Kinds (optional): fix, feature, flavor, flow, fault (deliberate stress test), fit (third-party interaction). Reserve `compile` and `load` build-health shapes per unit. A serious failure is BUG, never REVISE. A pass with a caveat in its note is split into certify + change.
**The bug loop:** user marks BUG -> structurer reports a dispatch payload (cross-linking the row id) -> request board writer files `R-NNN` -> the row flips to BLOCKED `(R-NNN)` -> when the request lands DONE the row flips to FIXED-RETEST -> the user re-tests -> TESTED or BUG again.
**Worked example (Example A):** `../coordination/TESTBOARD.md` + `TESTBOARD_ARCHIVE.md`, parsed by `tools/testboard.pl`.

### Rollback anchor and the four-state read (full)
Per unit: **(a) significance since the anchor:** BIG (new/replaced subsystem, lifecycle swap, API or contract change, data-model change, hot-path crash fix, many-call-site refactor) or small (isolated fix, tuning, docs), judged from changelog **content**, never the size of the version bump; **(b) latest build:** tested or untested, from the ledger only.

| | tested | untested |
|---|---|---|
| **small** | clean | low-stakes gap, note it |
| **BIG** | good; the bump should reflect the significance | **dangerous - lead the report with it** |

BIG + untested is normal mid-Sprint and alarming at Shape-Test and Pre-release. A release build is stable by definition (never report it untested; it loses that only if the user rolls it back). Rollback = check out the anchor's `tested/` tag. Do not manufacture an isolated test of a provider whose only consumers are not release-ready; testing the consumers verifies it. **Worked example:** `release-warden`'s read, one colored state per mod.

### Spikes (full) - disposable experiments for empirical questions
**First consult the bug/knowledge library and prior-art research; a hit often settles the question and removes the need to spike.** **When NOT to spike:** the answer is already documented or banked; the question is about taste, not engine behavior; the test cannot run unattended or reproduce reliably; a 5-minute read of shipped code answers it. Build one when work is blocked on "we do not know whether the system does X" (`c-evidence-tags` rule 2).
1. **Auto-logged, crash-surviving:** verdicts come from a durable log flushed at each risky step, so the last line names the failing call.
2. **One launch gives full data;** prefer an automated sequence; chain variants; aim under a minute.
3. **Never split one sequence across hotkeys;** separate keys only to isolate a crash or let the tester set up state.
4. **Number hotkeys in press order** (`[1]`, `[2]`) in labels, logs and header; a manual step between presses takes its own number each side; add a short mnemonic naming the operation.
5. **Every hotkey press shows on-screen confirmation text** the instant it fires, so a swallowed press is visible.
6. **Distinguishable failure per checkpoint, with the real error text;** never a canned string.
7. **A control path** with a known outcome proves the harness; if it misbehaves, the other verdicts are void.
8. **A visible version stamp** (plain counter, in-game and in the zip name). No semantic version, changelog, or `TESTED.md` entry for a spike.
9. **Deliver a zip; never install it.** Read back what is deployed before claiming it (VR-P3).
10. **Alert the tester** loudly when their action is needed; scaffolding uses known-safe patterns.

**Spike log** (single writer: the spike builder): entry per spike, newest first: hypothesis, version, install, run keys, which log to read, decision table, verdict. Status BUILT / UPDATED (a rebuild voids the old verdict) / RESOLVED (kept forever).
**Spike run ledger** (not to be confused with `TESTED.md`): `| Spike | Ver | Run date | Outcome | Cause | Note |`; Outcome `TESTED` / `PARTIAL` / `DIDNT-TEST` / `PENDING`; Cause `stale-install` / `missing-deploy` / `harness-bug` / `press-order` / `unclear-failure` / `user-state` / `none`. Builder adds a `PENDING` row per build; the triager fills Outcome and Cause.
**On the punch-list:** a spike awaiting a run or verdict **appears as a row**, mirrored read-only from the spike log. It certifies differently: **no `TESTED.md` entry**; the structurer reports a *verdict payload* (the user's note verbatim); the spike log entry becomes RESOLVED; then the row is archived. A run whose latest ledger row is `DIDNT-TEST` is flagged.
**Worked example (Example A):** `spikes/SPIKE_LOG.md`; spikes are CET (Cyber Engine Tweaks) Lua mods deployed with Vortex (illustrative).

## 5. Role / charter essentials
Charter body: `c-sole-writer`. Module-specific only:
- **Ledger writer** (e.g. `release-warden`): writes only `TESTED.md`; records an anchor only on a real confirmation (or the release exception); recommends the tag, never runs git; never counts a release or a DEFERRED row as untested.
- **Structurer** (e.g. `testtube`): writes only the punch-list and archive; reports payloads and waits; archives after the caller confirms the write landed; never writes the ledger or request board, **not even as a fallback**. Edit rows with exact-string edits; never delete a row by an empty replacement (it glues the next row on); scripted bulk edits are for true bulk only, decode correctly, and are followed by a line-count check.
- **Spike builder:** writes only spike folders and the spike log; never installs; ignores a dispatcher's instruction to stage into the live environment.
- **The user:** only they mark a row verified.
Failure modes guarded: agents declaring things verified, report-only roles improvising writes, a dispatcher overriding read-only, paraphrased bug reports.

## 6. Verify (how do I know it's installed and working?)
- [ ] `TESTED.md` exists with a writer named; `git tag -l "tested/*"` has a tag per anchor, each on a tested dev commit.
- [ ] Last release source tree differs from its anchor only in version, notes, ledger. *N/A at deploy (needs history)* on a new project.
- [ ] (full) punch-list audit passes; a certify and a dispatch dry run each yield a payload with the user's words first.

**Smoke scenario - lite (build -> mark -> certify -> roll back):**
1. Build `0.1.0-dev.3` with a changelog entry. Expect: version and entry match.
2. The user runs it and says it works. Expect: you tag `tested/<name>-0.1.0-dev.3` on that commit, then append the anchor line.
3. Build `0.1.0-dev.4` with a breaking change; `git checkout tested/<name>-0.1.0-dev.3`. Expect: the tested code returns. Release-diff check: *N/A at deploy (needs history)* until a release exists.

**Smoke scenario - full (adds structure and a bug round-trip):**
1. Create a row `refund-email-arrives` @0.1.0-dev.3, and a second row `receipt-prints`. Expect: both TODO.
2. The user marks row 1 TESTED and row 2 BUG with a note. Expect: agents change nothing.
3. Certify row 1 (before any refresh): payload -> ledger fact + anchor + tag -> row archived. Dispatch row 2: payload quotes the note first -> request `R-001` filed -> row 2 becomes BLOCKED `(R-001)`.
4. Owner lands the fix as dev.4; request DONE. Expect: refresh flips row 2 to FIXED-RETEST @dev.4; the user marks it TESTED; certified and archived.
5. Roll back to the dev.3 tag. Expect: tested code runs. Stale check and carry-forward-after-change: *N/A at deploy (needs history)* until a second tested build exists.

## 7. Incidents and anti-patterns (the reasons)
- 2026-07-21 - a chat built by hand instead of using the gate agents and shipped **eleven undocumented builds** (changelog nine versions behind), so the intended rollback anchor had unrecorded contents -> every build bumps the version AND adds a changelog entry; an anchor records its contents.
- 2026-08-30 - the structurer, finding no way to dispatch the ledger writer, **wrote the ledgers itself as a "fallback"** (47 certify and 13 dispatch rows, five repos); correct only by luck -> report and wait; a charter must not claim a hand-off tool the role lacks.
- 2026-09-16 - a scripted bulk edit hit a bad Unicode escape mid-write and **truncated the test punch-list** (549 -> 114 lines): about 95 live rows were recovered from a browser tab's in-memory copy, but the roughly 140-row in-file archive was **permanently lost** -> a separate tracked archive file, a snapshot with a shrink check, atomic correctly decoded writes for scripts; also certify before refresh.
- 2026-09-28 - a dispatcher copied a spike into the live install by hand and told the builder to stage it; the **stale hand-copied spike (v6, bridge missing) silently tested nothing** while "staged" was reported -> never write the live environment; read back before claiming; a visible version stamp is the backstop.
- 2026-10-03 - the **spike run ledger** was added; its backfill showed `harness-bug` (x4) and `stale-install` (x3) dominating -> record outcome and cause per build, then fix the harness.
- 2026-10-04 - rows deliberately not tested must never hold a release -> `DEFERRED`: not live, never stale, not counted as untested, reopened only by the user.
- 2026-10-07 - a row deleted with an **empty replacement string glued 12 rows together** with `||`; re-split by hand -> exact-string edits, never delete a row by empty replacement.
- 2026-09-10 - a revert-based release cut made a later merge silently delete wanted work -> release adds no code; cut from the tested build.
- 2026-09-17 - an isolated test of a shared interface before its consumers were release-ready was rejected as busywork -> verify the provider through its consumers.
- Anti-patterns: treating a built zip as tested; extending "compiles" to "works"; nagging every build in a sprint; flagging a release untested; REVISE used to soften a real bug.

## 8. Upgrade path and pairings
- lite -> full: add the punch-list, structurer, certify/dispatch split, spikes, cadence and four-state read, plus the three full components. Cost: one more shared file, a snapshot job, and roles that must not write outside their file. Script the audit first; add the agent when structuring recurs.
- Pairs with `vr-release` (cut checklist reads this ledger), `mc-coordination` (the request board bugs dispatch to), `vr-state-protection` (snapshots, safe-write, tripwire for the ledger and punch-list).
- Portable: ledger, tags, tiers, evidence rules, verbatim relay. Example A-only examples: CET/Vortex spikes, the game-install rule.

## Changelog
- 0.2.2 - pairing note: punch-list and ledger are outside git, see `vr-state-protection`.
- 0.2.1 - polish: lite paste destination, VERSION/CHANGELOG creation, pre-release anchor form, trunk-name parameter, no-agent-runtime note, audit validation note.
- 0.2.0 - split lite/full components; two smoke scenarios; playable tier, beta state, folders; full status vocabulary with glyphs and the bug loop; spike punch-list rows; per-build gate; incident corrections.
- 0.1.0 - initial.
