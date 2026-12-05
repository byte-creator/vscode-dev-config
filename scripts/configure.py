#!/usr/bin/env python3
"""Generate portable settings and a local workspace with discovered tools."""
from __future__ import annotations

import json
import os
from pathlib import Path

from environment import LOCAL, ROOT, Toolchain

LANGUAGES = ("c-cpp", "rust", "go", "ts-js", "python", "java")
LOCAL_WORKSPACE = LOCAL / "polyglot.code-workspace"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: object) -> None:
    content = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")


def common_settings() -> dict:
    return read_json(ROOT / "config/settings.json")


def language_settings(language: str) -> dict:
    return read_json(ROOT / "config/languages" / f"{language}.json")


def recommendations() -> dict:
    return read_json(ROOT / "config/extensions.json")


def project_settings(language: str) -> dict:
    return {**common_settings(), **language_settings(language)}


def workspace_settings() -> dict:
    settings = common_settings()
    for language in LANGUAGES:
        specific = language_settings(language)
        if language == "python":
            # These paths are relative to the Python project folder.
            specific.pop("python.defaultInterpreterPath")
            specific.pop("python.analysis.extraPaths")
        settings.update(specific)
    settings["typescript.tsdk"] = f"ts-js/{settings['typescript.tsdk']}"
    settings["java.format.settings.url"] = f"templates/java/{settings['java.format.settings.url']}"
    return settings


def write_workspace(path: Path, settings: dict) -> None:
    folders = {"Configuration": ROOT, **{name: ROOT / "templates" / name for name in LANGUAGES}}
    write_json(path, {
        "folders": [
            {"name": name, "path": Path(os.path.relpath(folder, path.parent)).as_posix()}
            for name, folder in folders.items()
        ],
        "settings": settings,
        "extensions": recommendations(),
    })


def generate_portable() -> None:
    write_workspace(ROOT / "polyglot.code-workspace", workspace_settings())
    write_json(ROOT / ".vscode/settings.json", {
        **common_settings(), "files.exclude": {"templates": True, ".local": True}
    })
    write_json(ROOT / ".vscode/extensions.json", recommendations())
    for language in LANGUAGES:
        folder = ROOT / "templates" / language / ".vscode"
        write_json(folder / "settings.json", project_settings(language))
        write_json(folder / "extensions.json", recommendations())


def generate_local(tools: Toolchain) -> Path:
    settings = workspace_settings()
    formatter = ROOT / settings["java.format.settings.url"]
    settings["java.format.settings.url"] = formatter.as_uri()
    settings[f"terminal.integrated.env.{tools.terminal_platform}"] = tools.workspace_env
    for setting, command in {
        "clangd.path": "clangd", "cmake.cmakePath": "cmake", "lldb.cargo": "cargo",
    }.items():
        if path := tools.which(command):
            settings[setting] = path
    if tools.compiler_drivers:
        settings["clangd.arguments"].append("--query-driver=" + ",".join(tools.compiler_drivers))
    settings["cmake.environment"] = {
        key: tools.env[key] for key in ("PATH", "CC", "CXX") if key in tools.env
    }
    settings["go.alternateTools"] = {
        name: path for name in ("go", "gopls", "dlv", "goimports", "staticcheck")
        if (path := tools.which(name))
    }
    settings["go.toolsEnvVars"] = {
        key: tools.env[key] for key in ("PATH", "GOPATH", "GOCACHE", "STATICCHECK_CACHE", "CGO_ENABLED", "CC", "CXX")
        if key in tools.env
    }
    settings["rust-analyzer.cargo.extraEnv"] = {
        key: tools.env[key] for key in ("PATH", "CARGO_TARGET_DIR")
    }
    if tools.java_home:
        settings["java.configuration.runtimes"] = [
            {"name": "JavaSE-21", "path": str(tools.java_home), "default": True}
        ]
    write_workspace(LOCAL_WORKSPACE, settings)
    return LOCAL_WORKSPACE


if __name__ == "__main__":
    generate_portable()
    print(f"Portable workspace: {ROOT / 'polyglot.code-workspace'}")
    print(f"Local workspace: {generate_local(Toolchain())}")
