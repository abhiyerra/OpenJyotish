#!/usr/bin/env bash
# Launch the jyotishraksa GUI. uv creates/syncs the environment on first run.
set -e
cd "$(dirname "$0")"
command -v uv >/dev/null 2>&1 || {
    echo "uv not found. Install it: https://docs.astral.sh/uv/getting-started/installation/"
    exit 1
}
exec uv run jyotishraksa gui "$@"
