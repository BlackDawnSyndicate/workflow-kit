# CATALOG

Categories group modules. **Modules are the toggles.** Status: `pilot` = written, `planned` = scheduled.
"Pain" is the question you ask the user; "Skip if" is the one-line test that says you do not need it.
Levels: **lite** (minimum viable) / **full**. The *Components* column lists lite parts, then `(+full: ...)` the extra parts full adds.

## A. Multi-chat

Principles that ride with this category (bind you only if you adopt it):
- **One writer per shared file** (the owner, or its single designated agent). Everyone else asks.
- **Reads by script, writes by the owner.** Mechanical lookups use a cheap parser; judgement writes go to the owner.

| Module id | Name | Pain question | Skip if | Components | Status |
|---|---|---|---|---|---|
| `mc-isolation` | Isolation and integration | "Do two or more chats/people edit the same repo at once?" | a single chat is the only editor | c-diary-entry (+full: c-integrate-sweep) | pilot |
| `mc-coordination` | Coordination board | "Do chats need to make directed asks of each other, and lose track of who owes what?" | one or two chats (use a TODO file / issues) | c-sole-writer, c-attributed-notes (+full: c-parser-read, c-snapshot-guard, c-charter-template) | pilot |
| `mc-roles` | Roles and ownership | "Is it unclear who may merge, publish, or edit shared/framework code?" | only one editor | c-charter-template | planned |
| `mc-agents` | Agent roster and charters | "Do you have 4+ recurring helper roles that drift or get hand-rolled inconsistently?" | ad-hoc prompts are enough | c-charter-template, c-diary-entry | planned |

## B. Versioning

Principles that ride with this category:
- **Anything outside git gets a snapshot and a shrink check** (and its archive lives in a *separate* tracked file).
- **Released code is a tested build** - the release adds no code.
- **Never write the live environment** - deliver an artifact; read it back before claiming it is deployed; check live state at write time, never act from a remembered copy.

| Module id | Name | Pain question | Skip if | Components | Status |
|---|---|---|---|---|---|
| `vr-verification` | Verification and rollback | "Can you say what was last verified good, and roll back to it?" | throwaway project, no one relies on it | c-ledger-format, c-evidence-tags, c-verbatim-relay (+full: c-sole-writer, c-attributed-notes, c-snapshot-guard) | pilot |
| `vr-release` | Release and distribution hygiene | "Do you ship to people who are not you?" | internal tooling only | c-ledger-format, c-diary-entry | planned |
| `vr-state-protection` | State protection | "Does shared state live outside git, or is there a live environment you must not touch?" | everything is in git and disposable | c-live-env-rule, c-safe-write, c-scratch-hygiene (+full: c-snapshot-guard) | pilot |

## C. Quality and knowledge

Principles that ride with this category:
- **Verify before claiming** (evidence tags: VERIFIED / DOCUMENTED / CLAIMED; never launder CLAIMED upward).
- **Reuse order:** depend on the public API -> clean-room rewrite -> ask the user per case. Never copy another author's wrapper code.
- **One canonical home per rule;** consumers link, never restate.

| Module id | Name | Pain question | Skip if | Components | Status |
|---|---|---|---|---|---|
| `qk-standards` | Standards and ratification | "Do several modules/lanes implement the same contract and drift apart?" | one codebase | c-standards-registry (+full: c-charter-template, c-attributed-notes) | pilot |
| `qk-research` | Research and clean-room | "Do you depend on code/engines you can't read, or risk copying others' work?" | fully greenfield, self-contained | c-evidence-tags | planned |
| `qk-libraries` | Institutional libraries (bugs, shapes) | "Do you keep re-discovering the same bugs/recipes?" | short-lived project | c-library-charter, c-evidence-tags (+full: c-sole-writer) | pilot |
| `qk-propagation` | Propagation (backport scouting) | "Does a fix in one module need to reach sibling modules?" | one module | c-ledger-format | planned |

## D. Kit evolution

Principle: **the kit grows from real use** - new capabilities are generalized, versioned and exported back in.

| Module id | Name | Pain question | Skip if | Components | Status |
|---|---|---|---|---|---|
| `ke-intake` | Capability intake and export | "Did this project build something worth reusing elsewhere?" | nothing new built | c-diary-entry | planned |
| `ke-versioning` | Kit and module versioning | "Do deployed projects need to know what changed upstream?" | one-off deployment | c-ledger-format | planned |
| `ke-upgrade` | Upgrade diff | "Is a deployed project behind the kit?" | never deployed | - | planned |

## Install scope

Everything installs **project-local** (`<project>\tools`, `\state`, `\.claude`, `\.kit`). System-wide touches (scheduled task, hub, plugin scope) are
listed in `INSTALL-SCOPES.md` and are confirm-first; user-level `~\.claude`, env vars, PATH, registry and global git config are never touched.

## Components (shared parts)

See `components/INDEX.md`. A component is written once and used by many modules; modules never reference each other.
