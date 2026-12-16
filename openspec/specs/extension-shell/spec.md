# extension-shell Specification

## Purpose

定义 SimplePhoto 作为 Chrome Manifest V3 扩展的产品外壳行为：入口窗口、CSP 与权限、编辑器页面宿主，以及打开、保存等浏览器平台语义。

## Requirements

### Requirement: 工具栏入口打开编辑器窗口

点击扩展工具栏图标 SHALL 打开编辑器扩展页 `editor/index.html`。没有深链查询参数且已有编辑器窗口时，SHALL 聚焦现有窗口而不是重复创建；带查询参数的深链 SHALL 在新窗口按原参数打开。

#### Scenario: 首次点击打开编辑器

- **WHEN** 当前没有打开的编辑器窗口，用户点击扩展工具栏图标
- **THEN** 打开一个 1280×800 的扩展窗口，地址为 `chrome-extension://<id>/editor/index.html`

#### Scenario: 再次点击聚焦现有窗口

- **WHEN** 编辑器窗口已经打开，用户再次点击工具栏图标且没有查询参数
- **THEN** 现有编辑器窗口被聚焦，不创建第二个窗口

#### Scenario: 深链打开新窗口

- **WHEN** 扩展收到带查询参数（例如 `?webgl`）的 `open-editor` 消息
- **THEN** 在新窗口打开带该查询参数的编辑器地址

### Requirement: Manifest V3 与最小权限

扩展 SHALL 使用 Manifest V3，声明 action 与 module background service worker；`extension_pages` CSP SHALL 允许 `'wasm-unsafe-eval'`，SHALL NOT 允许 `'unsafe-inline'` 或 `'unsafe-eval'`；manifest SHALL NOT 申请额外 permissions 或 host permissions。

#### Scenario: 加载未打包扩展

- **WHEN** 在 Chrome 开发者模式加载 `extension/` 并打开编辑器
- **THEN** 扩展无 manifest 错误，WASM 编辑器启动，控制台没有 CSP 或 WASM 编译错误

#### Scenario: 权限保持最小

- **WHEN** 检查 `extension/manifest.json`
- **THEN** `permissions` 为空，没有 host permissions、`downloads` 或剪贴板权限，也没有从远程加载业务代码

### Requirement: 编辑器页面与渲染回退入口

编辑器 SHALL 以扩展页面全视口运行 PhotoCraft 的 WASM UI，不引入自建 JS UI 框架或沙箱 iframe；默认入口 SHALL 使用 WebGPU 并在失败时回退 WebGL2，`?webgl` SHALL 强制 WebGL2，`?cpu` SHALL 强制 CPU canvas。

#### Scenario: 默认入口

- **WHEN** 用户打开 `editor/index.html`
- **THEN** 编辑器占满窗口并显示 PhotoCraft UI，加载完成后 loading 提示消失

#### Scenario: 渲染回退入口

- **WHEN** 用户打开 `editor/index.html?webgl` 或 `editor/index.html?cpu`，或从 `welcome.html` 点击对应链接
- **THEN** 编辑器分别以 WebGL2 或 CPU canvas 启动，页面可用

### Requirement: 扩展页的打开与保存语义

编辑器 SHALL 复用 PhotoCraft web 的文件语义：通过浏览器文件选择器打开图片、通过拖放把文件送入文档、通过浏览器下载完成保存/导出；保存 SHALL 保持 `write_unconfirmed` 语义，且不引入 `chrome.downloads` 桥。

#### Scenario: 打开与拖放

- **WHEN** 用户通过 Open 选择 PNG/JPEG/PSD，或把图片拖到编辑器窗口
- **THEN** 文件被读入并显示为可编辑文档

#### Scenario: 保存导出为下载

- **WHEN** 用户编辑后执行 Save As 或 Export
- **THEN** 浏览器开始下载文件，文档仍按未确认写入的 web 语义处理

### Requirement: 偏好、预设与桌面能力边界

编辑器偏好 SHALL 持久化在 `localStorage` 的 `photocraft.preferences`，预设 SHALL 持久化在 IndexedDB；文件夹选择 SHALL 不可用，TCP control 等桌面专有能力 SHALL 不出现在扩展页。

#### Scenario: 刷新后偏好保留

- **WHEN** 用户修改一项偏好并刷新编辑器
- **THEN** 该偏好在刷新后仍然生效

#### Scenario: 桌面专有能力不可用

- **WHEN** 检查扩展页面可用的文件夹选择或 TCP control 功能
- **THEN** 两者都不可用，页面不暴露相应入口
