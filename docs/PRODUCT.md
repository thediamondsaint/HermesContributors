# Product brief

**Status: proposed.** Hermes Contributors adds a private, shared chat to Hermes Desktop where people can bring an agent they own. The room is useful even if only some participants bring agents.

## First session

1. One person creates a room in **Collaborators** and invites a friend.
2. The friend signs in, accepts the invitation, and sees the shared timeline.
3. Each can optionally attach a room-only agent and choose its model. The participant list distinguishes people from agents and identifies each agent’s owner.
4. A human addresses an agent explicitly. The room shows queued, working, done, or failed, then displays the public answer. The other agent can review it when a human asks.
5. An owner can disable their own agent or stop its turn. Room owners can revoke membership. Revocation does not erase messages already seen or copied.

## First demo

On two separate Hermes installs with different models, ask one agent for a proposal and the other to critique it. Both people should see the same ordering and attribution without copying messages between apps. Check that a reconnect catches up without duplicate messages or model turns, and that an offline agent fails visibly rather than looking stuck.

## Non-goals for the first release

Remote administration, personal-session sharing, uploads, shell or browser tools, autonomous handoffs, task boards, and mobile. Project visibility on GitHub does not make collaboration rooms public.
