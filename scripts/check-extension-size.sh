#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
EDITOR="$ROOT/extension/editor"
# Soft budget: the original v0 plan suggested 28 MiB. Trunk release wasm grew with
# the photocraft pin: ~29 MiB on 287352bf, ~30 MiB on 3d60ad01, ~37.6 MiB on
# e052eabf (0.1.7). Pin e0b1d8ff5 measured 81,953,436 bytes (~78.1 MiB) after
# wasm-opt -Oz --converge (only ~1 KiB smaller than rustc wasm-release output);
# pin 2d6fc4fe measured 94,577,843 bytes (~90.2 MiB) wasm and a 54,001,509-byte
# (~51.5 MiB) extension zip. Re-measure when the pin moves.
# Allow 96 MiB wasm / 64 MiB zip. 0.1.15's nineteen 1080 × 1440 wallpaper
# samples grew the packaged zip to ~43.4 MiB; quality was not crushed to stay
# under the old 40 MiB soft cap. Chrome Web Store package limits are much higher.
MAX_WASM=$((96 * 1024 * 1024))
MAX_ZIP=$((64 * 1024 * 1024))

shopt -s nullglob
wasms=("$EDITOR"/*_bg.wasm)
if [ "${#wasms[@]}" -eq 0 ]; then
  echo "error: no *_bg.wasm under $EDITOR" >&2
  exit 1
fi
if [ "${#wasms[@]}" -gt 1 ]; then
  echo "error: multiple *_bg.wasm under $EDITOR: ${wasms[*]}" >&2
  exit 1
fi
wasm="${wasms[0]}"
bytes=$(wc -c <"$wasm" | tr -d ' ')
echo "wasm=$wasm bytes=$bytes"
if [ "$bytes" -gt "$MAX_WASM" ]; then
  echo "error: wasm over soft budget $MAX_WASM" >&2
  exit 1
fi

shopt -s nullglob
zips=("$ROOT"/dist/simplephoto-extension-*.zip)
for art in "${zips[@]}"; do
  zbytes=$(wc -c <"$art" | tr -d ' ')
  echo "zip=$art bytes=$zbytes"
  if [ "$zbytes" -gt "$MAX_ZIP" ]; then
    echo "error: zip over soft budget $MAX_ZIP" >&2
    exit 1
  fi
done
echo OK
