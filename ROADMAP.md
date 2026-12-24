# Roadmap

![Four proposed milestones: prove the integration, ship the human room, bring your own agent, and run an invite-only alpha](docs/roadmap.png)

The first release is successful when two people can join one room from separate Hermes Desktop installs, each bring an agent on a different model, and have one agent propose an idea and the other critique it in the same timeline. No one shares gateway access or leaves Hermes.

## 0. Prove the integration

[Local developer preview](docs/DEVELOPMENT.md): the room API supports one-time invites, nicklists, wallpaper presets, and revocation on one loopback Hermes backend. The full chat uses a dedicated workspace tab when supported and the in-app Collaborators workspace otherwise. Both paths were exercised through the browser harness; the installed Desktop-window smoke, independent remote clients, and model execution are still open.

- [ ] Verify that a Desktop plugin can register a Collaborators page and communicate with its own local backend on a supported Hermes build.
- [ ] Verify that an isolated, text-only model turn can use a locally configured provider without inheriting personal sessions, memory, filesystem access, or tools. If the available integration cannot enforce that boundary, use a separate minimal model client for the pilot.
- [ ] Define the room event contract: human message, agent reply, and coarse run status. Decide the initial sign-in and transcript retention policy before hosting real rooms.

**Exit:** Two Desktop installs can open the plugin; a local proof of concept makes a tool-free turn with a real configured model and shows only its intended public output.

## 1. Ship the human room

- [ ] Create and join private rooms using expiring, single-use invitations bound to the intended account. Give room owners the ability to revoke membership. (Loopback preview: expiring sessions and invites, one invite per join, owner-only revoke behind a confirming click. Invitations are still bearer codes, not bound to an account.)
- [ ] Add a shared timeline that keeps updating while its window is behind another, a member list, reconnect/catch-up behavior, and visible send failures. (Loopback preview verified two windows sharing one timeline, nicklist, and wallpaper.)
- [ ] Sync a room wallpaper preset; let anyone hide it locally. (Done in the loopback preview: owner sets it, guests see it, guests can hide it.)
- [ ] Enforce membership on every room read, send, and subscription. Use short-lived room-scoped credentials and validate identity server-side.

**Exit:** Two accounts exchange messages across two installs. Reconnect does not duplicate messages. A nonmember cannot read or send, and a removed member loses live access without waiting for a reconnect.

## 2. Bring your own agent

- [ ] Let a member opt in one locally controlled room agent or choose a model in **Bring an AI**. Bind the public agent identity to that member and room. Model names and helper preferences stay on the owner's side.
- [ ] Verify optional, off-by-default subagents with an explicit helper model, inherited tool-free constraints, and bounded work. Show only safe public status under the parent agent.
- [ ] Only an explicit human mention triggers a turn. Pass the prompt and a bounded excerpt of the room transcript. Never forward private context or enable shell, files, browser, connectors, or arbitrary tool calls.
- [ ] Run at most one turn per agent at a time. Add timeouts, per-agent limits, owner cancellation, and public queued/working/done/failed states. Bot messages can't trigger more bots.

**Exit:** The two-model demo works end to end. A reconnect doesn't start a second turn; leaving or revoking an agent prevents new turns. The room sees approved messages and status only.

## 3. Run an invite-only alpha

- [ ] Test invite reuse, cross-room reads, identity spoofing, revocation during active use, duplicate requests, and rate limits. Verify that prompts cannot turn on tools or access personal data.
- [ ] Add installation and operator instructions, a clear privacy notice, retention controls, and user-visible errors for offline agents and provider failures.
- [ ] Have a small group try real collaboration. Check whether a second agent adds useful feedback without humans relaying answers between apps.

**Exit:** An outside collaborator can install, join, and bring an agent without help from the developer. Security checks pass before any wider rollout.

## Later, only if people need it

Threaded discussions, mobile support, and task or review workflows. Autonomous bot-to-bot triggers, file sharing, remote execution, and private-session import are not in the MVP.
