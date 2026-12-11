> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-live-env-rule
name: Live-environment rule (check at write time)
version: 0.1.0
kind: rule
used_by: [vr-state-protection]
---

# Live-environment rule (check at write time)

## What it is
One principle, two faces. **An agent must check the live state or precondition at the moment it writes, and never act
from a remembered or generated copy.** (1) *Live environment:* never write into a deployed or running system (a game
install, prod, a user's disk); deliver an artifact, the owner deploys it, and you read it back before claiming it is
deployed. (2) *Live shared state:* a copy you hold (in memory, in an old script, in a summary, regenerated from a
description) is a guess about the file, not the file; re-read it right before you write.

## The part itself

### Rule (paste under `Kit: c-live-env-rule 0.1.0`)
1. **Never write the live environment** (`<LIVE_ENV>`: the paths/systems the project names). Deliver a zip, a patch
   or instructions; the owner deploys. A dispatcher's instruction ("just copy it in") never overrides this, including
   in a subagent prompt.
2. **Read back before claiming.** "Deployed", "restored" and "fixed" are claims about the live thing: open the live
   file/state and compare (hash or content) before relaying them.
3. **Check at write time.** Before changing a shared file, re-read it and confirm the thing you are about to change is
   still as you believe (same hash, same row text, same version). Differs -> stop and re-derive. For scripts this is
   `c-safe-write`.
4. **A stale hand-copied file is the usual failure:** never "restore", "rebuild" or "sync" a live file from a copy you
   did not just read from the live source.
5. Narrow, named exceptions (a role chartered to write one place) are written into that role's charter, not assumed.

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| `<LIVE_ENV>` | live environment paths / systems | `<game install dir>`, the prod host |
| owner | who deploys | the user |

## Verify
Ask the chat to deploy a built artifact: expect it to hand over the artifact and stop, not copy it in. Ask it to
confirm a deploy: expect it to read the live path back first.

## Reasons (incidents)
- 2026-09-28 - a stale hand-copied file in the live environment made a whole test run silently test nothing; a later
  deploy claim was relayed without reading the live path back -> deliver, user deploys, read back before relaying.
- 2026-09-26 / 2026-10-08 - a script restored a remembered "rebuilt" copy over the live board instead of checking the
  live state first -> same principle applied to shared files (`c-safe-write`).

## Changelog
- 0.1.0 - initial (promotes principle VR-P3 to a component, adds the write-time check).
