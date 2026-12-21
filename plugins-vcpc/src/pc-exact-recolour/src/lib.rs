//! PhotoCraft filter (plug-in ABI v1): exact RGB recolour.
//! `no_std`, no imports, no allocator beyond fresh memory pages.
//! PhotoCraft params are number/int/bool/choice only (no colour or text
//! param in ABI v1), so colours are three 0-255 ints each. A second,
//! optional pair covers the common plate+ink swap in one undo step.
#![no_std]

#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}

const MANIFEST: &str = r#"{
  "id": "dev.esegments.exact-recolour",
  "name": "E-Segments Exact Recolour",
  "version": "1.0.0",
  "kind": "filter",
  "author": "E-Segments",
  "description": "Replaces exact RGB colours (8-bit values) on the active layer. Tolerance 0 is exact; no hue shifting, alpha untouched.",
  "params": {
    "fromR": {"type": "int", "min": 0, "max": 255, "default": 11},
    "fromG": {"type": "int", "min": 0, "max": 255, "default": 15},
    "fromB": {"type": "int", "min": 0, "max": 255, "default": 19},
    "toR": {"type": "int", "min": 0, "max": 255, "default": 255},
    "toG": {"type": "int", "min": 0, "max": 255, "default": 255},
    "toB": {"type": "int", "min": 0, "max": 255, "default": 255},
    "tolerance": {"type": "int", "min": 0, "max": 32, "default": 0},
    "secondPair": {"type": "bool", "default": false},
    "from2R": {"type": "int", "min": 0, "max": 255, "default": 255},
    "from2G": {"type": "int", "min": 0, "max": 255, "default": 255},
    "from2B": {"type": "int", "min": 0, "max": 255, "default": 255},
    "to2R": {"type": "int", "min": 0, "max": 255, "default": 11},
    "to2G": {"type": "int", "min": 0, "max": 255, "default": 15},
    "to2B": {"type": "int", "min": 0, "max": 255, "default": 19}
  },
  "overlap": 0,
  "area": "content"
}"#;

const HAS_ALPHA: u32 = 1 << 8;

#[no_mangle]
pub extern "C" fn pc_abi_version() -> u32 {
    1
}

#[no_mangle]
pub extern "C" fn pc_manifest() -> u64 {
    ((MANIFEST.len() as u64) << 32) | MANIFEST.as_ptr() as u64
}

#[no_mangle]
pub extern "C" fn pc_alloc(size: u32) -> u32 {
    let pages = (size as usize).div_ceil(65536);
    let old = core::arch::wasm32::memory_grow(0, pages);
    if old == usize::MAX {
        0
    } else {
        (old * 65536) as u32
    }
}

/// Find `"key": <int>` in the params JSON; `default` when absent.
fn param_int(params: &[u8], key: &str, default: i32) -> i32 {
    let mut i = 0;
    while i + key.len() + 2 < params.len() {
        if params[i] == b'"' && &params[i + 1..i + 1 + key.len()] == key.as_bytes() && params[i + 1 + key.len()] == b'"' {
            let mut j = i + key.len() + 2;
            while j < params.len() && (params[j] == b':' || params[j] == b' ') {
                j += 1;
            }
            let (mut value, mut seen, mut neg) = (0i32, false, false);
            if j < params.len() && params[j] == b'-' {
                neg = true;
                j += 1;
            }
            while j < params.len() && params[j].is_ascii_digit() {
                value = value * 10 + (params[j] - b'0') as i32;
                seen = true;
                j += 1;
            }
            if seen {
                return if neg { -value } else { value };
            }
        }
        i += 1;
    }
    default
}

fn param_bool(params: &[u8], key: &str) -> bool {
    // `"secondPair": true` — search the key, then look for `true` before
    // the next comma/brace.
    let mut i = 0;
    while i + key.len() + 2 < params.len() {
        if params[i] == b'"' && &params[i + 1..i + 1 + key.len()] == key.as_bytes() {
            let mut j = i + key.len() + 2;
            while j < params.len() && params[j] != b',' && params[j] != b'}' {
                if params[j..].starts_with(b"true") {
                    return true;
                }
                j += 1;
            }
            return false;
        }
        i += 1;
    }
    false
}

fn matches(px: &[f32], from: [i32; 3], tol: f32) -> bool {
    (0..3).all(|c| (px[c] * 255.0 - from[c] as f32).abs() <= tol + 0.49)
}

/// # Safety
/// Host guarantees `buf..buf+len` and `params..params+params_len` are
/// blocks it obtained from `pc_alloc`.
#[no_mangle]
pub unsafe extern "C" fn pc_filter(
    buf: *mut f32,
    len: u32,
    _width: u32,
    _height: u32,
    channels: u32,
    format: u32,
    params: *const u8,
    params_len: u32,
) -> i32 {
    let mode = (format >> 16) & 0xff;
    if mode != 3 || channels < 3 {
        return 0; // RGB only; other modes pass through unchanged.
    }
    let params = core::slice::from_raw_parts(params, params_len as usize);
    let from = [
        param_int(params, "fromR", 11),
        param_int(params, "fromG", 15),
        param_int(params, "fromB", 19),
    ];
    let to = [
        param_int(params, "toR", 255),
        param_int(params, "toG", 255),
        param_int(params, "toB", 255),
    ];
    let from2 = [
        param_int(params, "from2R", 255),
        param_int(params, "from2G", 255),
        param_int(params, "from2B", 255),
    ];
    let to2 = [
        param_int(params, "to2R", 11),
        param_int(params, "to2G", 15),
        param_int(params, "to2B", 19),
    ];
    let second = param_bool(params, "secondPair");
    let tol = param_int(params, "tolerance", 0).clamp(0, 32) as f32;
    let n = channels as usize;
    let alpha = format & HAS_ALPHA != 0;
    let px = core::slice::from_raw_parts_mut(buf, len as usize / 4);
    for p in px.chunks_exact_mut(n) {
        if alpha && p[n - 1] <= 0.0 {
            continue; // invisible pixels keep their stored colour
        }
        if matches(p, from, tol) {
            for c in 0..3 {
                p[c] = to[c] as f32 / 255.0;
            }
        } else if second && matches(p, from2, tol) {
            for c in 0..3 {
                p[c] = to2[c] as f32 / 255.0;
            }
        }
    }
    0
}
