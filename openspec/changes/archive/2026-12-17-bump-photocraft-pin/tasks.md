# Tasks

## 1. 上游核对

- [x] 1.1 在 submodule 中 fetch 并比较 pin 与 `origin/main`；验证：确认 `2d6fc4fe75` 领先 `38e8bb8f` 且无未提交的子模块基线上游改动
- [x] 1.2 逐个在新基线上试应用旧 patch，记录失败文件与上游已修复的旧 patch；验证：确定需重放/删除的 patch 清单

## 2. 刷新补丁栈

- [x] 2.1 重放并解决 0001 语言/外观选择器与 0002 品牌化 patch；验证：`git diff` 只包含原职责的改动，冲突标记全部消除
- [x] 2.2 重放 Home 样张、PSD JPEG 解码与 Home › Learn 教程 patch，删除旧 0003 并重新编号；验证：新 `patches/` 文件按 0001–0005 顺序可连续 `git apply`

## 3. 更新 pin 与文档

- [x] 3.1 更新 `thirdparty/photocraft` 到新 pin，并同步 `scripts/*.sh`、`build.sh`、AGENTS.md、README、README_ZH.md、extension/PLATFORM.md 中的 pin 字符串；验证：`rg` 不再出现旧 pin（历史归档与 size 脚本的历史备注除外）
- [x] 3.2 复位 submodule 后运行 `./scripts/apply-patches.sh` 与 `./scripts/apply-branding-assets.sh`；验证：整个序列干净应用且品牌图标注入成功

## 4. 功能验证

- [x] 4.1 编译与测试相关 Rust 包；验证：`cargo check -p photocraft-ui-egui` 与 `cargo clippy -p photocraft-ui-egui --all-targets -- -D warnings` 通过；`cargo test -p photocraft-ui-egui` 的 SimplePhoto 相关测试通过，其余失败在干净 `origin/main` 的对应模块复跑中同样存在（其中两项仅并发全量时偶发，单独运行通过）
- [x] 4.2 验证 PSD 导入相关测试与 wasm web shell；验证：`cargo test -p photocraft-io --lib -- psd_import`（34 passed）与 `cargo check -p photocraft-web --target wasm32-unknown-unknown` 通过
- [x] 4.3 构建扩展与独立 Web 产物并更新体积软预算；验证：`./scripts/build-web-assets.sh`、`./scripts/package-extension.sh --skip-build`、`./scripts/check-extension-size.sh` 通过（wasm 94,577,843 字节，zip 54,001,509 字节）

## 5. 收尾

- [x] 5.1 记录验证命令结果并检查工作区只含本次 pin/patch/文档变更；验证：`git status --short` 与 `openspec validate bump-photocraft-pin --strict` 结果符合预期

## Workflow follow-up

- 验证通过后可归档本 change；是否提交与推送到 GitHub 由仓库所有者决定。
