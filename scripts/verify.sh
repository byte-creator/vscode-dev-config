#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"

selected="${1:-all}"
case "$selected" in all|c-cpp|rust|go|ts-js|python|java) ;; *) echo "Unknown language: $selected"; exit 2 ;; esac
report="$LOCAL_DIR/reports/verification.txt"
if [[ "$selected" != all ]]; then report="$LOCAL_DIR/reports/verification-$selected.txt"; fi
printf 'Verification date: %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" > "$report"
failures=0
check() {
    local label="$1"
    shift
    echo "[CHECK] $label"
    if "$@" >> "$report" 2>&1; then
        echo "[PASS] $label" | tee -a "$report"
    else
        echo "[FAIL] $label -- see $report" | tee -a "$report"
        failures=$((failures + 1))
    fi
}
in_project() {
    local language="$1"
    shift
    (cd "$CONFIG_ROOT/templates/$language" && "$@")
}

check "Configuration structure" python3 "$CONFIG_ROOT/scripts/validate-config.py"
if [[ "$selected" == all || "$selected" == c-cpp ]]; then
    check "C/C++ configure" in_project c-cpp cmake --preset debug
    check "C/C++ build" in_project c-cpp cmake --build --preset debug
    check "C/C++ tests" in_project c-cpp ctest --preset debug
    check "C/C++ format" in_project c-cpp clang-format --dry-run --Werror src/main.cpp src/arithmetic.c include/arithmetic.h tests/arithmetic_test.cpp
    check "C/C++ clang-tidy" in_project c-cpp clang-tidy -p build/debug src/main.cpp src/arithmetic.c tests/arithmetic_test.cpp
fi
if [[ "$selected" == all || "$selected" == rust ]]; then
    check "Rust format" in_project rust cargo fmt --all -- --check
    check "Rust clippy" in_project rust cargo clippy --all-targets --all-features --locked -- -D warnings
    check "Rust tests" in_project rust cargo test --all-targets --locked
fi
if [[ "$selected" == all || "$selected" == go ]]; then
    check "Go format" in_project go bash -c 'test -z "$(gofmt -l .)"'
    check "Go vet" in_project go go vet ./...
    check "Go staticcheck" in_project go staticcheck ./...
    check "Go tests + race detector" in_project go go test -race -cover ./...
fi
if [[ "$selected" == all || "$selected" == ts-js ]]; then
    check "TS/JS typecheck" in_project ts-js npm run typecheck
    check "TS/JS ESLint" in_project ts-js npm run lint
    check "TS/JS Prettier" in_project ts-js npm run format:check
    check "TS/JS tests + coverage" in_project ts-js npm run test:coverage
    check "TS/JS build" in_project ts-js npm run build
fi
if [[ "$selected" == all || "$selected" == python ]]; then
    check "Python Ruff lint" in_project python uv run --locked ruff check .
    check "Python Ruff format" in_project python uv run --locked ruff format --check .
    check "Python typecheck" in_project python uv run --locked pyright
    check "Python pytest" in_project python uv run --locked pytest
fi
if [[ "$selected" == all || "$selected" == java ]]; then
    check "Java compile + JUnit + format" in_project java mvn -B -ntp verify
fi
echo "Failures: $failures" | tee -a "$report"
[[ "$failures" -eq 0 ]]
