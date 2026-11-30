# SimplePhoto tutorials

Bundled, original documentation that teaches Photoshop-style image editing from a blank canvas through compositing, with steps checked against SimplePhoto (PhotoCraft) menus and tools.

## Shipped languages

Tutorials ship in seven languages: English (`en`), Simplified Chinese (`zh-hans`), Traditional Chinese (`zh-hant`), Japanese (`ja`), Korean (`ko`), German (`de`), and French (`fr`), across 17 chapters. The editor can still use its own language list; if Learn opens with `?lang=` set to a locale that has no tutorial, the pages fall back to English. In the embedded panel the editor's title-bar language picker is the language control; opened on its own, each page also shows its own selector at the top.

## Layout

| Path | Role |
|---|---|
| `tutorials/src/<lang>/<slug>.html` | Chapter bodies per shipped language. Edit these. |
| `tutorials/i18n/` | Language metadata, chrome strings, titles, glossary. |
| `tutorials/legacy-bilingual/` | Original combined Chinese+English sources (not packaged). |
| `scripts/build-tutorials.py` | Wraps bodies with shared chrome (nav, language switcher, pager). Incomplete languages in `languages.json` are skipped instead of failing the build. |
| `scripts/convert-zh-hant.py` | Generates `zh-hant` sources from `zh-hans` (Taiwan Photoshop terms). |
| `extension/tutorials/index.html` | Trampoline that resolves `?lang=`, saved preference, editor prefs, or the browser language, then redirects to `<lang>/index.html`. |
| `extension/tutorials/<lang>/` | Generated chapter pages for each shipped language. |
| `extension/tutorials/styles.css`, `app.js` | Shared theme (CSS variables the editor fills), language resolution and the embedded panel/page modes. |

Regenerate after editing a source chapter:

```bash
./scripts/build-tutorials.py
```

`scripts/package-extension.sh` copies all of `extension/`, so these pages are included automatically.

## How “Learn” opens this

The start-screen **Learn** / **学习** control fires the `window.learn` shell command. It computes
`crate::links::tutorials_url(app)` (`../tutorials/index.html?lang={lang}`, or `?lang=auto`) and the
panel's insets. On the web and in the extension, the editor's `Services::open_tutorials` shows that
URL in `#photocraft_tutorials` — an iframe filling the page right of the app rail, so the rail stays
visible and clickable. The panel shows only the tutorial's contents column and chapter: `app.js`
sees `data-embed="panel"` on the host iframe, hides the tutorial header, and the layout stretches to
the full panel width. The rail's Home (`window.home`) calls `Services::close_tutorials`, which hides
the panel and returns to the Home content. The editor's title-bar language picker is the tutorial's
language control in the panel; changing it reloads the open panel in the new language.

On a compact window (no rail beside the content) the iframe takes the body and is marked
`data-embed="page"`; the tutorial header stays, and its Home control posts
`simplephoto:tutorials-home` to the parent. Opened directly in a tab, the Home control navigates to
`../../editor/index.html` as before, and the page keeps its own top language selector.

The panel follows the editor's theme live: the shell posts the current theme's colours
(`simplephoto:tutorials-theme`) and `app.js` applies them as CSS variables, including while a
title-bar menu is open. While an in-window menu, dialog or the command palette is open, the shell
temporarily hides the panel's frame so the menu is not covered; the panel returns when it closes.
The editor's title-bar language picker goes through `LANGUAGE_COMMAND`, which reloads an open panel
in the new language.

No extra extension permission and no `web_accessible_resources` entry are required: the editor and
the tutorials are both extension pages, so the frame is same-origin.

## Sources and copyright

The wording here is original. Official Adobe pages are linked as further reading only and are not quoted. SimplePhoto is not affiliated with Adobe; Photoshop is a trademark of Adobe.

Suggested official starting points:

- https://helpx.adobe.com/photoshop/tutorials.html
- https://www.adobe.com/learn/photoshop/paths/photo-editing
- https://helpx.adobe.com/photoshop/desktop.html
