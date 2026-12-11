> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-evidence-tags
name: Evidence tags
version: 0.1.2
kind: rule
used_by: [vr-verification, qk-research, qk-libraries]
---

# Evidence tags

## What it is
A three-word vocabulary that stamps every factual claim with how it is known, so a guess never travels as a fact.
It rides with the Quality category (QK-P1, QK-P4) and is installed by any module that records or relays facts.

## The part itself
Tag each claim in a ledger, brief, board note or report with exactly one of:

- **VERIFIED** - seen working in shipped, running code (cite `file:line`), or observed by a human in the real
  environment, or settled by an empirical test you can name. High confidence.
- **DOCUMENTED** - an authoritative document says so, but nobody here has seen it exercised. Medium.
- **CLAIMED** - someone asserted it (forum post, chat message, memory). A *lead*, low confidence.

Rules:
1. **Never launder upward.** A CLAIMED fact stays CLAIMED until something here verifies it; repeating it, citing it
   twice, or writing it in a doc does not promote it. DOCUMENTED becomes VERIFIED only by an observation.
2. **A spike or empirical test settles engine behavior.** When the question is "what does the system actually
   do?", a small instrumented test beats any amount of argument; its recorded result is VERIFIED, tagged with
   the test version.
3. **Correlation is not mechanism.** "A crash happened near feature X" or "a log line is present near the
   fault" is not evidence X caused it. Before escalating (a warning, a revert, a blame), require a mechanism
   link: the suspect's own code on the failure path, tight timing between its last activity and the fault, or a
   reproducible pattern.
4. **Presence by construction is not evidence.** If a log line survives because it is the only thing written
   before the failure, it will be present near almost every failure. Only an *anomalous shape within it*
   (double-fire on one object, a broken pairing, an abnormal record) counts, and you need a baseline
   (a non-failing run) to call anything "abnormal". Without one, say so.
5. **A build existing is not a build tested.** A zip, a version bump or a changelog line is not verification;
   only the ledger or an explicit user statement is.
6. State the **absence** of evidence plainly ("no baseline logged, cannot judge density").

### Lite paste (five lines)
```
Tag every factual claim VERIFIED (seen working in real code/environment, or settled by a named test),
DOCUMENTED (a doc says so, unseen) or CLAIMED (someone said so). Never promote a tag by repeating it.
A near-by crash or a log line present by construction is not evidence: require a mechanism link.
A small experiment settles "what does the system do" better than an argument. A built zip is not a tested build.
State plainly when there is no evidence (no baseline run, no log).
```

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| tag set | the three words, if your team prefers others | VERIFIED / DOCUMENTED / CLAIMED |
| citation form | how VERIFIED points at its source | `path:line`, ledger row id, test version |

## Verify
1. Pick any recent report: every factual claim carries a tag; no CLAIMED item is cited as the basis for action.
2. Find one place a failure was attributed to something: the mechanism link is written next to it.

## Reasons (incidents)
- 2026-08-17 - a doc copy stated a reversed fact and survived until caught -> consumers link to the source and keep its confidence tag.
- 2026-09-16 - crash analysis leaned on ambient-traffic log lines; the user pointed out they appear near nearly every driving crash because they are the one log that survives to the fault -> presence by construction is not evidence; only anomalous shapes count; keep a baseline.
- 2026-09-26 - a warning was escalated to "suspected crash risk" because three crashes occurred with a toggle on; a cracked dump showed only base-engine frames and none of our code -> require a mechanism link; a real crash mechanism does not implicate a feature merely because it was nearby.

## Changelog
- 0.1.2 - polish round (anchor sample forms, lite paste destination).
- 0.1.1 - acceptance round 1 (lite paste block / release exception, playable and beta kinds, no component references).
- 0.1.0 - initial.
