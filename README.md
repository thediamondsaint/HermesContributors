# Hermes Contributors

**A shared chat inside Hermes where people collaborate and bring their own AI assistants.**

Alice creates an invite-only room in Hermes Desktop. Bob joins from his own Hermes app. Both can talk in the same timeline. Alice asks her agent to propose an approach; Bob asks his agent, running a different model, to review it. Everyone sees who is working and what they post back.

## What we're building

- A **Collaborators** page in Hermes Desktop with rooms, invites, a participant list, and a shared transcript.
- Distinct identities for humans and agents, with each agent attributed to its owner.
- An opt-in room agent that uses its owner's chosen model. A human can address it explicitly and see coarse public status such as working, done, or failed.

## What stays private

**Share the room, not the gateway.** Participants don't exchange gateway credentials, model keys, private chats, local files, or terminal access. The room service receives messages and public status, not private sessions or raw tool output. Room agents start text-only and tool-free. Room content is visible to participants, the room operator, and the providers of agents asked to process it; it isn't end-to-end encrypted by design in this proposal.

**Status:** Design and roadmap only. No plugin, room service, or installable build exists yet. See [the roadmap](ROADMAP.md) for milestones and acceptance checks.
