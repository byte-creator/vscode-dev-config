#!/usr/bin/env python3
"""Set up, open, and verify the VS Code workspace on macOS, Linux, or Windows."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys

from configure import LANGUAGES, generate_local, generate_portable, recommendations
from environment import LOCAL, ROOT, Toolchain
from fonts import install_fonts

GO_TOOLS = {
    "gopls": "golang.org/x/tools/gopls",
    "dlv": "github.com/go-delve/delve/cmd/dlv",
    "goimports": "golang.org/x/tools/cmd/goimports",
    "staticcheck": "honnef.co/go/tools/cmd/staticcheck",
}
PROJECT_SETUP = {
    "c-cpp": ("cmake", "--preset", "debug"),
    "rust": ("cargo", "fetch", "--locked"),
    "go": ("go", "mod", "tidy"),
    "ts-js": ("npm", "ci"),
    "python": ("uv", "sync", "--locked"),
    "java": ("mvn", "-B", "-ntp", "dependency:go-offline"),
}
VERIFY = {
    "c-cpp": (
        ("Configure", "cmake", "--preset", "debug"),
        ("Build", "cmake", "--build", "--preset", "debug"),
        ("Tests", "ctest", "--preset", "debug"),
        ("Format", "clang-format", "--dry-run", "--Werror", "src/main.cpp", "src/arithmetic.c", "include/arithmetic.h", "tests/arithmetic_test.cpp"),
        ("Clang-tidy", "clang-tidy", "-p", "build/debug", "src/main.cpp", "src/arithmetic.c", "tests/arithmetic_test.cpp"),
    ),
    "rust": (
        ("Format", "cargo", "fmt", "--all", "--", "--check"),
        ("Clippy", "cargo", "clippy", "--all-targets", "--all-features", "--locked", "--", "-D", "warnings"),
        ("Tests", "cargo", "test", "--all-targets", "--locked"),
    ),
    "go": (
        ("Format", "gofmt", "-l", "."),
        ("Vet", "go", "vet", "./..."),
        ("Staticcheck", "staticcheck", "./..."),
        ("Tests and race detector", "go", "test", "-race", "-cover", "./..."),
    ),
    "ts-js": tuple((script, "npm", "run", script) for script in (
        "typecheck", "lint", "format:check", "test:coverage", "build"
    )),
    "python": (
        ("Ruff lint", "uv", "run", "--locked", "ruff", "check", "."),
        ("Ruff format", "uv", "run", "--locked", "ruff", "format", "--check", "."),
        ("Typecheck", "uv", "run", "--locked", "pyright"),
        ("Tests", "uv", "run", "--locked", "pytest"),
    ),
    "java": (("Compile, test, and format", "mvn", "-B", "-ntp", "verify"),),
}
VERSIONS = {
    "clang": ("--version",), "clangd": ("--version",), "clang-format": ("--version",),
    "clang-tidy": ("--version",), "cmake": ("--version",), "ninja": ("--version",),
    "rustc": ("--version",), "cargo": ("--version",), "go": ("version",),
    "gopls": ("version",), "dlv": ("version",), "staticcheck": ("-version",),
    "node": ("--version",), "npm": ("--version",), "uv": ("--version",),
    "java": ("-version",), "javac": ("-version",), "mvn": ("-version",),
}


def record(label: str, action, failures: list[str]) -> None:
    try:
        action()
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"[FAIL] {label} ({error})", file=sys.stderr)
        failures.append(label)
    else:
        print(f"[OK] {label}", flush=True)


def install_system_tools(tools: Toolchain, failures: list[str]) -> None:
    llvm_missing = any(not tools.which(name) for name in ("clang", "clangd", "clang-format", "clang-tidy"))
    if sys.platform == "darwin":
        formulas = [name for name, missing in (
            ("llvm", llvm_missing), ("openjdk@21", not tools.java_home),
            ("maven", not tools.which("mvn")), ("cmake", not tools.which("cmake")),
            ("ninja", not tools.which("ninja")),
        ) if missing]
        if formulas:
            record("Homebrew tools", lambda: tools.run("brew", "install", *formulas, check=True), failures)
    elif sys.platform == "win32":
        for package, missing in (
            ("LLVM.LLVM", llvm_missing), ("Microsoft.OpenJDK.21", not tools.java_home),
            ("Kitware.CMake", not tools.which("cmake")), ("Ninja-build.Ninja", not tools.which("ninja")),
        ):
            if missing:
                record(f"WinGet {package}", lambda: tools.run(
                    "winget", "install", "--id", package, "--exact", "--source", "winget", check=True,
                ), failures)
    elif sys.platform.startswith("linux"):
        packages = []
        if llvm_missing:
            packages.extend(("clang", "clangd", "clang-format", "clang-tidy"))
        if not tools.java_home:
            packages.append("openjdk-21-jdk")
        for command, package in (("mvn", "maven"), ("cmake", "cmake"), ("ninja", "ninja-build"), ("c++", "build-essential")):
            if not tools.which(command):
                packages.append(package)
        if packages and tools.which("apt-get"):
            prefix = () if os.geteuid() == 0 else ("sudo",)
            record("APT tools", lambda: tools.run(*prefix, "apt-get", "install", *packages, check=True), failures)


def setup(args: argparse.Namespace, tools: Toolchain) -> int:
    failures: list[str] = []
    all_steps = not (args.tools or args.extensions or args.projects or args.fonts)
    if all_steps or args.tools:
        install_system_tools(tools, failures)
        tools = Toolchain()
        record("Rust components", lambda: tools.run(
            "rustup", "component", "add", "rustfmt", "clippy", "rust-src", check=True,
        ), failures)
        for name, package in GO_TOOLS.items():
            record(f"Go {name}", lambda: tools.run("go", "install", f"{package}@latest", check=True), failures)
        for command in ("clang", "clangd", "clang-format", "clang-tidy", "cmake", "ninja", "mvn"):
            if not tools.which(command):
                failures.append(f"Missing {command}")
        if sys.platform == "win32" and not (tools.which("gcc") and tools.which("g++")):
            failures.append("Missing MinGW-w64 GCC/G++ for the Windows C/C++ and Go templates.")
        if not tools.java_home:
            failures.append("JDK 21 unavailable. Install it or set JAVA_HOME.")
    if all_steps or args.fonts:
        record("JetBrains Mono", lambda: print(f"Fonts: {install_fonts(tools)}"), failures)
    if all_steps or args.extensions:
        for extension in recommendations()["recommendations"]:
            record(f"VS Code {extension}", lambda: tools.code("--install-extension", extension, check=True), failures)
    if all_steps or args.projects:
        for language, command in PROJECT_SETUP.items():
            record(f"Prepare {language}", lambda: tools.run(
                *command, cwd=ROOT / "templates" / language, check=True,
            ), failures)
    generate_portable()
    print(f"Workspace: {generate_local(tools)}")
    for failure in failures:
        print(f" - {failure}", file=sys.stderr)
    return int(bool(failures))


def report_file(name: str):
    path = LOCAL / "reports" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    report = path.open("w", encoding="utf-8", buffering=1)
    print(datetime.now(timezone.utc).isoformat(timespec="seconds"), file=report)
    return report


def verify(tools: Toolchain, selected: str) -> int:
    failures: list[str] = []
    filename = "verification.txt" if selected == "all" else f"verification-{selected}.txt"
    with report_file(filename) as report:
        record("Configuration structure", lambda: tools.run(
            sys.executable, str(ROOT / "scripts/validate-config.py"),
            stdout=report, stderr=subprocess.STDOUT, check=True,
        ), failures)
        for language in LANGUAGES if selected == "all" else (selected,):
            project = ROOT / "templates" / language
            for label, *command in VERIFY[language]:
                print(f"\n{language} {label}", file=report)

                def run_check():
                    if command[0] == "gofmt":
                        result = tools.run(*command, cwd=project, stdout=subprocess.PIPE, stderr=report, check=True)
                        if result.stdout.strip():
                            print(result.stdout.decode(errors="replace"), file=report)
                            raise OSError("gofmt found files that need formatting")
                    else:
                        tools.run(*command, cwd=project, stdout=report, stderr=subprocess.STDOUT, check=True)
                record(f"{language} {label}", run_check, failures)
        print(f"Failures: {len(failures)}", file=report)
        print(f"Verification: {report.name}")
    return int(bool(failures))


def doctor(tools: Toolchain) -> int:
    failures: list[str] = []
    with report_file("toolchain-versions.txt") as report:
        print(f"Python: {sys.version.split()[0]} ({sys.executable})", file=report)
        for name, flags in VERSIONS.items():
            print(f"\n{name}: {tools.which(name) or 'missing'}", file=report)
            record(name, lambda: tools.run(name, *flags, stdout=report, stderr=subprocess.STDOUT, check=True), failures)
        if not tools.java_home:
            failures.append("JDK 21")
            print("[MISSING] JDK 21")
        record("VS Code", lambda: tools.code("--version", stdout=report, stderr=subprocess.STDOUT, check=True), failures)
        try:
            result = tools.code("--list-extensions", "--show-versions", capture_output=True, text=True, check=True)
            (Path(report.name).parent / "extensions.txt").write_text(result.stdout, encoding="utf-8")
            installed = {line.split("@")[0].lower() for line in result.stdout.splitlines()}
            missing = [name for name in recommendations()["recommendations"] if name.lower() not in installed]
            if missing:
                failures.extend(missing)
                print("[MISSING] VS Code extensions: " + ", ".join(missing))
        except (OSError, subprocess.CalledProcessError) as error:
            failures.append("VS Code extensions")
            print(f"[FAIL] VS Code extensions ({error})", file=sys.stderr)
        print(f"Inventory: {report.name}")
    return int(bool(failures))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup_command = commands.add_parser("setup", help="install and configure the workspace")
    for name in ("tools", "extensions", "projects", "fonts"):
        setup_command.add_argument(f"--{name}", action="store_true", help=f"run the {name} step")
    commands.add_parser("open", help="open the local workspace in VS Code")
    commands.add_parser("doctor", help="check installed tools and extensions")
    commands.add_parser("verify", help="run project checks and tests").add_argument(
        "language", nargs="?", choices=("all", *LANGUAGES), default="all",
    )
    args = parser.parse_args()
    tools = Toolchain()
    if args.command == "setup":
        return setup(args, tools)
    if args.command == "verify":
        return verify(tools, args.language)
    if args.command == "doctor":
        return doctor(tools)
    return tools.code("--new-window", str(generate_local(tools))).returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from None
