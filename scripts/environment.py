"""Discover local tools and build the environment shared by setup and VS Code."""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / ".local"
CACHE_PATHS = {
    "GOBIN": "bin",
    "GOPATH": "go",
    "GOCACHE": "cache/go-build",
    "STATICCHECK_CACHE": "cache/staticcheck",
    "UV_CACHE_DIR": "cache/uv",
    "npm_config_cache": "cache/npm",
    "CARGO_TARGET_DIR": "cache/cargo-target",
}


class Toolchain:
    def __init__(self) -> None:
        self.terminal_platform = {"darwin": "osx", "win32": "windows"}.get(sys.platform, "linux")
        self.env = os.environ.copy()
        self.env.update({key: str(LOCAL / path) for key, path in CACHE_PATHS.items()})
        (LOCAL / "bin").mkdir(parents=True, exist_ok=True)
        cargo_home = Path(self.env.get("CARGO_HOME") or Path.home() / ".cargo")
        paths = [LOCAL / "bin", cargo_home / "bin"]
        if sys.platform == "darwin":
            paths.extend(prefix / "bin" for name in ("llvm", "node@24", "maven")
                         if (prefix := self.brew_prefix(name)))
        elif sys.platform == "win32":
            paths.extend(Path(entry) for entry in self.env.get("PATH", "").split(os.pathsep) if entry)
            paths.extend(self.windows_paths())
            if program_files := self.env.get("ProgramFiles"):
                paths.extend(Path(program_files) / tool / "bin" for tool in ("LLVM", "CMake"))
            if local_app_data := self.env.get("LOCALAPPDATA"):
                paths.append(Path(local_app_data) / "Microsoft/WinGet/Links")
        self.prepend_path(paths)
        if sys.platform == "win32" and self.which("gcc") and self.which("g++"):
            self.env.setdefault("CC", "gcc")
            self.env.setdefault("CXX", "g++")
        self.java_home = self.find_java()
        if self.java_home:
            self.env["JAVA_HOME"] = str(self.java_home)
            self.prepend_path([self.java_home / "bin"])
        keys = (*CACHE_PATHS, "PATH", "CC", "CXX", "CGO_ENABLED")
        if self.java_home:
            keys += ("JAVA_HOME",)
        self.workspace_env = {key: self.env[key] for key in keys if key in self.env}

    def prepend_path(self, paths: list[Path]) -> None:
        entries = [str(path) for path in paths if path.is_dir()]
        entries.extend(self.env.get("PATH", "").split(os.pathsep))
        self.env["PATH"] = os.pathsep.join(dict.fromkeys(entry for entry in entries if entry))

    def which(self, command: str) -> str | None:
        return shutil.which(command, path=self.env.get("PATH"))

    def output(self, command: str, *args: str) -> str:
        if path := self.which(command):
            result = subprocess.run(
                [path, *args], env=self.env, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, errors="replace", check=False,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        return ""

    def brew_prefix(self, formula: str) -> Path | None:
        output = self.output("brew", "--prefix", formula)
        candidate = Path(output)
        return candidate if candidate.is_absolute() and candidate.is_dir() else None

    @staticmethod
    def windows_paths() -> list[Path]:
        import winreg

        paths = []
        for hive, key in ((winreg.HKEY_CURRENT_USER, "Environment"), (
            winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
        )):
            try:
                with winreg.OpenKey(hive, key) as handle:
                    path, _ = winreg.QueryValueEx(handle, "Path")
                paths.extend(Path(item) for item in os.path.expandvars(path).split(os.pathsep) if item)
            except FileNotFoundError:
                continue
        # Installers update the registry before running shells receive the new PATH.
        return paths

    def find_java(self) -> Path | None:
        candidates = []
        if home := self.env.get("JAVA_HOME"):
            candidates.append(Path(home).expanduser())
        if sys.platform == "darwin":
            if prefix := self.brew_prefix("openjdk@21"):
                candidates.append(prefix / "libexec/openjdk.jdk/Contents/Home")
            if home := self.output("/usr/libexec/java_home", "-v", "21"):
                candidates.append(Path(home))
        elif sys.platform == "win32":
            for name in ("ProgramW6432", "ProgramFiles"):
                if folder := self.env.get(name):
                    for vendor in ("Microsoft", "Eclipse Adoptium", "Java"):
                        candidates.extend(sorted((Path(folder) / vendor).glob("jdk-21*"), reverse=True))
        elif sys.platform.startswith("linux"):
            compilers = self.output("update-alternatives", "--list", "javac")
            candidates.extend(Path(path).resolve().parent.parent for path in compilers.splitlines())
        if compiler := self.which("javac"):
            candidates.insert(1 if self.env.get("JAVA_HOME") else 0, Path(compiler).resolve().parent.parent)
        executable = "javac.exe" if sys.platform == "win32" else "javac"
        for candidate in dict.fromkeys(candidates):
            path = candidate.absolute() / "bin" / executable
            if re.match(r"javac 21(?:\.|\s|$)", self.output(str(path), "-version")):
                return path.parent.parent
        return None

    @property
    def compiler_drivers(self) -> list[str]:
        names = [self.env.get("CC", "clang"), self.env.get("CXX", "clang++"), "gcc", "g++"]
        paths = [Path(path) for name in names if (path := self.which(name))]
        if sys.platform == "darwin":
            for name in ("clang", "clang++"):
                if path := self.output("xcrun", "--find", name):
                    paths.append(Path(path))
        return list(dict.fromkeys(path.absolute().as_posix() for path in paths))

    def code_cli(self) -> list[str]:
        override = self.env.get("CODE_BIN")
        if override:
            if path := self.which(override):
                return [path]
            raise FileNotFoundError(f"CODE_BIN is not executable: {override}")
        if path := self.which("code"):
            return [path]
        candidates = []
        if sys.platform == "darwin":
            candidates = [root / "Visual Studio Code.app/Contents/Resources/app/bin/code"
                          for root in (Path.home() / "Applications", Path("/Applications"))]
        elif sys.platform == "win32":
            candidates = [Path(folder) / suffix / "Microsoft VS Code/bin/code.cmd"
                          for key, suffix in (("LOCALAPPDATA", "Programs"), ("ProgramFiles", ""))
                          if (folder := self.env.get(key))]
        for candidate in candidates:
            if path := self.which(str(candidate)):
                return [path]
        raise FileNotFoundError("VS Code CLI unavailable. Add 'code' to PATH or set CODE_BIN.")

    def code(self, *args: str, **kwargs) -> subprocess.CompletedProcess:
        command = self.code_cli()
        env = self.env
        if sys.platform == "win32" and Path(command[0]).suffix.lower() in (".cmd", ".bat"):
            # Invoke the bundled CLI directly so cmd.exe cannot expand characters in workspace paths.
            install = Path(command[0]).parent.parent
            executable = install / "Code.exe"
            cli = install / "resources/app/out/cli.js"
            if executable.is_file() and cli.is_file():
                command = [str(executable), str(cli)]
                env = {**env, "ELECTRON_RUN_AS_NODE": "1"}
        return subprocess.run([*command, *args], env=env, **kwargs)

    def run(self, *args: str, cwd: Path = ROOT, **kwargs) -> subprocess.CompletedProcess:
        command, *arguments = args
        path = self.which(command)
        if not path:
            raise FileNotFoundError(f"Command unavailable: {command}")
        return subprocess.run([path, *arguments], cwd=cwd, env=self.env, **kwargs)
