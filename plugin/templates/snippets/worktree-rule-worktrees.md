Worktrees: only the `devops` lane creates them (`git -C {{ROOT}}\repo worktree add {{ROOT}}\wt-<lane> <lane>`), on a request {{REQ_FILED}}; a builder never creates its own.
