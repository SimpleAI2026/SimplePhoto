#!/usr/bin/env python3
"""Generate the bundled Home-screen sample PSDs (layered, RLE, under 100 KiB each)."""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "extension" / "samples"
DW, DH = 420, 560
W, H = 300, 400
MAX_BYTES = 100 * 1024

FONTS = {
    "didot": ("/System/Library/Fonts/Supplemental/Didot.ttc", 0),
    "didot-italic": ("/System/Library/Fonts/Supplemental/Didot.ttc", 1),
    "didot-bold": ("/System/Library/Fonts/Supplemental/Didot.ttc", 2),
    "georgia": ("/System/Library/Fonts/Supplemental/Georgia.ttf", 0),
    "georgia-bold": ("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", 0),
    "georgia-italic": ("/System/Library/Fonts/Supplemental/Georgia Italic.ttf", 0),
    "futura": ("/System/Library/Fonts/Supplemental/Futura.ttc", 0),
    "futura-bold": ("/System/Library/Fonts/Supplemental/Futura.ttc", 2),
    "futura-cond": ("/System/Library/Fonts/Supplemental/Futura.ttc", 3),
    "gill": ("/System/Library/Fonts/Supplemental/GillSans.ttc", 0),
    "gill-bold": ("/System/Library/Fonts/Supplemental/GillSans.ttc", 1),
    "gill-light": ("/System/Library/Fonts/Supplemental/GillSans.ttc", 7),
    "gill-semi": ("/System/Library/Fonts/Supplemental/GillSans.ttc", 4),
    "bodoni": ("/System/Library/Fonts/Supplemental/Bodoni 72.ttc", 0),
    "bodoni-italic": ("/System/Library/Fonts/Supplemental/Bodoni 72.ttc", 1),
    "bodoni-bold": ("/System/Library/Fonts/Supplemental/Bodoni 72.ttc", 2),
    "neue": ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
    "neue-bold": ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
    "neue-light": ("/System/Library/Fonts/HelveticaNeue.ttc", 7),
    "neue-ultralight": ("/System/Library/Fonts/HelveticaNeue.ttc", 5),
    "times": ("/System/Library/Fonts/Supplemental/Times New Roman.ttf", 0),
    "times-italic": ("/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf", 0),
    "times-bold": ("/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf", 0),
    "songti": ("/System/Library/Fonts/Supplemental/Songti.ttc", 6),
    "songti-bold": ("/System/Library/Fonts/Supplemental/Songti.ttc", 1),
    "newyork": ("/System/Library/Fonts/NewYork.ttf", 0),
}


def font(key: str, size: float) -> ImageFont.FreeTypeFont:
    path, index = FONTS[key]
    return ImageFont.truetype(path, size=max(1, int(round(size * H / DH))), index=index)


def X(x: float) -> int:
    return int(round(x * W / DW))


def Y(y: float) -> int:
    return int(round(y * H / DH))


def packbits(data: bytes) -> bytes:
    """Photoshop PackBits for one scanline."""
    n = len(data)
    out = bytearray()
    i = 0
    while i < n:
        # run
        run = 1
        while i + run < n and data[i] == data[i + run] and run < 128:
            run += 1
        if run >= 3:
            out.append((1 - run) & 0xFF)  # - (run-1) as signed byte
            out.append(data[i])
            i += run
            continue
        # literal: stop before a long upcoming run
        j = i
        literal = bytearray()
        while j < n and len(literal) < 128:
            run = 1
            while j + run < n and data[j] == data[j + run] and run < 128:
                run += 1
            if run >= 3:
                break
            take = min(run, 128 - len(literal))
            literal.extend(data[j : j + take])
            j += take
        if not literal:
            # remaining is a short run of 1-2; emit as literal
            take = min(run, 128)
            out.append(take - 1)
            out.extend(data[j : j + take])
            i = j + take
            continue
        out.append(len(literal) - 1)
        out.extend(literal)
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
    # count is UTF-16 code units
    payload = struct.pack(">I", len(name)) + chars
    if len(payload) % 2:
        payload += b"\x00"
    return b"8BIM" + b"luni" + struct.pack(">I", len(payload)) + payload


def tight_rgba(img: Image.Image) -> tuple[int, int, int, int, Image.Image] | None:
    """Return (left, top, width, height, cropped RGBA) or None if fully transparent."""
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


def composite_over(dst: Image.Image, src: Image.Image, xy=(0, 0)) -> None:
    dst.alpha_composite(src if src.mode == "RGBA" else src.convert("RGBA"), dest=xy)


@dataclass
class Layer:
    name: str
    image: Image.Image  # full-document or tight; if not full, set origin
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
    # Layer info length, then the body; then a zero-length global layer mask.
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


# --- drawing helpers ---

def new_canvas(color: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGBA", (W, H), color + (255,))


def blank() -> Image.Image:
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def draw_text(img: Image.Image, xy, text, font_key, size, fill, *, anchor="lt", tracking=0) -> None:
    d = ImageDraw.Draw(img)
    f = font(font_key, size)
    xy = (X(xy[0]), Y(xy[1]))
    if tracking == 0:
        d.text(xy, text, font=f, fill=fill, anchor=anchor)
        return
    # manual tracking (1/1000 em approx as extra px)
    extra = size * tracking / 1000.0
    # compute positions
    if anchor in {"mt", "mm", "mb", "ms"}:
        # center-ish: measure full width first
        widths = [d.textlength(ch, font=f) for ch in text]
        total = sum(widths) + extra * (len(text) - 1)
        if anchor.startswith("m"):
            x0 = xy[0] - total / 2
        else:
            x0 = xy[0]
        y = xy[1]
        # use left-aligned of each glyph with vertical anchor
        v = "t" if anchor[1] == "t" else ("m" if anchor[1] == "m" else "b")
        x = x0
        for ch, w in zip(text, widths):
            d.text((x, y), ch, font=f, fill=fill, anchor=f"l{v}")
            x += w + extra
        return
    if anchor.endswith("r") or (len(anchor) == 2 and anchor[0] == "r"):
        widths = [d.textlength(ch, font=f) for ch in text]
        total = sum(widths) + extra * (len(text) - 1)
        x = xy[0] - total
        v = anchor[1] if len(anchor) == 2 else "t"
        for ch, wch in zip(text, widths):
            d.text((x, y := xy[1]), ch, font=f, fill=fill, anchor=f"l{v}")
            x += wch + extra
        return
    x, y = xy
    v = anchor[1] if len(anchor) == 2 else "t"
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill, anchor=f"l{v}")
        x += d.textlength(ch, font=f) + extra


def rect(img, box, color):
    x0, y0, x1, y1 = box
    ImageDraw.Draw(img).rectangle((X(x0), Y(y0), X(x1), Y(y1)), fill=color)


def ellipse(img, box, color):
    x0, y0, x1, y1 = box
    ImageDraw.Draw(img).ellipse((X(x0), Y(y0), X(x1), Y(y1)), fill=color)


def line(img, a, b, color, width=1):
    ImageDraw.Draw(img).line([(X(a[0]), Y(a[1])), (X(b[0]), Y(b[1]))], fill=color, width=max(1, Y(width) if False else width))


def polygon(img, pts, color):
    ImageDraw.Draw(img).polygon([(X(x), Y(y)) for x, y in pts], fill=color)


def vrule(img, x, y0, y1, color, width=1):
    line(img, (x, y0), (x, y1), color, width)


def hrule(img, y, x0, x1, color, width=1):
    line(img, (x0, y), (x1, y), color, width)


# --- 20 compositions ---

def editorial_poster():
    bg = new_canvas((244, 239, 230))
    shapes = blank()
    rect(shapes, (36, 72, 48, 488), (194, 58, 43, 255))
    typ = blank()
    draw_text(typ, (72, 86), "VOL. 07", "neue-light", 14, (40, 36, 32, 255), tracking=180)
    draw_text(typ, (72, 200), "ATLAS", "didot", 108, (22, 20, 18, 255), tracking=-20)
    draw_text(typ, (74, 318), "Cities at dusk", "didot-italic", 28, (22, 20, 18, 220))
    hrule(typ, 360, 74, 300, (22, 20, 18, 255), 1)
    draw_text(typ, (74, 380), "A winter issue", "neue", 16, (80, 70, 62, 255), tracking=40)
    return [Layer("Paper", bg), Layer("Mark", shapes), Layer("Type", typ)]


def swiss_grid():
    bg = new_canvas((245, 245, 243))
    shapes = blank()
    # a few structural rules, not a dense mesh (vertical hairlines RLE poorly)
    vrule(shapes, 28, 28, H - 28, (16, 16, 16, 40), 1)
    hrule(shapes, 28, 28, W - 28, (16, 16, 16, 40), 1)
    hrule(shapes, H - 28, 28, W - 28, (16, 16, 16, 40), 1)
    rect(shapes, (28, 28, 118, 118), (226, 58, 44, 255))
    typ = blank()
    draw_text(typ, (28, 210), "SWISS", "neue-bold", 56, (16, 16, 16, 255), tracking=-30)
    draw_text(typ, (30, 270), "GRID 1958", "neue", 14, (16, 16, 16, 255), tracking=120)
    return [Layer("Paper", bg), Layer("Grid", shapes), Layer("Type", typ)]


def ink_vermilion():
    bg = new_canvas((246, 241, 230))
    shapes = blank()
    # a sumi vertical stroke
    d = ImageDraw.Draw(shapes)
    d.rounded_rectangle((86, 70, 128, 470), radius=40, fill=(22, 20, 18, 245))
    # vermilion seal
    rect(shapes, (268, 390, 348, 470), (196, 42, 36, 255))
    typ = blank()
    draw_text(typ, (286, 408), "墨", "songti-bold", 48, (246, 241, 230, 255))
    draw_text(typ, (160, 92), "INK", "neue-ultralight", 20, (22, 20, 18, 255), tracking=280)
    return [Layer("Paper", bg), Layer("Marks", shapes), Layer("Seal", typ)]


def color_palette():
    bg = new_canvas((250, 248, 244))
    swatches = [
        ((198, 172, 143), "SAND"),
        ((166, 74, 52), "RUST"),
        ((34, 38, 42), "INK"),
        ((122, 138, 112), "SAGE"),
        ((232, 223, 208), "BONE"),
    ]
    shapes = blank()
    typ = blank()
    top = 48
    band = 88
    for i, (color, name) in enumerate(swatches):
        y0 = top + i * band
        rect(shapes, (0, y0, W, y0 + band), color + (255,))
        fill = (250, 248, 244, 255) if i in (1, 2) else (34, 38, 42, 255)
        draw_text(typ, (36, y0 + band / 2), name, "neue", 20, fill, anchor="lm", tracking=160)
    return [Layer("Paper", bg), Layer("Swatches", shapes), Layer("Names", typ)]


def magazine_cover():
    bg = new_canvas((28, 27, 25))
    shapes = blank()
    rect(shapes, (0, 210, W, H), (196, 132, 62, 255))
    typ = blank()
    draw_text(typ, (W / 2, 72), "NOIR", "didot", 92, (245, 240, 232, 255), anchor="mt", tracking=80)
    hrule(typ, 160, 80, W - 80, (245, 240, 232, 180), 1)
    draw_text(typ, (W / 2, 180), "ISSUE 11", "neue-light", 14, (245, 240, 232, 220), anchor="mt", tracking=240)
    draw_text(typ, (32, H - 56), "Autumn light", "didot-italic", 24, (28, 27, 25, 255))
    return [Layer("Ground", bg), Layer("Field", shapes), Layer("Type", typ)]


def bauhaus_geometry():
    bg = new_canvas((239, 232, 214))
    shapes = blank()
    ellipse(shapes, (48, 80, 248, 280), (196, 42, 36, 255))
    rect(shapes, (200, 220, 372, 400), (36, 72, 156, 255))
    polygon(shapes, [(90, 430), (250, 300), (300, 470)], (232, 186, 46, 255))
    typ = blank()
    draw_text(typ, (36, 36), "BAUHAUS", "futura-bold", 36, (20, 20, 20, 255), tracking=80)
    draw_text(typ, (38, 80), "1923", "futura", 16, (20, 20, 20, 200), tracking=200)
    return [Layer("Paper", bg), Layer("Forms", shapes), Layer("Type", typ)]


def quiet_invitation():
    bg = new_canvas((232, 226, 214))
    shapes = blank()
    hrule(shapes, 210, 80, W - 80, (168, 138, 74, 255), 1)
    hrule(shapes, 214, 80, W - 80, (168, 138, 74, 180), 1)
    typ = blank()
    draw_text(typ, (W / 2, 150), "THE GARDEN", "bodoni", 32, (62, 54, 42, 255), anchor="mt", tracking=220)
    draw_text(typ, (W / 2, 250), "an evening in June", "didot-italic", 22, (62, 54, 42, 255), anchor="mt")
    draw_text(typ, (W / 2, 430), "SEVEN O’CLOCK", "neue-light", 12, (62, 54, 42, 200), anchor="mt", tracking=280)
    return [Layer("Paper", bg), Layer("Rule", shapes), Layer("Type", typ)]


def film_title():
    bg = new_canvas((8, 8, 8))
    typ = blank()
    hrule(typ, 200, 70, W - 70, (232, 220, 196, 255), 1)
    draw_text(typ, (W / 2, 250), "LUMIÈRE", "didot", 56, (232, 220, 196, 255), anchor="mm", tracking=80)
    hrule(typ, 300, 70, W - 70, (232, 220, 196, 255), 1)
    draw_text(typ, (W / 2, 340), "A FILM", "neue-light", 12, (232, 220, 196, 200), anchor="mt", tracking=360)
    return [Layer("Black", bg), Layer("Title", typ)]


def concert_poster():
    bg = new_canvas((28, 42, 68))
    shapes = blank()
    rect(shapes, (0, 0, W, 300), (176, 78, 54, 255))
    typ = blank()
    draw_text(typ, (32, 48), "QUARTET", "futura-cond", 56, (248, 240, 230, 255), tracking=40)
    draw_text(typ, (34, 230), "LIVE", "futura-bold", 28, (248, 240, 230, 255), tracking=200)
    draw_text(typ, (34, 360), "FRIDAY NIGHT", "neue-light", 14, (232, 220, 196, 255), tracking=180)
    draw_text(typ, (34, 400), "the hall at nine", "didot-italic", 22, (232, 220, 196, 255))
    return [Layer("Navy", bg), Layer("Terracotta", shapes), Layer("Type", typ)]


def architecture_folio():
    bg = new_canvas((232, 230, 226))
    shapes = blank()
    # 3x3 grid in the upper two-thirds
    x0, y0, x1, y1 = 40, 80, W - 40, 420
    cols, rows = 3, 3
    for i in range(cols + 1):
        x = x0 + (x1 - x0) * i / cols
        vrule(shapes, x, y0, y1, (40, 40, 40, 80), 1)
    for j in range(rows + 1):
        y = y0 + (y1 - y0) * j / rows
        hrule(shapes, y, x0, x1, (40, 40, 40, 80), 1)
    # one ochre cell (middle-left)
    cell_w = (x1 - x0) / cols
    cell_h = (y1 - y0) / rows
    rect(shapes, (x0, y0 + cell_h, x0 + cell_w, y0 + 2 * cell_h), (184, 122, 58, 255))
    typ = blank()
    draw_text(typ, (40, 36), "FOLIO 12", "neue", 16, (40, 40, 40, 255), tracking=200)
    draw_text(typ, (40, 470), "PLAN", "neue-light", 12, (40, 40, 40, 180), tracking=240)
    return [Layer("Paper", bg), Layer("Grid", shapes), Layer("Type", typ)]


def poetry_broadside():
    bg = new_canvas((250, 246, 238))
    typ = blank()
    draw_text(typ, (W / 2, 80), "EVENING", "didot", 18, (40, 36, 32, 255), anchor="mt", tracking=280)
    lines = [
        "The river keeps",
        "its darker name,",
        "and every window",
        "holds a little day.",
    ]
    y = 200
    for ln in lines:
        draw_text(typ, (W / 2, y), ln, "georgia-italic", 22, (40, 36, 32, 255), anchor="mt")
        y += 36
    hrule(typ, 420, W / 2 - 20, W / 2 + 20, (40, 36, 32, 200), 1)
    return [Layer("Paper", bg), Layer("Type", typ)]


def fashion_look():
    bg = new_canvas((232, 213, 206))
    shapes = blank()
    vrule(shapes, 48, 48, H - 48, (20, 18, 18, 255), 1)
    typ = blank()
    draw_text(typ, (72, 200), "SIENNA", "neue-ultralight", 64, (20, 18, 18, 255), tracking=40)
    draw_text(typ, (74, 280), "spring lookbook", "didot-italic", 20, (20, 18, 18, 220))
    draw_text(typ, (74, 480), "NO. 04", "neue", 12, (20, 18, 18, 180), tracking=200)
    return [Layer("Blush", bg), Layer("Rule", shapes), Layer("Type", typ)]


def travel_horizon():
    bg = new_canvas((236, 214, 176))  # sand
    shapes = blank()
    rect(shapes, (0, 0, W, 220), (126, 166, 196, 255))  # sky
    rect(shapes, (0, 220, W, 380), (62, 102, 132, 255))  # sea
    typ = blank()
    draw_text(typ, (W / 2, 430), "LISBOA", "futura", 36, (62, 46, 32, 255), anchor="mt", tracking=280)
    hrule(typ, 478, W / 2 - 40, W / 2 + 40, (62, 46, 32, 200), 1)
    return [Layer("Sand", bg), Layer("Horizon", shapes), Layer("Type", typ)]


def recipe_card():
    bg = new_canvas((245, 236, 214))
    shapes = blank()
    hrule(shapes, 96, 40, W - 40, (92, 62, 36, 255), 1)
    hrule(shapes, 100, 40, W - 40, (92, 62, 36, 255), 1)
    typ = blank()
    draw_text(typ, (W / 2, 48), "FROM THE KITCHEN", "neue", 11, (92, 62, 36, 255), anchor="mt", tracking=220)
    draw_text(typ, (W / 2, 200), "OLIVE OIL", "bodoni", 40, (64, 42, 24, 255), anchor="mt", tracking=60)
    draw_text(typ, (W / 2, 252), "CAKE", "bodoni", 40, (64, 42, 24, 255), anchor="mt", tracking=80)
    draw_text(typ, (W / 2, 340), "a Sunday loaf", "georgia-italic", 20, (92, 62, 36, 255), anchor="mt")
    draw_text(typ, (W / 2, 480), "SERVES EIGHT", "neue-light", 12, (92, 62, 36, 200), anchor="mt", tracking=200)
    return [Layer("Paper", bg), Layer("Rules", shapes), Layer("Type", typ)]


def caption_plate():
    bg = new_canvas((236, 230, 220))
    # a slightly lighter field occupying most of the page
    shapes = blank()
    rect(shapes, (36, 36, W - 36, 420), (248, 244, 236, 255))
    typ = blank()
    draw_text(typ, (36, 460), "Fig. 12", "neue", 13, (60, 54, 46, 255), tracking=40)
    draw_text(typ, (36, 486), "River light, late afternoon.", "georgia-italic", 16, (60, 54, 46, 255))
    return [Layer("Mount", bg), Layer("Plate", shapes), Layer("Caption", typ)]


def gallery_label():
    bg = new_canvas((248, 246, 242))
    typ = blank()
    draw_text(typ, (48, 200), "Untitled (Blue)", "georgia-italic", 26, (28, 28, 28, 255))
    draw_text(typ, (48, 248), "1964", "neue-light", 16, (28, 28, 28, 255), tracking=80)
    hrule(typ, 290, 48, 140, (28, 28, 28, 255), 1)
    draw_text(typ, (48, 316), "Oil on linen", "neue", 13, (90, 90, 88, 255))
    draw_text(typ, (48, 340), "48 × 36 in", "neue", 13, (90, 90, 88, 255))
    return [Layer("Wall", bg), Layer("Label", typ)]


def october_palette():
    bg = new_canvas((250, 246, 240))
    colors = [
        (92, 44, 28),
        (166, 78, 36),
        (196, 132, 64),
        (214, 186, 122),
    ]
    shapes = blank()
    gap = 0
    col_w = W / 4
    for i, c in enumerate(colors):
        x0 = i * col_w
        rect(shapes, (x0, 0, x0 + col_w - gap, H - 100), c + (255,))
    typ = blank()
    draw_text(typ, (W / 2, H - 52), "OCTOBER", "neue", 16, (60, 40, 28, 255), anchor="mm", tracking=280)
    return [Layer("Paper", bg), Layer("Columns", shapes), Layer("Type", typ)]


def brutalist_form():
    bg = new_canvas((236, 234, 230))
    shapes = blank()
    rect(shapes, (36, 80, W - 36, 430), (16, 16, 16, 255))
    typ = blank()
    draw_text(typ, (W / 2, 255), "FORM", "futura-bold", 72, (236, 234, 230, 255), anchor="mm", tracking=40)
    return [Layer("Paper", bg), Layer("Block", shapes), Layer("Type", typ)]


def botanical_plate():
    bg = new_canvas((245, 239, 224))
    shapes = blank()
    # leaf-like ellipse, slightly rotated feel via two ovals
    ellipse(shapes, (130, 80, 290, 380), (90, 110, 62, 255))
    ellipse(shapes, (188, 200, 232, 420), (70, 88, 48, 255))  # stem
    typ = blank()
    draw_text(typ, (W / 2, 450), "OLEA EUROPAEA", "times-italic", 16, (50, 48, 36, 255), anchor="mt", tracking=80)
    draw_text(typ, (W / 2, 480), "PLATE VII", "neue", 11, (50, 48, 36, 180), anchor="mt", tracking=200)
    return [Layer("Paper", bg), Layer("Specimen", shapes), Layer("Type", typ)]


def night_initial():
    bg = new_canvas((21, 27, 44))
    typ = blank()
    draw_text(typ, (W / 2, 250), "A", "didot", 220, (212, 176, 106, 255), anchor="mm")
    hrule(typ, 400, 120, W - 120, (212, 176, 106, 200), 1)
    draw_text(typ, (W / 2, 430), "AFTER DARK", "neue-light", 12, (212, 176, 106, 220), anchor="mt", tracking=320)
    return [Layer("Night", bg), Layer("Initial", typ)]


SAMPLES = [
    ("editorial-poster", "Editorial Poster", editorial_poster),
    ("swiss-grid", "Swiss Grid", swiss_grid),
    ("ink-vermilion", "Ink & Vermilion", ink_vermilion),
    ("color-palette", "Color Palette", color_palette),
    ("magazine-cover", "Magazine Cover", magazine_cover),
    ("bauhaus-geometry", "Bauhaus Geometry", bauhaus_geometry),
    ("quiet-invitation", "Quiet Invitation", quiet_invitation),
    ("film-title", "Film Title", film_title),
    ("concert-poster", "Concert Poster", concert_poster),
    ("architecture-folio", "Architecture Folio", architecture_folio),
    ("poetry-broadside", "Poetry Broadside", poetry_broadside),
    ("fashion-look", "Fashion Look", fashion_look),
    ("travel-horizon", "Travel Horizon", travel_horizon),
    ("recipe-card", "Recipe Card", recipe_card),
    ("caption-plate", "Caption Plate", caption_plate),
    ("gallery-label", "Gallery Label", gallery_label),
    ("october-palette", "October Palette", october_palette),
    ("brutalist-form", "Brutalist Form", brutalist_form),
    ("botanical-plate", "Botanical Plate", botanical_plate),
    ("night-initial", "Night Initial", night_initial),
]


def merge(layers: list[Layer]) -> Image.Image:
    out = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    for layer in layers:
        composite_over(out, layer.image, (layer.left, layer.top))
    return out.convert("RGB")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    # self-check packbits roundtrip-ish lengths
    for sample in (b"\x00" * 100, b"abc" * 20, bytes(range(64)), b"\xff\x00" * 50):
        packed = packbits(sample)
        assert len(packed) <= len(sample) + 2, (len(packed), len(sample))

    sizes = []
    for sid, name, fn in SAMPLES:
        layers = fn()
        composite = merge(layers)
        path = OUT / f"{sid}.psd"
        size = write_psd(path, layers, composite)
        sizes.append((size, sid))
        print(f"{sid:22} {size:7} bytes  {name}")
        if size > MAX_BYTES:
            raise SystemExit(f"{sid} is {size} bytes, over {MAX_BYTES}")
    print(f"wrote {len(SAMPLES)} files, max {max(sizes)[0]} bytes ({max(sizes)[1]})")


if __name__ == "__main__":
    main()
