#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"

tools=false
extensions=false
projects=false
if [[ $# -eq 0 ]]; then tools=true; extensions=true; projects=true; fi
for arg in "$@"; do
    case "$arg" in
        --tools) tools=true ;;
        --extensions) extensions=true ;;
        --projects) projects=true ;;
        --help)
            echo "Usage: bash scripts/setup.sh [--tools] [--extensions] [--projects]"
            echo "No flags: install tools/extensions, configure paths, prepare all templates."
            exit 0 ;;
        *) echo "Unknown argument: $arg" >&2; exit 2 ;;
    esac
done

failures=()
run_step() {
    local label="$1"
    shift
    echo "[SETUP] $label"
    if "$@"; then
        echo "[OK] $label"
    else
        failures+=("$label")
        echo "[FAIL] $label" >&2
    fi
}

if $tools; then
    if [[ "$(uname -s)" != Darwin ]] || ! command -v brew >/dev/null 2>&1; then
        echo "Automatic tool installation requires macOS and Homebrew." >&2
        echo "Install prerequisites listed in README.md, then run configure.py." >&2
        exit 1
    fi
    export HOMEBREW_NO_AUTO_UPDATE=1
    for formula in llvm openjdk@21 maven; do
        if ! brew list --versions "$formula" >/dev/null 2>&1; then
            run_step "Homebrew: $formula" brew install "$formula"
        fi
    done
    run_step "Rust: rustfmt/clippy/rust-src" rustup component add rustfmt clippy rust-src
    run_step "Go: gopls" go install golang.org/x/tools/gopls@latest
    run_step "Go: Delve" go install github.com/go-delve/delve/cmd/dlv@latest
    run_step "Go: goimports" go install golang.org/x/tools/cmd/goimports@latest
    run_step "Go: staticcheck" go install honnef.co/go/tools/cmd/staticcheck@latest
fi

run_step "Generate workspace and machine paths" python3 "$CONFIG_ROOT/scripts/configure.py"
if [[ -f "$LOCAL_DIR/env.sh" ]]; then
    source "$LOCAL_DIR/env.sh"
fi

if $extensions; then
    if CODE_BIN="$(find_code)"; then
        while IFS= read -r extension; do
            run_step "VS Code: $extension" "$CODE_BIN" --install-extension "$extension"
        done < <(python3 -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["recommendations"]))' "$CONFIG_ROOT/config/extensions.json")
    else
        failures+=("VS Code CLI unavailable")
    fi
    run_step "Refresh extension setting scopes" python3 "$CONFIG_ROOT/scripts/configure.py"
fi

if $projects; then
    run_step "C/C++: configure CMake" bash -c 'cd "$1" && cmake --preset debug' _ "$CONFIG_ROOT/templates/c-cpp"
    run_step "Rust: resolve locked dependencies" bash -c 'cd "$1" && cargo fetch --locked' _ "$CONFIG_ROOT/templates/rust"
    run_step "Go: resolve dependencies" bash -c 'cd "$1" && go mod tidy' _ "$CONFIG_ROOT/templates/go"
    run_step "TS/JS: install locked dependencies" bash -c 'cd "$1" && npm ci' _ "$CONFIG_ROOT/templates/ts-js"
    run_step "Python: sync locked uv environment" bash -c 'cd "$1" && uv sync --locked' _ "$CONFIG_ROOT/templates/python"
    run_step "Java: resolve Maven dependencies" bash -c 'cd "$1" && mvn -B -ntp dependency:go-offline' _ "$CONFIG_ROOT/templates/java"
fi

if [[ ${#failures[@]} -gt 0 ]]; then
    printf '\nFailed steps:\n'
    printf ' - %s\n' "${failures[@]}"
    exit 1
fi
echo "Setup complete. Run: bash scripts/verify.sh"
