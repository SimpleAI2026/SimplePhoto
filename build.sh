#!/usr/bin/env bash
# SimplePhoto build entry point.
#
#   ./build.sh                 # patches + web/WASM editor + Chrome extension zip
#   ./build.sh web             # patches + web/WASM editor into dist/web/ (and extension/editor)
#   ./build.sh extension       # patches + web/WASM editor + extension zip (implies web)
#   ./build.sh all             # same as no target
#
# Flags:
#   --skip-apply   use the current thirdparty/photocraft worktree as-is (no reset/apply)
#   --skip-build   reuse the existing photocraft trunk output (no trunk build)
#   -h, --help     this text
#
# The steps are the scripts the README documents; this file only wraps them so contributors do
# not have to remember the order.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

usage() {
  sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'
}

TARGET="all"
SKIP_APPLY=0
SKIP_BUILD=0
for arg in "$@"; do
  case "$arg" in
    all | web | extension | chrome | plugin) TARGET="$arg" ;;
    --skip-apply) SKIP_APPLY=1 ;;
    --skip-build) SKIP_BUILD=1 ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      echo "error: unknown argument: $arg" >&2
      usage >&2
      exit 1
      ;;
  esac
done

# The web/WASM editor is built from the pinned PhotoCraft submodule.
if [ ! -e thirdparty/photocraft/.git ]; then
  echo "==> initializing thirdparty/photocraft submodule"
  ./scripts/bootstrap-submodule.sh
fi

if [ "$SKIP_APPLY" -eq 0 ]; then
  echo "==> applying patches/*.patch to thirdparty/photocraft (resets the submodule)"
  ./scripts/apply-patches.sh
  echo "==> installing SimplePhoto branding assets into the patched tree"
  ./scripts/apply-branding-assets.sh
else
  echo "==> --skip-apply: using the current thirdparty/photocraft worktree"
fi

build_web() {
  echo "==> building web/WASM editor -> dist/web/ (extension/editor for the package)"
  if [ "$SKIP_BUILD" -eq 1 ]; then
    ./scripts/build-web-assets.sh --skip-build
  else
    ./scripts/build-web-assets.sh
  fi
}

package_extension() {
  echo "==> packaging Chrome extension"
  if [ "$SKIP_BUILD" -eq 1 ]; then
    ./scripts/package-extension.sh --skip-build
  else
    ./scripts/package-extension.sh
  fi
}

case "$TARGET" in
  web) build_web ;;
  all | extension | chrome | plugin) package_extension ;;
esac

if [ -f dist/web/editor/BUILD_INFO.txt ]; then
  echo "==> web: dist/web/ ($(sed -n 's/^photocraft_sha=//p' dist/web/editor/BUILD_INFO.txt | cut -c1-12))"
fi
if [ "$TARGET" != "web" ]; then
  ls -1t dist/simplephoto-extension-*.zip 2>/dev/null | head -1 | sed 's/^/==> extension: /'
fi
echo "==> done"
