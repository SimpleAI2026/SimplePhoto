# bundled-tutorials Specification

## Purpose

定义 SimplePhoto 随扩展发布的内置教程：章节与语言来源、Home › Learn 的嵌入面板/整页模式、主题同步、菜单让位以及关闭与语言切换行为。

## Requirements

### Requirement: 教程章节与语言

教程 SHALL 由 `tutorials/src/<lang>/` 通过 `scripts/build-tutorials.py` 生成到 `extension/tutorials/<lang>/`，共 17 章；SHALL 随扩展发布 `en`、`zh-hans`、`zh-hant`、`ja`、`ko`、`de`、`fr` 七种语言；编辑器使用其它语言时教程 SHALL 回退到英语。

#### Scenario: 重新生成教程页

- **WHEN** 维护者修改章节源文件后运行 `./scripts/build-tutorials.py`
- **THEN** `extension/tutorials/<lang>/` 下生成对应的 17 章页面

#### Scenario: 未支持语言回退

- **WHEN** 编辑器界面语言不在七种教程语言内，用户打开 Learn
- **THEN** 教程以英语打开，教程语言切换器只列出七种已发布语言

### Requirement: Home › Learn 面板与整页模式

Home 的 Learn SHALL 触发 `window.learn`，在编辑器页面内用 `#photocraft_tutorials` iframe 打开 `../tutorials/index.html?lang={编辑器语言或 auto}`；宽窗口 SHALL 作为右侧面板只显示教程目录与当前章节，并保留应用 rail 与已打开文档；紧凑窗口 SHALL 占满主体并保留教程页头。

#### Scenario: 宽窗口嵌入面板

- **WHEN** 用户在宽窗口的 Home 点击 Learn
- **THEN** 教程 iframe 覆盖 Home 内容列，应用 rail 仍可见可点击，编辑器文档保持打开

#### Scenario: 紧凑窗口整页模式

- **WHEN** 窗口没有可用侧边 rail，用户点击 Learn
- **THEN** 教程占据整个主体并标记为 page 模式，教程页头保留

### Requirement: 教程主题与菜单让位

面板 SHALL 随编辑器主题实时更新：web 壳体发送 `simplephoto:tutorials-theme` 颜色载荷，教程页应用到 CSS 变量并在每次 iframe 加载后重放；窗口内菜单、对话框或命令面板打开时，面板框架 SHALL 暂时隐藏，关闭后恢复显示。

#### Scenario: 主题切换实时生效

- **WHEN** 用户在教程面板打开时切换编辑器主题或配色
- **THEN** 教程页颜色随主题更新，无需重新打开面板

#### Scenario: 菜单覆盖时隐藏面板

- **WHEN** 编辑器打开窗口内菜单栏、对话框或命令面板
- **THEN** 教程面板框架暂时隐藏，菜单关闭后重新显示

### Requirement: 面板语言与关闭行为

编辑器顶栏语言选择器 SHALL 作为面板内的教程语言控制并重载已打开面板；Home 命令 SHALL 关闭面板并回到 Home 内容；面板隐藏时 iframe SHALL 重置为 `about:blank`；直接打开教程页时 Home 控件 SHALL 返回编辑器。

#### Scenario: 切换语言重载面板

- **WHEN** 教程面板打开时，用户通过编辑器顶栏切换界面语言
- **THEN** 面板以新语言重新加载当前教程页面

#### Scenario: 回到 Home

- **WHEN** 面板打开时用户点击 Home，或在整页模式点击教程自己的 Home 控件
- **THEN** 面板关闭并回到 Home 内容，隐藏后面的 iframe 被重置

#### Scenario: 直接在标签页打开教程

- **WHEN** 用户在独立标签页打开 `extension/tutorials/` 并点击 Home
- **THEN** 页面导航回编辑器页面

### Requirement: 教程样式与可读性

教程样式 SHALL 默认使用编辑器 Pro 深色配色并通过 CSS 变量接收编辑器主题；正文在明暗主题下 SHALL 保持至少 4.5:1 对比度；嵌入面板模式下 SHALL 隐藏教程自有页头并拉伸布局到面板宽度。

#### Scenario: 面板宽度与页头

- **WHEN** 教程在面板模式加载
- **THEN** 教程自有页头被隐藏，目录与章节拉伸到面板宽度

#### Scenario: 明暗主题对比度

- **WHEN** 分别在浅色和深色编辑器主题下查看教程正文
- **THEN** 正文与背景的对比度不低于 4.5:1
