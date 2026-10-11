#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
report="$LOCAL_DIR/reports/toolchain-versions.txt"
printf 'Inventory date: %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" > "$report"
failures=0
check_tool() {
    local name="$1"
    shift
    if command -v "$name" >/dev/null 2>&1; then
        printf '\n%s: %s\n' "$name" "$(command -v "$name")" >> "$report"
        if "$name" "$@" >> "$report" 2>&1; then
            echo "[OK] $name"
        else
            echo "[FAIL] $name"
            failures=$((failures + 1))
        fi
    else
        echo "[MISSING] $name" | tee -a "$report"
        failures=$((failures + 1))
    fi
}
check_tool clang --version
check_tool clangd --version
check_tool clang-format --version
check_tool clang-tidy --version
check_tool cmake --version
check_tool ninja --version
check_tool rustc --version
check_tool cargo --version
check_tool go version
check_tool gopls version
check_tool dlv version
check_tool staticcheck -version
check_tool node --version
check_tool npm --version
check_tool python3.12 --version
check_tool uv --version
check_tool java -version
check_tool javac -version
check_tool mvn -version
if CODE_BIN="$(find_code)"; then
    "$CODE_BIN" --version >> "$report" 2>&1
    "$CODE_BIN" --list-extensions --show-versions > "$LOCAL_DIR/reports/extensions.txt"
    python3 - "$CONFIG_ROOT/config/extensions.json" "$LOCAL_DIR/reports/extensions.txt" <<'PY' || failures=$((failures + 1))
import json
from pathlib import Path
import sys
expected = json.loads(Path(sys.argv[1]).read_text())["recommendations"]
installed = {line.split("@")[0].lower() for line in Path(sys.argv[2]).read_text().splitlines()}
missing = [name for name in expected if name.lower() not in installed]
if missing:
    print("[MISSING] VS Code extensions: " + ", ".join(missing))
    sys.exit(1)
print("[OK] All recommended VS Code extensions")
PY
else
    failures=$((failures + 1))
    echo "[MISSING] VS Code"
fi
echo "Inventory: $report"
echo "Failures: $failures"
[[ "$failures" -eq 0 ]]
