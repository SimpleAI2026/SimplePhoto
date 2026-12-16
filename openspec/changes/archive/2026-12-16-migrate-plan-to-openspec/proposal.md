# Proposal

## Why

SimplePhoto 的计划仍散落在 `plan/` 的历史实施文档里，其中的 pin、体积上限、窗口形态和 patch 列表已落后于当前仓库；仓库也还没有 `openspec/` 根与可校验的现状 specs，新改动缺少统一的计划入口。把计划迁移到 OpenSpec，既保留历史内容，也让后续变更从真实基线出发。

## What Changes

- 初始化 `openspec/`（schema `spec-driven`，产物用简体中文），把当前可观察行为写成 `openspec/specs/` 下的能力基线：扩展外壳、构建发布、patch 工作流、品牌与 i18n、内置教程。
- 将 `plan/` 的 11 份文档原样移入本次变更归档的 `legacy/plan/`，移除根目录 `plan/`；历史文档不改写，已过时的内容在设计文档中说明。
- 在 `AGENTS.md` 加入「计划与变更（OpenSpec）」章节，更新根目录清单与仓库地图；同步修正 `README.md`、`README_ZH.md`、脚本注释中指向 `plan/` 的失效链接。
- **BREAKING**：`plan/` 不再是计划目录，新计划一律进入 `openspec/changes/`。

## Capabilities

### New Capabilities

- `extension-shell`: MV3 扩展外壳、编辑器宿主、窗口行为和打开/保存等平台语义。
- `build-pipeline`: 从钉住的 PhotoCraft submodule 构建编辑器、组装独立 Web 产物与扩展 zip，以及体积闸门。
- `patch-workflow`: 对上游 PhotoCraft 的 patch-only 修改、品牌资产注入与 pin 升级流程。
- `branding-i18n`: SimplePhoto 品牌资产、Help/About/splash/图标品牌化、顶栏语言选择与构建期语言目录。
- `bundled-tutorials`: Home › Learn 内置教程的章节与语言、嵌入面板/整页模式、主题与菜单让位行为。

### Modified Capabilities

（无）

## Impact

新增 `openspec/`；移除 `plan/`（内容归档到本次变更的 `legacy/plan/`）；修改 `AGENTS.md`、`README.md`、`README_ZH.md`、`extension/PLATFORM.md` 和两个脚本的注释。不修改产品代码或运行时行为。
