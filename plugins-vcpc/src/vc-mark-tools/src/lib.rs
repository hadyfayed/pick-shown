//! VectorCraft object filter (plug-in ABI v1, API level 2): trace QA and
//! mark ladder. See ../../README.md. No imports, no file/network access:
//! the host hands us the selected paths as JSON and applies our output
//! as one undo step.
use serde_json::{json, Value};
use std::collections::BTreeMap;

const MANIFEST: &str = r#"{
  "id": "dev.esegments.mark-tools",
  "name": "E-Segments Mark Tools",
  "version": "1.0.0",
  "kind": "filter",
  "api": 2,
  "author": "E-Segments",
  "description": "Trace QA (anchors, open/tiny paths, exact colour census) and an in-document mark ladder at 16/32/64/128 pt. Default run is Trace QA.",
  "params": {
    "minArea": {"type": "number", "min": 0, "max": 10000, "default": 4, "label": "Tiny below (pt2)",
      "help": "Paths whose bounds cover less than this area count as tiny trace debris."}
  },
  "commands": [
    {"id": "trace_qa", "label": "Trace QA", "params": {
      "minArea": {"type": "number", "min": 0, "max": 10000, "default": 4, "label": "Tiny below (pt2)"}}},
    {"id": "mark_ladder", "label": "Mark Ladder", "params": {
      "sizes": {"type": "numberList", "min": 4, "max": 1024, "default": [16, 32, 64, 128],
        "minItems": 1, "maxItems": 8, "label": "Sizes (pt)",
        "help": "Each copy is scaled so its longer side is this size, placed in a row below the selection."},
      "gap": {"type": "number", "min": 0, "max": 500, "default": 16, "label": "Gap (pt)"}}}
  ]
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

fn leak_string(s: String) -> i64 {
    let bytes = s.into_bytes();
    let out = pack(&bytes);
    std::mem::forget(bytes);
    out
}

/// # Safety
/// Host guarantees `input..input+input_len` and `params..params+params_len`
/// are readable blocks it obtained from `vc_alloc`.
#[no_mangle]
pub unsafe extern "C" fn vc_run(input: *const u8, input_len: u32, params: *const u8, params_len: u32) -> i64 {
    let input = std::slice::from_raw_parts(input, input_len as usize);
    let params = std::slice::from_raw_parts(params, params_len as usize);
    let out = run(input, params).unwrap_or_else(|e| json!({"error": e}).to_string());
    leak_string(out)
}

fn run(input: &[u8], params: &[u8]) -> Result<String, String> {
    let doc: Value = serde_json::from_slice(input).map_err(|e| format!("bad input JSON: {e}"))?;
    let params: Value = serde_json::from_slice(params).unwrap_or_else(|_| json!({}));
    let objects = doc
        .get("objects")
        .and_then(Value::as_array)
        .cloned()
        .unwrap_or_default();
    if objects.is_empty() {
        return Ok(json!({"error": "Select the traced paths / mark first."}).to_string());
    }
    let command = params
        .pointer("/_context/command")
        .and_then(Value::as_str)
        .unwrap_or("trace_qa");
    match command {
        "mark_ladder" => ladder(&objects, &params),
        _ => trace_qa(&objects, &params),
    }
}

fn bounds_of(objects: &[Value]) -> Option<[f64; 4]> {
    let mut out: Option<[f64; 4]> = None;
    for o in objects {
        if let Some(b) = o.get("bounds").and_then(Value::as_array) {
            if b.len() == 4 {
                let v: Vec<f64> = b.iter().filter_map(Value::as_f64).collect();
                if v.len() == 4 {
                    out = Some(match out {
                        None => [v[0], v[1], v[2], v[3]],
                        Some(a) => [a[0].min(v[0]), a[1].min(v[1]), a[2].max(v[2]), a[3].max(v[3])],
                    });
                }
            }
        }
    }
    out
}

fn hex_of(color: &Value) -> Option<String> {
    if color.get("model").and_then(Value::as_str) != Some("rgb") {
        return None;
    }
    let c = |k: &str| (color.get(k).and_then(Value::as_f64).unwrap_or(0.0) * 255.0).round().clamp(0.0, 255.0) as u8;
    Some(format!("#{:02X}{:02X}{:02X}", c("r"), c("g"), c("b")))
}

fn census_paint(paint: &Value, colours: &mut BTreeMap<String, u64>) {
    if paint.get("type").and_then(Value::as_str) == Some("solid") {
        if let Some(hex) = paint.get("color").and_then(hex_of) {
            *colours.entry(hex).or_default() += 1;
        }
    }
}

fn trace_qa(objects: &[Value], params: &Value) -> Result<String, String> {
    let min_area = params.get("minArea").and_then(Value::as_f64).unwrap_or(4.0);
    let (mut anchors, mut subpaths, mut open, mut tiny) = (0u64, 0u64, 0u64, 0u64);
    let mut colours: BTreeMap<String, u64> = BTreeMap::new();
    for o in objects {
        if let Some(subs) = o.pointer("/path/subpaths").and_then(Value::as_array) {
            for s in subs {
                subpaths += 1;
                if s.get("closed").and_then(Value::as_bool) != Some(true) {
                    open += 1;
                }
                anchors += s.get("anchors").and_then(Value::as_array).map_or(0, |a| a.len() as u64);
            }
        }
        if let Some(b) = bounds_of(std::slice::from_ref(o)) {
            if (b[2] - b[0]).abs() * (b[3] - b[1]).abs() < min_area {
                tiny += 1;
            }
        }
        if let Some(fills) = o.get("fills").and_then(Value::as_array) {
            for f in fills {
                census_paint(f, &mut colours);
            }
        }
        if let Some(strokes) = o.get("strokes").and_then(Value::as_array) {
            for s in strokes {
                if let Some(p) = s.get("paint") {
                    census_paint(p, &mut colours);
                }
            }
        }
    }
    let mut ranked: Vec<(&String, &u64)> = colours.iter().collect();
    ranked.sort_by(|a, b| b.1.cmp(a.1).then(a.0.cmp(b.0)));
    let top: Vec<String> = ranked.iter().take(6).map(|(h, n)| format!("{h}x{n}")).collect();
    let notice = format!(
        "Trace QA: {} objects, {anchors} anchors, {subpaths} subpaths ({open} open), {tiny} tiny <{min_area}pt2, {} colours {}",
        objects.len(),
        colours.len(),
        top.join(" ")
    );
    let keep: Vec<Value> = objects
        .iter()
        .filter_map(|o| o.get("id").map(|id| json!({"id": id})))
        .collect();
    Ok(json!({
        "objects": keep,
        "notice": notice,
        "documentData": {
            "tool": "trace-qa", "objects": objects.len(), "anchors": anchors,
            "subpaths": subpaths, "openSubpaths": open, "tiny": tiny,
            "minArea": min_area,
            "colours": ranked.iter().map(|(h, n)| json!({"hex": h, "count": n})).collect::<Vec<_>>()
        }
    })
    .to_string())
}

fn transform_point(p: &mut Value, b: [f64; 4], scale: f64, ox: f64, oy: f64) {
    if let Some(a) = p.as_array_mut() {
        if a.len() >= 2 {
            let (x, y) = (a[0].as_f64().unwrap_or(0.0), a[1].as_f64().unwrap_or(0.0));
            a[0] = json!(ox + (x - b[0]) * scale);
            a[1] = json!(oy + (y - b[1]) * scale);
        }
    }
}

fn ladder(objects: &[Value], params: &Value) -> Result<String, String> {
    let b = bounds_of(objects).ok_or("Selection has no bounds to scale from.")?;
    let (w, h) = ((b[2] - b[0]).abs(), (b[3] - b[1]).abs());
    if w == 0.0 || h == 0.0 {
        return Ok(json!({"error": "Selection has zero width or height."}).to_string());
    }
    let sizes: Vec<f64> = params
        .get("sizes")
        .and_then(Value::as_array)
        .map(|a| a.iter().filter_map(Value::as_f64).filter(|s| *s > 0.0).collect())
        .filter(|v: &Vec<f64>| !v.is_empty())
        .unwrap_or_else(|| vec![16.0, 32.0, 64.0, 128.0]);
    let gap = params.get("gap").and_then(Value::as_f64).unwrap_or(16.0);
    let mut out: Vec<Value> = objects
        .iter()
        .filter_map(|o| o.get("id").map(|id| json!({"id": id})))
        .collect();
    let mut x = b[0];
    let y = b[3] + gap;
    for size in &sizes {
        let scale = size / w.max(h);
        for o in objects {
            let mut o_copy = o.clone();
            let copy = o_copy.as_object_mut().expect("object");
            copy.remove("id");
            copy.remove("bounds");
            copy.remove("effects");
            let name = copy.get("name").and_then(Value::as_str).unwrap_or("mark").to_string();
            copy.insert("name".into(), json!(format!("{name}-ladder-{}", *size as i64)));
            if let Some(subs) = copy.get_mut("path").and_then(|p| p.get_mut("subpaths")).and_then(Value::as_array_mut) {
                for s in subs {
                    if let Some(anchors) = s.get_mut("anchors").and_then(Value::as_array_mut) {
                        for a in anchors {
                            for key in ["p", "in", "out"] {
                                if let Some(p) = a.get_mut(key) {
                                    transform_point(p, b, scale, x, y);
                                }
                            }
                        }
                    }
                }
            }
            if let Some(strokes) = copy.get_mut("strokes").and_then(Value::as_array_mut) {
                for s in strokes {
                    if let Some(width) = s.get("width").and_then(Value::as_f64) {
                        s["width"] = json!(width * scale);
                    }
                }
            }
            out.push(o_copy);
        }
        x += w * scale + gap;
    }
    Ok(json!({
        "objects": out,
        "notice": format!("Mark ladder: {} sizes ({}) below the selection", sizes.len(),
            sizes.iter().map(|s| format!("{}", *s as i64)).collect::<Vec<_>>().join("/"))
    })
    .to_string())
}
