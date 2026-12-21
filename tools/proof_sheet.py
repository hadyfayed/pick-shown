#!/usr/bin/env python3
"""Numbered proof/contact sheet for options gates (any harness).

Why: an options gate the user cannot see is not a gate (Grok v5:
options named in text, never shown). This builds the sheet every
harness can present: a numbered contact-sheet PNG, and/or a
self-contained HTML page with the images embedded as base64 (no
external files, opens anywhere). Numbering is stable and explicit
so the user picks by number; a recommendation may be labelled,
never pre-committed (selection is the user's eye).
See references/proof-presentation.md.

Usage:
  proof_sheet.py --label 1=design/opt-1.png --label 2=design/opt-2.png
                 [--out proof-sheet.png] [--html proof-sheet.html]
                 [--svg proof-sheet.svg] [--cols N] [--title TEXT]
                 [--thumb PX] [--json]
  proof_sheet.py --dir option-proof/ [--out ...] [--html ...]
  proof_sheet.py IMG [IMG...]            (numbered in given order)
--dir numbers images by a leading number in the filename when
present (1-hero.png, 02-mark.png), else in sorted order.
Pillow is used when present; without it (or with --no-pillow) a
pure-stdlib PNG writer/decoder (zlib+struct) still produces the
actual PNG contact sheet — PNG inputs are decoded and thumbnailed
in pure Python, non-PNG inputs get a labelled placeholder cell —
and the HTML sheet is written alongside (default: --out path with
.html) so nothing is hidden. If even that fails, an SVG sheet
(embedded base64) + HTML are written with a clear message, never a
silent failure. --fixtures runs the stdlib-path self-tests.
Exit 0 sheet written, 2 usage/input error.
"""
import argparse
import base64
import html as html_mod
import json
import math
import mimetypes
import re
import struct
import sys
import zlib
from pathlib import Path

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}

CHECKLIST = [
    "Embed the sheet (and per-option full-size images) INLINE in the "
    "chat/report — local paths/links alone do not count as shown.",
    "Every option numbered, same numbers in sheet, OPTIONS.md, and "
    "the pick prompt.",
    "Recommendation labelled 'recommendation only'; no option "
    "pre-selected, no default silently applied.",
    "Ask for the pick by number (every consulted axis: design/mark, "
    "colors, schemas, typography, imagery).",
    "Fair test: same size/crop/background per option; differences "
    "are the design, not the presentation.",
    "Record the human pick in OPTIONS.md (status: picked) before "
    "building on it.",
]


def collect(args):
    """[(label, Path)] in presentation order; raises ValueError."""
    items = []
    for spec in args.label or []:
        if "=" not in spec:
            raise ValueError(f"--label wants N=path, got {spec!r}")
        label, path = spec.split("=", 1)
        label = label.strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", label):
            raise ValueError(f"bad option label {label!r}")
        items.append((label, Path(path).expanduser()))
    if args.dir:
        d = Path(args.dir).expanduser()
        if not d.is_dir():
            raise ValueError(f"--dir {d} is not a directory")
        imgs = sorted(p for p in d.iterdir()
                      if p.is_file() and p.suffix.lower() in IMG_EXT)
        for i, p in enumerate(imgs, 1):
            m = re.match(r"(\d+)", p.stem)
            items.append((str(int(m.group(1))) if m else str(i), p))
    for i, path in enumerate(args.images or [], 1):
        items.append((str(i), Path(path).expanduser()))
    if not items:
        raise ValueError("no images: pass --label N=path, --dir DIR, "
                         "or image paths")
    seen = set()
    for label, p in items:
        if label in seen:
            raise ValueError(f"duplicate option label {label!r} — "
                             "numbers must be unambiguous to pick by")
        seen.add(label)
        if not p.is_file():
            raise ValueError(f"option {label}: image missing: {p}")
        if p.suffix.lower() not in IMG_EXT:
            raise ValueError(f"option {label}: not an image: {p}")
    return items


def build_png(items, out, cols, thumb, title):
    """Contact sheet via Pillow. Returns (w, h). Raises ImportError."""
    from PIL import Image, ImageDraw, ImageFont
    cols = cols or math.ceil(math.sqrt(len(items)))
    rows = math.ceil(len(items) / cols)
    pad, label_h = 16, 44
    cell_w, cell_h = thumb + pad * 2, thumb + label_h + pad
    title_h = 40 if title else 0
    sheet = Image.new("RGB", (cols * cell_w + pad,
                              rows * cell_h + pad + title_h),
                      (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=28)
        small = ImageFont.load_default(size=16)
    except TypeError:  # older Pillow: bitmap default font
        font = small = ImageFont.load_default()
    if title:
        draw.text((pad, 8), title, fill=(20, 20, 20), font=font)
    for i, (label, path) in enumerate(items):
        x = pad + (i % cols) * cell_w
        y = title_h + pad + (i // cols) * cell_h
        # Number badge first: readable even if an image fails.
        draw.ellipse([x, y, x + 40, y + 40], fill=(20, 20, 20))
        draw.text((x + 20, y + 20), label, fill=(255, 255, 255),
                   font=font, anchor="mm")
        draw.text((x + 48, y + 12), path.name[:40],
                   fill=(60, 60, 60), font=small)
        try:
            im = Image.open(path).convert("RGB")
        except Exception:
            draw.rectangle([x, y + label_h, x + thumb, y + label_h + thumb],
                           outline=(180, 0, 0), width=3)
            draw.text((x + 8, y + label_h + 8),
                      "unreadable image (see HTML sheet)",
                      fill=(180, 0, 0), font=small)
            continue
        im.thumbnail((thumb, thumb))
        sheet.paste(im, (x + (thumb - im.width) // 2,
                         y + label_h + (thumb - im.height) // 2))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return sheet.size


# ------------------------------------------------- stdlib PNG fallback
# Pure-Python PNG decode (colour types 0/2/3/4/6, bit depths
# 1/2/4/8/16, all filters, Adam7) + contact-sheet render + PNG
# encode (zlib/struct). No Pillow needed for the common case
# (PNG option renders); non-PNG options become labelled
# placeholder cells and the HTML sheet carries the real image.
_FONT = {
 "A": "01110 10001 10001 11111 10001 10001 10001",
 "B": "11110 10001 10001 11110 10001 10001 11110",
 "C": "01110 10001 10000 10000 10000 10001 01110",
 "D": "11100 10010 10001 10001 10001 10010 11100",
 "E": "11111 10000 10000 11110 10000 10000 11111",
 "F": "11111 10000 10000 11110 10000 10000 10000",
 "G": "01110 10001 10000 10111 10001 10001 01111",
 "H": "10001 10001 10001 11111 10001 10001 10001",
 "I": "01110 00100 00100 00100 00100 00100 01110",
 "J": "00111 00010 00010 00010 00010 10010 01100",
 "K": "10001 10010 10100 11000 10100 10010 10001",
 "L": "10000 10000 10000 10000 10000 10000 11111",
 "M": "10001 11011 10101 10101 10001 10001 10001",
 "N": "10001 11001 10101 10011 10001 10001 10001",
 "O": "01110 10001 10001 10001 10001 10001 01110",
 "P": "11110 10001 10001 11110 10000 10000 10000",
 "Q": "01110 10001 10001 10001 10101 10010 01101",
 "R": "11110 10001 10001 11110 10100 10010 10001",
 "S": "01111 10000 10000 01110 00001 00001 11110",
 "T": "11111 00100 00100 00100 00100 00100 00100",
 "U": "10001 10001 10001 10001 10001 10001 01110",
 "V": "10001 10001 10001 10001 10001 01010 00100",
 "W": "10001 10001 10001 10101 10101 11011 10001",
 "X": "10001 01010 00100 00100 00100 01010 10001",
 "Y": "10001 01010 00100 00100 00100 00100 00100",
 "Z": "11111 00001 00010 00100 01000 10000 11111",
 "0": "01110 10001 10011 10101 11001 10001 01110",
 "1": "00100 01100 00100 00100 00100 00100 01110",
 "2": "01110 10001 00001 00010 00100 01000 11111",
 "3": "11110 00001 00001 01110 00001 00001 11110",
 "4": "00010 00110 01010 10010 11111 00010 00010",
 "5": "11111 10000 11110 00001 00001 10001 01110",
 "6": "00110 01000 10000 11110 10001 10001 01110",
 "7": "11111 00001 00010 00100 01000 01000 01000",
 "8": "01110 10001 10001 01110 10001 10001 01110",
 "9": "01110 10001 10001 01111 00001 00010 01100",
 " ": "00000 00000 00000 00000 00000 00000 00000",
 "-": "00000 00000 00000 01110 00000 00000 00000",
 "_": "00000 00000 00000 00000 00000 00000 11111",
 ".": "00000 00000 00000 00000 00000 01100 01100",
 "/": "00001 00001 00010 00100 01000 10000 10000",
 ":": "00000 01100 01100 00000 01100 01100 00000",
 "(": "00010 00100 01000 01000 01000 00100 00010",
 ")": "01000 00100 00010 00010 00010 00100 01000",
 "+": "00000 00100 00100 01110 00100 00100 00000",
 "#": "01010 01010 11111 01010 11111 01010 01010",
 "'": "00100 00100 01000 00000 00000 00000 00000",
}
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
_MAX_PIXELS = 40_000_000


def _png_chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def write_png_rgb(out, width, height, rgb):
    """Encode flat RGB bytearray as PNG (filter 0 rows)."""
    stride = width * 3
    raw = b"".join(b"\x00" + bytes(rgb[y * stride:(y + 1) * stride])
                   for y in range(height))
    data = (b"\x89PNG\r\n\x1a\n"
            + _png_chunk(b"IHDR", struct.pack(
                ">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + _png_chunk(b"IDAT", zlib.compress(raw, 6))
            + _png_chunk(b"IEND", b""))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return width, height


def _add_bytes(a, b, n):
    """Bytewise (a+b) mod 256 on little-endian ints (SWAR, no carry
    between bytes) — fast Up/Sub unfiltering without numpy."""
    mask7 = int.from_bytes(b"\x7f" * n, "little")
    mask8 = int.from_bytes(b"\x80" * n, "little")
    return (((a & mask7) + (b & mask7)) ^ ((a ^ b) & mask8)) \
        & ((1 << (8 * n)) - 1)


def _unfilter(ftype, raw, prior, bpp):
    n = len(raw)
    if ftype == 0:
        return bytearray(raw)
    if ftype == 1:  # Sub: prefix sums per bpp channel (doubling)
        x = int.from_bytes(raw, "little")
        k = bpp
        while k < n:
            x = _add_bytes(x, x << (8 * k), n)
            k *= 2
        return bytearray(x.to_bytes(n, "little"))
    if ftype == 2:  # Up
        return bytearray(_add_bytes(
            int.from_bytes(raw, "little"),
            int.from_bytes(prior, "little"), n).to_bytes(n, "little"))
    out = bytearray(n)
    if ftype == 3:  # Average
        for i in range(n):
            left = out[i - bpp] if i >= bpp else 0
            out[i] = (raw[i] + ((left + prior[i]) >> 1)) & 0xFF
        return out
    if ftype == 4:  # Paeth
        for i in range(n):
            a = out[i - bpp] if i >= bpp else 0
            b = prior[i]
            c = prior[i - bpp] if i >= bpp else 0
            p = a + b - c
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            pred = a if (pa <= pb and pa <= pc) else b if pb <= pc else c
            out[i] = (raw[i] + pred) & 0xFF
        return out
    raise ValueError(f"bad PNG filter {ftype}")


def _row_samples(row, count, bitdepth):
    """Unpack `count` samples from a scanline (bitdepth < 8 or 16)."""
    if bitdepth == 16:
        return list(row[0:count * 2:2])  # high byte is enough here
    if bitdepth == 8:
        return list(row[:count])
    vals, per = [], 8 // bitdepth
    mask = (1 << bitdepth) - 1
    for byte in row:
        for s in range(per - 1, -1, -1):
            vals.append((byte >> (s * bitdepth)) & mask)
            if len(vals) == count:
                return vals
    return vals


def decode_png_rgb(path):
    """(w, h, flat RGB bytearray, alpha composited on white).
    Raises ValueError on anything that is not a decodable PNG."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, ihdr, plte, trns, idat = 8, None, None, None, []
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind, chunk = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", chunk[:13])
        elif kind == b"PLTE":
            plte = chunk
        elif kind == b"tRNS":
            trns = chunk
        elif kind == b"IDAT":
            idat.append(chunk)
        elif kind == b"IEND":
            break
        pos += 12 + length
    if ihdr is None or not idat:
        raise ValueError("PNG missing IHDR/IDAT")
    w, h, bitdepth, ctype, _comp, _filt, interlace = ihdr
    if ctype not in _CHANNELS or bitdepth not in (1, 2, 4, 8, 16) \
            or w * h > _MAX_PIXELS or w == 0 or h == 0:
        raise ValueError(f"unsupported PNG {w}x{h} type={ctype} "
                         f"depth={bitdepth}")
    channels = _CHANNELS[ctype]
    passes = [(0, 0, 1, 1)] if not interlace else [
        (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
        (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]
    # Expected raw size caps decompression (zip-bomb guard).
    expected = 0
    for x0, y0, dx, dy in passes:
        pw = max(0, (w - x0 + dx - 1) // dx)
        ph = max(0, (h - y0 + dy - 1) // dy)
        expected += ph * (1 + (pw * channels * bitdepth + 7) // 8)
    raw = zlib.decompressobj().decompress(b"".join(idat), expected + 1)
    if len(raw) < expected:
        raise ValueError("truncated PNG image data")
    out = bytearray(b"\xff" * (w * h * 3))
    pal_tables = None
    if ctype == 3:
        if not plte:
            raise ValueError("palette PNG without PLTE")
        pal_tables = [bytes(plte[c::3].ljust(256, b"\x00")[:256])
                      for c in range(3)]
    offset = 0
    for x0, y0, dx, dy in passes:
        pw = max(0, (w - x0 + dx - 1) // dx)
        ph = max(0, (h - y0 + dy - 1) // dy)
        if pw == 0 or ph == 0:
            continue
        rowlen = (pw * channels * bitdepth + 7) // 8
        bpp = max(1, (channels * bitdepth + 7) // 8)
        prior = bytearray(rowlen)
        for py in range(ph):
            ftype = raw[offset]
            row = _unfilter(ftype, raw[offset + 1:offset + 1 + rowlen],
                            prior, bpp)
            prior = row
            offset += 1 + rowlen
            y = y0 + py * dy
            if not interlace and bitdepth == 8 and ctype in (0, 2, 3) \
                    and not (ctype == 3 and trns and min(trns) < 255):
                base = y * w * 3
                if ctype == 2:
                    out[base:base + w * 3] = row[:w * 3]
                elif ctype == 0:
                    for c in range(3):
                        out[base + c:base + w * 3:3] = row[:w]
                else:
                    for c in range(3):
                        out[base + c:base + w * 3:3] = \
                            row[:w].translate(pal_tables[c])
                continue
            if not interlace and bitdepth == 8 and ctype in (4, 6) \
                    and min(row[channels - 1::channels]) == 255:
                base = y * w * 3  # fully opaque: strip alpha fast
                for c in range(3):
                    src = row[c::channels] if ctype == 6 else row[0::2]
                    out[base + c:base + w * 3:3] = src[:w]
                continue
            # Generic per-pixel path (interlace, alpha, odd depths).
            samples = _row_samples(row, pw * channels, bitdepth)
            maxv = (1 << bitdepth) - 1
            for px in range(pw):
                s = samples[px * channels:(px + 1) * channels]
                if ctype == 3:
                    idx = s[0]
                    rgb = [pal_tables[c][idx] for c in range(3)]
                    alpha = trns[idx] if trns and idx < len(trns) else 255
                elif ctype == 0:
                    v = s[0] * 255 // maxv if bitdepth < 8 else s[0]
                    rgb, alpha = [v, v, v], 255
                elif ctype == 4:
                    rgb, alpha = [s[0]] * 3, s[1]
                elif ctype == 2:
                    rgb, alpha = list(s[:3]), 255
                else:
                    rgb, alpha = list(s[:3]), s[3]
                if alpha < 255:
                    rgb = [(c * alpha + 255 * (255 - alpha) + 127) // 255
                           for c in rgb]
                base = (y * w + x0 + px * dx) * 3
                out[base:base + 3] = bytes(rgb)
    return w, h, out


def _canvas_fill(canvas, width, x, y, w, h, color):
    row = bytes(color) * max(0, w)
    for yy in range(max(0, y), y + h):
        base = (yy * width + max(0, x)) * 3
        canvas[base:base + len(row)] = row


def _canvas_text(canvas, width, x, y, text, color, scale=2):
    cx = x
    for ch in text.upper():
        glyph = _FONT.get(ch, _FONT[" "]).split()
        for r, bits in enumerate(glyph):
            for c, bit in enumerate(bits):
                if bit == "1":
                    _canvas_fill(canvas, width, cx + c * scale,
                                 y + r * scale, scale, scale, color)
        cx += 6 * scale
    return cx - x


def build_png_stdlib(items, out, cols, thumb, title):
    """Contact sheet without Pillow. Returns (w, h, placeholders)
    where placeholders = labels whose image could not be decoded
    as PNG (labelled cell in the sheet; HTML carries the image)."""
    cols = cols or math.ceil(math.sqrt(len(items)))
    rows = math.ceil(len(items) / cols)
    pad, label_h = 16, 44
    cell_w, cell_h = thumb + pad * 2, thumb + label_h + pad
    title_h = 40 if title else 0
    width, height = cols * cell_w + pad, rows * cell_h + pad + title_h
    canvas = bytearray(b"\xff" * (width * height * 3))
    if title:
        _canvas_text(canvas, width, pad, 10,
                     title[:max(1, (width - 2 * pad) // 18)],
                     (20, 20, 20), scale=3)
    placeholders = []
    for i, (label, path) in enumerate(items):
        x = pad + (i % cols) * cell_w
        y = title_h + pad + (i // cols) * cell_h
        # Number badge: filled circle, white label centred.
        for yy in range(41):
            half = int(math.sqrt(max(0, 20 * 20 - (yy - 20) ** 2)))
            _canvas_fill(canvas, width, x + 20 - half, y + yy,
                         half * 2 + 1, 1, (20, 20, 20))
        scale = 3 if len(label) <= 2 else 2 if len(label) <= 3 else 1
        tw = len(label) * 6 * scale - scale
        _canvas_text(canvas, width, x + 20 - tw // 2,
                     y + 20 - 7 * scale // 2, label, (255, 255, 255),
                     scale=scale)
        _canvas_text(canvas, width, x + 48, y + 12,
                     path.name[:max(1, (cell_w - 56) // 12)],
                     (60, 60, 60), scale=2)
        bx, by = x, y + label_h
        try:
            iw, ih, rgb = decode_png_rgb(path)
        except Exception:
            placeholders.append(label)
            _canvas_fill(canvas, width, bx, by, thumb, thumb,
                         (244, 244, 244))
            for t in range(3):  # red border
                _canvas_fill(canvas, width, bx, by + t, thumb, 1,
                             (180, 0, 0))
                _canvas_fill(canvas, width, bx, by + thumb - 1 - t,
                             thumb, 1, (180, 0, 0))
                _canvas_fill(canvas, width, bx + t, by, 1, thumb,
                             (180, 0, 0))
                _canvas_fill(canvas, width, bx + thumb - 1 - t, by, 1,
                             thumb, (180, 0, 0))
            _canvas_text(canvas, width, bx + 12, by + 12,
                         "SEE HTML SHEET", (180, 0, 0), scale=2)
            _canvas_text(canvas, width, bx + 12, by + 32,
                         f"{path.suffix.lstrip('.').upper()} NOT "
                         "DECODED WITHOUT PILLOW"[:thumb // 12],
                         (180, 0, 0), scale=2)
            continue
        fit = min(thumb / iw, thumb / ih, 1.0)
        dw, dh = max(1, round(iw * fit)), max(1, round(ih * fit))
        ox, oy = bx + (thumb - dw) // 2, by + (thumb - dh) // 2
        for yy in range(dh):
            sy = min(ih - 1, yy * ih // dh)
            src_row = sy * iw * 3
            dst = ((oy + yy) * width + ox) * 3
            if dw == iw:
                canvas[dst:dst + dw * 3] = rgb[src_row:src_row + dw * 3]
            else:  # nearest-neighbour sample
                row = bytearray(dw * 3)
                for xx in range(dw):
                    sx = min(iw - 1, xx * iw // dw)
                    row[xx * 3:xx * 3 + 3] = \
                        rgb[src_row + sx * 3:src_row + sx * 3 + 3]
                canvas[dst:dst + dw * 3] = row
    write_png_rgb(out, width, height, canvas)
    return width, height, placeholders


def build_svg(items, out, title):
    """SVG sheet with embedded base64 images (last-resort fallback
    and explicit --svg). Numbered like every other sheet."""
    esc = html_mod.escape
    cols = math.ceil(math.sqrt(len(items)))
    cell_w, cell_h, pad = 496, 540, 16
    rows = math.ceil(len(items) / cols)
    width, height = cols * cell_w + pad, rows * cell_h + pad + 40
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" '
             f'width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}">',
             f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
             f'<text x="{pad}" y="28" font-family="sans-serif" '
             f'font-size="24">{esc(title or "Options proof sheet")}'
             "</text>"]
    for i, (label, path) in enumerate(items):
        x = pad + (i % cols) * cell_w
        y = 40 + pad + (i // cols) * cell_h
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        b64 = base64.b64encode(path.read_bytes()).decode()
        parts.append(
            f'<circle cx="{x + 20}" cy="{y + 20}" r="20" fill="#141414"/>'
            f'<text x="{x + 20}" y="{y + 28}" fill="#ffffff" '
            f'font-family="sans-serif" font-size="22" '
            f'text-anchor="middle">{esc(label)}</text>'
            f'<text x="{x + 48}" y="{y + 28}" font-family="sans-serif" '
            f'font-size="16">{esc(path.name[:40])}</text>'
            f'<image x="{x}" y="{y + 44}" width="480" height="480" '
            f'preserveAspectRatio="xMidYMid meet" '
            f'href="data:{mime};base64,{b64}"/>')
    parts.append("</svg>")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    return out


def build_html(items, out, title):
    esc = html_mod.escape
    cards = []
    for label, path in items:
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        b64 = base64.b64encode(path.read_bytes()).decode()
        cards.append(
            f'<figure><figcaption><strong>Option {esc(label)}</strong>'
            f' — {esc(path.name)}</figcaption>'
            f'<img alt="Option {esc(label)}: {esc(path.name)}" '
            f'src="data:{mime};base64,{b64}"></figure>')
    listing = "".join(
        f"<li>Option {esc(label)} — {esc(str(path))}</li>"
        for label, path in items)
    checks = "".join(f"<li>{esc(c)}</li>" for c in CHECKLIST)
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title or 'Options proof sheet')}</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;line-height:1.5}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:1rem}}
figure{{margin:0;border:1px solid #ccc;padding:.75rem}}
img{{max-width:100%;height:auto;display:block}}
figcaption{{font-size:1.1rem;margin-bottom:.5rem}}</style></head><body>
<h1>{esc(title or 'Options proof sheet')}</h1>
<p>Open this file in any browser, or attach/embed it (and the
per-option images) inline in the chat/report — a local path alone
does not count as shown. Reply with the option number you pick;
any recommendation is labelled recommendation only.</p>
<div class="grid">{''.join(cards)}</div>
<h2>Options</h2><ol>{listing}</ol>
<h2>Presentation checklist</h2><ul>{checks}</ul>
</body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out



def fixtures():
    """Stdlib-path self-tests: PNG filters round-trip, stdlib sheet
    is a real PNG, non-PNG option = labelled placeholder + HTML."""
    import contextlib
    import io
    import tempfile
    cases = []
    # Known 4x3 RGB image, re-encoded with each filter type.
    w, h = 4, 3
    rgb = bytearray()
    for y in range(h):
        for x in range(w):
            rgb += bytes(((x * 60 + y * 17) % 256, (y * 80 + x * 9) % 256,
                          (x * x * 13 + y * 31) % 256))
    rows = [bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h)]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for ftype in range(5):
            raw = b""
            prior = bytes(w * 3)
            for row in rows:
                filt = bytearray()
                for i, v in enumerate(row):
                    a = row[i - 3] if i >= 3 else 0
                    b = prior[i]
                    c = prior[i - 3] if i >= 3 else 0
                    if ftype == 0:
                        pred = 0
                    elif ftype == 1:
                        pred = a
                    elif ftype == 2:
                        pred = b
                    elif ftype == 3:
                        pred = (a + b) >> 1
                    else:
                        p = a + b - c
                        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                        pred = a if (pa <= pb and pa <= pc) \
                            else b if pb <= pc else c
                    filt.append((v - pred) & 0xFF)
                raw += bytes([ftype]) + bytes(filt)
                prior = row
            p = td / f"filter{ftype}.png"
            p.write_bytes(
                b"\x89PNG\r\n\x1a\n"
                + _png_chunk(b"IHDR", struct.pack(
                    ">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + _png_chunk(b"IDAT", zlib.compress(raw))
                + _png_chunk(b"IEND", b""))
            dw, dh, decoded = decode_png_rgb(p)
            cases.append((f"stdlib decode filter {ftype}",
                          (dw, dh) == (w, h) and decoded == rgb))
        # Palette + alpha + gray decoders via hand-built PNGs.
        pal = td / "pal.png"
        pal.write_bytes(
            b"\x89PNG\r\n\x1a\n"
            + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, 3,
                                              0, 0, 0))
            + _png_chunk(b"PLTE", bytes((255, 0, 0, 0, 0, 255)))
            + _png_chunk(b"IDAT", zlib.compress(b"\x00\x00\x01"))
            + _png_chunk(b"IEND", b""))
        cases.append(("stdlib decode palette",
                      decode_png_rgb(pal)[2]
                      == bytearray((255, 0, 0, 0, 0, 255))))
        # CLI --no-pillow: real PNG sheet + HTML, SVG option placeholder.
        a = td / "1-a.png"
        write_png_rgb(a, 60, 40, bytearray((30, 90, 160)) * 2400)
        b = td / "2-b.svg"
        b.write_text('<svg xmlns="http://www.w3.org/2000/svg" '
                     'width="10" height="10"><rect width="10" '
                     'height="10" fill="#0b5c46"/></svg>')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["proof_sheet.py", "--label", f"1={a}",
                       "--label", f"2={b}", "--out", str(td / "s.png"),
                       "--no-pillow", "--json", "--title", "Fixture"])
        result = json.loads(buf.getvalue())
        sheet = (td / "s.png").read_bytes()
        sw, sh, _ = decode_png_rgb(td / "s.png")
        cases.append(("--no-pillow writes real stdlib PNG + HTML",
                      rc == 0 and sheet[:8] == b"\x89PNG\r\n\x1a\n"
                      and result["png_engine"] == "stdlib"
                      and result["html"] and Path(result["html"]).exists()
                      and sw > 480 and sh > 480))
        cases.append(("non-PNG option = labelled placeholder, named",
                      result["placeholder_labels"] == ["2"]))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["proof_sheet.py", "--label", f"1={a}",
                       "--out", str(td / "s2.png"),
                       "--svg", str(td / "s2.svg")])
        cases.append(("--svg sheet embeds base64 image",
                      rc == 0 and "data:image/png;base64,"
                      in (td / "s2.svg").read_text()))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"proof_sheet fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


def main(argv):
    ap = argparse.ArgumentParser(
        description="Numbered options proof/contact sheet "
                    "(PNG via Pillow or pure-stdlib fallback, "
                    "embedded-base64 HTML/SVG sheets)")
    ap.add_argument("images", nargs="*", help="image paths, numbered in order")
    ap.add_argument("--label", action="append", metavar="N=PATH",
                    help="numbered option image (repeatable)")
    ap.add_argument("--dir", metavar="DIR",
                    help="directory of option images")
    ap.add_argument("--out", default="proof-sheet.png",
                    help="contact-sheet PNG path (default proof-sheet.png)")
    ap.add_argument("--html", metavar="FILE",
                    help="also write embedded-base64 HTML sheet here")
    ap.add_argument("--svg", metavar="FILE",
                    help="also write embedded-base64 SVG sheet here")
    ap.add_argument("--cols", type=int, help="grid columns (default ~square)")
    ap.add_argument("--thumb", type=int, default=480,
                    help="max thumbnail edge px (default 480)")
    ap.add_argument("--title", default="", help="sheet title")
    ap.add_argument("--no-pillow", action="store_true",
                    help="force pure-stdlib PNG sheet (+ HTML alongside)")
    ap.add_argument("--fixtures", action="store_true",
                    help="run stdlib-path self-tests")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv[1:])
    if args.fixtures:
        return fixtures()
    if args.thumb < 16 or (args.cols is not None and args.cols < 1):
        ap.error("--thumb must be >=16 and --cols >=1")
    try:
        items = collect(args)
    except ValueError as e:
        print(f"proof_sheet: {e}", file=sys.stderr)
        return 2
    out = Path(args.out).expanduser()
    result = {"options": [{"label": l, "path": str(p)} for l, p in items],
              "png": None, "png_engine": None, "placeholder_labels": [],
              "html": None, "svg": None, "checklist": CHECKLIST}
    html_out = Path(args.html).expanduser() if args.html else None
    svg_out = Path(args.svg).expanduser() if args.svg else None

    def stdlib_sheet(reason):
        nonlocal html_out, svg_out
        try:
            w, h, placeholders = build_png_stdlib(
                items, out, args.cols, args.thumb, args.title)
        except Exception as e:  # last resort: SVG + HTML, said out loud
            print(f"proof_sheet: {reason}; stdlib PNG failed ({e}) — "
                  "SVG + HTML sheets written instead", file=sys.stderr)
            svg_out = svg_out or out.with_suffix(".svg")
            html_out = html_out or out.with_suffix(".html")
            return
        result["png"] = str(out)
        result["png_size"] = [w, h]
        result["png_engine"] = "stdlib"
        result["placeholder_labels"] = placeholders
        # HTML alongside: carries any placeholder options at full size.
        html_out = html_out or out.with_suffix(".html")
        note = (f"; options {','.join(placeholders)} are labelled "
                "placeholders in the PNG (non-PNG without Pillow) — "
                "see HTML sheet") if placeholders else ""
        print(f"proof_sheet: {reason} — pure-stdlib PNG sheet "
              f"written{note}", file=sys.stderr)

    if args.no_pillow:
        stdlib_sheet("--no-pillow")
    else:
        try:
            w, h = build_png(items, out, args.cols, args.thumb, args.title)
            result["png"] = str(out)
            result["png_size"] = [w, h]
            result["png_engine"] = "pillow"
        except ImportError:
            stdlib_sheet("Pillow not available")
    if html_out:
        build_html(items, html_out, args.title)
        result["html"] = str(html_out)
    if svg_out:
        build_svg(items, svg_out, args.title)
        result["svg"] = str(svg_out)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for label, path in items:
            print(f"  Option {label}: {path}")
        if result["png"]:
            print(f"proof_sheet: PNG sheet ({result['png_engine']}) -> "
                  f"{result['png']} "
                  f"({result['png_size'][0]}x{result['png_size'][1]})")
        if result["html"]:
            print(f"proof_sheet: HTML sheet (embedded images) -> "
                  f"{result['html']} — open in a browser or attach inline")
        if result["svg"]:
            print(f"proof_sheet: SVG sheet (embedded images) -> "
                  f"{result['svg']}")
        print("presentation checklist:")
        for c in CHECKLIST:
            print(f"  [ ] {c}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
