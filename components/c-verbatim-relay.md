> Legacy wording: the built-project contract (BUILT-PROJECT-CONTRACT.md) supersedes paths/tool names here; to be rewritten.

---
id: c-verbatim-relay
name: Verbatim relay
version: 0.1.2
kind: rule
used_by: [vr-verification]
---

# Verbatim relay

## What it is
When a human's observation or request is forwarded to someone else (a bug to the owning chat, a change request to a
board, a note to a ledger), the **human's exact words** lead the forwarded item. The forwarder adds context
*after* them and never replaces them. This keeps a chain of hand-offs from drifting away from what the person
actually said.

## The part itself
1. **Quote first.** Start any dispatched request, bug or change with the user's note, in quotation marks,
   unedited (typos included). Your own framing goes underneath, labelled as yours.
2. **No paraphrase.** Do not tidy, summarize, soften or strengthen it. If it is long, quote it all and add a
   one-line gist *below*.
3. **No invention.** A status mark that implies follow-on work but carries no user text (a REVISE-type "worked,
   but I want it changed" or a SPARK-type "worked, plus a new idea" with an empty note) is listed as
   **needs user text**. Do not guess the content; ask, or leave the follow-on unfiled.
4. **Split caveats.** If a "passed" mark's note contains a caveat ("works, but X", "mostly", "except..."),
   produce two items: a **certify** row for what worked and a **change** row for X, quoting the user for each.
   Do not let a caveat ride silently inside a certify-only pass.
5. **Frame honestly.** A change request is framed "change requested", never "fix" (the tested code is not
   broken). A bug is framed as observed behavior, not a diagnosis.
6. A change request being filed is **not** a claim the change is done; the ledger line says so.

### Lite paste (five lines)
```
When forwarding a person's bug, request or note, start with their exact words in quotes; add your framing after.
Never paraphrase. A "worked, but change it" or "worked, plus an idea" mark with no text is listed "needs user text".
If a pass note holds a caveat ("works, but X"), make two items: certify what worked, file X separately.
Frame a requested change as "change requested", not "fix". Filing a request is not a claim it is done.
```

## Parameters (fill these per project)
| Placeholder | Meaning | Example |
|---|---|---|
| follow-on marks | statuses that mean "passed, plus more" | REVISE, SPARK |
| carrier field | where the verbatim text sits in your request format | the Ask / Why field |

## Verify
1. Open one dispatched request: its first content is a quotation that matches the source row's note character for character.
2. Find a pass whose note held a caveat: two items exist (certify and change).

## Reasons (incidents)
- 2026-09-27 - paraphrased relays lost the user's meaning across hand-offs -> directive: the user's note goes in verbatim as the Ask/Why.
- 2026-10-07 - a batch certified a shape the user marked REVISE, quoting the note verbatim and stating the requested 30-second delay was a separate request, NOT done -> rules 4 and 6.

## Changelog
- 0.1.2 - polish round (anchor sample forms, lite paste destination).
- 0.1.1 - acceptance round 1 (lite paste block / release exception, playable and beta kinds, no component references).
- 0.1.0 - initial.
