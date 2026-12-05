# VS Code 多语言开发配置

**简体中文** · [English](README.en.md)

同一个 VS Code 多根工作区包含 C/C++、Rust、Go、TypeScript/JavaScript、Python 和 Java 六个可运行模板。每个模板都提供格式化、静态检查、构建、调试和测试配置，也可以单独复制使用。

## 先决条件

三端都需要 VS Code、Python 3.10+（运行脚本）、Rustup 的稳定工具链、当前稳定版 Go、Node.js 22+ 和 uv。Python 模板通过 `.python-version` 使用 Python 3.12，uv 可以在首次同步时下载它。

| 平台 | 系统工具 |
| --- | --- |
| macOS | 安装 Xcode Command Line Tools（`xcode-select --install`），然后在终端配置 Homebrew。安装脚本会通过 Homebrew 补齐 LLVM、JDK 21、Maven、CMake 和 Ninja。 |
| Linux | Ubuntu 24.04 和 Debian 13 可通过 APT 补齐 C/C++ 工具链、LLVM、CMake、Ninja、JDK 21 和 Maven。其他发行版用各自的包管理器准备这些工具，并确保 `clang`、`clangd`、`clang-format`、`clang-tidy`、`cmake`、`ninja`、`javac`、`mvn` 在 `PATH`。 |
| Windows | 原生 PowerShell 即可运行脚本。安装 WinGet 和 Maven 3.9，并将 Maven 的 `bin` 加入 `PATH`。WinGet 可补齐 LLVM、JDK 21、CMake 和 Ninja。Windows x64 上，在 MSYS2 的 UCRT64 终端执行 `pacman -S --needed mingw-w64-ucrt-x86_64-gcc`，将该安装的 `ucrt64\bin` 加入 Windows 用户 `PATH`，供 Go race detector 和 C/C++ 构建使用。Rust 的 MSVC 工具链还需要 Visual Studio Build Tools 的 C++ 工作负载和 Windows SDK。 |

## 安装和打开

macOS 或 Linux：

```bash
bash scripts/setup.sh
bash scripts/open.sh
```

Windows PowerShell：

```powershell
py -3 scripts/dev.py setup
py -3 scripts/dev.py open
```

默认安装系统及语言配套工具、VS Code 推荐扩展和字体，并准备六个模板。APT 可能要求 `sudo`，WinGet 可能显示安装器的确认提示。也可以组合使用 `--tools`、`--extensions`、`--fonts` 和 `--projects` 运行选定步骤。

`open` 会重新探测本机工具，并用 `.local/polyglot.code-workspace` 打开六个项目。该文件保存当前机器的工具路径，随仓库移动后由脚本重新生成。也可直接在 VS Code 打开仓库根目录的 `polyglot.code-workspace`，使用 VS Code 已能从 `PATH` 找到的工具。首次打开时信任自己的工作区，等待扩展完成索引。

截至本版本，仓库包含 JetBrains Mono 2.304 的 Regular、Bold、Italic 和 Bold Italic 四个字重样式及其 SIL OFL 许可证。安装脚本从仓库复制字体到当前用户的字体目录，Windows 同时将字体注册到当前用户。若 VS Code 已在运行，重新启动即可刷新字体列表。 [上游版本](https://github.com/JetBrains/JetBrainsMono/releases/tag/v2.304) · [许可证](fonts/JetBrainsMono/OFL.txt)

## 开发功能

| 语言 | 语义与检查 | 构建 / 包管理 | 调试和测试 |
| --- | --- | --- | --- |
| C17 / C++20 | clangd、clang-format、clang-tidy、CMake 编译数据库 | CMake Presets + Ninja | CodeLLDB、CTest。macOS 和 Linux 还提供 ASan/UBSan 预设。 |
| Rust 2024 | rust-analyzer、Clippy、rustfmt | Cargo | CodeLLDB 自动查找 Cargo 产物，`cargo test` 和 CodeLens。 |
| Go | gopls、goimports、staticcheck、go vet | Go Modules | Delve、Go Test Explorer、race detector 和覆盖率。 |
| TS / JS | 工作区 TypeScript、严格类型检查、ESLint、Prettier | Node.js + npm lockfile | 内置 Node 调试器、Vitest Test Explorer 和 V8 覆盖率。 |
| Python 3.12 | Pylance strict、Ruff、Pyright CLI | uv + 项目独立 `.venv` | debugpy、pytest Test Explorer。 |
| Java 21 | Java 扩展包、Eclipse 格式化、Spotless | Maven，支持导入已有 Gradle Wrapper 项目 | Java Debugger、远程 JVM、Hot Code Replace 和 JUnit 5。 |

- `F5` 选择调试配置，可在源文件边栏设置断点。
- `Cmd+Shift+B`（macOS）或 `Ctrl+Shift+B`（Windows/Linux）运行默认构建。也可在命令面板执行 `Tasks: Run Test Task`。
- Testing 面板可运行和调试 CTest、Go、Vitest、pytest 和 JUnit 测试。Rust 使用 CodeLens 或 `Rust: test` 任务。
- 保存时按语言配置格式化和修复。`F2` 重命名，`F12` 跳转到定义，`Shift+F12` 查找引用。
- 如需 JetBrains 风格的 macOS 快捷键，通过 `Preferences: Open Keyboard Shortcuts (JSON)` 合并可选的映射。 [macOS 快捷键](config/keybindings.jetbrains-macos.json)

## 创建独立项目

```bash
python3 scripts/new-project.py rust ../my-rust-app
python3 scripts/new-project.py ts-js ../my-web-app
```

Windows 使用 `py -3 scripts/new-project.py` 加相同参数。语言可选 `c-cpp`、`rust`、`go`、`ts-js`、`python`、`java`，目标目录必须尚未创建。复制的项目带有自己的 `.vscode` 和 lockfile，可以独立打开。相应的工具需要在新项目的 VS Code `PATH` 上可用。

| 项目 | 首次执行 |
| --- | --- |
| C/C++ | `cmake --preset debug` |
| Rust | `cargo build --locked` |
| Go | `go mod tidy`。可用 `go install` 安装 `gopls`、`dlv`、`goimports` 和 `staticcheck`。 |
| TS/JS | `npm ci` |
| Python | `uv sync --locked` |
| Java | `mvn verify` |

新项目可以修改包名和项目名。Rust 的 Cargo 包名还出现在 `.vscode/launch.json` 的产物过滤条件中。Java 调试配置中的 `mainClass` 和 `projectName` 应与修改后的项目匹配。

## 检查与维护

```bash
bash scripts/doctor.sh
bash scripts/verify.sh
bash scripts/verify.sh python
python3 scripts/configure.py
```

Windows 使用 `py -3 scripts/dev.py doctor`、`py -3 scripts/dev.py verify [语言]` 和 `py -3 scripts/configure.py`。验收脚本运行实际的编译、静态检查和测试，报告保存在 `.local/reports/`。CMake 的编译数据库位于 `templates/c-cpp/build/debug/compile_commands.json`。迁移过含有旧构建缓存的目录时，可在 C/C++ 项目中运行 `cmake --fresh --preset debug`，Python 的 `.venv` 可由 `uv sync --locked` 重新创建。

- 编辑 `config/settings.json` 或 `config/languages/*.json` 后运行 `configure.py`，同步根配置、六个模板和工作区。任务与调试设置可直接编辑各模板的 `.vscode/tasks.json` 和 `.vscode/launch.json`。
- 命令 `code` 不在 `PATH` 时，可将 `CODE_BIN` 设为 VS Code CLI 的实际位置。有多个 JDK 时，可通过 `JAVA_HOME` 指定用于项目和 Maven 的 JDK 21，Java 扩展使用自带运行时启动语言服务器。
- Python 扩展曾保存过旧解释器时，执行 `Python: Select Interpreter`，选择 `.venv/bin/python`（macOS/Linux）或 `.venv/Scripts/python.exe`（Windows）。
- 最新版 VS Code 可通过 `TypeScript: Select TypeScript Version` 选择工作区版本。C/C++ 使用 clangd 提供语义检查，如同时启用 Microsoft C/C++ 扩展，可在此工作区禁用其 IntelliSense。

[VS Code 多根工作区](https://code.visualstudio.com/docs/editing/workspaces/multi-root-workspaces) · [CMake Tools](https://github.com/microsoft/vscode-cmake-tools/tree/main/docs) · [clangd](https://clangd.llvm.org/installation#project-setup) · [VS Code Go](https://github.com/golang/vscode-go/tree/master/docs) · [uv 项目工作流](https://docs.astral.sh/uv/guides/projects/) · [VS Code Java](https://code.visualstudio.com/docs/languages/java)
