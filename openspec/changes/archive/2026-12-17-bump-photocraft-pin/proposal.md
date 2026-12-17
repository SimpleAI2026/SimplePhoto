# Proposal

## Why

SimplePhoto 的 PhotoCraft submodule 仍钉在 2026-12-05 的 `38e8bb8f6e5c67a32ca2e9bb92eb371e75bc1e84`，而上游默认分支在 2026-12-17 已到 `2d6fc4fe75`（相差 12,749 个提交）。上游同时改动了 SimplePhoto 依赖的标题栏与 Home API，并已自行修复此前由 `0003-web-frame-upkeep-no-std-clock.patch` 规避的 wasm 时钟问题；需要把 pin 更新到最新默认分支并重新核对 patch 与功能。

## What Changes

- 把 `thirdparty/photocraft` 钉到 `2d6fc4fe75`，同步更新 `scripts/*.sh`、`build.sh`、AGENTS.md、README、extension/PLATFORM.md 中的 pin 字符串。
- 以新基线刷新 `patches/`：保留并重放 0001 语言/外观选择器、0002 SimplePhoto 品牌化、Home 样张卡片、PSD JPEG 解码、Home › Learn 内嵌教程；删除上游已修复的 no-std-clock patch，其余补丁按顺序重新编号。
- 在新 pin 上验证补丁顺序应用、品牌资产注入、Rust 编译/测试/clippy、wasm 编辑器构建、扩展打包与体积闸门。
- 新 pin 的 wasm 为 94,577,843 字节（约 90.2 MiB），超过原 80 MiB 软预算；把 `build-pipeline` 的体积闸门更新为 wasm ≤ 96 MiB、zip ≤ 64 MiB，并在脚本注释记录实测值。

## Capabilities

### New Capabilities

（无）

### Modified Capabilities

- `build-pipeline`: `体积闸门` 的 wasm 与 zip 软预算随新 pin 的产物体积上调。

## Impact

`thirdparty/photocraft` gitlink、`patches/*.patch`、`scripts/*.sh`、`build.sh`、`AGENTS.md`、`README.md`、`README_ZH.md`、`extension/PLATFORM.md`、`openspec/`。不修改 SimplePhoto 自有产品代码。
