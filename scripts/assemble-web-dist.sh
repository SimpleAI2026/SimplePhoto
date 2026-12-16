#!/usr/bin/env bash
# Assemble the standalone web build under dist/web/ from the built editor and the
# bundled extension assets:
#
#   dist/web/
#     index.html      redirect to editor/index.html
#     editor/         the WASM editor page (trunk build)
#     tutorials/      bundled tutorials (Home › Learn)
#     samples/        Home sample PSDs and thumbnails
#
# The Chrome extension keeps using extension/editor/, extension/tutorials/ and
# extension/samples/; this script only copies them into the distributable web tree.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/dist/web"
PC="$ROOT/thirdparty/photocraft"
EDITOR="$ROOT/extension/editor"
TUTORIALS="$ROOT/extension/tutorials"
SAMPLES="$ROOT/extension/samples"

[[ -f "$EDITOR/index.html" ]] || {
  echo "error: $EDITOR/index.html missing — run ./scripts/build-web-assets.sh first" >&2
  exit 1
}
[[ -d "$TUTORIALS" ]] || { echo "error: $TUTORIALS missing" >&2; exit 1; }
[[ -d "$SAMPLES" ]] || { echo "error: $SAMPLES missing" >&2; exit 1; }

rm -rf "$OUT"
mkdir -p "$OUT"

# Copy with rsync when it is available (same exclusion as the extension package); cp -R
# otherwise, so a minimal checkout can still build the web tree.
copy_tree() {
  local src="$1" dest="$2"
  mkdir -p "$dest"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a --exclude '.DS_Store' --exclude '.gitkeep' --exclude '.trunk-lock' "$src/" "$dest/"
  else
    cp -R "$src"/. "$dest"/
    find "$dest" \( -name .DS_Store -o -name .gitkeep -o -name .trunk-lock \) -delete 2>/dev/null || true
  fi
}

copy_tree "$EDITOR" "$OUT/editor"
copy_tree "$TUTORIALS" "$OUT/tutorials"
copy_tree "$SAMPLES" "$OUT/samples"

# Licences/attribution for the PhotoCraft engine, as in the extension zip.
[[ -f "$PC/LICENSE-MIT" ]] && cp "$PC/LICENSE-MIT" "$OUT/LICENSE-PHOTCRAFT-MIT"
[[ -f "$PC/NOTICE" ]] && cp "$PC/NOTICE" "$OUT/NOTICE-PHOTCRAFT"

cat > "$OUT/index.html" <<'HTML'
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="0; url=./editor/index.html">
  <title>SimplePhoto</title>
  <style>
    html, body { height: 100%; margin: 0; background: #262626; color: #dedede;
      font: 15px system-ui, sans-serif; }
    body { display: flex; align-items: center; justify-content: center; }
    a { color: #6fb2f8; }
  </style>
</head>
<body>
  <p>Opening SimplePhoto… <a href="./editor/index.html">Open the editor</a></p>
</body>
</html>
HTML

echo "web dist -> $OUT ($(du -sh "$OUT" 2>/dev/null | cut -f1))"
