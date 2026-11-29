#!/usr/bin/env python3
"""Download openly licensed SVG illustrations and package them as Home sample PSDs.

The previous typographic generator painted procedural posters. This pipeline instead
downloads official Open Doodles SVGs (CC0, Pablo Stanley) and writes layered RGB
PSDs plus same-origin PNG thumbnails that the start-screen cards can preview
without packing bitmap data into the WASM binary.

Usage (from the repository root):

    python3 scripts/generate-sample-psds.py

SVGs are cached in `.cache/sample-svgs/` (gitignored). Outputs:

    extension/samples/<id>.psd   300 x 400, RGB, layered (Paper + Artwork), < 100 KB
    extension/samples/<id>.png   180 x 240 thumbnail of the same composition
    extension/samples/README.md  catalog, source URLs, and license
    NOTICE                       third-party attribution

Each PSD is meant to be opened by PhotoCraft's `craft_psd` parser.
"""

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "sample-svgs"
OUT = ROOT / "extension" / "samples"
NOTICE = ROOT / "NOTICE"

W, H = 300, 400
THUMB_W, THUMB_H = 180, 240
MAX_PSD = 100 * 1024
MARGIN = 0.10
USER_AGENT = "SimplePhoto sample packager (https://github.com/SimpleAI2026/SimplePhoto)"
S3 = "https://opendoodles.s3-us-west-1.amazonaws.com"
SITE = "https://www.opendoodles.com/"
LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
AUTHOR = "Pablo Stanley"
COLLECTION = "Open Doodles"
LICENSE = "CC0 1.0 Universal"


@dataclass(frozen=True)
class Sample:
    id: str
    name: str
    name_zh: str
    paper: tuple[int, int, int]


# Soft paper tints so the twenty cards read as a set without looking identical.
SAMPLES: list[Sample] = [
    Sample("reading", "Reading", "阅读", (247, 241, 230)),
    Sample("sitting-reading", "Sitting Reading", "坐读", (242, 236, 247)),
    Sample("coffee", "Coffee", "咖啡", (245, 232, 220)),
    Sample("plant", "Plant", "绿植", (232, 242, 230)),
    Sample("meditating", "Meditating", "冥想", (232, 240, 245)),
    Sample("dancing", "Dancing", "舞蹈", (252, 232, 236)),
    Sample("loving", "Loving", "相爱", (252, 236, 240)),
    Sample("float", "Floating", "漂浮", (230, 240, 250)),
    Sample("jumping", "Jumping", "跳跃", (255, 244, 220)),
    Sample("swinging", "Swinging", "荡秋千", (236, 246, 236)),
    Sample("ice-cream", "Ice Cream", "冰淇淋", (255, 236, 244)),
    Sample("ballet", "Ballet", "芭蕾", (248, 236, 244)),
    Sample("laying", "Reclining", "倚躺", (245, 240, 232)),
    Sample("strolling", "Strolling", "散步", (236, 244, 236)),
    Sample("petting", "Petting", "抚摸", (244, 238, 230)),
    Sample("levitate", "Levitating", "悬浮", (232, 236, 250)),
    Sample("unboxing", "Unboxing", "拆箱", (255, 242, 224)),
    Sample("groovy", "Groovy", "律动", (255, 236, 228)),
    Sample("chilling", "Chilling", "小憩", (236, 244, 242)),
    Sample("dog-jump", "Dog Jump", "小狗", (255, 244, 228)),
]


def source_url(sample_id: str) -> str:
    return f"{S3}/{sample_id}.svg"


def packbits(data: bytes) -> bytes:
    out = bytearray()
    i = 0
    n = len(data)
    while i < n:
        if i + 1 < n and data[i] == data[i + 1]:
            run = 2
            while i + run < n and data[i] == data[i + run] and run < 128:
                run += 1
            out.append(257 - run)
            out.append(data[i])
            i += run
        else:
            j = i
            while j < n:
                if j + 1 < n and data[j] == data[j + 1]:
                    break
                if j - i >= 128:
                    break
                j += 1
            length = j - i
            out.append(length - 1)
            out.extend(data[i:j])
            i = j
    return bytes(out)


def rle_channel(plane: bytes, width: int, height: int) -> bytes:
    rows = []
    packed = []
    for y in range(height):
        row = packbits(plane[y * width : (y + 1) * width])
        rows.append(len(row))
        packed.append(row)
    out = bytearray(struct.pack(">H", 1))  # RLE
    out.extend(struct.pack(">" + "H" * height, *rows))
    out.extend(b"".join(packed))
    return bytes(out)


def pascal_name(name: str) -> bytes:
    raw = name.encode("ascii", "replace")[:255]
    body = bytes([len(raw)]) + raw
    pad = (4 - (len(body) % 4)) % 4
    return body + b"\x00" * pad


def luni_block(name: str) -> bytes:
    chars = name.encode("utf-16-be")
    payload = struct.pack(">I", len(name)) + chars
    if len(payload) % 2:
        payload += b"\x00"
    return b"8BIM" + b"luni" + struct.pack(">I", len(payload)) + payload


def tight_rgba(img: Image.Image) -> tuple[int, int, int, int, Image.Image] | None:
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    alpha = img.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        return None
    l, t, r, b = bbox
    return l, t, r - l, b - t, img.crop(bbox)


def split_planes(img: Image.Image) -> tuple[bytes, bytes, bytes, bytes]:
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    r, g, b, a = img.split()
    return r.tobytes(), g.tobytes(), b.tobytes(), a.tobytes()


@dataclass
class Layer:
    name: str
    image: Image.Image
    left: int = 0
    top: int = 0


def write_psd(path: Path, layers: list[Layer], composite: Image.Image) -> int:
    if composite.mode != "RGB":
        bg = Image.new("RGB", composite.size, (255, 255, 255))
        if composite.mode == "RGBA":
            bg.paste(composite, mask=composite.split()[-1])
            composite = bg
        else:
            composite = composite.convert("RGB")
    width, height = composite.size
    assert (width, height) == (W, H)

    prepared: list[tuple[str, int, int, int, int, Image.Image]] = []
    for layer in layers:
        img = layer.image
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        if img.size == (W, H) and (layer.left, layer.top) == (0, 0):
            tight = tight_rgba(img)
            if tight is None:
                continue
            l, t, w, h, crop = tight
        else:
            l, t, w, h, crop = layer.left, layer.top, img.width, img.height, img
            if w <= 0 or h <= 0:
                continue
        prepared.append((layer.name, l, t, w, h, crop))

    layer_records = bytearray()
    channel_data = bytearray()
    for name, l, t, w, h, crop in prepared:
        r, g, b, a = split_planes(crop)
        ch = [
            (-1, rle_channel(a, w, h)),
            (0, rle_channel(r, w, h)),
            (1, rle_channel(g, w, h)),
            (2, rle_channel(b, w, h)),
        ]
        extra = luni_block(name)
        name_bytes = pascal_name(name)
        extra_data = struct.pack(">I", 0) + struct.pack(">I", 0) + name_bytes + extra
        rec = b""
        rec += struct.pack(">iiii", t, l, t + h, l + w)
        rec += struct.pack(">H", 4)
        for cid, data in ch:
            rec += struct.pack(">hI", cid, len(data))
        rec += b"8BIM" + b"norm"
        rec += struct.pack(">BBBB", 255, 0, 0, 0)
        rec += struct.pack(">I", len(extra_data))
        rec += extra_data
        layer_records += rec
        for _, data in ch:
            channel_data += data

    layer_count = len(prepared)
    layer_info_body = struct.pack(">h", layer_count) + layer_records + channel_data
    if len(layer_info_body) % 2:
        layer_info_body += b"\x00"
    layer_info = struct.pack(">I", len(layer_info_body)) + layer_info_body
    global_mask = struct.pack(">I", 0)
    section_data = layer_info + global_mask
    layer_mask_section = struct.pack(">I", len(section_data)) + section_data

    res_data = struct.pack(">IHH IHH", 72 << 16, 1, 1, 72 << 16, 1, 1)
    res_block = b"8BIM" + struct.pack(">H", 1005) + b"\x00\x00" + struct.pack(">I", len(res_data)) + res_data
    if len(res_data) % 2:
        res_block += b"\x00"
    resources = struct.pack(">I", len(res_block)) + res_block

    cr, cg, cb = composite.split()
    comp = bytearray(struct.pack(">H", 1))
    row_lens = []
    packed_rows = []
    for plane in (cr.tobytes(), cg.tobytes(), cb.tobytes()):
        for y in range(height):
            packed = packbits(plane[y * width : (y + 1) * width])
            row_lens.append(len(packed))
            packed_rows.append(packed)
    comp.extend(struct.pack(">" + "H" * (height * 3), *row_lens))
    comp.extend(b"".join(packed_rows))

    header = b"8BPS" + struct.pack(">H", 1) + b"\x00" * 6
    header += struct.pack(">HIIHH", 3, height, width, 8, 3)
    color_mode = struct.pack(">I", 0)

    data = header + color_mode + resources + layer_mask_section + bytes(comp)
    path.write_bytes(data)
    return len(data)


def find_rsvg() -> str:
    for candidate in ("rsvg-convert", "/opt/homebrew/bin/rsvg-convert", "/usr/local/bin/rsvg-convert", "/usr/bin/rsvg-convert"):
        path = shutil.which(candidate) if not candidate.startswith("/") else (candidate if Path(candidate).exists() else None)
        if path:
            return path
    sys.exit("rsvg-convert is required (install librsvg)")


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
        ctype = resp.headers.get("Content-Type", "")
    if not data.startswith(b"<?xml") and not data.startswith(b"<svg") and b"<svg" not in data[:200]:
        sys.exit(f"not an SVG at {url} (content-type {ctype}, {len(data)} bytes)")
    dest.write_bytes(data)


def alpha_bbox(im: Image.Image, threshold: int = 16) -> tuple[int, int, int, int] | None:
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    mask = im.getchannel("A").point(lambda p, t=threshold: 255 if p >= t else 0)
    return mask.getbbox()


def render_svg(rsvg: str, svg_path: Path) -> Image.Image:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        png_path = Path(tmp.name)
    try:
        subprocess.run(
            [rsvg, "-w", "800", "-a", "--background-color=none", "-o", str(png_path), str(svg_path)],
            check=True,
            capture_output=True,
        )
        im = Image.open(png_path).convert("RGBA")
    finally:
        png_path.unlink(missing_ok=True)
    return im


def svg_ink_colors(svg_path: Path) -> list[tuple[int, int, int]]:
    """Solid fill colors declared in the SVG (Open Doodles are two or three inks)."""
    import re

    svg_text = svg_path.read_text(encoding="utf-8")
    found: list[tuple[int, int, int]] = []
    seen: set[tuple[int, int, int]] = set()
    for raw in re.findall(r"fill=[\"\']#([0-9A-Fa-f]{3,8})[\"\']", svg_text):
        if len(raw) == 3:
            raw = "".join(ch * 2 for ch in raw)
        elif len(raw) == 4:
            raw = "".join(ch * 2 for ch in raw[:3])
        elif len(raw) == 8:
            raw = raw[:6]
        if len(raw) != 6:
            continue
        rgb = (int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))
        if rgb not in seen:
            seen.add(rgb)
            found.append(rgb)
    if not found:
        found = [(0, 0, 0), (255, 86, 120)]
    return found


def snap_to_inks(art: Image.Image, inks: list[tuple[int, int, int]], alpha_cut: int = 64) -> Image.Image:
    """Restore crisp vector fills after rasterization.

    librsvg anti-aliases edges into many mid-tones, which inflate RLE size past
    the 100 KB budget. Snapping each opaque pixel to the SVG's own ink colors
    recovers the original flat fills and keeps every 300 x 400 PSD under budget.
    """
    art = art.convert("RGBA")
    src = art.tobytes()
    out = bytearray(len(src))
    for i in range(0, len(src), 4):
        r, g, b, a = src[i], src[i + 1], src[i + 2], src[i + 3]
        if a < alpha_cut:
            continue
        best = inks[0]
        best_d = 1 << 30
        for ir, ig, ib in inks:
            d = (r - ir) * (r - ir) + (g - ig) * (g - ig) + (b - ib) * (b - ib)
            if d < best_d:
                best_d = d
                best = (ir, ig, ib)
        # Pale fringe against the paper is not ink; leave it transparent.
        pale = r + g + b
        if best_d > 80 * 80 and pale > 480:
            continue
        out[i], out[i + 1], out[i + 2], out[i + 3] = best[0], best[1], best[2], 255
    return Image.frombytes("RGBA", art.size, bytes(out))


def fit_artwork(im: Image.Image, inks: list[tuple[int, int, int]]) -> tuple[Image.Image, int, int]:
    bbox = alpha_bbox(im)
    if not bbox:
        sys.exit("rendered SVG was fully transparent")
    cropped = im.crop(bbox)
    max_w = int(W * (1 - 2 * MARGIN))
    max_h = int(H * (1 - 2 * MARGIN))
    cw, ch = cropped.size
    scale = min(max_w / cw, max_h / ch)
    nw = max(1, round(cw * scale))
    nh = max(1, round(ch * scale))
    fitted = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    fitted = snap_to_inks(fitted, inks)
    tight = alpha_bbox(fitted, threshold=1)
    if tight:
        l, t, r, b = tight
        fitted = fitted.crop(tight)
        x = (W - nw) // 2 + l
        y = (H - nh) // 2 + t
        return fitted, x, y
    x = (W - nw) // 2
    y = (H - nh) // 2
    return fitted, x, y


def compose(sample: Sample, artwork: Image.Image, x: int, y: int) -> tuple[list[Layer], Image.Image]:
    paper = Image.new("RGBA", (W, H), sample.paper + (255,))
    art_full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    art_full.paste(artwork, (x, y), artwork)
    composite = Image.new("RGB", (W, H), sample.paper)
    composite.paste(artwork.convert("RGB"), (x, y), artwork)
    layers = [
        Layer("Paper", paper, 0, 0),
        Layer("Artwork", artwork, x, y),
    ]
    return layers, composite


def write_readme(sizes: dict[str, tuple[int, int]]) -> None:
    lines = [
        "# Home sample PSDs",
        "",
        "Twenty small layered sample documents shown as cards on the SimplePhoto start",
        "screen (300 × 400 px, RGB, under 100 KB each), plus a matching PNG thumbnail",
        f"({THUMB_W} × {THUMB_H}) used by the start-screen cards. The thumbnails are",
        "loaded from this same-origin folder at runtime; they are not packed into the",
        "WASM binary, and the extension does not fetch them from the network.",
        "",
        "Regenerated by `scripts/generate-sample-psds.py`, which downloads the official",
        "Open Doodles SVGs and composites each illustration onto a paper layer.",
        "",
        "## License",
        "",
        f"Illustrations are **{COLLECTION}** by **{AUTHOR}**, released under",
        f"[{LICENSE}]({LICENSE_URL}). The author's site ({SITE}) states they are free",
        "for commercial and personal use and that credit is not required. Credit is",
        "given here anyway so redistributors of this Chrome extension can see the",
        "source of every file.",
        "",
        "unDraw was considered as a source but was not used: its license does not",
        "allow redistributing the illustrations in a pack.",
        "",
        "## Catalog",
        "",
        "| File | English | 中文 | Source SVG | License | PSD | PNG |",
        "| --- | --- | --- | --- | --- | ---: | ---: |",
    ]
    for sample in SAMPLES:
        psd_n, png_n = sizes[sample.id]
        url = source_url(sample.id)
        lines.append(
            f"| `{sample.id}.psd` / `{sample.id}.png` | {sample.name} | {sample.name_zh} "
            f"| [{sample.id}.svg]({url}) | {LICENSE} | {psd_n:,} B | {png_n:,} B |"
        )
    lines.extend(
        [
            "",
            "## Layers",
            "",
            "Each PSD has two layers: **Paper** (a solid tinted background) and **Artwork**",
            "(the downloaded illustration, cropped to its ink and fitted with a 10% margin).",
            "After rasterizing the SVG, opaque pixels are snapped back to the file's own",
            "fill colors so the doodle stays crisp and each PSD stays under 100 KB.",
            "",
        ]
    )
    OUT.joinpath("README.md").write_text("\n".join(lines), encoding="utf-8")


def write_notice() -> None:
    body = f"""Third-party notices for SimplePhoto
==================================

The Home-screen sample illustrations in `extension/samples/` are Open Doodles
by {AUTHOR} ({SITE}), downloaded from {S3}/
and packaged as layered PSD documents with PNG thumbnails.

  Collection : {COLLECTION}
  Author     : {AUTHOR}
  License    : {LICENSE}
  License URI: {LICENSE_URL}

The author's site states the doodles are free for commercial and personal use
and that credit is not required. Attribution is included here for every
shipped file.

"""
    for sample in SAMPLES:
        body += f"  {sample.id}.psd / {sample.id}.png\n"
        body += f"    Source : {source_url(sample.id)}\n"
        body += f"    Author : {AUTHOR}\n"
        body += f"    License: {LICENSE}\n\n"
    NOTICE.write_text(body, encoding="utf-8")


def write_sources_json() -> None:
    # Kept next to the script's cache docs; the committed record is README + NOTICE.
    payload = {
        "collection": COLLECTION,
        "author": AUTHOR,
        "license": LICENSE,
        "license_url": LICENSE_URL,
        "site": SITE,
        "samples": [
            {
                "id": s.id,
                "name": s.name,
                "name_zh": s.name_zh,
                "source": source_url(s.id),
                "paper": list(s.paper),
            }
            for s in SAMPLES
        ],
    }
    (OUT / "sources.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    rsvg = find_rsvg()
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    # Remove previous sample rasters so leftover procedural PSDs cannot ship.
    for pattern in ("*.psd", "*.png", "sources.json"):
        for old in OUT.glob(pattern):
            old.unlink()

    sizes: dict[str, tuple[int, int]] = {}
    for sample in SAMPLES:
        svg = CACHE / f"{sample.id}.svg"
        url = source_url(sample.id)
        if not svg.exists() or svg.stat().st_size < 100:
            print(f"download {url}")
            download(url, svg)
        else:
            print(f"cached  {svg.name} ({svg.stat().st_size} bytes)")
        im = render_svg(rsvg, svg)
        inks = svg_ink_colors(svg)
        artwork, x, y = fit_artwork(im, inks)
        layers, composite = compose(sample, artwork, x, y)
        psd_path = OUT / f"{sample.id}.psd"
        png_path = OUT / f"{sample.id}.png"
        size = write_psd(psd_path, layers, composite)
        thumb = composite.resize((THUMB_W, THUMB_H), Image.Resampling.LANCZOS)
        thumb.save(png_path, format="PNG", optimize=True)
        png_n = png_path.stat().st_size
        sizes[sample.id] = (size, png_n)
        flag = " OK" if size < MAX_PSD else " OVERSIZE"
        print(f"  {sample.id}.psd {size} B  {sample.id}.png {png_n} B{flag}")
        if size >= MAX_PSD:
            sys.exit(f"{psd_path} is {size} bytes, over the 100 KB budget")

    write_readme(sizes)
    write_notice()
    write_sources_json()
    max_psd = max(v[0] for v in sizes.values())
    print(f"wrote {len(SAMPLES)} samples to {OUT} (max PSD {max_psd} B)")


if __name__ == "__main__":
    main()
