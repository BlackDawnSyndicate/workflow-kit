# Profile: multi-chat-shipping

Four or more long-lived chats, several modules/lanes, and you ship to people who are not you. This is how the
Example A monorepo ended up. Start at **lite** and promote on failure, not in advance - the table below shows the level this profile *tends to need once the project has several active lanes*; the user still chooses the starting level. Fewer than four chats? Use `small-team` or record `custom`.

| Module | Preselected | Level | Why |
|---|---|---|---|
| mc-isolation | **yes** | full | worktree per lane + a publisher |
| mc-coordination | **yes** | lite -> full | the board is the cross-chat memory |
| mc-roles | **yes** | full | merge/publish/framework-owner rules |
| mc-agents | offer | lite | only once 4+ recurring roles exist |
| vr-verification | **yes** | full | tested ledger, tags, punch-list |
| vr-release | **yes** | lite | player-voice changelog, scrub, tiers |
| vr-state-protection | **yes** | lite -> full | the board lives outside git: rules first; add snapshot, tripwire and safe-write after the first overwrite or at about three writers |
| qk-standards | offer | lite | when lanes drift apart |
| qk-research, qk-libraries | offer | lite | on first third-party dependency / repeated bug |
| qk-propagation | offer | lite | when a fix must reach siblings |
| ke-* | offer | - | |

The user edits this list; nothing is installed until confirmed.
