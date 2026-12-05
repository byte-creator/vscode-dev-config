# VS Code Polyglot Development Configuration

[简体中文](README.md) · **English**

This VS Code multi-root workspace includes six working templates for C/C++, Rust, Go, TypeScript/JavaScript, Python, and Java. Each template includes formatting, static analysis, build, debug, and test configurations and can be copied into a standalone project.

## Prerequisites

All platforms need VS Code, Python 3.10+ for the scripts, a stable Rust toolchain through Rustup, the current stable Go release, Node.js 22+, and uv. The Python template pins Python 3.12 in `.python-version`. uv can download it on the first sync.

| Platform | System tools |
| --- | --- |
| macOS | Install the Xcode Command Line Tools with `xcode-select --install` and make Homebrew available in the terminal. Setup uses Homebrew to fill in LLVM, JDK 21, Maven, CMake, and Ninja. |
| Linux | On Ubuntu 24.04 and Debian 13, setup can use APT to install the C/C++ toolchain, LLVM, CMake, Ninja, JDK 21, and Maven. On other distributions, use the system package manager and put `clang`, `clangd`, `clang-format`, `clang-tidy`, `cmake`, `ninja`, `javac`, and `mvn` on `PATH`. |
| Windows | Run the scripts in native PowerShell. Install WinGet and Maven 3.9, and add Maven's `bin` directory to `PATH`. Setup can use WinGet for LLVM, JDK 21, CMake, and Ninja. On Windows x64, run `pacman -S --needed mingw-w64-ucrt-x86_64-gcc` in the MSYS2 UCRT64 shell, then add that installation's `ucrt64\bin` to your Windows user `PATH` for the Go race detector and C/C++ builds. The Rust MSVC toolchain also needs the Visual Studio Build Tools C++ workload and a Windows SDK. |

## Install and open

On macOS or Linux, run the Bash entry points.

```bash
bash scripts/setup.sh
bash scripts/open.sh
```

On Windows, run the Python entry point in PowerShell.

```powershell
py -3 scripts/dev.py setup
py -3 scripts/dev.py open
```

Setup installs missing system and language tools, recommended VS Code extensions, and fonts, and prepares all six templates. APT may prompt for `sudo`, and WinGet may display installer prompts. Pass `--tools`, `--extensions`, `--fonts`, or `--projects` in any combination to run selected steps.

The `open` command rediscovers local tools and opens `.local/polyglot.code-workspace`. That file holds paths for the current machine and is regenerated after moving the checkout. You can also open the repository's `polyglot.code-workspace` directly to use the tools already available to VS Code on `PATH`. On the first launch, trust your own workspace and let the extensions finish indexing.

The repository includes JetBrains Mono 2.304 in Regular, Bold, Italic, and Bold Italic under the SIL Open Font License. Setup copies these files into your user font directory and registers them for your Windows account. Restart an open VS Code session to refresh its font list. [Upstream release](https://github.com/JetBrains/JetBrainsMono/releases/tag/v2.304) · [License](fonts/JetBrainsMono/OFL.txt)

## Development features

| Language | Language services and checks | Build and packages | Debug and test |
| --- | --- | --- | --- |
| C17 / C++20 | clangd, clang-format, clang-tidy, CMake compilation database | CMake Presets and Ninja | CodeLLDB and CTest. macOS and Linux also have ASan/UBSan presets. |
| Rust 2024 | rust-analyzer, Clippy, rustfmt | Cargo | CodeLLDB locates Cargo artifacts, and tests run through `cargo test` and CodeLens. |
| Go | gopls, goimports, staticcheck, go vet | Go Modules | Delve, Go Test Explorer, race detection, and coverage. |
| TS / JS | Workspace TypeScript, strict type checking, ESLint, Prettier | Node.js with an npm lockfile | Built-in Node debugger, Vitest Test Explorer, and V8 coverage. |
| Python 3.12 | Pylance strict mode, Ruff, Pyright CLI | uv and a project `.venv` | debugpy and pytest Test Explorer. |
| Java 21 | Java Extension Pack, Eclipse formatting, Spotless | Maven with support for importing existing Gradle Wrapper projects | Java Debugger, remote JVM attach, Hot Code Replace, and JUnit 5. |

- Press `F5` to pick a debug configuration. Click in the editor gutter to add breakpoints.
- Use `Cmd+Shift+B` on macOS or `Ctrl+Shift+B` on Windows/Linux for the default build. The Command Palette also provides `Tasks: Run Test Task`.
- Use the Testing view to run and debug CTest, Go, Vitest, pytest, and JUnit tests. For Rust, use CodeLens or the `Rust: test` task.
- Saving formats and fixes code according to the language settings. Use `F2` to rename, `F12` to go to definition, and `Shift+F12` to find references.
- To use JetBrains-style shortcuts on macOS, merge the optional bindings through `Preferences: Open Keyboard Shortcuts (JSON)`. [macOS keybindings](config/keybindings.jetbrains-macos.json)

## Create a standalone project

```bash
python3 scripts/new-project.py rust ../my-rust-app
python3 scripts/new-project.py ts-js ../my-web-app
```

On Windows, use `py -3 scripts/new-project.py` with the same arguments. Choose `c-cpp`, `rust`, `go`, `ts-js`, `python`, or `java` and a destination that does not exist yet. The copy includes its own `.vscode` and lockfiles. Open the copy directly with the required tools on VS Code's `PATH`.

| Project | First command |
| --- | --- |
| C/C++ | `cmake --preset debug` |
| Rust | `cargo build --locked` |
| Go | `go mod tidy`. Use `go install` to install `gopls`, `dlv`, `goimports`, and `staticcheck` as needed. |
| TS/JS | `npm ci` |
| Python | `uv sync --locked` |
| Java | `mvn verify` |

When renaming a Rust package, update the Cargo artifact filter in `.vscode/launch.json`. For Java, update `mainClass` and `projectName` in the launch configuration to match the new project.

## Verify and maintain

```bash
bash scripts/doctor.sh
bash scripts/verify.sh
bash scripts/verify.sh python
python3 scripts/configure.py
```

On Windows, use `py -3 scripts/dev.py doctor`, `py -3 scripts/dev.py verify [language]`, and `py -3 scripts/configure.py`. Verification runs real builds, static checks, and tests and writes reports under `.local/reports/`. CMake generates the compilation database at `templates/c-cpp/build/debug/compile_commands.json`. After moving a checkout with old build caches, run `cmake --fresh --preset debug` from the C/C++ project. Python's `.venv` can be recreated with `uv sync --locked`.

- Edit `config/settings.json` or `config/languages/*.json` and run `configure.py` to update the root settings, six templates, and workspace. Edit task or debug definitions in the template's `.vscode/tasks.json` and `.vscode/launch.json`.
- If `code` is unavailable on `PATH`, set `CODE_BIN` to the path of the VS Code CLI. With multiple JDKs, set `JAVA_HOME` to the JDK 21 used for the project and Maven. The Java extension uses its bundled runtime to start the language server.
- If the Python extension remembers an old interpreter, run `Python: Select Interpreter` and choose `.venv/bin/python` on macOS/Linux or `.venv/Scripts/python.exe` on Windows.
- Use `TypeScript: Select TypeScript Version` to select the workspace version. C/C++ uses clangd for language services. If you also enable Microsoft's C/C++ extension, you can disable its IntelliSense for this workspace.

[VS Code multi-root workspaces](https://code.visualstudio.com/docs/editing/workspaces/multi-root-workspaces) · [CMake Tools](https://github.com/microsoft/vscode-cmake-tools/tree/main/docs) · [clangd](https://clangd.llvm.org/installation#project-setup) · [VS Code Go](https://github.com/golang/vscode-go/tree/master/docs) · [uv project workflow](https://docs.astral.sh/uv/guides/projects/) · [VS Code Java](https://code.visualstudio.com/docs/languages/java)
