> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

# Components index

A component is a reusable part written once. Modules list the components they use; ticking a module installs
them (once, even if several modules use the same one). Components never depend on other components.

| Id | Kind | What | Used by | Status |
|---|---|---|---|---|
| `c-diary-entry` | format | process diary entry template ("what changed / why / blast radius / don't re-do") | mc-isolation, vr-release, mc-agents, qk-standards, ke-intake | pilot |
| `c-charter-template` | charter | skeleton for any agent/role charter (one writable file, never-do list, failure modes) | mc-coordination, mc-roles, mc-agents | pilot |
| `c-sole-writer` | rule + charter | the single-writer rule and the owner/agent charter body | mc-coordination, vr-verification, qk-libraries | pilot |
| `c-parser-read` | script-pattern | cheap parser for reads (audit / list / mine) so agents are only for writes | mc-coordination | pilot |
| `c-attributed-notes` | format | append-only `**[Author - date]** text` blocks, separated by a configurable delimiter (default ` ↳ `, ASCII fallback ` // `), never rewritten | mc-coordination, qk-standards | pilot |
| `c-snapshot-guard` | script-pattern | scheduled snapshot + retention + pre-write shrink check + tripwire (known-bad hash, id regression, hash chain) | mc-coordination (full), vr-state-protection | pilot |
| `c-ledger-format` | format | dated known-good ledger: build-health facts + verified shapes + anchors | vr-verification, vr-release, qk-propagation, ke-versioning | pilot |
| `c-evidence-tags` | rule | VERIFIED / DOCUMENTED / CLAIMED tagging | vr-verification, qk-research, qk-libraries | pilot |
| `c-verbatim-relay` | rule | relay a user's words verbatim into a dispatched request; never paraphrase | vr-verification | pilot |
| `c-integrate-sweep` | script-pattern | the lane integration sweep: WIP checkpoint with size guard, adopt trunk, contribute, resync worktrees; clean merges only | mc-isolation (full) | pilot |
| `c-live-env-rule` | rule | never write the live environment; check live state at write time, never act from a remembered copy; deliver, read back | vr-state-protection | pilot |
| `c-safe-write` | rule + script-pattern | compare-and-swap writes (expect-sha), write log, edit specs as data | vr-state-protection, mc-coordination (full) | pilot |
| `c-scratch-hygiene` | rule + script-pattern | no stdlib-named or leftover live-writing scripts; `python -P`; run_once; scratch audit | vr-state-protection | pilot |
| `c-standards-registry` | rule + format | standards process (detect, ratify, apply, enforce), `C-NNN` entry format, one-home rule, drift backlog | qk-standards | pilot |
| `c-library-charter` | charter | capture and consult charter for a bug or shape library: layout, required fields, rules | qk-libraries, qk-standards | pilot |
