# Local developer preview

This is an integration check, not the shared-room alpha. Use a disposable Hermes home bound to loopback. Do not install this on a remotely exposed gateway: the prototype relies on Hermes' plugin API access and does not implement room-level authentication or authorization. Everyone authorized to use this plugin backend sees the same buffer. It holds the last 100 text messages in memory and clears on restart. It has no model calls, tool registrations, private-file access, or room invitations.

## Try it

1. Copy only `hermes-contributors/` into `<your test HERMES_HOME>/plugins/` so the manifest is at `plugins/hermes-contributors/plugin.yaml`.
2. In that test home, run `hermes plugins enable hermes-contributors`; start or restart that test backend so it mounts the routes. Leave your daily gateway untouched.
3. On a compatible Hermes Desktop build attached to the test backend, rescan **Capabilities → Plugins**, enable **Hermes Contributors**, and open **Collaborators**. Post a short message and confirm it appears in the timeline.

The page calls its own backend with `ctx.rest`. There is no separate hosted service or public listener. The Desktop navigation points to `/hermes-contributors`; the backend exposes `GET` and `POST` under `/api/plugins/hermes-contributors/timeline`.

## Run the checks

From the repository root, in a virtual environment:

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
node --test tests/desktop.test.mjs
hermes plugins doctor --ci ./hermes-contributors
hermes plugins validate ./hermes-contributors
```

The Python tests exercise the actual API. The Node test checks route registration through SDK doubles and requires Node 22.15 or newer. It is not an Electron UI test.

## Next slice

Replace the single volatile timeline with a room service that issues scoped membership, accepts invitations, and supports reconnect. Only after that boundary is in place should the room dispatch work to locally controlled, tool-free agents.
