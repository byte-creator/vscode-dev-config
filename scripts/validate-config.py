#!/usr/bin/env python3
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES = ("c-cpp", "rust", "go", "ts-js", "python", "java")
files = [
    path for path in ROOT.rglob("*")
    if path.is_file()
    and not any(part in {".local", ".venv", "node_modules", "build", "target"} for part in path.relative_to(ROOT).parts)
    and (path.suffix in {".json", ".code-workspace"} or path.name == "pom.xml")
]
for path in files:
    if path.name == "pom.xml":
        ET.parse(path)
    else:
        json.loads(path.read_text())
for language in LANGUAGES:
    folder = ROOT / "templates" / language / ".vscode"
    tasks = json.loads((folder / "tasks.json").read_text())["tasks"]
    labels = {task["label"] for task in tasks}
    assert len(labels) == len(tasks), f"Duplicate task in {language}"
    for task in tasks:
        dependencies = task.get("dependsOn", [])
        if isinstance(dependencies, str):
            dependencies = [dependencies]
        assert all(value in labels for value in dependencies), f"Broken dependency in {language}"
    launches = json.loads((folder / "launch.json").read_text())["configurations"]
    for launch in launches:
        assert launch.get("preLaunchTask", next(iter(labels))) in labels, f"Broken launch task in {language}"
assert (ROOT / "polyglot.code-workspace").exists()
print(f"Validated {len(files)} JSON/XML files and six task/debug configurations.")
