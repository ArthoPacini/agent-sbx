#!/bin/sh
# User-local code install only. No curl|sh, package manager, image pull, auth or RC edit.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PYTHON=${PYTHON:-python3}
exec "$PYTHON" "$ROOT/bin/pisb-install" "$@"
