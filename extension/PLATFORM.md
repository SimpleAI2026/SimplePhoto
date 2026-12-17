# Extension vs static web host

Pinned PhotoCraft: `2d6fc4fe75316021f9cf036a7bf6852a3e644832`

| 能力 | 静态 https / localhost | Chrome extension page (v0) |
|---|---|---|
| Open | rfd file picker | rfd / same as web (user confirmed splash Open available) |
| Save | `<a download>`，unconfirmed | `<a download>`, unconfirmed (v0 accepted) |
| Prefs | localStorage | 同左（extension page secure context; load verified） |
| Presets | IndexedDB | 同左 |
| WebGPU | secure context | chrome-extension:// 亦是（editor page load verified） |
| Folder pick | 不支持 | 同左 |
| TCP control | 无 | 无 |

## v0 decisions

- **Standalone window** — the action opens the editor extension page (`chrome-extension://…/editor/…`) in its own 1280×800 window, not a content-script overlay. With no deep-link query, clicking the action focuses the existing editor window; a query opens a new window.
- **No chrome.downloads bridge for v0** — Save/Export keeps PhotoCraft web semantics (`<a download>` + `write_unconfirmed: true`). No `downloads` permission; no photocraft patches.
- **Open** — same as web via `rfd`; splash New/Open UI confirmed working.

## Bundled tutorials

The start-screen **Learn** action fires `window.learn`, which resolves `../tutorials/index.html?lang={lang}` from the editor page to `chrome-extension://<id>/tutorials/index.html?lang=…`. The web shell (`apps/photocraft-web/src/web.rs`) shows that URL in a `#photocraft_tutorials` iframe filling the page right of the app rail, so the rail stays usable and the editor keeps its open documents. The panel shows only the tutorial's contents column and chapter, stretches to the full panel width, and hides the tutorial's own header; the editor's title-bar language picker is the tutorial language control and reloads an open panel. The shell posts the current theme's colours into the page (`simplephoto:tutorials-theme`), so the panel follows light/dark and theme colours live. While an in-window menu, dialog or the command palette is open, the panel frame is temporarily hidden so the menu is visible and clickable. The rail's Home (`window.home`) hides the panel and toggles Home as usual. `{lang}` is the editor interface language, or `auto`. Both pages are extension pages, so the same-origin frame needs no `web_accessible_resources` entry. Packaged via `scripts/package-extension.sh` (copies all of `extension/`).

Tutorials ship in English, Simplified Chinese, Traditional Chinese, Japanese, Korean, German, and French (`en`, `zh-hans`, `zh-hant`, `ja`, `ko`, `de`, `fr`). The tutorial switcher lists only those seven. Any other editor language falls back to English. The editor's own language selector is unchanged.
