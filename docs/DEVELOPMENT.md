# Local developer preview

This is a **loopback-only integration test**, not an alpha or internet deployment. Use a disposable Hermes home and do not expose this plugin through a tunnel or a remote gateway. It uses Hermes plugin API authorization as an outer gate and expiring, room-scoped sessions as a second gate. Do not share a Hermes gateway credential with a collaborator. A future standalone room service must replace the test transport before testing across machines.

## Try it on one machine

The browser harness is a developer test tool, not the room entry point. `bash scripts/preview/launch.sh` starts an isolated Hermes backend, builds the page, prints the URL, and stops everything on exit. Each launch creates a fresh `.preview/run-*` directory and waits for that backend's readiness announcement. The bridge only forwards to `127.0.0.1` without following redirects; the temporary gateway token stays in process memory and is not written to a token file. Do not install or enable the preview on your daily gateway. Verified on Windows Git Bash; `cygpath` hands native paths to Hermes.

On the isolated Desktop test installation, open **Collaborators** from the Hermes sidebar. Creating or joining opens a full chat with a scrolling transcript, bottom composer, and nicklist. Builds exposing `host.openWorkspace` open a dedicated workspace tab; older builds use the full Collaborators workspace page in place. Neither path opens a browser from Desktop. Enter sends, Shift+Enter inserts a new line, and closing the view does not revoke room membership. The room pauses if its Hermes connection or profile changes.

For browser regression testing, append `#workspace-contract` to the harness URL to exercise the tab API through an SDK double. The URL without a fragment exercises the fallback. Neither mode verifies the installed Electron window.

By hand:

1. Copy only `hermes-contributors/` into a disposable `<HERMES_HOME>/plugins/`, then run `hermes plugins enable hermes-contributors` in that home. Start the isolated test backend on loopback. Leave your regular gateway untouched.
2. On a compatible Desktop build attached to that backend, rescan **Capabilities → Plugins**, enable **Hermes Contributors**, then open **Collaborators** in two test windows connected to the same backend.
3. Create a room in one window and join from the other with a one-time invite. Send a message, change the room wallpaper as owner, and confirm both can see the updated timeline and nicklist. The local **Hide wallpaper** control affects only your window.
4. Open **Bring an AI**. Set its public nickname, choose room-agent or model mode, and optionally turn on subagents and name a helper model. This is configuration only: enter a local name or model ID manually, and never enter a credential. No model runs. Only the public nickname is sent to the room; model and subagent choices live in the current window and are discarded on close.
5. Revoke the guest from the owner window. New guest reads and writes are denied immediately by the server; the guest page hides the timeline at the next failed poll. This cannot recall content already viewed.

Invites expire after ten minutes at most and are bearer codes, not bound to an account yet. A test room and its sessions stop accepting requests one hour after room creation. The preview holds at most the last 100 messages per room in memory. Backend restart clears all rooms and codes; closing a window clears its local session, not the server history. The prototype does not implement durable sign-in, multi-machine connectivity, or secure session recovery.

## Checks

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
node --test tests/desktop.test.mjs
hermes plugins doctor --ci ./hermes-contributors
hermes plugins validate ./hermes-contributors
```

Python exercises the API, including cross-room isolation, expired invites and sessions, live revocation, refusal of a taken nickname without consuming the invite, and redacted validation failures. Every room response, successes and rejections alike, must carry `Cache-Control: no-store`; the gateway's own 401 sits outside the plugin and does not. Node 22.15+ tests the UI contract and local/public settings split through SDK doubles; it does not launch Electron.

## Preview scaffold

`scripts/preview/` is a development-only harness: `sdk.mjs` supplies the handful of SDK exports the page uses, `entry.mjs` provides an `ctx.rest` that goes through a loopback proxy, `serve.py` forwards only the room POST routes and adds `no-store` plus a strict CSP, and `index.html` is the shell. None of it ships with the plugin, and the proxy holds the gateway token server-side so no credential enters a URL.

## Before inviting people

Verify native Desktop rendering and then give the room service its own authenticated transport, account-bound invites, rate limits, log and retention policy, and independent clients on separate machines. Only add model execution after a room-only runner can pass isolation and consent checks. Subagents remain off by default and cannot inherit personal tools or private context.

## What the two-window test proved

Driving the real page in two independent browser windows against one loopback Hermes backend:

- Two clients in one room saw the same timeline, nicklist, and wallpaper; a member's AI appeared under its owner with no model or helper identifiers leaving the window.
- A message reached the other window while that window was behind another (the room timeline polls with background refetching enabled). Without that option React Query pauses the interval for hidden windows and the chat silently stops updating.
- The room owner's wallpaper choice reached the guest window, and guest windows hide owner-only controls.
- Revoking a member hid the guest's timeline at the next poll without a reload. Removal now takes a confirming second click, because it cannot be undone from that window.

Not yet verified this way: the native Desktop window (the sidebar page) and any second machine.