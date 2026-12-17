# Spec Delta

## MODIFIED Requirements

### Requirement: 体积闸门

`scripts/check-extension-size.sh` SHALL 要求 `extension/editor/` 恰好有一个 `*_bg.wasm`，wasm 不超过 96 MiB，且 `dist/simplephoto-extension-*.zip` 每个不超过 64 MiB；任一超限 SHALL 非零退出。

#### Scenario: 产物在预算内

- **WHEN** wasm 与所有扩展 zip 都在预算内
- **THEN** 脚本打印 `OK` 并以 0 退出

#### Scenario: 产物超预算

- **WHEN** wasm 超过 96 MiB 或任一 zip 超过 64 MiB
- **THEN** 脚本输出错误并以非零退出
