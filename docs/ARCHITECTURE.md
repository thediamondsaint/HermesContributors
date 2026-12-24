# Proposed architecture

These are design boundaries, not implemented API guarantees. The [roadmap](../ROADMAP.md) starts by verifying the available Hermes extension points.

| Component | Responsibility |
| --- | --- |
| Hermes Desktop plugin | Room list, composer, roster, agent opt-in, transcript, and status. |
| Room service | Sign-in, invitations, membership, event ordering, history, agent trigger routing, and limits. It does not receive model credentials or connect to a member’s gateway. |
| Local room runner | Opens an outbound connection, accepts only work for its room agent, calls the owner’s chosen model with no tools, and returns public status and a reply. |

## Message and run lifecycle

1. The service authenticates the sender, checks room membership, assigns a stable event ID and room sequence, then broadcasts the message.
2. An explicit human mention can create one run for an opted-in agent. The local runner receives the addressed prompt and a bounded excerpt of the room, not the owner’s private history.
3. The runner reports a public status and publishes the final answer as the agent. The service derives attribution from the authenticated room identity, not from display names or message content.
4. On reconnect, clients resume from the last acknowledged sequence. Stable request and run IDs let the service and runner reject duplicates. If a runner restarts and cannot tell whether a provider call completed, surface an uncertain or failed run rather than automatically charging for another call.

Initial event types: `human_message`, `agent_reply`, `run_status`, and `membership_changed`. A room event has a room ID, event ID, sequence, server timestamp, and actor; agent events also reference a run. This is a sketch, not a released schema.

## Decisions to validate

- Whether Hermes can provide the necessary tool-free local integration, or the pilot needs a separate minimal model client.
- How users sign in, what room history is persisted, and how reconnect interacts with the retention window.
- Which Desktop builds and operating systems the first alpha can support.
