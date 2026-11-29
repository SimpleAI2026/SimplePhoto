#!/usr/bin/env python3
"""Download openly licensed landscape photos and package them as Home sample PSDs.

The previous pack used CC0 Open Doodles (flat ink, 300 × 400, PackBits). This
pipeline instead downloads wallpaper / landscape photographs from Wikimedia
Commons (CC0, public domain, or CC BY — never CC BY-SA / CC BY-NC, and never
Pinterest) and writes 1080 × 1440 layered RGB PSDs plus same-origin JPEG
thumbnails that the start-screen cards preview without packing bitmap data
into the WASM binary or fetching anything at runtime.

A 1080 × 1440 photograph does not fit the old 100 KB PackBits budget: Zip /
ZipPrediction of natural image data is typically 1.5–4 MB per RGB copy, which
would push the extension zip well past a small zip budget. The writer
therefore stores the Photo layer (and the merged preview) as a baseline JPEG
under compression method 8, which PhotoCraft's importer understands. Adobe
Photoshop may not decode that channel data. Quality is wallpaper-like
(JPEG q=85); do not crush it just to stay under a zip cap.

Usage (from the repository root):

    python3 scripts/generate-sample-psds.py

Sources are cached in `.cache/sample-photos/` (gitignored). Outputs:

    extension/samples/<id>.psd   1080 × 1440, RGB, layered (Paper + Photo)
    extension/samples/<id>.jpg   270 × 360 thumbnail of the same crop
    extension/samples/README.md  catalog, source URLs, authors, and licenses
    extension/samples/sources.json
    NOTICE and extension/NOTICE  third-party attribution
"""

from __future__ import annotations

import io
import json
import struct
import sys
import time
import urllib.parse
import urllib.request
import zlib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "sample-photos"
OUT = ROOT / "extension" / "samples"
NOTICE = ROOT / "NOTICE"
EXT_NOTICE = ROOT / "extension" / "NOTICE"

W, H = 1080, 1440
THUMB_W, THUMB_H = 270, 360
JPEG_QUALITY = 85
THUMB_QUALITY = 82
DOWNLOAD_WIDTH = 3840
# Historical cap from the typographic / SVG packs; photographs will exceed it.
SOFT_PSD_CAP = 100 * 1024
USER_AGENT = "SimplePhoto/0.1 (sample packager; https://github.com/SimpleAI2026/SimplePhoto)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
# Non-standard PSD compression: a baseline JPEG of the RGB image.
COMPRESSION_JPEG = 8


@dataclass(frozen=True)
class Sample:
    id: str
    name: str
    name_zh: str
    commons_title: str
    author: str
    license: str
    license_url: str
    # Crop window origin along the leftover axis (0 = top/left, 1 = bottom/right).
    focus_x: float = 0.5
    focus_y: float = 0.42


# Nineteen distinct landscapes, one subject each, mixed authors and licenses.
SAMPLES: list[Sample] = [
    Sample(
        "matterhorn-sunset",
        "Matterhorn Sunset",
        "马特洪峰日落",
        "File:Matterhorn sunset 2016 (Unsplash).jpg",
        "Sam Ferrara",
        "CC0 1.0",
        "https://creativecommons.org/publicdomain/zero/1.0/",
        0.50,
        0.40,
    ),
    Sample(
        "canyon-sunrise",
        "Canyon Sunrise",
        "峡谷日出",
        "File:Sunrise from Grand Canyon Village - 8349 (55121088440).jpg",
        "Grand Canyon NPS",
        "Public domain",
        "https://creativecommons.org/publicdomain/mark/1.0/",
        0.50,
        0.45,
    ),
    Sample(
        "moraine-lake",
        "Moraine Lake",
        "梦莲湖",
        "File:Lake Moraine-Banff National Park.jpg",
        "Florian Fuchs",
        "CC BY 3.0",
        "https://creativecommons.org/licenses/by/3.0/",
        0.50,
        0.42,
    ),
    Sample(
        "desert-dunes",
        "Desert Dunes",
        "沙漠沙丘",
        "File:Utah Dunes Landscape - West Desert District.jpg",
        "Bureau of Land Management / Bob Wick",
        "Public domain",
        "https://creativecommons.org/publicdomain/mark/1.0/",
        0.50,
        0.40,
    ),
    Sample(
        "milky-way",
        "Milky Way",
        "银河",
        "File:Night Sky - Boney Mountain & Milky Way (11074300594).jpg",
        "Santa Monica Mountains National Recreation Area",
        "Public domain",
        "https://creativecommons.org/publicdomain/mark/1.0/",
        0.50,
        0.35,
    ),
    Sample(
        "turquoise-beach",
        "Turquoise Beach",
        "碧蓝海滩",
        "File:Malapascua (island), Tropical beach, Turquoise water, Philippines.jpg",
        "Vyacheslav Argenberg",
        "CC BY 4.0",
        "https://creativecommons.org/licenses/by/4.0/",
        0.50,
        0.45,
    ),
    Sample(
        "redwood-grove",
        "Redwood Grove",
        "红杉林",
        "File:Sequoia sempervirens Big Basin Redwoods State Park 1.jpg",
        "Brian Gratwicke",
        "CC BY 2.0",
        "https://creativecommons.org/licenses/by/2.0/",
        0.50,
        0.40,
    ),
    Sample(
        "seljalandsfoss",
        "Seljalandsfoss",
        "塞里亚兰瀑布",
        "File:Seljalandsfoss Waterfall, Iceland, 20240720 1500 3096.jpg",
        "Jakub Hałun",
        "CC BY 4.0",
        "https://creativecommons.org/licenses/by/4.0/",
        0.50,
        0.50,
    ),
    Sample(
        "rice-terraces",
        "Rice Terraces",
        "梯田",
        "File:Hani Rice Terraces (53696485640).jpg",
        "xiquinhosilva",
        "CC BY 2.0",
        "https://creativecommons.org/licenses/by/2.0/",
        0.50,
        0.45,
    ),
    Sample(
        "cherry-bay",
        "Cherry Blossoms",
        "樱花海湾",
        "File:Miyagi-Landscape of cherry blossoms and Matsushima Bay-xl.jpg",
        "Makoto_Lab",
        "CC BY 4.0",
        "https://creativecommons.org/licenses/by/4.0/",
        0.50,
        0.50,
    ),
    Sample(
        "antelope-canyon",
        "Antelope Canyon",
        "羚羊峡谷",
        "File:USA Antelope-Canyon.jpg",
        "Lucas Löffler",
        "Public domain",
        "https://creativecommons.org/publicdomain/mark/1.0/",
        0.50,
        0.45,
    ),
    Sample(
        "torres-del-paine",
        "Torres del Paine",
        "百内国家公园",
        "File:Lake Nordenskjoe with mountains Torres Del Paine National Park Chile.jpg",
        "amanderson2",
        "CC BY 2.0",
        "https://creativecommons.org/licenses/by/2.0/",
        0.50,
        0.40,
    ),
    Sample(
        "kirkjufell",
        "Kirkjufell",
        "教堂山",
        "File:Kirkjufell, Iceland (Unsplash LoKG7kKx7Zc).jpg",
        "Steven Diaz",
        "CC0 1.0",
        "https://creativecommons.org/publicdomain/zero/1.0/",
        0.50,
        0.42,
    ),
    Sample(
        "zhangjiajie",
        "Zhangjiajie",
        "张家界",
        "File:Zhangjiajie National Forest Park.jpg",
        "Kuruman",
        "CC BY 2.0",
        "https://creativecommons.org/licenses/by/2.0/",
        0.50,
        0.40,
    ),
    Sample(
        "plitvice-lakes",
        "Plitvice Lakes",
        "十六湖",
        "File:Croatia - Plitvice Lakes National Park.jpg",
        "5snake5",
        "CC0 1.0",
        "https://creativecommons.org/publicdomain/zero/1.0/",
        0.50,
        0.45,
    ),
    Sample(
        "yosemite-meadow",
        "Yosemite Meadow",
        "优胜美地",
        "File:Yosemite meadows 2004-09-04.jpg",
        "Jon Sullivan",
        "Public domain",
        "https://creativecommons.org/publicdomain/mark/1.0/",
        0.50,
        0.42,
    ),
    Sample(
        "autumn-forest",
        "Autumn Forest",
        "红叶森林",
        "File:Autumn forest in Nasu (52509047792).jpg",
        "Raita Futo",
        "CC BY 2.0",
        "https://creativecommons.org/licenses/by/2.0/",
        0.50,
        0.45,
    ),
    Sample(
        "aurora-night",
        "Aurora",
        "极光",
        "File:Green lights on sky at night northern lights.jpg",
        "Primmer, Rich and Rose, U.S. Fish and Wildlife Service",
        "Public domain",
        "https://creativecommons.org/publicdomain/mark/1.0/",
        0.50,
        0.48,
    ),
    Sample(
        "lavender-fields",
        "Lavender Fields",
        "薰衣草田",
        "File:Lavender field at the foot of the Alps, Provence, France (51695209778).jpg",
        "dronepicr",
        "CC BY 2.0",
        "https://creativecommons.org/licenses/by/2.0/",
        0.50,
        0.45,
    ),
]


def file_page_url(title: str) -> str:
    return "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))


def cache_name(title: str) -> str:
    import re

    slug = title.replace("File:", "")
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", slug)
    return slug[:120]


def predict_plane(plane: bytes, width: int, height: int) -> bytes:
    out = bytearray(plane)
    for y in range(height):
        row = memoryview(out)[y * width : (y + 1) * width]
        for i in range(width - 1, 0, -1):
            row[i] = (row[i] - row[i - 1]) & 0xFF
    return bytes(out)


def zip_channel(plane: bytes, width: int, height: int) -> bytes:
    packed = zlib.compress(predict_plane(plane, width, height), 9)
    return struct.pack(">H", 3) + packed


def zip_planes(planes: list[bytes], width: int, height: int) -> bytes:
    buf = bytearray()
    for plane in planes:
        buf.extend(predict_plane(plane, width, height))
    return struct.pack(">H", 3) + zlib.compress(bytes(buf), 9)


def jpeg_bytes(img: Image.Image, quality: int) -> bytes:
    if img.mode != "RGB":
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True, subsampling=2)
    return buf.getvalue()


def jpeg_channel(data: bytes) -> bytes:
    return struct.pack(">H", COMPRESSION_JPEG) + data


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


def cover_crop(im: Image.Image, tw: int, th: int, focus_x: float, focus_y: float) -> Image.Image:
    im = im.convert("RGB")
    sw, sh = im.size
    scale = max(tw / sw, th / sh)
    nw = max(tw, int(round(sw * scale)))
    nh = max(th, int(round(sh * scale)))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = int(round((nw - tw) * focus_x))
    top = int(round((nh - th) * focus_y))
    left = max(0, min(left, nw - tw))
    top = max(0, min(top, nh - th))
    return im.crop((left, top, left + tw, top + th))


def paper_color(im: Image.Image) -> tuple[int, int, int]:
    small = im.resize((18, 24), Image.Resampling.BOX)
    raw = small.tobytes()
    n = len(raw) // 3
    r = sum(raw[i] for i in range(0, len(raw), 3)) // n
    g = sum(raw[i] for i in range(1, len(raw), 3)) // n
    b = sum(raw[i] for i in range(2, len(raw), 3)) // n
    # Nudge toward a muted placeholder so the loading card stays calm.
    return ((r * 4 + 128) // 5, (g * 4 + 128) // 5, (b * 4 + 128) // 5)


def write_layer_record(name: str, channels: list[tuple[int, bytes]], top: int, left: int, bottom: int, right: int) -> tuple[bytes, bytes]:
    extra = luni_block(name)
    name_bytes = pascal_name(name)
    extra_data = struct.pack(">I", 0) + struct.pack(">I", 0) + name_bytes + extra
    rec = b""
    rec += struct.pack(">iiii", top, left, bottom, right)
    rec += struct.pack(">H", len(channels))
    for cid, data in channels:
        rec += struct.pack(">hI", cid, len(data))
    rec += b"8BIM" + b"norm"
    rec += struct.pack(">BBBB", 255, 0, 0, 0)
    rec += struct.pack(">I", len(extra_data))
    rec += extra_data
    body = b"".join(data for _, data in channels)
    return rec, body


def write_psd(path: Path, photo: Image.Image, paper: tuple[int, int, int], jpeg: bytes) -> int:
    if photo.mode != "RGB":
        photo = photo.convert("RGB")
    width, height = photo.size
    assert (width, height) == (W, H)

    pr = bytes([paper[0]]) * (width * height)
    pg = bytes([paper[1]]) * (width * height)
    pb = bytes([paper[2]]) * (width * height)
    paper_ch = [
        (0, zip_channel(pr, width, height)),
        (1, zip_channel(pg, width, height)),
        (2, zip_channel(pb, width, height)),
    ]
    # Photo RGB is one color JPEG on channel 0; 1 and 2 are empty JPEG stubs
    # (the PhotoCraft importer expands the color JPEG across R, G and B).
    photo_jpeg = jpeg_channel(jpeg)
    photo_ch = [
        (0, photo_jpeg),
        (1, struct.pack(">H", COMPRESSION_JPEG)),
        (2, struct.pack(">H", COMPRESSION_JPEG)),
    ]

    layer_records = bytearray()
    channel_data = bytearray()
    for name, chans in (("Paper", paper_ch), ("Photo", photo_ch)):
        rec, body = write_layer_record(name, chans, 0, 0, height, width)
        layer_records += rec
        channel_data += body

    layer_info_body = struct.pack(">h", 2) + layer_records + channel_data
    if len(layer_info_body) % 2:
        layer_info_body += b"\x00"
    layer_info = struct.pack(">I", len(layer_info_body)) + layer_info_body
    global_mask = struct.pack(">I", 0)
    section_data = layer_info + global_mask
    layer_mask_section = struct.pack(">I", len(section_data)) + section_data

    res_data = struct.pack(">IHH IHH", 72 << 16, 1, 1, 72 << 16, 1, 1)
    res_block = b"8BIM" + struct.pack(">H", 1005) + b"\x00\x00" + struct.pack(">I", len(res_data)) + res_data
    resources = struct.pack(">I", len(res_block)) + res_block

    # Merged preview is the same JPEG so a flattened fallback still looks right.
    merged = jpeg_channel(jpeg)

    header = b"8BPS" + struct.pack(">H", 1) + b"\x00" * 6
    header += struct.pack(">HIIHH", 3, height, width, 8, 3)
    color_mode = struct.pack(">I", 0)
    data = header + color_mode + resources + layer_mask_section + merged
    path.write_bytes(data)
    return len(data)


def api(params: dict) -> dict:
    query = dict(params)
    query.setdefault("format", "json")
    query.setdefault("formatversion", "2")
    url = COMMONS_API + "?" + urllib.parse.urlencode(query)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def fetch(url: str, dest: Path, tries: int = 4) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    last_err: Exception | None = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "image/jpeg,image/*"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = resp.read()
            if len(data) < 10_000:
                raise RuntimeError(f"too small: {len(data)} bytes from {url}")
            tmp.write_bytes(data)
            tmp.replace(dest)
            return len(data)
        except Exception as exc:  # noqa: BLE001 — retry then raise
            last_err = exc
            print(f"  retry {i + 1}: {exc}")
            time.sleep(1.5 * (i + 1))
    raise last_err or RuntimeError(f"download failed: {url}")


def ensure_sources() -> dict[str, dict]:
    """Resolve a reasonably-sized download URL for each Commons file."""
    titles = [s.commons_title for s in SAMPLES]
    res = api(
        {
            "action": "query",
            "titles": "|".join(titles),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": DOWNLOAD_WIDTH,
        }
    )
    pages = {p["title"]: p for p in res.get("query", {}).get("pages", [])}
    info: dict[str, dict] = {}
    for sample in SAMPLES:
        page = pages.get(sample.commons_title)
        if not page or page.get("missing") or not page.get("imageinfo"):
            sys.exit(f"Commons title not found or missing imageinfo: {sample.commons_title}")
        ii = page["imageinfo"][0]
        url = ii.get("thumburl") or ii["url"].split("?")[0]
        info[sample.id] = {
            "page": file_page_url(sample.commons_title),
            "original_url": ii["url"].split("?")[0],
            "download_url": url,
            "download_width": ii.get("thumbwidth") or ii["width"],
            "download_height": ii.get("thumbheight") or ii["height"],
            "width": ii["width"],
            "height": ii["height"],
        }
    return info


def write_readme(rows: list[dict]) -> None:
    lines = [
        "# Home sample PSDs",
        "",
        "Nineteen wallpaper / landscape photographs shown as cards on the SimplePhoto",
        "start screen (1080 × 1440 px, RGB, layered), plus a matching JPEG thumbnail",
        f"({THUMB_W} × {THUMB_H}) used by the start-screen cards. The thumbnails are",
        "loaded from this same-origin folder at runtime; they are not packed into the",
        "WASM binary, and the extension does not fetch them from the network.",
        "",
        "Regenerated by `scripts/generate-sample-psds.py`, which downloads the source",
        "photographs from [Wikimedia Commons](https://commons.wikimedia.org/) and",
        "cover-crops them to 1080 × 1440 (3:4). Pinterest pins are not used: they are",
        "typically copyrighted, and that board is not clearly owned by this project.",
        "",
        "## License",
        "",
        "Every file is CC0, public domain, or CC BY (2.0 / 3.0 / 4.0). CC BY-SA and",
        "CC BY-NC works were skipped. CC BY files require attribution; the author,",
        "Commons file page, and license are listed below and in `NOTICE`.",
        "",
        "## Encoding",
        "",
        "Each PSD has two layers: **Paper** (a muted average of the crop, stored with",
        "ZIP prediction) and **Photo** (the cover-cropped photograph). The Photo layer",
        "and the merged composite store a baseline JPEG (quality 85) under compression",
        "method 8, which the PhotoCraft importer decodes. This is not a standard Adobe",
        "PSD compression method; Photoshop may not display the photograph. Standard",
        "ZIP / ZipPrediction of a 1080 × 1440 photo is typically 1.5–4 MB per RGB copy,",
        "which would overflow a small extension zip budget. Quality is kept at JPEG q=85 rather than crushed to fit. The old 100 KB",
        "per-PSD cap was for flat SVG / typographic art and is not applied here.",
        "",
        "## Catalog",
        "",
        "| File | English | 中文 | Author | License | Source | PSD | JPEG |",
        "| --- | --- | --- | --- | --- | --- | ---: | ---: |",
    ]
    for row in rows:
        s: Sample = row["sample"]
        lines.append(
            f"| `{s.id}.psd` / `{s.id}.jpg` | {s.name} | {s.name_zh} "
            f"| {s.author} | [{s.license}]({s.license_url}) "
            f"| [{s.commons_title.removeprefix('File:')}]({row['page']}) "
            f"| {row['psd']:,} B | {row['thumb']:,} B |"
        )
    lines.extend(["", ""])
    OUT.joinpath("README.md").write_text("\n".join(lines), encoding="utf-8")


def write_notice(rows: list[dict]) -> None:
    body = """Third-party notices for SimplePhoto
==================================

The Home-screen sample photographs in `extension/samples/` are landscape /
wallpaper photos from Wikimedia Commons, cover-cropped to 1080 × 1440 and
packaged as layered PSD documents with JPEG thumbnails. Pinterest content
is not included.

Each file's author, source page, and license are listed below. Works under
CC BY require attribution; credit is given for every file, including CC0
and public-domain photographs.

"""
    for row in rows:
        s: Sample = row["sample"]
        body += f"  {s.id}.psd / {s.id}.jpg\n"
        body += f"    Title  : {s.commons_title.removeprefix('File:')}\n"
        body += f"    Author : {s.author}\n"
        body += f"    Source : {row['page']}\n"
        body += f"    Media  : {row['original_url']}\n"
        body += f"    License: {s.license}\n"
        body += f"    License URI: {s.license_url}\n\n"
    NOTICE.write_text(body, encoding="utf-8")
    EXT_NOTICE.write_text(body, encoding="utf-8")


def write_sources_json(rows: list[dict]) -> None:
    payload = {
        "canvas": [W, H],
        "thumb": [THUMB_W, THUMB_H],
        "jpeg_quality": JPEG_QUALITY,
        "compression": "jpeg-8",
        "samples": [
            {
                "id": row["sample"].id,
                "name": row["sample"].name,
                "name_zh": row["sample"].name_zh,
                "author": row["sample"].author,
                "license": row["sample"].license,
                "license_url": row["sample"].license_url,
                "commons_title": row["sample"].commons_title,
                "source": row["page"],
                "media": row["original_url"],
                "paper": list(row["paper"]),
                "psd_bytes": row["psd"],
                "thumb_bytes": row["thumb"],
            }
            for row in rows
        ],
    }
    (OUT / "sources.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_rust_catalog(rows: list[dict]) -> None:
    lines = ["/// The nineteen shipped sample PSDs, in card order after the open card.", "pub const SAMPLES: &[Sample] = &["]
    for row in rows:
        s: Sample = row["sample"]
        r, g, b = row["paper"]
        lines.append(
            f'    Sample {{ id: "{s.id}", name: "{s.name}", detail: "1080 × 1440 px", paper: [{r}, {g}, {b}] }},'
        )
    lines.append("];")
    path = ROOT / ".cache" / "home_samples_catalog.rs"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote Rust catalog snippet to {path}")


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    for pattern in ("*.psd", "*.png", "*.jpg", "sources.json"):
        for old in OUT.glob(pattern):
            old.unlink()

    def meets_canvas(w: int, h: int) -> bool:
        return w >= W and h >= H

    print("resolving Wikimedia Commons download URLs…")
    sources = ensure_sources()
    rows: list[dict] = []
    for sample in SAMPLES:
        src = sources[sample.id]
        dest = CACHE / cache_name(sample.commons_title)
        use_cached = False
        if dest.exists() and dest.stat().st_size > 10_000:
            with Image.open(dest) as cached:
                cw, ch = cached.size
            if meets_canvas(cw, ch):
                print(f"cached  {dest.name} ({cw}×{ch}, {dest.stat().st_size} bytes)")
                use_cached = True
            else:
                print(f"cached too small {dest.name} ({cw}×{ch}), re-fetching")
        if not use_cached:
            url = src["download_url"]
            if not meets_canvas(src["download_width"], src["download_height"]):
                url = src["original_url"]
                print(f"thumb too small {src['download_width']}×{src['download_height']}, using original")
            print(f"download {url}")
            fetch(url, dest)
            print(f"  saved {dest.stat().st_size} bytes")
        im = Image.open(dest)
        crop = cover_crop(im, W, H, sample.focus_x, sample.focus_y)
        paper = paper_color(crop)
        jpeg = jpeg_bytes(crop, JPEG_QUALITY)
        psd_path = OUT / f"{sample.id}.psd"
        thumb_path = OUT / f"{sample.id}.jpg"
        size = write_psd(psd_path, crop, paper, jpeg)
        thumb = crop.resize((THUMB_W, THUMB_H), Image.Resampling.LANCZOS)
        thumb.save(thumb_path, format="JPEG", quality=THUMB_QUALITY, optimize=True, subsampling=2)
        thumb_n = thumb_path.stat().st_size
        flag = "" if size < SOFT_PSD_CAP else f"  (over historical {SOFT_PSD_CAP} B cap)"
        print(f"  {sample.id}.psd {size} B  {sample.id}.jpg {thumb_n} B  jpeg {len(jpeg)} B{flag}")
        rows.append(
            {
                "sample": sample,
                "paper": paper,
                "psd": size,
                "thumb": thumb_n,
                "page": src["page"],
                "original_url": src["original_url"],
            }
        )

    keep = {s.id for s in SAMPLES}
    for leftover in list(OUT.glob("*.psd")) + list(OUT.glob("*.jpg")):
        if leftover.stem not in keep:
            print(f"removing leftover {leftover.name}")
            leftover.unlink()

    write_readme(rows)
    write_notice(rows)
    write_sources_json(rows)
    write_rust_catalog(rows)
    psd_sizes = [r["psd"] for r in rows]
    thumb_sizes = [r["thumb"] for r in rows]
    print(
        f"wrote {len(SAMPLES)} samples to {OUT} "
        f"(PSD min {min(psd_sizes)} B, max {max(psd_sizes)} B, "
        f"sum {sum(psd_sizes) + sum(thumb_sizes)} B)"
    )


if __name__ == "__main__":
    main()
