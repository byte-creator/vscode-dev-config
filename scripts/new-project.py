#!/usr/bin/env python3
"""Copy a configured template into an empty destination."""
import argparse
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument("language", choices=("c-cpp", "rust", "go", "ts-js", "python", "java"))
parser.add_argument("destination", type=Path)
args = parser.parse_args()
destination = args.destination.expanduser().resolve()
if destination.exists():
    parser.error("Destination already exists. Choose a new directory to avoid overwriting files.")
template = ROOT / "templates" / args.language
if not (template / ".vscode/settings.json").exists():
    parser.error("Run scripts/configure.py first.")
ignore = shutil.ignore_patterns(
    ".venv", "node_modules", "build", "target", "__pycache__", ".pytest_cache",
    ".ruff_cache", "*.egg-info", "coverage", ".coverage", "repository"
)
shutil.copytree(template, destination, ignore=ignore)
shutil.copyfile(ROOT / ".gitignore", destination / ".gitignore")
settings_path = destination / ".vscode/settings.json"
settings = json.loads(settings_path.read_text())
workspace_settings = json.loads((ROOT / "polyglot.code-workspace").read_text())["settings"]
for key, value in workspace_settings.items():
    settings.setdefault(key, value)
specific = json.loads((ROOT / "config/languages" / f"{args.language}.json").read_text())
settings.update(specific)
if args.language == "python":
    settings["python.analysis.extraPaths"] = ["${workspaceFolder}/src"]
settings_path.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
print(f"Created: {destination}")
print("Machine tool paths refer to this configuration bundle; rerun configure.py after moving it.")
