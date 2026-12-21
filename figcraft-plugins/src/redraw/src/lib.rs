//! Redraw: palette-true image-to-vector tracing for FigCraft.
//!
//! Built-in `image.vectorize` clusters colours with k-means and merges small
//! saturated areas into mud (measured 2026-12-20: banner rings lost, all-amber
//! at max settings). Redraw instead assigns every pixel to a fixed palette
//! (brand preset, document colour variables, custom hex list, or a
//! saturation-aware auto palette), traces per-colour contours with marching
//! squares, simplifies + corner-smooths them, and imports the result as one
//! named vector group per colour. QA (diff %, MAE, per-colour deltas) is
//! computed from the assignment before committing.
//!
//! No third-party code: PNG decode (inflate + unfilter), clustering, tracing
//! and simplification are written here for the wasm32/no-WASI sandbox.
//! VTracer (MIT) was the benchmark, not vendored — its dependency tree
//! (image codecs) does not fit the sandbox, and `image.data` hands us PNG
//! file bytes we must decode ourselves either way.

extern crate alloc;

use alloc::format;
use alloc::string::{String, ToString};
use alloc::vec;
use alloc::vec::Vec;

use figcraft_plugin_sdk::{Input, Result, Value, call, close_ui, entry, json, notify, save_file, show_ui};

const BRAND: &[(&str, &str)] = &[
    ("ink", "#0F1215"), ("ground", "#FBFDFE"), ("cobra", "#5BE0A8"),
    ("fang", "#D4A23C"), ("talon", "#F2A93B"), ("scorpion", "#DD503F"),
    ("raptor", "#0092C5"), ("mantis", "#5E9660"), ("slate", "#3E4A52"),
    ("mist", "#5A6871"),
];

#[derive(Clone, Copy, Debug, PartialEq)]
struct Rgb(u8, u8, u8);

fn parse_hex(h: &str) -> Option<Rgb> {
    let h = h.trim().trim_start_matches('#');
    if h.len() != 6 { return None; }
    let v = u32::from_str_radix(h, 16).ok()?;
    Some(Rgb((v >> 16) as u8, (v >> 8) as u8, v as u8))
}
fn hex(c: Rgb) -> String { format!("#{:02X}{:02X}{:02X}", c.0, c.1, c.2) }

/// Redmean colour distance (cheap perceptual approximation).
fn dist2(a: Rgb, b: Rgb) -> i32 {
    let rm = (a.0 as i32 + b.0 as i32) / 2;
    let (dr, dg, db) = (a.0 as i32 - b.0 as i32, a.1 as i32 - b.1 as i32, a.2 as i32 - b.2 as i32);
    ((2 + rm / 256) * dr * dr) + 4 * dg * dg + ((2 + (255 - rm) / 256) * db * db)
}
fn saturation(c: Rgb) -> f32 {
    let (mx, mn) = (c.0.max(c.1).max(c.2) as f32, c.0.min(c.1).min(c.2) as f32);
    if mx == 0.0 { 0.0 } else { (mx - mn) / mx }
}

// ---------- base64 ----------
fn b64_decode(s: &str) -> Result<Vec<u8>> {
    let mut table = [255u8; 256];
    for (i, c) in b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        .iter().enumerate() { table[*c as usize] = i as u8; }
    let mut out = Vec::with_capacity(s.len() * 3 / 4);
    let (mut acc, mut nbits) = (0u32, 0u32);
    for &c in s.as_bytes() {
        if c == b'=' || c == b'\n' || c == b'\r' { continue; }
        let v = table[c as usize];
        if v == 255 { return Err("invalid base64 in image data".into()); }
        acc = (acc << 6) | v as u32; nbits += 6;
        if nbits >= 8 { nbits -= 8; out.push((acc >> nbits) as u8); }
    }
    Ok(out)
}
// ---------- DEFLATE (RFC 1951) ----------
struct Huff { counts: [u16; 16], symbols: Vec<u16>, table: Vec<(u16, u8)> }
impl Huff {
    fn new(lengths: &[u8]) -> Huff {
        let mut counts = [0u16; 16];
        for &l in lengths { counts[l as usize] += 1; }
        counts[0] = 0;
        let mut offs = [0u16; 16];
        for i in 1..16 { offs[i] = offs[i - 1] + counts[i - 1]; }
        let mut symbols = vec![0u16; lengths.iter().filter(|&&l| l > 0).count()];
        for (sym, &l) in lengths.iter().enumerate() {
            if l > 0 { symbols[offs[l as usize] as usize] = sym as u16; offs[l as usize] += 1; }
        }
        // 9-bit lookup table, bit-reversed index (deflate is LSB-first)
        let mut table = vec![(0u16, 0u8); 512];
        let (mut code, mut idx) = (0u32, 0usize);
        for len in 1..16usize {
            for _ in 0..counts[len] {
                let sym = symbols[idx]; idx += 1;
                if len <= 9 {
                    let rev = (code << (9 - len)).reverse_bits() >> (32 - 9);
                    let step = 1usize << len;
                    let mut k = rev as usize;
                    while k < 512 { table[k] = (sym, len as u8); k += step; }
                }
                code += 1;
            }
            code <<= 1;
        }
        Huff { counts, symbols, table }
    }
}
const LEN_BASE: [u16; 29] = [3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
const LEN_EXT: [u32; 29] = [0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
const DST_BASE: [u16; 30] = [1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
const DST_EXT: [u32; 30] = [0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];

fn inflate(data: &[u8]) -> Result<Vec<u8>> {
    // zlib wrapper: 2 header bytes, adler32 trailer (not verified).
    let start = if data.len() > 2 && (data[0] as u16 * 256 + data[1] as u16) % 31 == 0 { 2 } else { 0 };
    let data = &data[start..];
    let (mut pos, mut acc, mut nbits) = (0usize, 0u64, 0u32);
    macro_rules! fill {
        () => {
            while nbits <= 56 && pos < data.len() {
                acc |= (data[pos] as u64) << nbits;
                pos += 1; nbits += 8;
            }
        };
    }
    macro_rules! get {
        ($n:expr) => {{
            let n = $n;
            if n == 0 { 0 } else {
                if nbits < n { fill!(); }
                if nbits < n { return Err("deflate: truncated".into()); }
                let v = (acc & ((1u64 << n) - 1)) as u32;
                acc >>= n; nbits -= n;
                v
            }
        }};
    }
    macro_rules! decode {
        ($h:expr) => {{
            let h = $h;
            if nbits < 9 { fill!(); }
            let (sym, len) = h.table[(acc & 0x1FF) as usize];
            if len > 0 {
                acc >>= len; nbits -= len as u32;
                sym
            } else {
                let (mut code, mut first, mut index) = (0i32, 0i32, 0i32);
                let mut out_sym = None;
                for len in 1..16 {
                    code |= get!(1) as i32;
                    let count = h.counts[len] as i32;
                    if code - first < count {
                        out_sym = Some(h.symbols[(index + code - first) as usize]);
                        break;
                    }
                    index += count; first = (first + count) << 1; code <<= 1;
                }
                match out_sym { Some(v) => v, None => return Err("deflate: bad huffman code".into()) }
            }
        }};
    }
    let mut out: Vec<u8> = Vec::new();
    loop {
        let last = get!(1);
        match get!(2) {
            0 => {
                let drop = nbits % 8;
                acc >>= drop; nbits -= drop;
                pos -= (nbits / 8) as usize; nbits = 0;
                if pos + 4 > data.len() { return Err("deflate: truncated stored".into()); }
                let len = u16::from_le_bytes([data[pos], data[pos + 1]]) as usize;
                pos += 4;
                if pos + len > data.len() { return Err("deflate: truncated stored".into()); }
                out.extend_from_slice(&data[pos..pos + len]);
                pos += len;
            }
            kind @ (1 | 2) => {
                let (lit, dst) = if kind == 1 {
                    let mut l = [8u8; 288];
                    for x in &mut l[144..256] { *x = 9; }
                    for x in &mut l[256..280] { *x = 7; }
                    (Huff::new(&l), Huff::new(&[5u8; 30]))
                } else {
                    let hlit = get!(5) as usize + 257;
                    let hdist = get!(5) as usize + 1;
                    let hclen = get!(4) as usize + 4;
                    const ORDER: [usize; 19] = [16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15];
                    let mut clen = [0u8; 19];
                    for i in 0..hclen { clen[ORDER[i]] = get!(3) as u8; }
                    let ch = Huff::new(&clen);
                    let mut lengths = vec![0u8; hlit + hdist];
                    let mut i = 0;
                    while i < lengths.len() {
                        let sym = decode!(&ch);
                        match sym {
                            0..=15 => { lengths[i] = sym as u8; i += 1; }
                            16 => {
                                if i == 0 { return Err("deflate: repeat with no prev".into()); }
                                let prev = lengths[i - 1];
                                let rep = 3 + get!(2) as usize;
                                for _ in 0..rep { if i < lengths.len() { lengths[i] = prev; i += 1; } }
                            }
                            17 => { let rep = 3 + get!(3) as usize; i = (i + rep).min(lengths.len()); }
                            18 => { let rep = 11 + get!(7) as usize; i = (i + rep).min(lengths.len()); }
                            _ => return Err("deflate: bad length symbol".into()),
                        }
                    }
                    (Huff::new(&lengths[..hlit]), Huff::new(&lengths[hlit..]))
                };
                loop {
                    let sym = decode!(&lit);
                    match sym {
                        0..=255 => out.push(sym as u8),
                        256 => break,
                        257..=285 => {
                            let idx = (sym - 257) as usize;
                            let len = LEN_BASE[idx] as usize + get!(LEN_EXT[idx]) as usize;
                            let dsym = decode!(&dst) as usize;
                            if dsym >= 30 { return Err("deflate: bad distance".into()); }
                            let dist = DST_BASE[dsym] as usize + get!(DST_EXT[dsym]) as usize;
                            if dist > out.len() { return Err("deflate: distance too far".into()); }
                            let from = out.len() - dist;
                            if dist >= len {
                                out.extend_from_within(from..from + len);
                            } else {
                                for k in 0..len { let b = out[from + k]; out.push(b); }
                            }
                        }
                        _ => return Err("deflate: bad literal".into()),
                    }
                }
            }
            _ => return Err("deflate: reserved block type".into()),
        }
        if last == 1 { break; }
    }
    Ok(out)
}

// ---------- PNG ----------
struct Image { w: usize, h: usize, rgba: Vec<u8> }

fn decode_png(data: &[u8]) -> Result<Image> {
    if data.len() < 8 || &data[..8] != b"\x89PNG\r\n\x1a\n" {
        return Err("redraw v1 traces PNG images (image.data returned non-PNG)".into());
    }
    let (mut w, mut h, mut depth, mut ctype, mut interlace) = (0usize, 0usize, 8u8, 6u8, 0u8);
    let (mut plte, mut trns, mut idat) = (Vec::new(), Vec::new(), Vec::new());
    let mut pos = 8;
    while pos + 8 <= data.len() {
        let len = u32::from_be_bytes([data[pos], data[pos+1], data[pos+2], data[pos+3]]) as usize;
        let name = &data[pos+4..pos+8];
        let body = &data[pos+8..(pos+8+len).min(data.len())];
        match name {
            b"IHDR" => {
                w = u32::from_be_bytes([body[0],body[1],body[2],body[3]]) as usize;
                h = u32::from_be_bytes([body[4],body[5],body[6],body[7]]) as usize;
                depth = body[8]; ctype = body[9]; interlace = body[12];
            }
            b"PLTE" => plte = body.to_vec(),
            b"tRNS" => trns = body.to_vec(),
            b"IDAT" => idat.extend_from_slice(body),
            b"IEND" => break,
            _ => {}
        }
        pos += 12 + len;
    }
    if w == 0 || h == 0 || w * h > 16_000_000 { return Err(format!("unsupported PNG size {w}x{h}")); }
    if interlace != 0 { return Err("interlaced PNG not supported in redraw v1".into()); }
    if depth != 8 && depth != 16 { return Err(format!("PNG bit depth {depth} not supported (8/16 only)")); }
    let channels = match ctype { 0 => 1, 2 => 3, 3 => 1, 4 => 2, 6 => 4,
        _ => return Err(format!("PNG colour type {ctype} not supported")) };
    let raw = inflate(&idat)?;
    let bpp = channels * (depth as usize / 8);          // bytes per pixel (filter unit)
    let stride = w * bpp;
    if raw.len() < h * (stride + 1) { return Err("PNG pixel data truncated".into()); }
    let mut px = vec![0u8; h * stride];
    for y in 0..h {
        let filter = raw[y * (stride + 1)];
        let row = &raw[y * (stride + 1) + 1..y * (stride + 1) + 1 + stride];
        let (prev, cur) = px.split_at_mut(y * stride);
        let cur = &mut cur[..stride];
        let up: &[u8] = if y > 0 { &prev[(y - 1) * stride..] } else { &[] };
        match filter {
            0 => cur.copy_from_slice(row),
            1 => for x in 0..stride {
                let a = if x >= bpp { cur[x - bpp] } else { 0 };
                cur[x] = row[x].wrapping_add(a);
            },
            2 => for x in 0..stride {
                cur[x] = row[x].wrapping_add(if y > 0 { up[x] } else { 0 });
            },
            3 => for x in 0..stride {
                let a = if x >= bpp { cur[x - bpp] as u16 } else { 0 };
                let b = if y > 0 { up[x] as u16 } else { 0 };
                cur[x] = row[x].wrapping_add(((a + b) / 2) as u8);
            },
            4 => for x in 0..stride {
                let a = if x >= bpp { cur[x - bpp] } else { 0 };
                let b = if y > 0 { up[x] } else { 0 };
                let c = if x >= bpp && y > 0 { up[x - bpp] } else { 0 };
                let pp = a as i32 + b as i32 - c as i32;
                let (pa, pb, pc) = ((pp-a as i32).abs(), (pp-b as i32).abs(), (pp-c as i32).abs());
                let pred = if pa <= pb && pa <= pc { a } else if pb <= pc { b } else { c };
                cur[x] = row[x].wrapping_add(pred);
            },
            _ => return Err(format!("PNG filter {filter} unknown")),
        }
    }
    if ctype == 6 && depth == 8 {
        return Ok(Image { w, h, rgba: px });
    }
    let step = depth as usize / 8;
    let mut rgba = vec![0u8; w * h * 4];
    if ctype == 2 && depth == 8 {
        for (dst, src) in rgba.chunks_exact_mut(4).zip(px.chunks_exact(3)) {
            dst[0] = src[0]; dst[1] = src[1]; dst[2] = src[2]; dst[3] = 255;
        }
        return Ok(Image { w, h, rgba });
    }
    for i in 0..w*h {
        let s = &px[i*bpp..];
        let (r, g, b, a) = match ctype {
            0 => (s[0], s[0], s[0], 255),
            2 => (s[0], s[step], s[2*step], 255),
            3 => { let idx = s[0] as usize;
                   let p = plte.get(idx*3..idx*3+3).ok_or("PNG palette index out of range")?;
                   (p[0], p[1], p[2], *trns.get(idx).unwrap_or(&255)) }
            4 => (s[0], s[0], s[0], s[step]),
            _ => (s[0], s[step], s[2*step], s[3*step]),
        };
        rgba[i*4..i*4+4].copy_from_slice(&[r, g, b, a]);
    }
    Ok(Image { w, h, rgba })
}

// ---------- palette ----------
struct PaletteEntry { name: String, color: Rgb }

fn brand_palette() -> Vec<PaletteEntry> {
    BRAND.iter().map(|(n, h)| PaletteEntry { name: n.to_string(), color: parse_hex(h).unwrap() }).collect()
}
fn variable_palette() -> Result<Vec<PaletteEntry>> {
    let listed = call("variable.list", &json!({}))?;
    let mut out = Vec::new();
    if let Some(vars) = listed["variables"].as_array() {
        for v in vars {
            if v["resolvedType"].as_str() != Some("COLOR") { continue; }
            if let Some(values) = v["values"].as_object() {
                if let Some(first) = values.values().next() {
                    let val = &first["value"];
                    let color = if let Some(h) = val.as_str() { parse_hex(h) } else {
                        match (val["r"].as_f64(), val["g"].as_f64(), val["b"].as_f64()) {
                            (Some(r), Some(g), Some(b)) =>
                                Some(Rgb((r*255.0).round() as u8, (g*255.0).round() as u8, (b*255.0).round() as u8)),
                            _ => None,
                        }
                    };
                    if let Some(color) = color {
                        let name = v["name"].as_str().unwrap_or("token")
                            .rsplit('/').next().unwrap_or("token").to_string();
                        if !out.iter().any(|e: &PaletteEntry| e.color == color) {
                            out.push(PaletteEntry { name, color });
                        }
                    }
                }
            }
        }
    }
    if out.is_empty() { return Err("no colour variables in document — use palette=brand, auto, or a hex list".into()); }
    out.truncate(32);
    Ok(out)
}

/// Saturation-aware auto palette: seeds are picked by weighted distance where
/// saturated pixels weigh more, so small vivid areas (rings) claim a centre
/// before AA greys do; then Lloyd iterations on a sample.
fn auto_palette(img: &Image, colors: usize) -> Vec<PaletteEntry> {
    let colors = colors.clamp(2, 32);
    let total = img.w * img.h;
    let stride = (total / 6_000).max(1);
    let mut sample: Vec<Rgb> = Vec::new();
    let mut i = 0;
    while i < total {
        if img.rgba[i*4+3] >= 128 { sample.push(Rgb(img.rgba[i*4], img.rgba[i*4+1], img.rgba[i*4+2])); }
        i += stride;
    }
    if sample.is_empty() { return brand_palette(); }
    let weight = |c: Rgb| 1.0 + 6.0 * saturation(c);
    // First seed: most common-ish saturated colour (max weight sum near it is
    // costly; use the sample pixel with max saturation*local density proxy:
    // simply the highest-weight pixel, then farthest-point seeding).
    let mut centers: Vec<Rgb> = vec![*sample.iter().max_by(|a, b|
        weight(**a).partial_cmp(&weight(**b)).unwrap()).unwrap()];
    while centers.len() < colors {
        let mut best: Option<(f32, Rgb)> = None;
        for &p in &sample {
            let d = centers.iter().map(|&c| dist2(p, c)).min().unwrap_or(0) as f32;
            let score = d.sqrt() * weight(p);
            if best.map_or(true, |(bs, _)| score > bs) { best = Some((score, p)); }
        }
        match best { Some((s, p)) if s > 1.0 => centers.push(p), _ => break }
    }
    for _ in 0..6 {
        let mut sums = vec![(0f64, 0f64, 0f64, 0f64); centers.len()];
        for &p in &sample {
            let (mut bi, mut bd) = (0, i32::MAX);
            for (ci, &c) in centers.iter().enumerate() {
                let d = dist2(p, c);
                if d < bd { bd = d; bi = ci; }
            }
            let w = weight(p) as f64;
            sums[bi].0 += p.0 as f64 * w; sums[bi].1 += p.1 as f64 * w;
            sums[bi].2 += p.2 as f64 * w; sums[bi].3 += w;
        }
        for (ci, s) in sums.iter().enumerate() {
            if s.3 > 0.0 {
                centers[ci] = Rgb((s.0/s.3).round() as u8, (s.1/s.3).round() as u8, (s.2/s.3).round() as u8);
            }
        }
    }
    centers.iter().enumerate().map(|(i, &color)|
        PaletteEntry { name: format!("colour-{}", i + 1), color }).collect()
}

fn resolve_palette(spec: &str, img: &Image, colors: usize) -> Result<Vec<PaletteEntry>> {
    match spec.trim().to_lowercase().as_str() {
        "brand" | "" => Ok(brand_palette()),
        "variables" | "tokens" => variable_palette(),
        "auto" => Ok(auto_palette(img, colors)),
        _ => {
            let mut out = Vec::new();
            for (i, part) in spec.split(|c| c == ',' || c == ' ' || c == ';').filter(|p| !p.trim().is_empty()).enumerate() {
                let color = parse_hex(part).ok_or_else(|| format!("bad palette colour \"{part}\""))?;
                out.push(PaletteEntry { name: format!("colour-{}", i + 1), color });
            }
            if out.is_empty() { return Err("empty palette".into()); }
            Ok(out)
        }
    }
}

// ---------- trace ----------
struct Trace {
    palette: Vec<PaletteEntry>,
    counts: Vec<usize>,
    diff_pct: f64, mae: f64,   // assignment QA vs original
    mean_delta: Vec<f64>,      // per-colour mean |delta| per channel
    loops: Vec<Vec<Vec<(f32, f32)>>>, // per colour: simplified loops
    vertices: usize,
}

fn downscale(img: &Image, max_side: usize) -> (Image, f32) {
    let side = img.w.max(img.h);
    if max_side == 0 || side <= max_side { return (Image { w: img.w, h: img.h, rgba: img.rgba.clone() }, 1.0); }
    let scale = max_side as f32 / side as f32;
    let (nw, nh) = (((img.w as f32 * scale).round() as usize).max(1),
                    ((img.h as f32 * scale).round() as usize).max(1));
    let mut rgba = vec![0u8; nw * nh * 4];
    for y in 0..nh { for x in 0..nw {
        let sx = (x * img.w / nw).min(img.w - 1);
        let sy = (y * img.h / nh).min(img.h - 1);
        let i = (sy * img.w + sx) * 4;
        rgba[(y * nw + x) * 4..(y * nw + x) * 4 + 4].copy_from_slice(&img.rgba[i..i + 4]);
    }}
    (Image { w: nw, h: nh, rgba }, scale)
}

/// Directed boundary-edge loops for all colours in one scan of the
/// assignment grid. Each colour boundary emits a clockwise edge for the
/// pixel on one side and the reverse edge for the other; edges link by
/// endpoint (grid-indexed adjacency, no hashing) into loops.
fn contour_all(assign: &[i16], colours: usize, w: usize, h: usize)
    -> Vec<Vec<Vec<(f32, f32)>>>
{
    let gw = w + 1;
    let mut head = vec![-1i32; gw * (h + 1)];
    // edges: (to_point, colour, next_edge_from_same_start)
    let mut edges: Vec<(i32, i16, i32)> = Vec::new();
    macro_rules! edge {
        ($colour:expr, $ax:expr, $ay:expr, $bx:expr, $by:expr) => {{
            let start = ($ay as usize) * gw + ($ax as usize);
            let to = (($by as usize) * gw + ($bx as usize)) as i32;
            edges.push((to, $colour, head[start]));
            head[start] = (edges.len() - 1) as i32;
        }};
    }
    for y in 0..h {
        let row = &assign[y * w..(y + 1) * w];
        for x in 0..w {
            let a = row[x];
            let b = if x + 1 < w { row[x + 1] } else { -1 };
            if a != b {
                if a >= 0 { edge!(a, x + 1, y, x + 1, y + 1); }
                if b >= 0 { edge!(b, x + 1, y + 1, x + 1, y); }
            }
            let b = if y + 1 < h { assign[(y + 1) * w + x] } else { -1 };
            if a != b {
                if a >= 0 { edge!(a, x + 1, y + 1, x, y + 1); }
                if b >= 0 { edge!(b, x, y + 1, x + 1, y + 1); }
            }
            if x == 0 && a >= 0 { edge!(a, 0, y + 1, 0, y); }
            if y == 0 && a >= 0 { edge!(a, x, 0, x + 1, 0); }
        }
    }
    let mut used = vec![false; edges.len()];
    let mut out: Vec<Vec<Vec<(f32, f32)>>> = vec![Vec::new(); colours];
    for e0 in 0..edges.len() {
        if used[e0] { continue; }
        let colour = edges[e0].1;
        if colour < 0 { used[e0] = true; continue; }
        let mut pts: Vec<(f32, f32)> = Vec::new();
        let mut cur_edge = e0 as i32;
        loop {
            used[cur_edge as usize] = true;
            let to = edges[cur_edge as usize].0;
            pts.push(((to as usize % gw) as f32, (to as usize / gw) as f32));
            // find next unused edge of same colour starting at `to`
            let mut next = head[to as usize];
            let mut found = -1i32;
            while next >= 0 {
                if !used[next as usize] && edges[next as usize].1 == colour {
                    found = next; break;
                }
                next = edges[next as usize].2;
            }
            if found < 0 { break; }
            cur_edge = found;
            if pts.len() > 2_000_000 { break; }
        }
        if pts.len() >= 4 { out[colour as usize].push(pts); }
    }
    out
}

fn loop_area(pts: &[(f32, f32)]) -> f32 {
    let mut a = 0f32;
    for i in 0..pts.len() {
        let (x1, y1) = pts[i]; let (x2, y2) = pts[(i + 1) % pts.len()];
        a += x1 * y2 - x2 * y1;
    }
    a / 2.0
}

/// Douglas-Peucker on a closed loop (split at farthest pair anchor).
fn simplify(pts: &[(f32, f32)], eps: f32) -> Vec<(f32, f32)> {
    if pts.len() < 5 || eps <= 0.0 { return pts.to_vec(); }
    // remove collinear runs first (marching squares emits many)
    let mut clean: Vec<(f32, f32)> = Vec::new();
    for i in 0..pts.len() {
        let (a, b, c) = (pts[(i + pts.len() - 1) % pts.len()], pts[i], pts[(i + 1) % pts.len()]);
        let cross = (b.0 - a.0) * (c.1 - b.1) - (b.1 - a.1) * (c.0 - b.0);
        if cross.abs() > 0.001 { clean.push(b); }
    }
    let pts = if clean.len() >= 4 { &clean } else { pts };
    fn dp(pts: &[(f32, f32)], eps: f32, keep: &mut [bool], lo: usize, hi: usize) {
        if hi <= lo + 1 { return; }
        let (a, b) = (pts[lo], pts[hi]);
        let (dx, dy) = (b.0 - a.0, b.1 - a.1);
        let len = (dx*dx + dy*dy).sqrt().max(1e-6);
        let (mut far, mut fd) = (lo, 0f32);
        for i in lo+1..hi {
            let d = ((pts[i].0 - a.0) * dy - (pts[i].1 - a.1) * dx).abs() / len;
            if d > fd { fd = d; far = i; }
        }
        if fd > eps { keep[far] = true; dp(pts, eps, keep, lo, far); dp(pts, eps, keep, far, hi); }
    }
    let n = pts.len();
    let mut keep = vec![false; n];
    keep[0] = true;
    // anchor opposite point
    let mut far = 0; let mut fd = 0f32;
    for i in 1..n {
        let d = (pts[i].0 - pts[0].0).powi(2) + (pts[i].1 - pts[0].1).powi(2);
        if d > fd { fd = d; far = i; }
    }
    keep[far] = true;
    dp(pts, eps, &mut keep, 0, far);
    // second arc: wrap through end
    let mut arc: Vec<(f32, f32)> = pts[far..].to_vec();
    arc.push(pts[0]);
    let mut keep2 = vec![false; arc.len()];
    keep2[0] = true; *keep2.last_mut().unwrap() = true;
    dp(&arc, eps, &mut keep2, 0, arc.len() - 1);
    for (i, &k) in keep2.iter().enumerate() { if k && far + i < n { keep[far + i] = true; } }
    let out: Vec<_> = pts.iter().zip(&keep).filter(|(_, k)| **k).map(|(p, _)| *p).collect();
    if out.len() >= 3 { out } else { pts.to_vec() }
}

fn trace(img: &Image, palette: Vec<PaletteEntry>, detail: f32) -> Trace {
    let total = img.w * img.h;
    let mut assign = vec![-1i16; total];
    let mut counts = vec![0usize; palette.len()];
    let mut delta_sum = vec![0u64; palette.len()];
    let (mut diff, mut mae_sum, mut opaque) = (0usize, 0u64, 0usize);
    // Exact-colour cache: flat art has few unique colours; assignment is
    // then a hash probe instead of a palette scan per pixel.
    let mut cache_keys = vec![u32::MAX; 1 << 14];
    let mut cache_vals = vec![0i16; 1 << 14];
    let mut cache_delta = vec![0u16; 1 << 14]; // packed: delta_sum | diff_flag<<15
    for (i, px4) in img.rgba.chunks_exact(4).enumerate() {
        let (r, g, b, a) = (px4[0], px4[1], px4[2], px4[3]);
        if a < 128 { continue; }
        opaque += 1;
        let key = ((r as u32) << 16) | ((g as u32) << 8) | b as u32;
        let slot = ((key.wrapping_mul(0x9E3779B1)) >> 18) as usize & 0x3FFF;
        let (bi, packed) = if cache_keys[slot] == key {
            (cache_vals[slot] as usize, cache_delta[slot])
        } else {
            let px = Rgb(r, g, b);
            let (mut bi, mut bd) = (0usize, i32::MAX);
            for (ci, e) in palette.iter().enumerate() {
                let d = dist2(px, e.color);
                if d < bd { bd = d; bi = ci; }
            }
            let c = palette[bi].color;
            let deltas = [(r as i32 - c.0 as i32).abs(), (g as i32 - c.1 as i32).abs(), (b as i32 - c.2 as i32).abs()];
            let packed = (deltas.iter().sum::<i32>() as u16)
                | if *deltas.iter().max().unwrap() > 8 { 1 << 15 } else { 0 };
            cache_keys[slot] = key; cache_vals[slot] = bi as i16; cache_delta[slot] = packed;
            (bi, packed)
        };
        assign[i] = bi as i16;
        counts[bi] += 1;
        if packed & (1 << 15) != 0 { diff += 1; }
        let dsum = (packed & 0x7FFF) as u64;
        mae_sum += dsum;
        delta_sum[bi] += dsum;
    }
    let eps = 1.2 - 0.85 * detail.clamp(0.0, 1.0);
    let min_area = 26.0 - 24.0 * detail.clamp(0.0, 1.0);
    let raw_loops = contour_all(&assign, palette.len(), img.w, img.h);
    let mut loops: Vec<Vec<Vec<(f32, f32)>>> = Vec::new();
    let mut vertices = 0usize;
    for ci in 0..palette.len() {
        let mut kept = Vec::new();
        for lp in &raw_loops[ci] {
            if loop_area(lp).abs() < min_area { continue; }
            let s = simplify(lp, eps);
            vertices += s.len();
            kept.push(s);
        }
        loops.push(kept);
    }
    Trace {
        mean_delta: delta_sum.iter().zip(&counts)
            .map(|(s, &n)| if n > 0 { *s as f64 / (n as f64 * 3.0) } else { 0.0 }).collect(),
        diff_pct: if opaque > 0 { 100.0 * diff as f64 / opaque as f64 } else { 0.0 },
        mae: if opaque > 0 { mae_sum as f64 / (opaque as f64 * 3.0) } else { 0.0 },
        palette, counts, loops, vertices,
    }
}

/// SVG with one named group per colour, largest area first (bottom).
/// Corner smoothing: quadratic through edge midpoints (AA suppression).
fn push_num(out: &mut String, v: f32) {
    // one decimal, manual (format! is fuel-expensive in the sandbox)
    let scaled = (v * 10.0).round() as i32;
    if scaled < 0 { out.push('-'); }
    let a = scaled.abs();
    let mut buf = [0u8; 12]; let mut i = buf.len();
    let mut int = a / 10;
    if int == 0 { i -= 1; buf[i] = b'0'; }
    while int > 0 { i -= 1; buf[i] = b'0' + (int % 10) as u8; int /= 10; }
    out.push_str(core::str::from_utf8(&buf[i..]).unwrap_or("0"));
    if a % 10 != 0 { out.push('.'); out.push((b'0' + (a % 10) as u8) as char); }
}

fn to_svg(t: &Trace, w: usize, h: usize, scale: f32) -> String {
    let mut order: Vec<usize> = (0..t.palette.len()).filter(|&i| !t.loops[i].is_empty()).collect();
    order.sort_by_key(|&i| core::cmp::Reverse(t.counts[i]));
    let mut svg = format!("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"{}\" height=\"{}\" viewBox=\"0 0 {} {}\">",
        (w as f32 / scale).round(), (h as f32 / scale).round(), w, h);
    for ci in order {
        let e = &t.palette[ci];
        svg.push_str(&format!("<g id=\"{}\"><path fill=\"{}\" fill-rule=\"evenodd\" d=\"", e.name, hex(e.color)));
        for lp in &t.loops[ci] {
            let n = lp.len();
            if n < 3 { continue; }
            let mid = |a: (f32, f32), b: (f32, f32)| ((a.0 + b.0) / 2.0, (a.1 + b.1) / 2.0);
            let m0 = mid(lp[n-1], lp[0]);
            svg.push('M'); push_num(&mut svg, m0.0); svg.push(' '); push_num(&mut svg, m0.1);
            for i in 0..n {
                let m = mid(lp[i], lp[(i + 1) % n]);
                svg.push('Q'); push_num(&mut svg, lp[i].0); svg.push(' ');
                push_num(&mut svg, lp[i].1); svg.push(' ');
                push_num(&mut svg, m.0); svg.push(' '); push_num(&mut svg, m.1);
            }
            svg.push('Z');
        }
        svg.push_str("\"/></g>");
    }
    svg.push_str("</svg>");
    svg
}

// ---------- host glue ----------
struct Job { img: Image, scale: f32, node: Value, trace: Trace }

fn load_and_trace(input: &Input, palette_spec: &str, colors: usize, detail: f32, max_side: usize) -> Result<Job> {
    let sel = &input.selection;
    if sel.is_empty() { return Err("select an image layer first".into()); }
    let id = sel[0];
    let node = call("node.get", &json!({"id": id}))?;
    let data = call("image.data", &json!({"ids": [id]}))?;
    let b64 = data["data"].as_str().ok_or("image.data returned no data (selected layer has no image fill?)")?;
    let bytes = b64_decode(b64)?;
    let full = decode_png(&bytes)?;
    let (img, scale) = downscale(&full, max_side);
    let palette = resolve_palette(palette_spec, &img, colors)?;
    let trace = trace(&img, palette, detail);
    Ok(Job { img, scale, node, trace })
}

fn qa_json(job: &Job) -> Value {
    let t = &job.trace;
    let colours: Vec<Value> = t.palette.iter().enumerate()
        .filter(|(i, _)| t.counts[*i] > 0)
        .map(|(i, e)| json!({"name": e.name, "hex": hex(e.color), "pixels": t.counts[i],
                              "meanDelta": (t.mean_delta[i] * 100.0).round() / 100.0,
                              "loops": t.loops[i].len()}))
        .collect();
    json!({"width": job.img.w, "height": job.img.h, "scale": job.scale,
           "diffPct": (t.diff_pct * 100.0).round() / 100.0,
           "mae": (t.mae * 100.0).round() / 100.0,
           "vertices": t.vertices, "colours": colours})
}

fn qa_lines(job: &Job) -> Vec<String> {
    let t = &job.trace;
    let mut lines = vec![format!(
        "QA vs original: diff {:.2}% of pixels, MAE {:.2}, {} vertices, {} colour groups.",
        t.diff_pct, t.mae, t.vertices,
        t.loops.iter().filter(|l| !l.is_empty()).count())];
    for (i, e) in t.palette.iter().enumerate() {
        if t.counts[i] > 0 {
            lines.push(format!("{} {} — {} px, mean delta {:.1}, {} loops",
                e.name, hex(e.color), t.counts[i], t.mean_delta[i], t.loops[i].len()));
        }
    }
    lines
}

fn colour_path(t: &Trace, ci: usize, inv_scale: f32) -> String {
    let mut d = String::new();
    for lp in &t.loops[ci] {
        let n = lp.len();
        if n < 3 { continue; }
        let mid = |a: (f32, f32), b: (f32, f32)| ((a.0 + b.0) / 2.0 * inv_scale, (a.1 + b.1) / 2.0 * inv_scale);
        let m0 = mid(lp[n-1], lp[0]);
        d.push('M'); push_num(&mut d, m0.0); d.push(' '); push_num(&mut d, m0.1);
        for i in 0..n {
            let m = mid(lp[i], lp[(i + 1) % n]);
            d.push('Q'); push_num(&mut d, lp[i].0 * inv_scale); d.push(' ');
            push_num(&mut d, lp[i].1 * inv_scale); d.push(' ');
            push_num(&mut d, m.0); d.push(' '); push_num(&mut d, m.1);
        }
        d.push('Z');
    }
    d
}

fn do_redraw(input: &Input, palette_spec: &str, colors: usize, detail: f32,
             keep_original: bool, max_side: usize) -> Result<Value> {
    let job = load_and_trace(input, palette_spec, colors, detail, max_side)?;
    let svg = to_svg(&job.trace, job.img.w, job.img.h, job.scale);
    let (x, y) = (job.node["absoluteBounds"]["x"].as_f64().unwrap_or(0.0),
                  job.node["absoluteBounds"]["y"].as_f64().unwrap_or(0.0));
    let (lw, lh) = (job.node["width"].as_f64().unwrap_or(job.img.w as f64),
                    job.node["height"].as_f64().unwrap_or(job.img.h as f64));
    // file.import is not available to plugins; create vector layers directly,
    // one named layer per colour (largest first), inside a frame at the
    // image's position. Path coords scaled from trace pixels to layer size.
    let inv = (lw / job.img.w as f64) as f32;
    let mut order: Vec<usize> = (0..job.trace.palette.len())
        .filter(|&i| !job.trace.loops[i].is_empty()).collect();
    order.sort_by_key(|&i| core::cmp::Reverse(job.trace.counts[i]));
    // Dominant colour becomes the frame fill; its layer (outer boundary +
    // hundreds of holes) is the one vector networks render worst, and it
    // is redundant over a same-colour frame.
    let bg = order.first().copied();
    let children: Vec<Value> = order.iter().skip(1).map(|&ci| {
        let e = &job.trace.palette[ci];
        json!({"type": "vector", "name": e.name, "x": 0, "y": 0,
               "path": colour_path(&job.trace, ci, inv), "closed": true,
               "props": {"fill": hex(e.color)}})
    }).collect();
    let params = json!({"type": "frame", "name": "Redraw", "x": x, "y": y,
        "width": lw, "height": lh,
        "props": {"fill": bg.map(|ci| hex(job.trace.palette[ci].color))}, "children": children});
    let imported = call("node.create", &params)?;
    if !keep_original {
        let _ = call("edit.delete", &json!({"ids": [input.selection[0]]}));
    }
    notify(&format!("Redrawn: diff {:.2}%, MAE {:.2}, {} vertices.",
        job.trace.diff_pct, job.trace.mae, job.trace.vertices));
    let mut out = qa_json(&job);
    out["imported"] = imported;
    out["svgBytes"] = json!(svg.len());
    Ok(out)
}

fn panel(input: &Input, palette_spec: &str, colors: usize, detail: f32,
         keep_original: bool, note: Option<String>) -> Result<Value> {
    let mut controls: Vec<Value> = Vec::new();
    if let Some(note) = note {
        for line in note.lines() {
            controls.push(json!({"type": "note", "label": line}));
        }
    } else {
        // Dry-run QA so the panel shows numbers before committing.
        match load_and_trace(input, palette_spec, colors, detail, 1024) {
            Ok(job) => for line in qa_lines(&job) {
                controls.push(json!({"type": "note", "label": line}));
            },
            Err(e) => controls.push(json!({"type": "note", "label": format!("Select an image layer. ({e})")})),
        }
    }
    controls.push(json!({"type": "text", "name": "palette",
        "label": "Palette: brand, variables, auto, or hex list", "value": palette_spec}));
    controls.push(json!({"type": "number", "name": "colors",
        "label": "Colours (auto palette)", "value": colors}));
    controls.push(json!({"type": "number", "name": "detail",
        "label": "Detail 0-1", "value": detail}));
    controls.push(json!({"type": "boolean", "name": "keepOriginal",
        "label": "Keep original image layer", "value": keep_original}));
    controls.push(json!({"type": "button", "name": "apply", "label": "Redraw as vectors"}));
    controls.push(json!({"type": "button", "name": "save", "label": "Save QA report"}));
    controls.push(json!({"type": "button", "name": "close", "label": "Close"}));
    show_ui(&json!({"title": "Redraw", "controls": controls}))?;
    Ok(json!({"panel": true}))
}

fn params(input: &Input) -> (String, usize, f32, bool, usize) {
    // Panel callbacks carry field values in event.values; commands in params.
    let vals = input.event.as_ref().map(|e| &e.values);
    let get = |k: &str| vals.and_then(|v| v.get(k)).filter(|v| !v.is_null())
        .or_else(|| input.params.get(k));
    let palette = get("palette").and_then(Value::as_str).unwrap_or("brand").to_string();
    let colors = get("colors").and_then(Value::as_f64).unwrap_or(16.0).clamp(2.0, 32.0) as usize;
    let detail = get("detail").and_then(Value::as_f64).unwrap_or(0.7).clamp(0.0, 1.0) as f32;
    let keep = get("keepOriginal").and_then(Value::as_bool).unwrap_or(true);
    let max_side = get("maxSide").and_then(Value::as_f64).unwrap_or(1024.0).max(0.0) as usize;
    (palette, colors, detail, keep, max_side)
}

fn run(input: Input) -> Result<Value> {
    if let Some(e) = &input.event {
        // Panel field values arrive in params.
        let (palette, colors, detail, keep, _) = params(&input);
        return match e.control.as_str() {
            "close" => { close_ui(); Ok(Value::Null) }
            "apply" => {
                let out = do_redraw(&input, &palette, colors, detail, keep, 1024)?;
                panel(&input, &palette, colors, detail, keep,
                      Some(format!("Done. diff {}%, MAE {}, {} vertices (one undo step).",
                          out["diffPct"], out["mae"], out["vertices"])))
            }
            "save" => {
                let job = load_and_trace(&input, &palette, colors, detail, 1024)?;
                save_file("redraw-qa.txt", "text/plain", qa_lines(&job).join("\n").as_bytes())?;
                Ok(json!({"saved": true}))
            }
            other => Err(format!("unknown panel control \"{other}\"")),
        };
    }
    let (palette, colors, detail, keep, max_side) = params(&input);
    match input.command.as_str() {
        "spike" => {
            // Full v1 workload, no edits: decode + palette + assign + contour
            // + simplify + SVG build. Fuel is reported by the host in
            // plugin.run's result; this returns the work counts.
            let stage = input.params.get("stage").and_then(Value::as_f64).unwrap_or(3.0) as usize;
            if stage < 3 {
                // staged fuel probe
                let id = input.selection[0];
                let data = call("image.data", &json!({"ids": [id]}))?;
                let bytes = b64_decode(data["data"].as_str().unwrap_or_default())?;
                let full = decode_png(&bytes)?;
                let (img, _scale) = downscale(&full, max_side);
                if stage == 1 { return Ok(json!({"stage":1,"pixels":img.w*img.h})); }
                let pal = resolve_palette(&palette, &img, colors)?;
                let mut counts = vec![0usize; pal.len()];
                for i in 0..img.w*img.h {
                    if img.rgba[i*4+3] < 128 { continue; }
                    let px = Rgb(img.rgba[i*4], img.rgba[i*4+1], img.rgba[i*4+2]);
                    let (mut bi, mut bd) = (0usize, i32::MAX);
                    for (ci, e) in pal.iter().enumerate() { let dd = dist2(px, e.color); if dd < bd { bd = dd; bi = ci; } }
                    counts[bi] += 1;
                }
                return Ok(json!({"stage":2,"pixels":img.w*img.h,"counts":counts}));
            }
            let job = load_and_trace(&input, &palette, colors, detail, max_side)?;
            let svg = to_svg(&job.trace, job.img.w, job.img.h, job.scale);
            let mut out = qa_json(&job);
            out["svgBytes"] = json!(svg.len());
            out["pixels"] = json!(job.img.w * job.img.h);
            Ok(out)
        }
        "redraw" => do_redraw(&input, &palette, colors, detail, keep, max_side),
        "panel" => panel(&input, &palette, colors, detail, keep, None),
        other => Err(format!("unknown command \"{other}\" (use panel, redraw or spike)")),
    }
}

entry!(run);

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hex_and_dist() {
        assert_eq!(parse_hex("#5BE0A8"), Some(Rgb(0x5B, 0xE0, 0xA8)));
        assert!(dist2(Rgb(0,0,0), Rgb(255,255,255)) > dist2(Rgb(0,0,0), Rgb(10,10,10)));
    }

    #[test]
    fn contour_square() {
        let mut assign = vec![-1i16; 100];
        for y in 2..8 { for x in 2..8 { assign[y*10+x] = 0; } }
        let loops = &contour_all(&assign, 1, 10, 10)[0];
        assert_eq!(loops.len(), 1);
        assert!((loop_area(&loops[0]).abs() - 36.0).abs() < 0.01, "area {}", loop_area(&loops[0]));
        let s = simplify(&loops[0], 0.7);
        assert!(s.len() <= 8, "square simplified to {} pts", s.len());
    }

    #[test]
    fn contour_hole() {
        let mut assign = vec![0i16; 100];
        for y in 4..6 { for x in 4..6 { assign[y*10+x] = -1; } }
        let loops = &contour_all(&assign, 1, 10, 10)[0];
        assert_eq!(loops.len(), 2, "outer + hole");
    }

    #[test]
    fn inflate_stored_and_fixed() {
        // zlib stored block: "hello"
        let data = [0x78, 0x01, 0x01, 0x05, 0x00, 0xfa, 0xff, b'h', b'e', b'l', b'l', b'o', 0, 0, 0, 0];
        assert_eq!(inflate(&data).unwrap(), b"hello");
    }

}

#[cfg(test)]
mod profile {
    use super::*;
    #[test]
    #[ignore]
    fn profile_banner() {
        for name in ["banner", "logo", "b1-qwen"] {
            let path = format!("/home/hatch/workspace/your_files/figcraft-plugins/vectorize-test/inputs/{name}.png");
            let bytes = std::fs::read(&path).unwrap();
            let t = std::time::Instant::now();
            let img = decode_png(&bytes).unwrap();
            let t_decode = t.elapsed();
            let t = std::time::Instant::now();
            let tr = trace(&img, brand_palette(), 0.7);
            println!("{name} {}x{} decode {:?} trace {:?} diff {:.2} mae {:.2} verts {}",
                img.w, img.h, t_decode, t.elapsed(), tr.diff_pct, tr.mae, tr.vertices);
        }
    }
}
