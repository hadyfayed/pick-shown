//! VectorCraft exporter (plug-in ABI v1): a Markdown mark report.
//! The host hands us the native document JSON and writes the bytes we
//! return; the plug-in itself never touches a file. Extension is
//! `.markmd` so installing this never hijacks plain `.md` exports —
//! pick the format explicitly (File > Export > Export As, or
//! `document.export {"format": "plugin.dev.esegments.mark-report"}`).
use serde_json::{json, Value};
use std::collections::BTreeMap;

const MANIFEST: &str = r#"{
  "id": "dev.esegments.mark-report",
  "name": "E-Segments Mark Report",
  "version": "1.0.0",
  "kind": "exporter",
  "api": 2,
  "author": "E-Segments",
  "description": "Exports a Markdown census of the document: object kinds and exact RGB colours, for mark/trace QA records.",
  "extensions": ["markmd"],
  "params": {
    "title": {"type": "string", "default": "Mark report", "maxLength": 120, "label": "Title"}
  }
}"#;

#[no_mangle]
pub extern "C" fn vc_abi_version() -> i32 {
    1
}

#[no_mangle]
pub extern "C" fn vc_manifest() -> i64 {
    pack(MANIFEST.as_bytes())
}

#[no_mangle]
pub extern "C" fn vc_alloc(size: u32) -> u32 {
    let mut buf = vec![0u8; size as usize];
    let ptr = buf.as_mut_ptr() as u32;
    std::mem::forget(buf);
    ptr
}

fn pack(bytes: &[u8]) -> i64 {
    ((bytes.len() as i64) << 32) | (bytes.as_ptr() as u32 as i64)
}

/// # Safety
/// Host guarantees the input/params blocks are readable (from `vc_alloc`).
#[no_mangle]
pub unsafe extern "C" fn vc_run(input: *const u8, input_len: u32, params: *const u8, params_len: u32) -> i64 {
    let input = std::slice::from_raw_parts(input, input_len as usize);
    let params = std::slice::from_raw_parts(params, params_len as usize);
    let out = run(input, params).unwrap_or_else(|e| json!({"error": e}).to_string());
    let bytes = out.into_bytes();
    let packed = pack(&bytes);
    std::mem::forget(bytes);
    packed
}

fn walk(v: &Value, in_paint: bool, kinds: &mut BTreeMap<String, u64>, colours: &mut BTreeMap<String, u64>) {
    // Only paints on objects count: the document JSON also carries the
    // default swatch library, which would swamp a mark census.
    const KINDS: &[&str] = &["path", "compound", "type", "image", "layer", "group",
        "artboard", "symbolInstance", "guide"];
    match v {
        Value::Object(map) => {
            if let Some(t) = map.get("type").and_then(Value::as_str) {
                if KINDS.contains(&t) {
                    *kinds.entry(t.to_string()).or_default() += 1;
                }
            }
            if in_paint && map.get("model").and_then(Value::as_str) == Some("rgb")
                && map.contains_key("r") && map.contains_key("g") && map.contains_key("b") {
                let c = |k: &str| {
                    (map.get(k).and_then(Value::as_f64).unwrap_or(0.0) * 255.0)
                        .round().clamp(0.0, 255.0) as u8
                };
                *colours.entry(format!("#{:02X}{:02X}{:02X}", c("r"), c("g"), c("b")))
                    .or_default() += 1;
            }
            for (key, child) in map {
                if matches!(key.as_str(), "swatches" | "swatch_groups" | "graphic_styles") {
                    continue; // libraries, not art on the page
                }
                let paint = in_paint || matches!(key.as_str(),
                    "fills" | "strokes" | "fill" | "stroke" | "paint");
                walk(child, paint, kinds, colours);
            }
        }
        Value::Array(items) => {
            for child in items {
                walk(child, in_paint, kinds, colours);
            }
        }
        _ => {}
    }
}

fn base64(data: &[u8]) -> String {
    const T: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::new();
    for chunk in data.chunks(3) {
        let b = [chunk[0], *chunk.get(1).unwrap_or(&0), *chunk.get(2).unwrap_or(&0)];
        let n = ((b[0] as u32) << 16) | ((b[1] as u32) << 8) | b[2] as u32;
        out.push(T[(n >> 18) as usize & 63] as char);
        out.push(T[(n >> 12) as usize & 63] as char);
        out.push(if chunk.len() > 1 { T[(n >> 6) as usize & 63] as char } else { '=' });
        out.push(if chunk.len() > 2 { T[n as usize & 63] as char } else { '=' });
    }
    out
}

fn run(input: &[u8], params: &[u8]) -> Result<String, String> {
    let doc: Value = serde_json::from_slice(input).map_err(|e| format!("bad document JSON: {e}"))?;
    let params: Value = serde_json::from_slice(params).unwrap_or_else(|_| json!({}));
    let title = params.get("title").and_then(Value::as_str).unwrap_or("Mark report");
    let name = params
        .pointer("/_context/name")
        .and_then(Value::as_str)
        .unwrap_or("document");
    let (mut kinds, mut colours) = (BTreeMap::new(), BTreeMap::new());
    walk(&doc, false, &mut kinds, &mut colours);
    let mut md = format!("# {title}\n\nDocument: {name}\n\n## Object kinds\n\n");
    if kinds.is_empty() {
        md.push_str("- (none found)\n");
    }
    for (k, n) in &kinds {
        md.push_str(&format!("- {k}: {n}\n"));
    }
    md.push_str("\n## Exact RGB colours\n\n");
    let mut ranked: Vec<(&String, &u64)> = colours.iter().collect();
    ranked.sort_by(|a, b| b.1.cmp(a.1).then(a.0.cmp(b.0)));
    if ranked.is_empty() {
        md.push_str("- (no RGB colours found)\n");
    }
    for (hex, n) in ranked.iter().take(64) {
        md.push_str(&format!("- `{hex}` x{n}\n"));
    }
    md.push_str("\nGenerated by dev.esegments.mark-report (VectorCraft exporter plug-in). Colours are paint occurrences on objects (default swatch library excluded), not rendered pixels.\n");
    Ok(json!({"dataBase64": base64(md.as_bytes())}).to_string())
}
