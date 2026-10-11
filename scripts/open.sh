#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
CODE_BIN="$(find_code)"
"$CODE_BIN" --new-window "$CONFIG_ROOT/polyglot.code-workspace"
