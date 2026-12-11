---
id: <cat-prefix>-<slug>            # e.g. mc-coordination  (mc / vr / qk / ke)
name: <Human name>
category: <Multi-chat | Versioning | Quality and knowledge | Kit evolution>
version: 0.1.0                     # the module's own semver; bump on any behavioural change
status: pilot | stable | planned
levels: [lite, full]
components_lite: [c-...]           # parts the LITE level installs (only these are installed at lite)
components_full: [c-...]           # ADDITIONAL parts the FULL level installs on top of lite (one level deep; modules never depend on modules)
pairs_with: [<module ids>]         # OPTIONAL upgrades that work well together - suggest, never force
principles: [<principle ids from the category file>]
source_examples:                   # where this was learned (the Example A monorepo paths) - EXAMPLES only
  - <path>
---

# <Name>

## 1. Trigger - the pain
Two or three sentences in the user's terms: what goes wrong without this. No jargon about the solution.

## 2. Decision test
- **You need this if:** <one question>.
- **Skip it if:** <one question>.
- **Start at lite if:** <...>.  **Go full if:** <...>.

## 3. Install
Mechanism ladder: **rule -> script -> agent.** Start at the lightest rung that removes the pain.

### Lite
**Lite needs:** <the templates/components/rules this level uses, in one line - so a reader never has to hunt>.
Numbered, idempotent steps ("skip if it already exists"; commit or stash existing work first where relevant). Each step ends with `verify:` (a command, a file that must exist, or a thing to observe).
1. <step> - verify: <...>

### Full
Everything in lite, then:
1. <step> - verify: <...>

## 4. Artifacts (templates)
Each artifact: path in the *target project*, purpose, who writes it (the **single writer**), minimal template.
Then **Worked example (Example A):** the real file in our monorepo, for reference only.

## 5. Role / charter essentials
For every agent or role the module creates: what it may write (exactly one file/folder), what it must never do,
the failure modes it guards. Link the charter *component* (`c-charter-template`); only module-specific rules go here.

## 6. Verify (how do I know it's installed and working?)
A short checklist the deploying chat runs, plus **two smoke scenarios: one for LITE, one for FULL** (do X, expect Y). Mark any check that needs project history as `N/A at deploy (needs history)` - it is not a failure.


## 7. Incidents and anti-patterns (the reasons)
`YYYY-MM-DD - what happened -> the rule it produced.` These are the evidence; keep them dated and honest.

## 8. Upgrade path and pairings
- lite -> full: what to add and what it costs.
- Pairs with: <modules> because <reason>. Project-specific vs portable notes.

## Changelog
- 0.1.0 - initial.
