#!/usr/bin/env python3
"""Validate repository configuration and detect machine paths in portable files."""
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from configure import LANGUAGES, read_json
from environment import ROOT

IGNORED = {".git", ".local", ".venv", "node_modules", "build", "target", "repository", "coverage"}
ABSOLUTE_PATH = re.compile(r"(?:^|[=,])(?:file:/|[A-Za-z]:[/\\]|\\\\|/(?!/))", re.IGNORECASE)


def check_paths(value: object, path: Path) -> None:
    if isinstance(value, str):
        assert not ABSOLUTE_PATH.search(value), f"Machine path in {path}: {value}"
    elif isinstance(value, dict):
        for item in value.values():
            check_paths(item, path)
    elif isinstance(value, list):
        for item in value:
            check_paths(item, path)


def main() -> None:
    count = 0
    for directory, subdirs, files in os.walk(ROOT):
        subdirs[:] = [name for name in subdirs if name not in IGNORED]
        for name in files:
            path = Path(directory) / name
            if name == "pom.xml":
                ET.parse(path)
            elif path.suffix in {".json", ".code-workspace"}:
                data = read_json(path)
                if path.suffix == ".code-workspace" or name == "CMakePresets.json" or (
                    {"config", ".vscode"}.intersection(path.relative_to(ROOT).parts)
                ):
                    check_paths(data, path.relative_to(ROOT))
            else:
                continue
            count += 1

    for language in LANGUAGES:
        folder = ROOT / "templates" / language / ".vscode"
        tasks = read_json(folder / "tasks.json")["tasks"]
        labels = {task["label"] for task in tasks}
        assert len(labels) == len(tasks), f"Duplicate task in {language}"
        for task in tasks:
            dependencies = task.get("dependsOn", [])
            if isinstance(dependencies, str):
                dependencies = [dependencies]
            assert all(value in labels for value in dependencies), f"Broken dependency in {language}"
        for launch in read_json(folder / "launch.json")["configurations"]:
            assert "preLaunchTask" not in launch or launch["preLaunchTask"] in labels, f"Broken launch task in {language}"

    workspace = read_json(ROOT / "polyglot.code-workspace")
    for folder in workspace["folders"]:
        assert (ROOT / folder["path"]).is_dir(), f"Missing workspace folder: {folder['path']}"
    print(f"Validated {count} JSON/XML files and {len(LANGUAGES)} task/debug configurations.")


if __name__ == "__main__":
    main()
