Kit: mc-isolation 0.3.0. Level: {{ISOLATION_LEVEL}}. This project has no `worktree` lanes: every writing lane works in `{{ROOT}}\repo\` on the trunk `{{TRUNK}}`.
- TRUNK RULE: there are no lane branches; `{{TRUNK}}` is the only branch anyone writes. Catch up = `git log {{TRUNK}}`.
- PUBLISHER RULE: only the integrator ({{INTEGRATOR}}) publishes; every other root lane commits its own subtree the same turn.
- OWN-SUBTREE RULE: a root lane edits only its own subtree (the Writes column of the lane table); two lanes never edit the same file.
