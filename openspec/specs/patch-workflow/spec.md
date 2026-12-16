# patch-workflow Specification

## Purpose

定义 SimplePhoto 修改上游 PhotoCraft 的 patch-only 工作流：改动来源、应用与验证、品牌资产注入和 pin 升级，确保子模块工作区永远不是长期真相源。

## Requirements

### Requirement: 上游改动只来自 patch

对 `thirdparty/photocraft` 的永久改动 SHALL 只以编号 `patches/NNNN-short-description.patch` 存在并按文件名顺序应用；SHALL NOT 把子模块工作区改动留在子模块提交里，父仓库 SHALL 只记录 patch 文件与钉住的 gitlink。

#### Scenario: 从干净 pin 应用整个序列

- **WHEN** 子模块位于钉住的提交并运行 `./scripts/apply-patches.sh`
- **THEN** 所有 patch 按文件名顺序应用成功，子模块 `status` 只显示这些 patch 带来的改动

#### Scenario: 父仓库不提交子模块工作区

- **WHEN** 检查父仓库某次提交的变更内容
- **THEN** 其中是 `patches/*.patch`、脚本与 gitlink，而不是 `thirdparty/photocraft` 的文件内容

### Requirement: 应用脚本先复位再应用

`scripts/apply-patches.sh` SHALL 在确认 HEAD 等于 pin 后 hard reset 并清理未跟踪文件，再逐个执行 `git apply --check` 与 `git apply`；没有任何 patch 时 SHALL 作为 no-op 成功退出，并在成功后提示运行 `scripts/apply-branding-assets.sh`。

#### Scenario: 重复应用得到一致结果

- **WHEN** 连续两次运行 `./scripts/apply-patches.sh`
- **THEN** 两次都从 pin 开始应用同一序列并成功，没有“文件已存在”冲突

#### Scenario: 空 patch 目录

- **WHEN** `patches/` 下没有任何 `*.patch`
- **THEN** 脚本成功退出并说明没有 patch 可应用

### Requirement: 新 patch 以临时 commit 为基线

生成新 patch SHALL 以子模块内的临时本地 commit 作为先前 patch 的基线，通过 `git add -A` 与 `git diff --cached` 捕获本次改动（包括新增文件）；生成后 SHALL 把子模块 reset 到 pin、清理并重新应用整个序列验证；临时 commit 不得推送或合并。

#### Scenario: 新 patch 只包含本次改动

- **WHEN** 先前的 patch 已应用到工作区，再以临时 commit 为基线生成新 patch
- **THEN** 新 patch 只包含本次改动与新增文件，能应用在先前 patch 之后

#### Scenario: 生成后验证序列

- **WHEN** 新 patch 生成后执行 reset、clean 与 `./scripts/apply-patches.sh`
- **THEN** 整个 patch 序列仍然应用成功

### Requirement: patch 排除生成物和本地文件

patch SHALL NOT 包含 `target/`、`dist/`、`corpus/`、`plan/`、`log/`、品牌 PNG、生成的编辑器资源或子模块临时 commit。

#### Scenario: 检查 patch 路径

- **WHEN** 检查 patch 中的文件路径
- **THEN** 没有构建产物、本地笔记目录、品牌 PNG 或生成资源

### Requirement: patch 的允许范围

patch SHALL 仅用于扩展集成确需的编辑器行为变化（平台桥、web 壳修复）或 SimplePhoto 的 UI chrome（语言选择、Help/About/splash 品牌、顶栏图标）；仅涉及扩展壳、manifest、扩展图标或欢迎页的改动 SHALL 留在根仓库。

#### Scenario: 扩展壳改动不改上游

- **WHEN** 改动只涉及 `extension/manifest.json`、`extension/background.js`、`extension/icons/` 或 `extension/welcome.html`
- **THEN** 不新增或修改 `patches/*.patch`，也不改动 `thirdparty/photocraft`

### Requirement: 品牌图标由脚本注入

顶栏品牌图标 SHALL 由 `scripts/apply-branding-assets.sh` 在应用 patch 后从 `branding/simplephoto-app-128.png` 复制到子模块的 `assets/app-icon/hicolor/128x128/apps/ai.storyteller.photocraft.png`，不得以二进制 patch 或子模块提交记录。

#### Scenario: 应用 patch 后注入图标

- **WHEN** 执行 `./scripts/apply-patches.sh` 后运行 `./scripts/apply-branding-assets.sh`
- **THEN** 子模块目标 PNG 被替换为 SimplePhoto 图标，`patches/` 中没有二进制图标 patch

#### Scenario: 重置后需要重新注入

- **WHEN** 子模块被 reset 或重新 bootstrap 后构建
- **THEN** 需要再次运行品牌资产脚本，且随后重新构建 WASM 才能更新内嵌图标

### Requirement: 升级 pin 时整体刷新

升级 PhotoCraft pin SHALL 检出新的提交、重放或刷新全部 patch、更新构建脚本与文档里的 pin 字符串，并在同一次父仓库提交中记录新的 gitlink 与刷新后的 patch 序列。

#### Scenario: 在新提交上刷新 patch

- **WHEN** 子模块检出新的 PhotoCraft 提交并完成 patch 重放
- **THEN** 所有 patch 可干净应用，pin 字符串与 gitlink 一致

#### Scenario: pin 未同步时构建拦截

- **WHEN** 子模块 HEAD 与脚本中的 pin 不一致
- **THEN** `apply-patches.sh` 拒绝继续，直到 pin 被同步更新
