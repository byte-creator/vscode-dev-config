#!/usr/bin/env python3
"""Copy a standalone project template into a new directory."""
import argparse
from pathlib import Path
import shutil

from configure import LANGUAGES, project_settings, recommendations, write_json
from environment import ROOT


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", choices=LANGUAGES)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    destination = args.destination.expanduser().resolve()
    template = ROOT / "templates" / args.language
    if destination.exists():
        parser.error("Destination already exists. Choose a new directory to avoid overwriting files.")
    if destination.is_relative_to(template):
        parser.error("Choose a destination outside the source template.")
    ignore = shutil.ignore_patterns(
        ".local", ".venv", "node_modules", "build", "target", "__pycache__", ".pytest_cache",
        ".ruff_cache", "*.egg-info", "coverage", ".coverage", "repository", ".DS_Store",
    )
    shutil.copytree(template, destination, ignore=ignore)
    shutil.copyfile(ROOT / ".gitignore", destination / ".gitignore")
    write_json(destination / ".vscode/settings.json", project_settings(args.language))
    write_json(destination / ".vscode/extensions.json", recommendations())
    print(f"Created: {destination}")


if __name__ == "__main__":
    main()
