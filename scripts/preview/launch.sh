#!/usr/bin/env bash
# Launch the loopback Collaborators preview: an isolated Hermes backend plus a
# browser page that renders the real plugin component. Local only; nothing here
# is a deployment. See docs/DEVELOPMENT.md.
set -euo pipefail

root=$(cd "$(dirname "$0")/../.." && pwd)
base=${PREVIEW_WORK_DIR:-$root/.preview}
backend_port=${PREVIEW_BACKEND_PORT:-39135}
preview_port=${PREVIEW_PORT:-39136}
pids=()

native() { cygpath -am "$1" 2>/dev/null || printf '%s' "$1"; }

cleanup() {
  for pid in "${pids[@]:+${pids[@]}}"; do kill "$pid" 2>/dev/null || true; done
}
trap cleanup EXIT INT TERM

mkdir -p "$base"
work=$(mktemp -d "$base/run-XXXXXXXX")
home=$(native "$work/home")
mkdir -p "$work/home/plugins"
cp -R "$root/hermes-contributors" "$work/home/plugins/"

# hermes is a native binary: HERMES_HOME must be a native path, not /c/...
export HERMES_HOME="$home"
hermes plugins enable hermes-contributors >/dev/null

build="$work/build"
mkdir -p "$build"
cp "$root/hermes-contributors/desktop/plugin.js" "$root/scripts/preview/entry.mjs" \
   "$root/scripts/preview/sdk.mjs" "$root/scripts/preview/index.html" "$root/scripts/preview/serve.py" "$build/"
npm --prefix "$(native "$build")" install --no-audit --no-fund react react-dom @tanstack/react-query esbuild >/dev/null

echo "building the preview bundle"
(cd "$build" && node node_modules/esbuild/bin/esbuild entry.mjs --bundle --alias:@hermes/plugin-sdk=./sdk.mjs --outfile=bundle.js >/dev/null)

HERMES_DASHBOARD_SESSION_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
export HERMES_DASHBOARD_SESSION_TOKEN
echo "starting the isolated Hermes backend on 127.0.0.1:$backend_port"
hermes serve --isolated --skip-build --host 127.0.0.1 --port "$backend_port" >"$work/backend.log" 2>&1 &
pids+=($!)

# Require the readiness announcement from this process, not a response from any listener.
for _ in $(seq 60); do
  grep -Fxq "HERMES_DASHBOARD_READY port=$backend_port" <(tr -d '\r' < "$work/backend.log") && break
  kill -0 "${pids[0]}" 2>/dev/null || break
  sleep 0.5
done
if ! grep -Fxq "HERMES_DASHBOARD_READY port=$backend_port" <(tr -d '\r' < "$work/backend.log"); then
  printf 'Isolated backend not ready; see %s/backend.log\n' "$work" >&2
  exit 1
fi
echo "open http://127.0.0.1:$preview_port/ in two windows to try one room"
PREVIEW_BACKEND="http://127.0.0.1:$backend_port" PREVIEW_PORT="$preview_port" python "$(native "$build/serve.py")"