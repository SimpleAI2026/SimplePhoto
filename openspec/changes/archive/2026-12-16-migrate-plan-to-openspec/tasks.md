# Tasks

## 1. 初始化与配置

- [x] 1.1 在仓库根运行 `openspec init . --tools none --no-animation` 并创建 `migrate-plan-to-openspec`；验证：`openspec status --change migrate-plan-to-openspec --json` 的 root 指向本仓库
- [x] 1.2 在 `openspec/config.yaml` 写入仓库 context 与 artifacts rules；验证：`openspec context --json` 返回本仓库路径且 `openspec doctor` 无错误

## 2. 迁移 change 的规划产物

- [x] 2.1 写 `proposal.md`，列出五个新能力且不虚构 Modified Capabilities；验证：文件包含 Capabilities 小节且能力名与 `specs/<capability>/` 目录一致
- [x] 2.2 写 `extension-shell`、`build-pipeline`、`patch-workflow`、`branding-i18n`、`bundled-tutorials` 五个 delta spec，每个 Requirement 至少一个带 WHEN/THEN 的 Scenario；验证：`openspec validate migrate-plan-to-openspec --strict` 通过
- [x] 2.3 写 `design.md` 记录旧计划漂移点、迁移决策与回滚方式；验证：design 含 Context / Goals / Decisions / Migration Plan 小节

## 3. 历史计划与文档迁移

- [x] 3.1 把 `plan/` 的 11 份文档原样移到 `openspec/changes/migrate-plan-to-openspec/legacy/plan/` 并移除空 `plan/`；验证：`plan/` 不存在，legacy 目录含原 README、patches 与 00–08
- [x] 3.2 在 `AGENTS.md` 加入「计划与变更（OpenSpec）」章节，更新根目录清单与仓库地图；验证：`grep -n "计划与变更（OpenSpec）" AGENTS.md` 有命中且根目录清单不再列 `plan/`
- [x] 3.3 更新 `README.md`、`README_ZH.md`、`extension/PLATFORM.md` 与脚本注释中的失效 `plan/` 引用；验证：`grep -rn "plan/" --exclude-dir=.git --exclude-dir=thirdparty --exclude-dir=dist --exclude-dir=.cache .` 只剩归档/历史说明或上游路径
- [x] 3.4 确认迁移未改动产品代码且既有未提交改动保留；验证：`git status --short` 只出现本次文档/openspec 迁移相关路径，`thirdparty/photocraft` 无新的工作区改动

## 4. 验证

- [x] 4.1 全量严格校验；验证：`openspec validate --all --strict` 全部通过

## Workflow follow-up

- 归档本 change，把五个 delta spec 合入 `openspec/specs/`（`openspec archive migrate-plan-to-openspec`）。
- 归档后验证 `openspec list --specs` 列出五个能力，归档目录下存在本 change 与 `legacy/plan/`。
- 注意：`plan/` 删除与文档链接更新会出现在 git 工作区，提交由仓库所有者决定。
