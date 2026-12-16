# Design

## Context

仓库此前没有 `openspec/` 根，`plan/` 下 11 份受版本控制的文档（`00-analysis.md` 至 `08-i18n-branding-logo.md`、`README.md`、`patches.md`）是 v0 与 post-v0 的历史实施计划。它们描述的是当时的快照，和当前树已有多处出入：

- 计划里的 PhotoCraft pin 是 `287352bf…`，当前是 `38e8bb8f…`，patch 系列也已从 0001–0002 增长到 0006。
- 计划写的是全标签页编辑器；当前 `background.js` 用独立 1280×800 窗口打开，并在无深链时聚焦已有窗口。
- 计划/早期脚本写的 wasm/zip 软预算为 32/35 MiB；当前体积闸门是 80/48 MiB。
- `plan/08` 记录为“下一里程碑”，但其语言选择器与品牌化早已实现，之后又增加了内置教程、Home 样张、独立 Web 产物与 `craft-i18n` 语言目录。

因此迁移不能简单照抄计划文字作为现状需求；需要以当前代码、脚本和文档为准重写可校验的 specs，同时原样保留历史计划。

## Goals / Non-Goals

**Goals:**

- 在仓库根建立 OpenSpec（`spec-driven`、简体中文产物）并写入与实际行为一致的 `openspec/specs/` 基线。
- 历史 `plan/` 内容零丢失、可在 OpenSpec 归档中查阅。
- `AGENTS.md` 明确新计划入口；README 与脚本注释不再指向已删除路径。

**Non-Goals:**

- 不修改任何应用代码、脚本行为、manifest、patch 或 submodule。
- 不把 11 份历史文档逐一改写成 11 个 change，也不重写历史计划的结论。
- 不执行 `git add`、`git commit` 或改动已有未提交修改。

## Decisions

- **repo-local 根、`--tools none`**：`openspec init` 只生成 `openspec/` 与 `config.yaml`。OpenSpec 技能由代理环境提供，本次不生成项目级工具文件，避免额外未请求的文件；替代方案是 `--tools all` 生成各类技能目录，超出本次范围。
- **用一个迁移 change 建立全部能力基线**：`migrate-plan-to-openspec` 用 `ADDED Requirements` 建立五个能力。旧计划已经完成且部分过时，逐个建 change 会产生一批任务已完成但内容失真的计划；用一个 change 能从当前树统一核对。替代方案（每个里程碑一个 change）被放弃。
- **specs 从当前行为重新推导**：能力边界按可观察行为划分（扩展外壳、构建发布、patch 工作流、品牌与 i18n、内置教程），不按旧文件编号划分。现状事实来自 `extension/`、`scripts/`、`patches/`、`AGENTS.md`、README 与教程源文件，而不是旧计划的数字。替代方案（照搬 `plan/` 文本）会把错误 pin 和预算写进基线。
- **历史文档移入归档 change 的 `legacy/plan/`**：原文不改地随本次 change 一起归档，所有历史内容仍在 `openspec/` 内；README 链接改指向归档路径。替代方案（放到 `docs/archive/plan/`）会把“迁移到 OpenSpec”变成迁移到 docs，因此不采用。
- **保留 delta specs 而非 `skip_specs`**：本次虽然以文档整理为主，但产物之一是首次建立现状 specs，因此五个能力都写 delta 并在归档时合入 `openspec/specs/`。之后的纯文档/工具变更才可以按 AGENTS.md 设 `skip_specs: true`。
- **配置只写仓库级约束**：`openspec/config.yaml` 的 `context` 记录 SimplePhoto 是 PhotoCraft 的 MV3 壳、上游只通过 patch 修改、产物用中文、`plan/` 停用等代理无法自动推断的信息；不复述可从代码读到的细节。

## Risks / Trade-offs

- [specs 提炼时遗漏旧计划中的理由] → 保留原文档，设计文档记录主要漂移点；需要细节时直接查 `legacy/plan/`。
- [移动 `plan/` 打断文档链接] → 同步更新 README 中英、AGENTS.md 与脚本注释；submodule 内的上游 `plan/` 是 PhotoCraft 自己的忽略目录，保持不动。
- [5 个能力在一个 change 中较大] → 每个能力按行为拆成短 Requirement，逐个 Scenario 可校验；后续变更只需引用对应能力。
- [基线 specs 会随功能演进过期] → AGENTS.md 把 `openspec/specs/` 定为动手前必查的现状基线，行为变化必须通过新的 OpenSpec change 更新。

## Migration Plan

1. `openspec init . --tools none` 建立根并补充 `config.yaml` 的仓库约束。
2. 创建 `migrate-plan-to-openspec`，按 proposal → specs → design → tasks 写产物；`openspec validate migrate-plan-to-openspec --strict` 通过。
3. 把 `plan/*.md` 移到 change 的 `legacy/plan/`，删除空 `plan/`；更新 `AGENTS.md`、README 与失效引用。
4. 执行任务并再次校验；归档后 delta 合入 `openspec/specs/`，历史文档随 change 保存在 `openspec/changes/archive/`。

回滚：把 `legacy/plan/` 移回 `plan/`，删除 `openspec/` 并还原文档改动即可；不涉及产品代码。

## Open Questions

（无）
