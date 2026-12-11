# <PROJECT> - standards: process and convention registry

**Owner:** the <STEWARD ROLE> (a chat or an agent). Nobody else edits this file. A chat that wants a convention
changed or added files a request to <STEWARD ROLE>. The steward edits only this file: no code, no git, no other docs.

Sections: **§A the process** · **§B the convention registry** (ratified - the actual rules) · **§C the drift backlog**
(spotted, not yet ratified) · change log. Other docs point here for conventions and do not restate them (C-001).

---

## §A - The process

```
DETECT --> INTAKE --> RATIFY --> APPLY --> PROPAGATE --> ENFORCE
(anyone)   (steward)  (steward)  (owners)  (steward)     (sweeps + commit review)
```
- **DETECT - anyone.** One contract done N different ways across parts of the project, or a principle being broken: file
  a request to <STEWARD ROLE> naming the files.
- **INTAKE - steward.** The flag becomes a `D-NNN` row in §C.
- **RATIFY - steward.** Pick ONE shape (default: the majority shape already in use, unless another is clearly better).
  Write it as `C-NNN` in §B. A convention that changes how chats work day to day, or that the user may dispute, goes
  to the user before ratifying. Ratify small and often.
- **APPLY - the owners, never the steward.** A ratified convention that needs a code change becomes a request to that
  part's owner.
- **PROPAGATE - steward finds, owners edit.** List the docs and agent charters that must point at the new rule and file
  requests to their owners. Pointers, not copies (C-001).
- **ENFORCE - two layers.** The steward runs read-only conformance sweeps and files findings to owners. Commit review
  checks changes against §B before they land. A lint that fails on a violation is a stretch goal, not required.

**Scope boundary.** IS a standards question: the shared shape of something two or more parts implement; a cross-cutting
principle (performance, release hygiene, persistence, coupling); where a rule lives. ISN'T: one part's private internals,
domain knowledge (the library), bugs (the bug library), or release mechanics (the release runbook).

---

## §B - Convention registry (RATIFIED)

Format: `C-NNN - <rule> [RATIFIED yyyy-mm-dd]` · **Contract** · **Rule** · **Why** · **Apply** · **Status**.

### C-001 - One canonical home per rule; other docs LINK, never restate [RATIFIED <DATE>]
- **Contract:** every shared rule has exactly one home. Conventions go here; project-wide rules go in the root
  `CLAUDE.md` (or equivalent); bug knowledge goes to the bug library; a part's public API goes next to its code.
- **Rule:** a doc that is not the home MUST link to it, MAY summarize it in one line, and MUST NEVER contradict it. If it
  does, the home wins and the copy is fixed.
- **Why:** copies drift silently until they contradict.
- **Apply:** incremental - fix a restatement when its section is next touched. Do not mass-rewrite.
- **Status:** RATIFIED.

### C-002 - Versions are tiered: `-dev.N` untested, `-beta.N` outside testers, plain = tested release [RATIFIED <DATE>]
- **Rule:** the suffix says what a build is. The tier order is by convention (dev -> beta -> release), not by string
  comparison: strict SemVer sorts `beta` before `dev`. Never order tiers by comparing version strings; gates match the
  literal suffix.
- **Why:** tier order is not recoverable from a string comparison (SemVer sorts `beta` before `dev`), so gates must match the suffix literally. Example B ratified the tiers with its 2026-10-22 version freeze.
- **Status:** RATIFIED. *(Example from the Example B family. Replace with your own versioning rule.)*

### C-003 - A public API lives in one doc, updated in the same change [RATIFIED <DATE>]
- **Contract:** a part with at least one external consumer, or one meant to have one.
- **Rule:** one API reference per provider: discovery, version, every call with its semantics and its failure value, plus an
  "Unreleased changes" list. Every change to the public surface updates it in the SAME change. At release, fold the
  unreleased list into the reference. Size is proportional to the surface.
- **Status:** RATIFIED. *(Example from the Example B family.)*

### C-004 - Persistent side files have a bounded size and a stated lifecycle [RATIFIED <DATE>]
- **Rule:** every file a part writes outside the save or the repo states how large it may grow, what prunes it, and when
  it is deleted.
- **Status:** RATIFIED. *(Example from the Example B family.)*

### C-005 - Adversarial vetting at a genuine crossroad, not on routine calls [RATIFIED <DATE>]
- **Contract:** a one-way door only: a shared substrate every part will build on, a shared data format, an ownership split,
  an irreversible design choice.
- **Steps:** (1) list the options; (2) steelman each; (3) a red-team pass told to break the leading option; (4) ground the
  load-bearing claims in evidence; (5) test before standardizing on anything nobody has proven; (6) a scored options matrix
  so the user decides with the analysis in hand.
- **Fast path:** ordinary calls get a single reasoned ruling. The full pass on routine decisions is theatre.
- **Status:** RATIFIED. *(Example from the Example B family.)*

### C-006 - Removing or changing a released id: stop at the first yes [RATIFIED <DATE>]
- **Contract:** any id a player can hold or another part can call. "Released" means obtainable in a shipped build.
- **Rule:** walk the questions in order. (1) Unobtainable in every shipped build? Remove it. (2) Does something replace it or
  is it moving? Redirect it. (3) Is the design still wanted? Fix it in place. (4) Can the old code safely keep running? Hide
  it: keep the id, stop new grants, keep it for existing owners. (5) None of the above: retire it, never reuse the id, and
  refund on load.
- **Why:** a removed id that a save still holds breaks that save; the five paths keep the choice explicit.
- **Status:** RATIFIED. *(Example from the Example B family, 2026-11-05, at the user's direction.)*

---

## §C - Drift backlog (spotted; not yet ratified)

### D-001 - First conformance sweep of the imported conventions [<STEWARD>, <DATE>, OPEN]
- Sweep the parts against §B and file each finding as a request to its owner.

---

## Import map
What came in from elsewhere, and what did not. Keep origin tags on imported rules (`(CP C-NNN)`) so provenance survives.

## Change log
- <DATE> - registry created from the workflow-kit template.
