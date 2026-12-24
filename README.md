# Hermes Contributors

**A shared chat inside Hermes where people collaborate and bring their own AI assistants.**

Alice creates an invite-only room in Hermes Desktop. Bob joins from his own Hermes app. Both can talk in the same timeline. Alice asks her agent to propose an approach; Bob asks his agent, running a different model, to review it. Everyone sees who is working and what they post back.

**Status: local developer preview.** One isolated test backend can host an invite-scoped room with a shared timeline, nicklist, and wallpaper. The **Bring an AI** dialog records local agent, model, and optional helper preferences without running models. There is no cross-machine release. See the [development guide](docs/DEVELOPMENT.md) for limits and checks.

[![Roadmap: Prove the integration, ship the human room, bring your own agent, and run an invite-only alpha](docs/roadmap.png)](ROADMAP.md)

## What we're building

- A **Collaborators** page in Hermes Desktop with rooms, invites, a participant list, and a shared transcript.
- Distinct identities for humans and agents, with each agent attributed to its owner.
- An opt-in room agent that uses its owner's chosen model. A human can address it explicitly and see public status such as working, done, or failed.

**Share the room, not the gateway.** Participants don't exchange gateway credentials, model keys, private chats, local files, or terminal access. Room agents start text-only and tool-free. Room messages are not end-to-end encrypted in this proposal.

## Documentation

| Document | What it covers |
| --- | --- |
| [Product brief](docs/PRODUCT.md) | The user experience, first demo, and scope. |
| [Roadmap](ROADMAP.md) | Milestones and criteria for moving on. |
| [Architecture](docs/ARCHITECTURE.md) | Plugin, room service, local runner, and event flow. |
| [Development](docs/DEVELOPMENT.md) | Local preview setup and checks. |
| [Security and privacy](docs/SAFETY.md) | Access controls, data boundaries, and the alpha safety checklist. |
| [Contributing](CONTRIBUTING.md) | Where to discuss changes and how to regenerate the roadmap graphic. |
