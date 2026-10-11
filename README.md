# VS Code 多语言开发配置

这个目录将 C/C++、Rust、Go、TypeScript/JavaScript、Python 和 Java 组织成一个可以直接运行的多根工作区。目标是补齐接近 JetBrains 日常开发的能力：语义补全、跳转与重命名、参数提示、代码检查、格式化、构建任务、断点调试和测试。

自动安装脚本以当前 macOS Apple Silicon 环境为目标。工作区不修改原有 VS Code 用户设置、主题和快捷键。扩展安装到当前 VS Code 配置；LLVM、JDK 和 Maven 安装到 Homebrew。Go 工具、公共缓存、验收记录放在本目录的 `.local/`；项目依赖分别保存在模板的 `node_modules`、`.venv` 和 `.mvn/repository` 中。Java 的 Spotless 还会使用用户目录下的 `.m2` 下载格式化组件。

## 打开

```bash
cd vscode-dev-config
bash scripts/setup.sh
bash scripts/open.sh
```

也可以在 VS Code 中打开 `polyglot.code-workspace`。请打开工作区文件，而不是只打开外层目录：语言相关设置分别属于各个项目根目录。

第一次打开时，允许自己创建的工作区运行工具；等待 CMake、Rust、Go 和 Java 索引结束。Python 使用 `templates/python/.venv/bin/python`。TypeScript 使用模板内安装的 TypeScript；如果弹出选择提示，选择工作区版本。

## 已配置的能力

| 语言 | 语义与检查 | 构建 / 包管理 | 调试 | 测试 |
| --- | --- | --- | --- | --- |
| C17 / C++20 | clangd、clang-format、clang-tidy、真实编译数据库 | CMake Presets + Ninja | CodeLLDB | CTest；额外提供 ASan/UBSan 任务 |
| Rust 2024 | rust-analyzer、Clippy、rustfmt、宏展开、内联提示 | Cargo | CodeLLDB；自动查找 Cargo 产物 | cargo test；编辑器 CodeLens |
| Go | gopls、goimports、staticcheck、go vet | Go Modules | Delve | Go Test Explorer；race detector、覆盖率 |
| TS / JS | 工作区 TypeScript、严格类型检查、JS 的 JSDoc 检查、ESLint、Prettier | Node.js + npm lockfile | VS Code 内置 Node 调试器、源映射 | Vitest Test Explorer、V8 覆盖率 |
| Python 3.12 | Pylance strict、Ruff、Pyright CLI | uv + 项目独立 `.venv` | debugpy | pytest Test Explorer |
| Java 21 | Java 扩展包、重构、自动导入、Eclipse 格式化、Spotless | Maven；支持导入已有 Gradle Wrapper 项目 | Java Debugger、远程 JVM、Hot Code Replace | JUnit 5 + Java Test Runner |

编辑器与命令行检查使用同一套项目规则。Python 的类型诊断由 Pylance 展示，Pyright 用于命令行验收；没有同时启用两个 Python 类型语言服务器。C/C++ 只使用 clangd 作为语义提供者，CodeLLDB 负责调试。

这里没有把已有 TypeScript 预览扩展卸载；此工作区关闭实验性 tsgo，使用有 lockfile 的项目 TypeScript，减少正式编译与编辑器类型诊断不一致的问题。

## 常用操作

- `F5`：选择对应语言的调试配置；在源文件左侧设置断点。
- `Cmd+Shift+B`：选择项目的默认构建任务。
- `Cmd+Shift+P` → `Tasks: Run Test Task`：运行测试任务。
- 左侧 Testing 面板：运行或调试 CTest、Go、Vitest、pytest、JUnit 测试。Rust 的测试入口为 CodeLens 和 `Rust: test` 任务。
- 保存文件：执行格式化和该语言的修复 / 导入整理。自动保存关闭，避免检查与修改不断触发。
- `F2` 重命名、`F12` 跳转定义、`Shift+F12` 引用、`Cmd+.` 快速修复、`Cmd+P` 文件搜索、`Cmd+Shift+O` 文件结构。

`config/keybindings.jetbrains-macos.json` 是可选的 JetBrains 风格映射，例如 `Alt+Enter`、`Shift+F6`、`Cmd+B`。VS Code 不支持项目级快捷键，因而没有自动改写你的全局快捷键。需要时使用命令面板 `Preferences: Open Keyboard Shortcuts (JSON)`，合并这份数组中的条目。JetBrains 的双击 Shift 没有用普通 VS Code 快捷键强行模拟；文件搜索使用 `Cmd+P`，命令搜索使用 `Cmd+Shift+A`。

## 新建自己的项目

```bash
python3 scripts/new-project.py rust ../my-rust-app
python3 scripts/new-project.py c-cpp ../my-cpp-app
python3 scripts/new-project.py go ../my-go-app
python3 scripts/new-project.py ts-js ../my-node-app
python3 scripts/new-project.py python ../my-python-app
python3 scripts/new-project.py java ../my-java-app
```

目标目录必须不存在。脚本复制源代码、配置、lockfile 和 `.vscode`，跳过构建产物、虚拟环境和下载缓存；不会向已有项目覆盖文件。单独打开复制出的项目也会带有统一设置。

在新项目中准备依赖：

| 项目 | 第一次执行 |
| --- | --- |
| C/C++ | `cmake --preset debug` |
| Rust | `cargo build --locked` |
| Go | `go mod tidy` |
| TS/JS | `npm ci` |
| Python | `uv sync --locked` |
| Java | `mvn verify` |

新 Go 项目应修改 `go.mod` 中的 `example.com/go-starter`。Java 应修改 Maven 坐标和包名；Rust 修改包名后也要同步 `launch.json` 中的 Cargo 过滤条件。TS/JS 修改 `package.json` 的项目名。

编译器和工具路径根据当前机器生成；复制出的项目仍引用本配置目录下的 Go 工具。移动本目录、换电脑或升级 JDK/LLVM 后，重新运行 `python3 scripts/configure.py`，再复制模板。若应用到已有工程，请先阅读并合并对应配置，保留该工程自己的构建与测试规则。

## 安装、更新与验收

```bash
bash scripts/setup.sh                 # 全部安装和初始化
bash scripts/setup.sh --tools         # 只补齐工具并刷新路径
bash scripts/setup.sh --extensions    # 只安装推荐扩展并刷新路径
bash scripts/setup.sh --projects      # 只准备模板依赖并刷新路径
bash scripts/doctor.sh                # 保存工具版本，检查缺项
bash scripts/verify.sh                # 六类语言全部验收
bash scripts/verify.sh python         # 也可指定 c-cpp/rust/go/ts-js/python/java
```

模板已包含经过验收的 npm / uv / Cargo lockfile；`--projects` 按 lockfile 安装，不自动升级 TS/JS 和 Python 项目依赖。TypeScript 固定为 6.0.3，与 `typescript-eslint` 的支持范围匹配。日常安装 TS/JS 用 `npm ci`，Python 用 `uv sync --locked`，Rust 用 `cargo build --locked`。Go 工具安装时解析 `@latest`，实际版本由 `doctor.sh` 记录。Java 构建插件和 JUnit 版本在 `pom.xml` 中固定。

验收日志位于 `.local/reports/verification.txt`。它验证编译、类型检查、格式、静态分析和真实测试，不等同于自动点击验证所有编辑器功能。首次使用时可以在各语言的 `main` 中设置断点并按 `F5`，检查 Variables / Watch / Call Stack；测试调试入口见各项目 `launch.json`。

## 目录

```text
vscode-dev-config/
  polyglot.code-workspace      # 主入口
  config/
    settings.json             # 统一体验
    extensions.json           # 扩展清单
    languages/                # 每种语言的设置来源
    keybindings.jetbrains-macos.json
  scripts/                    # 安装、生成、创建项目与验收
  templates/                  # 六个完整的示例工程
  .local/                     # 工具、缓存、版本与验收记录，忽略提交
```

需要长期修改时，编辑 `config/settings.json` 或 `config/languages/*.json`，然后运行 `configure.py`。生成的 `settings.json` 会被重建；修改任务和调试配置可以直接编辑模板内的 `tasks.json` 和 `launch.json`。

## 使用边界和排错

- VS Code 的语义能力由各语言服务器提供。复杂跨语言重构、IntelliJ 的框架模型、CLion 的全部分析功能和 PyCharm 的部分专业工具并不会因为安装扩展就完全相同。此套配置覆盖日常编辑、诊断、构建、测试与调试。
- Java 的 Gradle 支持针对已有项目的 `./gradlew`；此套 Java 示例采用 Maven。没有额外安装一个全局 Gradle 版本，也没有生成未验证的 Gradle 示例。
- C/C++ 编译器采用 Xcode 的 Apple Clang，clangd/clang-format/clang-tidy 采用 Homebrew LLVM。`build/debug/compile_commands.json` 由 CMake 生成；不要手写头文件搜索路径。切换到其他编译目录时，同步 clangd 的 `--compile-commands-dir`。
- 如果已有 C/C++ 扩展 `ms-vscode.cpptools`，在本工作区禁用其 IntelliSense，避免与 clangd 同时给出语义诊断。当前机器没有安装该扩展。
- 如果 Python 选中了旧解释器，用 `Python: Select Interpreter` 选择 `.venv/bin/python`，并重新发现测试。
- 如果 Java 没索引，先运行 `doctor.sh` 检查 JDK，再执行 `Java: Clean Java Language Server Workspace`。项目 JDK 与语言服务器 JDK 均在生成配置中明确指定。
- 如果终端找不到 Go 工具，重新打开工作区或新建终端；`go.alternateTools` 也配置了绝对路径。不要依赖桌面启动的 VS Code 恰好继承 shell 的 PATH。
- Rust 已安装的工具链保持不变；脚本只补齐组件。生产工程建议自行固定 `rust-toolchain.toml`，根据实际 MSRV 选版本。
- 自动安装依赖当前机器已有 Homebrew、Xcode、Rust、Go、Node.js、uv 和 Python；迁移至空白机器时，先安装这些基础工具。此套脚本会补齐 LLVM、JDK 21、Maven 和语言配套工具。

## 官方参考

- [VS Code 多根工作区](https://code.visualstudio.com/docs/editing/workspaces/multi-root-workspaces)
- [CMake Tools 文档](https://github.com/microsoft/vscode-cmake-tools/tree/main/docs)
- [clangd 项目设置](https://clangd.llvm.org/installation#project-setup)
- [CodeLLDB 手册](https://github.com/vadimcn/codelldb/blob/master/MANUAL.md)
- [rust-analyzer 配置](https://rust-analyzer.github.io/book/configuration.html)
- [VS Code Go 文档](https://github.com/golang/vscode-go/tree/master/docs)
- [VS Code Node.js 调试](https://code.visualstudio.com/docs/nodejs/nodejs-debugging)
- [Vitest 编辑器集成](https://vitest.dev/guide/ide)
- [uv 项目工作流](https://docs.astral.sh/uv/guides/projects/)
- [Ruff 编辑器配置](https://docs.astral.sh/ruff/editors/settings/)
- [VS Code Java](https://code.visualstudio.com/docs/languages/java)
