Kit: mc-isolation 0.3.0. Level: {{ISOLATION_LEVEL}}
- TRUNK RULE: chats coordinate through `{{TRUNK}}`; never read another chat's in-progress branch. Adopt = merge the trunk into your own branch. Contribute = the integrator merges your branch. Catch up = `git log {{TRUNK}}`.
- PUBLISHER RULE: only the integrator merges a lane into the trunk. "Merge main" in a lane chat means INTO its own branch.
- OWN-SUBTREE RULE: a worktree contains the whole repo; edit only your lane's subtree.
