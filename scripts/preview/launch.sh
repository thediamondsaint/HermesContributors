#!/usr/bin/env bash
# Launch the loopback Collaborators preview: an isolated Hermes backend plus a
# browser page that renders the real plugin component. Local only; nothing here
# is a deployment. See docs/DEVELOPMENT.md.
set -euo pipefail

root=$(cd "$(dirname "$0")/../.." && pwd)
work=${PREVIEW_WORK_DIR:-$root/.preview}
backend_port=${PREVIEW_BACKEND_PORT:-39135}
preview_port=${PREVIEW_PORT:-39136}
pids=()

native() { cygpath -am "$1" 2>/dev/null || printf '%s' "$1"; }

cleanup() {
  for pid in "${pids[@]:+${pids[@]}}"; do kill "$pid" 2>/dev/null || true; done
}
trap cleanup EXIT INT TERM

home=$(native "$work/home")
mkdir -p "$work/home/plugins"
rm -rf "$work/home/plugins/hermes-contributors"
cp -R "$root/hermes-contributors" "$work/home/plugins/"

# hermes is a native binary: HERMES_HOME must be a native path, not /c/...
export HERMES_HOME="$home"
hermes plugins enable hermes-contributors >/dev/null
export HERMES_DASHBOARD_SESSION_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
python -c 'import os, pathlib; pathlib.Path(os.environ["HERMES_HOME"], "smoke-token").write_text(os.environ["HERMES_DASHBOARD_SESSION_TOKEN"], encoding="ascii")'

echo "starting the isolated Hermes backend on 127.0.0.1:$backend_port"
hermes serve --isolated --skip-build --host 127.0.0.1 --port "$backend_port" >"$work/backend.log" 2>&1 &
pids+=($!)
for _ in $(seq 60); do
  # Any HTTP answer means the listener is up; `/` itself returns 404.
  curl -s -o /dev/null "http://127.0.0.1:$backend_port/" && break
  sleep 0.5
done

build="$work/build"
mkdir -p "$build"
cp "$root/hermes-contributors/desktop/plugin.js" "$root/scripts/preview/entry.mjs" \
   "$root/scripts/preview/sdk.mjs" "$root/scripts/preview/index.html" "$root/scripts/preview/serve.py" "$build/"
npm --prefix "$(native "$build")" install --no-audit --no-fund react react-dom @tanstack/react-query esbuild >/dev/null

echo "building the preview bundle"
(cd "$build" && node node_modules/esbuild/bin/esbuild entry.mjs --bundle --alias:@hermes/plugin-sdk=./sdk.mjs --outfile=bundle.js >/dev/null)

echo "open http://127.0.0.1:$preview_port/ in two windows to try one room"
PREVIEW_TOKEN_FILE="$home/smoke-token" PREVIEW_BACKEND="http://127.0.0.1:$backend_port" PREVIEW_PORT="$preview_port" python "$(native "$build/serve.py")"