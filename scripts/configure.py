#!/usr/bin/env python3
"""Generate resource-scoped settings; do not change VS Code user settings."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / ".local"
LANGUAGES = ("c-cpp", "rust", "go", "ts-js", "python", "java")


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def brew_prefix(formula: str) -> Path | None:
    if not shutil.which("brew"):
        return None
    result = subprocess.run(
        ["brew", "--prefix", formula], capture_output=True, text=True, check=False
    )
    candidate = Path(result.stdout.strip()) if result.returncode == 0 else None
    return candidate if candidate and candidate.exists() else None


def setting_scopes() -> dict[str, str]:
    scopes = {}
    roots = (
        Path.home() / ".vscode/extensions",
        Path("/Applications/Visual Studio Code.app/Contents/Resources/app/extensions"),
    )
    for root in roots:
        for path in sorted(root.glob("*/package.json")):
            try:
                package = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            configurations = package.get("contributes", {}).get("configuration", [])
            if isinstance(configurations, dict):
                configurations = [configurations]
            for configuration in configurations:
                for key, spec in configuration.get("properties", {}).items():
                    scopes[key] = spec.get("scope", configuration.get("scope", "window"))
    return scopes


def replace_folder(value: object, folder: Path) -> object:
    if isinstance(value, str):
        return value.replace("${workspaceFolder}", str(folder))
    if isinstance(value, list):
        return [replace_folder(item, folder) for item in value]
    if isinstance(value, dict):
        return {key: replace_folder(item, folder) for key, item in value.items()}
    return value


def generate() -> None:
    LOCAL.mkdir(exist_ok=True)
    llvm = brew_prefix("llvm")
    jdk = brew_prefix("openjdk@21")
    java_home = jdk / "libexec/openjdk.jdk/Contents/Home" if jdk else None
    if not java_home and os.environ.get("JAVA_HOME"):
        candidate = Path(os.environ["JAVA_HOME"])
        if (candidate / "bin/javac").exists():
            java_home = candidate
    python = shutil.which("python3.12") or shutil.which("python3")
    base = json.loads((ROOT / "config/settings.json").read_text())
    extensions = json.loads((ROOT / "config/extensions.json").read_text())
    scopes = setting_scopes()
    language_settings = {
        language: json.loads((ROOT / "config/languages" / f"{language}.json").read_text())
        for language in LANGUAGES
    }
    # Many extensions read window-scoped settings only once in a multi-root workspace.
    for language, settings in language_settings.items():
        base.update(replace_folder(settings, ROOT / "templates" / language))
    base["typescript.tsdk"] = str(ROOT / "templates/ts-js/node_modules/typescript/lib")
    bin_paths = [str(LOCAL / "bin")]
    if llvm:
        bin_paths.append(str(llvm / "bin"))
        base["clangd.path"] = str(llvm / "bin/clangd")
    else:
        base["clangd.path"] = shutil.which("clangd") or "clangd"
    for name in ("cargo", "go", "node", "mvn", "uv"):
        path = shutil.which(name)
        if path:
            bin_paths.append(str(Path(path).parent))
    base["go.alternateTools"] = {
        name: str(LOCAL / "bin" / name)
        for name in ("gopls", "dlv", "goimports", "staticcheck")
        if (LOCAL / "bin" / name).exists()
    }
    if java_home:
        bin_paths.insert(0, str(java_home / "bin"))
        base["java.jdt.ls.java.home"] = str(java_home)
        base["java.configuration.runtimes"] = [
            {"name": "JavaSE-21", "path": str(java_home), "default": True}
        ]
    path_prefix = ":".join(dict.fromkeys(bin_paths))
    environment = {
        "PATH": path_prefix + ":${env:PATH}",
        "GOPATH": str(LOCAL / "go"),
        "GOCACHE": str(LOCAL / "cache/go-build"),
        "STATICCHECK_CACHE": str(LOCAL / "cache/staticcheck"),
        "UV_CACHE_DIR": str(LOCAL / "cache/uv"),
        "npm_config_cache": str(LOCAL / "cache/npm"),
        "CARGO_TARGET_DIR": str(LOCAL / "cache/cargo-target"),
    }
    if java_home:
        environment["JAVA_HOME"] = str(java_home)
    base["terminal.integrated.env.osx"] = environment
    base["terminal.integrated.env.linux"] = environment
    base["go.toolsEnvVars"] = {
        "GOPATH": str(LOCAL / "go"),
        "GOCACHE": str(LOCAL / "cache/go-build"),
        "STATICCHECK_CACHE": str(LOCAL / "cache/staticcheck"),
    }
    base["cmake.cmakePath"] = shutil.which("cmake") or "cmake"
    base["cmake.environment"] = environment
    base["lldb.cargo"] = shutil.which("cargo") or "cargo"
    workspace = {
        "folders": [{"name": "Configuration", "path": "."}] + [
            {"name": language, "path": "templates/" + language} for language in LANGUAGES
        ],
        "settings": base,
        "extensions": extensions,
    }
    write_json(ROOT / "polyglot.code-workspace", workspace)
    write_json(ROOT / ".vscode/extensions.json", extensions)
    write_json(ROOT / ".vscode/settings.json", {
        **base, "files.exclude": {"templates": True, ".local": True}
    })
    shell_lines = [
        "# Generated by scripts/configure.py",
        "export PATH=" + shlex.quote(path_prefix) + ':\"$PATH\"',
    ]
    if java_home:
        shell_lines.append("export JAVA_HOME=" + shlex.quote(str(java_home)))
    (LOCAL / "env.sh").write_text("\n".join(shell_lines) + "\n")
    write_json(LOCAL / "environment.json", {
        "llvm": str(llvm) if llvm else None,
        "java_home": str(java_home) if java_home else None,
        "python": python,
    })
    for language in LANGUAGES:
        template = ROOT / "templates" / language
        specific = language_settings[language].copy()
        # Window settings belong in the workspace (or user settings), not folder settings.
        folder_base = {
            key: value for key, value in base.items()
            if not key.startswith(("workbench.", "window.", "extensions.", "terminal."))
            and key not in ("go.testExplorer.enable", "problems.defaultViewMode")
            and scopes.get(key) not in ("window", "application", "machine")
        }
        if language == "python" and python:
            (template / ".python-version").write_text("3.12\n" if "3.12" in python else f"{os.sys.version_info.major}.{os.sys.version_info.minor}\n")
        if language == "java" and java_home:
            specific["java.import.gradle.java.home"] = str(java_home)
        write_json(template / ".vscode/settings.json", {
            **folder_base,
            **{
                key: value for key, value in specific.items()
                if scopes.get(key) not in ("window", "application", "machine")
            },
        })
        write_json(template / ".vscode/extensions.json", extensions)
        tasks_path = template / ".vscode/tasks.json"
        tasks = json.loads(tasks_path.read_text())
        for task in tasks["tasks"]:
            task.setdefault("options", {})["env"] = environment
        write_json(tasks_path, tasks)
        launch_path = template / ".vscode/launch.json"
        launches = json.loads(launch_path.read_text())
        for launch in launches["configurations"]:
            launch["env"] = environment
            if isinstance(launch.get("cargo"), dict):
                launch["cargo"]["env"] = environment
                launch["cargo"]["cwd"] = "${workspaceFolder}"
        write_json(launch_path, launches)
        shutil.copyfile(ROOT / ".editorconfig", template / ".editorconfig")
    print(f"Generated: {ROOT / 'polyglot.code-workspace'}")
    print(f"LLVM: {llvm or 'not installed'}; Java: {java_home or 'not installed'}")


if __name__ == "__main__":
    generate()
