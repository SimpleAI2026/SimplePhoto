# Design

## Context

`origin/main` 从钉住的 `38e8bb8f` 到 `2d6fc4fe75` 的更新主要包括：标题栏改用新的 `TitleBar` API（Appearance 等入口迁入菜单）、Home 的 `StartScreen` 增加 recent rows/type badges/now 与模板区交互、web 帧循环改用 `web_time::Instant` 修复 wasm 时钟路径，以及大量编辑器功能与测试更新。四个 SimplePhoto patch 因这些 API 变化无法直接应用；品牌化 patch 的 `links.rs` 也与上游新增的 `SMART_OBJECT_HELP` 冲突。

## Goals / Non-Goals

**Goals:**

- 将 pin 移到当前 `origin/main` head，保持此前 pin bump 跟随默认分支 head 的做法。
- 让 SimplePhoto 的 patch 序列在新 pin 上从头干净应用，并保留原有产品行为。
- 通过相关编译、测试、clippy、wasm 构建与扩展打包检查。

**Non-Goals:**

- 不追加上游新功能到 SimplePhoto specs，也不修改 SimplePhoto 自有产品代码。
- 不升级 `craft-i18n` 之外的额外依赖或重写 patch 目标。

## Decisions

- **目标取 `origin/main` head**：与之前 pin bump 跟随默认分支 head 的做法一致；最新 nightly 标签距该 head 仍有 7,994 个提交，直接取 head 才能覆盖当前上游。
- **用 3-way apply + 临时提交重建 patch 栈**：逐个将旧 patch 应用在新基线上，解决冲突后按原顺序切成独立 patch；保证每个 patch 只包含自身职责，新序列可重复 `git apply`。
- **删除 no-std-clock patch**：上游已改用 `web_time::Instant`，原 patch 的前提消失；保留它只会与上游修复重复。
- **保留上游新行为，叠加 SimplePhoto 覆盖**：Home 保留 recent rows / type badges / now，同时保留 SimplePhoto 的 open card、样张模板与 3:4 卡片；Help 链接保留上游 `SMART_OBJECT_HELP` 常量，同时采用 SimplePhoto 的 GitHub/网站地址并删除 Discord/ArtCraft 行；顶栏 Language/Appearance 选择器改用上游新 `craft::ui::pickers::Select`（上游 lint 禁止直接用 egui ComboBox），并保留上游的 title-bar 缓存节奏。
- **同步适配上游新增测试**：新增的 `file_info_copyright_title_tests` 断言应用名为 SimplePhoto、`home_recent_count_tests` 断言无 recent 时保留 open card、以及 title bar 的弹出/滚轮行为；对应测试随 patch 更新以匹配 SimplePhoto 的既定行为。
- **上调体积软预算**：新 pin 的 Trunk release wasm 实测 94,577,843 字节（约 90.2 MiB），扩展 zip 实测 54,001,509 字节（约 51.5 MiB），都超过原 80/48 MiB 预算；按此前 pin bump 的做法把软预算调到 96/64 MiB，并在脚本注释中记录实测值。替代方案（压质量或移除功能）会损害产品，不采用。
- **补丁重新编号**：删除旧 0003 后，将 Home 样张、PSD JPEG、Home › Learn 依次编号为 0003、0004、0005，保持按文件名顺序应用。

## Risks / Trade-offs

- [12k 个上游提交带来未知 API 变化] → 先编译相关 crate、跑针对性测试，再跑 wasm 构建与打包；失败则继续在新 pin 上适配。
- [wasm 体积可能随上游增长] → 运行 `scripts/check-extension-size.sh`，超过 80 MiB wasm 或 48 MiB zip 时再评估预算。
- [上游新增 UI 与 SimplePhoto 品牌覆盖冲突] → 逐文件核对冲突点，保留新 API 用法并只叠加 SimplePhoto 的文案/行为。

## Migration Plan

1. 在隔离 worktree 中按顺序 3-way 重放旧 patch，解决冲突并生成刷新后的补丁文件。
2. 更新 SimplePhoto 的 pin 字符串与 gitlink，复位 submodule 后执行 `./scripts/apply-patches.sh` 和 `./scripts/apply-branding-assets.sh`。
3. 运行 `cargo test -p photocraft-ui-egui`、clippy、wasm `cargo check`、扩展构建/打包与体积检查。
4. 记录验证结果并归档本 change；回滚时恢复旧 pin、旧 patch 与旧 pin 字符串即可。

## Open Questions

（无）
