# build-pipeline Specification

## Purpose

定义 SimplePhoto 从钉住的 PhotoCraft submodule 到扩展与独立 Web 产物的可复现构建流程，包括入口脚本、生成物边界与体积闸门。

## Requirements

### Requirement: 构建使用钉住的子模块

构建 SHALL 使用 `thirdparty/photocraft` submodule 并钉在脚本声明的提交；bootstrap SHALL 初始化子模块、检出钉住的提交并验证 HEAD；`apply-patches.sh` SHALL 在 HEAD 不等于 pin 时拒绝执行。

#### Scenario: 首次引导到钉住提交

- **WHEN** 在干净克隆上运行 `./scripts/bootstrap-submodule.sh`
- **THEN** 子模块被检出到声明的提交，脚本打印并验证该 HEAD

#### Scenario: 子模块基线错误

- **WHEN** `thirdparty/photocraft` 的 HEAD 与 pin 不一致时运行 `./scripts/apply-patches.sh`
- **THEN** 脚本报错并非零退出，不应用任何 patch

### Requirement: 统一构建入口

`./build.sh` SHALL 作为构建入口：默认目标完成引导、应用 patch、注入品牌资产、构建同步编辑器并打包扩展 zip；`web` 目标只构建编辑器与独立 Web 产物；`--skip-apply` 复用当前子模块工作区，`--skip-build` 复用现有 trunk 输出。

#### Scenario: 默认构建

- **WHEN** 运行 `./build.sh` 且工具链可用
- **THEN** 依次完成 patch 应用、品牌资产注入、编辑器构建同步和扩展 zip 打包

#### Scenario: 只构建 Web 产物

- **WHEN** 运行 `./build.sh web`
- **THEN** 生成 `dist/web/` 与 `extension/editor/`，不生成扩展 zip

### Requirement: 编辑器构建与同步

`scripts/build-web-assets.sh` SHALL 用 `trunk build --release` 构建 `apps/photocraft-web`（`--skip-build` 复用现有输出），拒绝包含根绝对 URL 的 `index.html`，把产物同步到 `extension/editor/`，并写出含 `photocraft_sha`、`built_at`、`source` 的 `BUILD_INFO.txt`。

#### Scenario: 构建同步成功

- **WHEN** 运行 `./scripts/build-web-assets.sh`
- **THEN** `extension/editor/index.html`、glue JS 与 `*_bg.wasm` 存在，`BUILD_INFO.txt` 记录钉住的 PhotoCraft SHA

#### Scenario: 检测到根绝对 URL

- **WHEN** Trunk 产物 `index.html` 含 `src="/…"` 或 `href="/…"` 形式的根绝对引用
- **THEN** 脚本报错并非零退出

### Requirement: 内联启动脚本外链化

编辑器同步后 SHALL 把 `index.html` 中的内联 module 启动脚本抽取为外链 `trunk-boot.js`（多个时为 `trunk-boot-N.js`）；若抽取后仍残留内联 `<script>`，构建 SHALL 失败。

#### Scenario: 满足 MV3 CSP

- **WHEN** 构建完成并检查 `extension/editor/index.html`
- **THEN** 启动脚本通过 `<script type="module" src="./trunk-boot.js">` 加载，页面没有内联脚本

#### Scenario: 抽取失败时终止

- **WHEN** 抽取后 `index.html` 仍含带正文的内联脚本
- **THEN** 脚本输出错误并非零退出

### Requirement: 独立 Web 产物

`scripts/assemble-web-dist.sh` SHALL 在 `dist/web/` 组装 `editor/`、`tutorials/`、`samples/` 和重定向到 `./editor/index.html` 的 `index.html`，并附带 PhotoCraft 的 `LICENSE-PHOTCRAFT-MIT` 与 `NOTICE-PHOTCRAFT`。

#### Scenario: 组装独立 Web 站

- **WHEN** 编辑器已构建并组装 `dist/web/`
- **THEN** `dist/web/index.html` 重定向到编辑器，`dist/web/editor/`、`tutorials/`、`samples/` 与许可文件都存在

### Requirement: 扩展打包

`scripts/package-extension.sh` SHALL 使用 `extension/manifest.json` 的版本生成 `dist/simplephoto-extension-<version>.zip`；打包前 SHALL 同步编辑器（`--skip-build` 复用）、执行体积闸门、排除 `.DS_Store`、`.gitkeep` 与 `.trunk-lock`，并加入 `LICENSE-PHOTCRAFT-MIT` 与 `NOTICE-PHOTCRAFT`。

#### Scenario: 生成扩展 zip

- **WHEN** 运行 `./scripts/package-extension.sh`
- **THEN** `dist/simplephoto-extension-<version>.zip` 生成，解压后含扩展文件与两份 PhotoCraft 许可/归属文件

#### Scenario: 复用现有构建

- **WHEN** 已有 `extension/editor/` 并运行 `./scripts/package-extension.sh --skip-build`
- **THEN** 不重新运行 trunk，只同步现有输出并打包

### Requirement: 体积闸门

`scripts/check-extension-size.sh` SHALL 要求 `extension/editor/` 恰好有一个 `*_bg.wasm`，wasm 不超过 96 MiB，且 `dist/simplephoto-extension-*.zip` 每个不超过 64 MiB；任一超限 SHALL 非零退出。

#### Scenario: 产物在预算内

- **WHEN** wasm 与所有扩展 zip 都在预算内
- **THEN** 脚本打印 `OK` 并以 0 退出

#### Scenario: 产物超预算

- **WHEN** wasm 超过 96 MiB 或任一 zip 超过 64 MiB
- **THEN** 脚本输出错误并以非零退出

### Requirement: 生成物不手工编辑

`extension/editor/` 与 `dist/` SHALL 是构建产物并被 gitignore；教程生成页 `extension/tutorials/<lang>/*.html` SHALL 从 `tutorials/src/` 通过构建脚本重新生成，而不是手工修改。

#### Scenario: 构建产物不进入版本库

- **WHEN** 检查 `.gitignore` 或对 `extension/editor/index.html`、`dist/` 运行 `git check-ignore`
- **THEN** 这些构建产物均被忽略

#### Scenario: 修改教程后重新生成

- **WHEN** 修改 `tutorials/src/<lang>/` 下的章节源文件
- **THEN** 运行 `./scripts/build-tutorials.py` 重生成 `extension/tutorials/<lang>/*.html`
