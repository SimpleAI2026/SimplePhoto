# branding-i18n Specification

## Purpose

定义 SimplePhoto 的品牌外观与多语言行为：logo 与扩展图标、编辑器内 Help/About/splash/顶栏品牌文案，以及顶栏语言选择与构建期语言目录。

## Requirements

### Requirement: 品牌资产与扩展图标

仓库 SHALL 在 `branding/` 保留 SimplePhoto 画笔 logo 的规范源、1024 母版与 128 应用图；`extension/icons/` SHALL 提供 16、32、48、128 尺寸图标，圆角方形外角落 SHALL 为透明（alpha 0），manifest SHALL 引用这些图标。

#### Scenario: 品牌资源文件齐全

- **WHEN** 检查 `branding/`、`extension/icons/` 与 `extension/manifest.json`
- **THEN** 各尺寸图标存在且 manifest 的 action 与 icons 字段指向它们

#### Scenario: 图标角落透明

- **WHEN** 检查任一 `extension/icons/icon*.png` 的四角像素
- **THEN** 圆角外的角落 alpha 为 0

### Requirement: 编辑器内 SimplePhoto 品牌化

Help 菜单的 Website、GitHub、Issues 链接 SHALL 指向 SimplePhoto 仓库；Discord 与 ArtCraft 条目 SHALL 移除；About SHALL 显示「SimplePhoto — PhotoCraft-powered local image editor.」；splash SHALL 使用 SimplePhoto 品牌，同时保留 PhotoCraft 的归属与许可。

#### Scenario: Help 菜单指向 SimplePhoto

- **WHEN** 用户在编辑器中打开 Help 菜单
- **THEN** Website/GitHub/Issues 指向 `https://github.com/SimpleAI2026/SimplePhoto` 对应地址，没有 Discord 或 ArtCraft 条目

#### Scenario: About 与 splash 品牌

- **WHEN** 用户打开 About 或没有文档的启动画面
- **THEN** 标题与文案使用 SimplePhoto，并仍可读到 PhotoCraft 的归属与许可信息

### Requirement: 顶栏语言选择器

web 与扩展构建 SHALL 在顶栏右上角提供与 Appearance 并列的 Language 选择器，选项为 `auto` 加 i18n 已注册语言；选择 SHALL 写入偏好 `interface.language`，界面文案 SHALL 立即切换，并与 Preferences 中的语言设置保持一致。

#### Scenario: 切换界面语言

- **WHEN** 用户在顶栏 Language 选择器选择 `ja` 或其他已注册语言
- **THEN** 菜单、面板等界面文案立即切换到该语言

#### Scenario: 语言偏好持久化

- **WHEN** 用户切换语言后刷新编辑器，或打开 Preferences › Language
- **THEN** 刷新后仍为该语言，Preferences 显示同一语言选择

### Requirement: 构建期语言目录与品牌覆盖

编辑器构建 SHALL 使用子模块 `craft-i18n.rev` 指定的 `craft-i18n` 提交准备语言目录，并把 `branding/i18n-overrides/*.tsv` 追加到对应 locale 的 `photocraft.tsv`，使品牌文案覆盖在构建产物中生效。

#### Scenario: 使用钉住的目录与覆盖

- **WHEN** 运行 `./scripts/build-web-assets.sh`
- **THEN** 构建使用的语言目录来自钉住的 craft-i18n 提交，且存在的 `branding/i18n-overrides/*.tsv` 被追加到对应 locale

#### Scenario: 无覆盖语言

- **WHEN** 某个 locale 没有对应的 SimplePhoto 覆盖文件
- **THEN** 该 locale 仍使用上游目录，构建继续
