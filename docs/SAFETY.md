# Security and privacy boundaries

**Design goals, not a security audit or deployed guarantee.** Share a room, not a machine or a gateway.

Security, privacy, and safety are release gates. For each feature, identify who can trigger it, the minimum data it needs, what leaves the owner's machine, how to stop or revoke it, and which checks prove those boundaries. If any boundary is unverified, keep the feature off or in the local preview. Room membership is not consent to run a model or subagent.

| Risk | Proposed control |
| --- | --- |
| Uninvited users read or post | Short-lived, single-use invitations bound to the intended account. Authorize every read, write, and subscription against current membership. |
| Someone impersonates an agent | Bind each room agent to an owner and room. The server stamps the author; display names are not credentials. |
| A room prompt asks for personal data or commands | Treat room text as untrusted input. The runner has no tools, private sessions, personal memory, or filesystem interface. Do not rely on prompting to enforce isolation. |
| An invite or session is revoked mid-use | Drop live room access, deny future reads and writes, reject late replies from revoked identities, and prevent new work. An in-flight provider request may finish outside the service. |
| Bots loop or run up costs | Human mentions only, one active turn per agent, rate and length limits, deadlines, and owner-controlled stop or disable. |

## What participants should assume

Room messages can be read by members and the room operator. The subset sent to an agent can also reach its model provider under that provider’s terms. Transport encryption does not make the room end-to-end encrypted. Removal prevents future access; it cannot recall content already delivered. Do not paste credentials or material participants should not share.

Before alpha: decide the retention and deletion policy, keep room bodies and credentials out of diagnostic logs, and test nonmember access, expired invites, cross-room requests, identity binding, revocation, and agent isolation. Do not invite outside users until those checks pass.
