# AGENTS.md — SimplePhoto

SimplePhoto is a Chrome Manifest V3 product shell around the open-source PhotoCraft WASM image
editor. The editor's source is the git submodule at `thirdparty/photocraft`, pinned to one commit;
everything SimplePhoto owns (extension chrome, tutorials, branding, scripts, patches) lives in this
repository. Read this file before changing code or building.

## Hard rules

1. **Never treat `thirdparty/photocraft` as the source of truth.** Do not edit files inside the
   submodule and leave them there, and do not commit the submodule's worktree to the parent
   repository. Every change to the editor goes into a numbered
   `patches/NNNN-short-description.patch` and is applied on top of the pinned commit by
   `scripts/apply-patches.sh`. The one temporary commit the patch workflow below uses as a diff
   baseline is local, reset right after, and never pushed or merged.
2. `thirdparty/photocraft/AGENTS.md` and `CLAUDE.md` are upstream copies. Do not edit them; this
   root file is the SimplePhoto instruction file.
3. Do not add submodule content to this repository's index with `git add -f`, and do not move the
   `thirdparty/photocraft` gitlink unless the pin is deliberately bumped in the same commit as the
   refreshed patches.
4. Keep generated files generated: `extension/tutorials/<lang>/*.html` come from
   `tutorials/src/` through `scripts/build-tutorials.py`; `extension/editor/` and `dist/` are build
   output and gitignored. Do not hand-edit those.
5. SimplePhoto-only files stay at the root: `extension/`, `tutorials/`, `branding/`, `scripts/`,
   `build.sh`, `docs/`, `plan/`, `patches/`.

**Pinned PhotoCraft commit:** `e0b1d8ff5fe959d9befca1c493a4d5f6daf42a8c`
**Patch order:** `patches/*.patch`, applied in filename order.

## Build

```bash
./build.sh                  # patches + web/WASM editor + Chrome extension zip
./build.sh web              # patches + web/WASM editor into extension/editor
./build.sh extension        # patches + web/WASM editor + extension zip (implies web)
./build.sh --skip-apply web        # keep the current submodule worktree
./build.sh --skip-build extension  # reuse the existing web build
```

`build.sh` wraps the individual scripts; run them directly when debugging a step:

| Step | Script |
|---|---|
| First submodule checkout | `scripts/bootstrap-submodule.sh` |
| Reset the pin and apply `patches/*.patch` | `scripts/apply-patches.sh` |
| Copy `branding/simplephoto-app-128.png` into the patched tree | `scripts/apply-branding-assets.sh` |
| `trunk build --release` → `extension/editor/` | `scripts/build-web-assets.sh` |
| Size gate | `scripts/check-extension-size.sh` |
| Zip `dist/simplephoto-extension-<version>.zip` | `scripts/package-extension.sh` |
| Generate tutorial pages | `scripts/build-tutorials.py` |

```bash
./build.sh
chrome://extensions → Developer mode → Load unpacked → extension/
```

`extension/editor/` is produced by the build; `dist/` holds the packaged zip. Both are gitignored.

## Editing PhotoCraft (patch-only workflow)

Work in the patched submodule, then capture only your change as a patch. Because earlier patches
are uncommitted worktree changes, `git diff` would fold them into the new file — use a temporary
local commit as the baseline:

```bash
./scripts/bootstrap-submodule.sh       # first checkout only
./scripts/apply-patches.sh             # pin + patches 0001…, clean worktree

cd thirdparty/photocraft
git add -A
git commit -m "temp: baseline for 0007"   # local only; never pushed or merged
# … make the change …
cargo fmt --all -- --check                # only your code, see the note below
cargo check -p photocraft-web --target wasm32-unknown-unknown
git add -A
git diff --cached > ../../patches/0007-short-description.patch

cd ../..
git -C thirdparty/photocraft reset --hard e0b1d8ff5fe959d9befca1c493a4d5f6daf42a8c
git -C thirdparty/photocraft clean -fdq
./scripts/apply-patches.sh             # verify the whole series, now including 0007
git -C thirdparty/photocraft status -sb
```

Notes:

- `git diff --cached` includes new files (e.g. a new `home_samples.rs`), and compares against the
  temporary baseline, so the patch applies **after** the earlier patches.
- The submodule worktree after a build intentionally shows `M` files; the superproject only
  records the pinned gitlink. Do not stage or commit those files in the parent repository.
- Never put `target/`, `dist/`, `corpus/`, `plan/`, `log/`, the branding PNG
  (`scripts/apply-branding-assets.sh` installs it locally) or generated editor assets into a patch.
- `cargo fmt --check` reports three pre-existing formatting diffs in patched SimplePhoto files
  (`credits.rs`, `links.rs`); leave them unless the change touches those lines.
- Checks for `crates/ui-egui` changes, run from `thirdparty/photocraft`:
  `cargo test -p photocraft-ui-egui`, `cargo clippy -p photocraft-ui-egui --all-targets -- -D warnings`.
  For the web shell: `cargo check -p photocraft-web --target wasm32-unknown-unknown`.

To bump the pin: check out the new commit, replay/refresh every patch, update the pin strings in
`scripts/*.sh`, `build.sh` docs and READMEs, then commit the new gitlink together with the patches.

## Home › Learn

The Home screen's **Learn** rail item is the `window.learn` shell command
(`crates/engine-core/src/shell_commands.rs`), handled by `crates/ui-egui/src/links.rs`'s
`open_tutorials`. The panel's place comes from the Home layout: `start_screen` records the body
room each pass, and `open_tutorials` turns it into insets from the window edges (everything right
of the rail, down to the window edges). On a wide window the tutorial shows only its contents
column and chapter, stretched to the full panel width; the app rail stays visible and clickable.

- The web shell's `Services::open_tutorials` (`apps/photocraft-web/src/web.rs`) creates
  `#photocraft_tutorials` (styled in `apps/photocraft-web/index.html`), sets the insets in CSS
  pixels (egui points × pixels-per-point ÷ `devicePixelRatio`), and marks the iframe
  `data-embed="panel"`. A compact Home has no rail beside the content, so the panel takes the body
  and is marked `data-embed="page"`.
- `app.js` reads `data-embed` from `window.frameElement`: in panel mode it hides the tutorial's
  own header (`.top`) and the stylesheet stretches `.layout` to the panel width; the editor's
  title-bar language picker goes through `LANGUAGE_COMMAND`, which reloads the open panel
  (`title_bar.rs` must not write `interface.language` directly). In page mode the header stays
  and its Home control posts `simplephoto:tutorials-home`.
- `links::sync_tutorials_panel` runs at the end of each frame while the panel is up. It hides the
  panel's frame (`data-popup-hidden`, a CSS `visibility: hidden`) while `egui::Popup::is_any_open`,
  the in-window menu bar (`craft::ui::menu::bar::is_open`), a framework dialog or the command
  palette is over the canvas, so menus are not covered; it
  shows the frame again when they close. It also posts the theme as
  `simplephoto:tutorials-theme` (surface, text, accent and status colours); `app.js` applies them
  as CSS variables, and the web shell replays the stored payload on every iframe load. Theme
  changes therefore apply live, including while a menu is open.
- The rail's Home (`window.home`) calls `Services::close_tutorials` (`hide_tutorials`), then
  toggles Home as usual. The Home rail marks Learn selected while the panel is up, and the
  tutorial frame is reset to `about:blank` when it hides. Off the web, the same command opens the
  tutorial page in the browser.

Tutorial pages live in `extension/tutorials/`; shared assets are hand-written:

| Path | Role |
|---|---|
| `tutorials/src/<lang>/<slug>.html` | Chapter bodies; edit these |
| `tutorials/i18n/` | Language metadata, chrome strings, titles, glossary |
| `extension/tutorials/styles.css` | Defaults to the editor's Pro dark theme; the editor retints it via CSS variables |
| `extension/tutorials/app.js` | Language resolution and the embedded panel/page modes |
| `scripts/build-tutorials.py` | Generates `extension/tutorials/<lang>/*.html` (17 chapters) |

After editing sources run `./scripts/build-tutorials.py` and include the regenerated pages. When
changing the tutorial look, keep the CSS variables (`--bg`, `--paper`, `--ink`, accent, lines)
as the editor sets them; the defaults are the Pro dark palette (`--bg #1e1e1e`, `--paper #2b2b2b`,
`--ink #dedede`, accent `#378ef0`). Keep body text at 4.5:1 contrast in both light and dark themes.

## Repository map

| Path | Role |
|---|---|
| `extension/` | MV3 manifest, background worker, icons, samples, tutorials, built editor |
| `tutorials/` | Tutorial sources and i18n data (not shipped directly) |
| `patches/` | The only source of PhotoCraft changes |
| `scripts/` | Bootstrap, patch, branding, web build, tutorial build, packaging |
| `branding/` | SimplePhoto logo and i18n overrides |
| `docs/` | Store screenshots and tutorial previews |
| `plan/` | Historical implementation plan and patch notes |
| `dist/` | Packaged extension zips (gitignored) |

Conventions: user-facing editor text goes through PhotoCraft's i18n (English key) or the tutorial
i18n files; keep the bundled tutorials in all seven shipped languages (`en`, `ja`, `zh-hans`,
`zh-hant`, `fr`, `ko`, `de`). The SimplePhoto extension adds no permissions and no remote code.
