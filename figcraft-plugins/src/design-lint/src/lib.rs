//! Design lint: read-only Floor/Reflex/Finish audit of the selection, or of every
//! top-level frame on the current page when nothing is selected. Ports the spirit of
//! our design-lint.py brief checker to the canvas itself: WCAG contrast via the
//! host's own inspect.contrast, placeholder/vanity/generic copy, AI-default
//! gradients, small touch targets on mobile-width frames, default layer names,
//! tiny text, and tracked-out all-caps eyebrows. Audit only: it never edits.

extern crate alloc;

use alloc::format;
use alloc::string::String;
use alloc::vec::Vec;

use figcraft_plugin_sdk::{Input, Result, Value, call, close_ui, entry, json, notify, save_file, show_ui};

const MAX_NODES: usize = 10_000;
const GENERIC: &[&str] = &[
    "seamless experience", "cutting-edge", "revolutionize", "game-changer",
    "one beautiful app", "money that moves at your speed", "supercharge",
    "effortlessly", "in today's fast-paced", "unlock the power", "lorem ipsum",
];
const DEFAULT_NAMES: &[&str] = &[
    "frame", "rectangle", "ellipse", "text", "group", "line", "vector",
    "component", "instance", "polygon", "star", "image",
];

#[derive(Default)]
struct Findings {
    floor: Vec<String>,
    reflex: Vec<String>,
    finish: Vec<String>,
    nodes: usize,
    truncated: bool,
    texts: usize,
    contrast_checked: usize,
    contrast_unchecked: usize,
}

fn s<'a>(v: &'a Value, k: &str) -> &'a str {
    v[k].as_str().unwrap_or_default()
}
fn f(v: &Value, k: &str) -> f64 {
    v[k].as_f64().unwrap_or_default()
}

/// Hue in degrees for an {r,g,b} 0..1 colour object, if present.
fn hue(c: &Value) -> Option<f64> {
    let (r, g, b) = (c["r"].as_f64()?, c["g"].as_f64()?, c["b"].as_f64()?);
    let (max, min) = (r.max(g).max(b), r.min(g).min(b));
    if (max - min).abs() < 0.02 {
        return None; // near-grey: no hue story
    }
    let h = if max == r {
        60.0 * (((g - b) / (max - min)) % 6.0)
    } else if max == g {
        60.0 * ((b - r) / (max - min) + 2.0)
    } else {
        60.0 * ((r - g) / (max - min) + 4.0)
    };
    Some(if h < 0.0 { h + 360.0 } else { h })
}

fn vanity(text: &str) -> bool {
    let t = text.to_lowercase();
    // "2M+ customers", "$4B+ moved", "4.9/5", "trusted by millions"
    let num_suffix = |unit: char| {
        t.match_indices(unit).any(|(i, _)| {
            let before: String = t[..i].chars().rev().take_while(|c| c.is_ascii_digit() || *c == '.').collect();
            !before.is_empty() && t[i + 1..].starts_with('+')
        })
    };
    (num_suffix('m') || num_suffix('b'))
        && ["customer", "user", "download", "moved", "processed", "saved", "happy"].iter().any(|w| t.contains(w))
        || t.contains("/5") && t.chars().any(|c| c.is_ascii_digit())
        || t.contains("trusted by thousands")
        || t.contains("trusted by millions")
        || t.contains("trusted by leading")
}

fn audit_node(node: &Value, mobile: bool, depth: usize, out: &mut Findings) {
    if out.nodes >= MAX_NODES {
        out.truncated = true;
        return;
    }
    out.nodes += 1;
    let name = s(node, "name");
    let ty = s(node, "type");
    let (w, h) = (f(node, "width"), f(node, "height"));

    // Default layer names (Finish): "Rectangle 12", "Frame", ...
    let base = name.trim_end_matches(|c: char| c.is_ascii_digit() || c == ' ').to_lowercase();
    if depth > 0 && DEFAULT_NAMES.contains(&base.as_str()) {
        out.finish.push(format!("default layer name \"{name}\" — name it for its job"));
    }
    if name.to_lowercase().contains(" copy") {
        out.finish.push(format!("layer name \"{name}\" still carries a duplicate \"copy\" suffix"));
    }

    // Gradients (Reflex): purple-to-blue is the canonical AI default.
    if let Some(fills) = node["fills"].as_array() {
        for fill in fills {
            if s(fill, "type") == "gradient" {
                let hues: Vec<f64> = fill["stops"].as_array().map(|stops| {
                    stops.iter().filter_map(|st| hue(&st["color"])).collect()
                }).unwrap_or_default();
                let purple = hues.iter().any(|h| (240.0..=300.0).contains(h));
                let blue = hues.iter().any(|h| (190.0..=245.0).contains(h));
                if purple && blue {
                    out.reflex.push(format!("\"{name}\": purple-to-blue gradient — the canonical AI-fintech default"));
                } else {
                    out.reflex.push(format!("\"{name}\": gradient fill — record why it earns its place"));
                }
            }
        }
    }

    // Touch targets on mobile-width frames (Floor when clearly interactive-sized
    // but under 44pt in both dimensions is too noisy; flag named controls).
    let lname = name.to_lowercase();
    let interactive = ["button", "tab", "nav", "link", "chip", "toggle", "cta"]
        .iter().any(|k| lname.contains(k));
    if mobile && interactive && w >= 8.0 && h >= 8.0 && (w < 44.0 || h < 44.0) && ty != "TEXT" {
        out.floor.push(format!("\"{name}\": touch target {:.0}x{:.0}pt is under 44pt", w, h));
    }

    if ty == "TEXT" {
        out.texts += 1;
        let text = s(node, "characters");
        let lower = text.to_lowercase();
        if ["lorem", "placeholder", "todo", "tbd"].iter().any(|k| lower.contains(k)) {
            out.floor.push(format!("\"{name}\": placeholder copy \"{}\"", truncate(text, 48)));
        }
        if vanity(text) {
            out.floor.push(format!("\"{name}\": invented-stat copy \"{}\" — use checkable proof", truncate(text, 48)));
        }
        if let Some(g) = GENERIC.iter().find(|g| lower.contains(**g)) {
            out.reflex.push(format!("\"{name}\": generic AI copy (\"{g}\")"));
        }
        let size = f(node, "fontSize");
        if size > 0.0 && size < 11.0 {
            out.finish.push(format!("\"{name}\": {:.0}pt text is below comfortable reading size", size));
        }
        // Tracked-out all-caps eyebrow (Reflex).
        let ls = s(node, "letterSpacing");
        let tracked = ls.trim_end_matches('%').parse::<f64>().map(|v| v >= 8.0).unwrap_or(false);
        let caps = text.chars().any(|c| c.is_alphabetic())
            && text == text.to_uppercase() && text.chars().count() >= 4;
        if tracked && caps {
            out.reflex.push(format!("\"{name}\": tracked-out all-caps eyebrow \"{}\"", truncate(text, 32)));
        }
        // Contrast via the host (Floor below AA).
        if let Some(id) = node["id"].as_u64() {
            match call("inspect.contrast", &json!({"id": id})) {
                Ok(r) => {
                    out.contrast_checked += 1;
                    if r["passes"]["AA"].as_bool() == Some(false) {
                        out.floor.push(format!(
                            "\"{name}\": contrast {:.2}:1 ({} on {}) below WCAG AA {:.1}:1{}",
                            r["ratio"].as_f64().unwrap_or_default(),
                            s(&r, "color"), s(&r, "backdrop"),
                            r["needed"]["AA"].as_f64().unwrap_or(4.5),
                            r["nearest"]["AA"].as_str().map(|n| format!("; nearest passing {n}")).unwrap_or_default(),
                        ));
                    }
                }
                Err(_) => out.contrast_unchecked += 1,
            }
        }
    }

    if let Some(children) = node["children"].as_array() {
        for child in children {
            audit_node(child, mobile, depth + 1, out);
        }
    }
}

fn truncate(text: &str, max: usize) -> String {
    let flat: String = text.chars().map(|c| if c == '\n' { ' ' } else { c }).collect();
    if flat.chars().count() <= max { flat } else { format!("{}…", flat.chars().take(max).collect::<String>()) }
}

/// Root ids to audit: the selection, else top-level frames of the current page.
fn roots(input: &Input) -> Result<Vec<u64>> {
    if !input.selection.is_empty() {
        return Ok(input.selection.clone());
    }
    let pages = call("page.list", &json!({}))?;
    let page = pages.as_array()
        .and_then(|ps| ps.iter().find(|p| p["current"].as_bool() == Some(true)).or_else(|| ps.first()))
        .and_then(|p| p["id"].as_u64())
        .ok_or("no page to audit")?;
    let node = call("node.get", &json!({"id": page, "depth": 1}))?;
    let ids: Vec<u64> = node["children"].as_array()
        .map(|cs| cs.iter().filter_map(|c| c["id"].as_u64()).collect())
        .unwrap_or_default();
    if ids.is_empty() { Err("nothing to audit on this page".into()) } else { Ok(ids) }
}

fn audit(input: &Input) -> Result<(String, Findings)> {
    let mut out = Findings::default();
    let mut scope = Vec::new();
    for id in roots(input)? {
        let node = call("node.get", &json!({"id": id, "depth": 64}))?;
        scope.push(format!("{} ({:.0}x{:.0})", s(&node, "name"), f(&node, "width"), f(&node, "height")));
        let mobile = f(&node, "width") <= 430.0 && f(&node, "width") > 0.0;
        audit_node(&node, mobile, 0, &mut out);
    }
    let mut report = format!(
        "Design lint — {}\n{} layers, {} text, contrast checked {} ({} unchecked: gradient/image backdrop)\n",
        scope.join(", "), out.nodes, out.texts, out.contrast_checked, out.contrast_unchecked);
    if out.truncated {
        report.push_str(&format!("TRUNCATED at {MAX_NODES} layers — audit a narrower selection\n"));
    }
    for (label, items) in [("FLOOR (never ship)", &out.floor), ("REFLEX (override with a reason)", &out.reflex), ("FINISH (polish)", &out.finish)] {
        report.push_str(&format!("\n{} — {}\n", label, items.len()));
        if items.is_empty() {
            report.push_str("  clean\n");
        }
        for item in items {
            report.push_str(&format!("  - {item}\n"));
        }
    }
    Ok((report, out))
}

fn summary(out: &Findings) -> String {
    format!("Design lint: {} Floor, {} Reflex, {} Finish ({} layers)",
        out.floor.len(), out.reflex.len(), out.finish.len(), out.nodes)
}

/// Panel note labels reject control characters, so flatten any that layer
/// names or copy carried into a finding.
fn one_line(text: &str) -> String {
    text.chars().map(|c| if c.is_control() { ' ' } else { c }).collect()
}

fn panel(report: &str, out: &Findings) -> Result<Value> {
    // Panel notes are short; show counts + first findings, full text via report save.
    let mut lines = alloc::vec![summary(out)];
    if out.truncated {
        lines.push(format!("Truncated at {MAX_NODES} layers — audit a narrower selection."));
    }
    for item in out.floor.iter().chain(out.reflex.iter()).take(8) {
        lines.push(format!("- {}", truncate(item, 90)));
    }
    if out.floor.is_empty() && out.reflex.is_empty() {
        lines.push("No Floor or Reflex findings.".into());
    }
    let _ = report;
    // Note labels reject control characters (a multi-line label fails the
    // whole panel headless), so one note control per line.
    let mut controls: Vec<Value> = lines
        .iter()
        .map(|line| json!({"type": "note", "label": one_line(line)}))
        .collect();
    controls.push(json!({"type": "button", "name": "again", "label": "Re-audit"}));
    controls.push(json!({"type": "button", "name": "save", "label": "Save full report"}));
    controls.push(json!({"type": "button", "name": "close", "label": "Close"}));
    show_ui(&json!({"title": "Design lint", "controls": controls}))?;
    Ok(json!({"floor": out.floor.len(), "reflex": out.reflex.len(), "finish": out.finish.len()}))
}

fn run(input: Input) -> Result<Value> {
    if let Some(e) = &input.event {
        return match e.control.as_str() {
            "close" => { close_ui(); Ok(Value::Null) }
            "save" => {
                let (report, out) = audit(&input)?;
                save_file("design-lint-report.txt", "text/plain", report.as_bytes())?;
                notify(&summary(&out));
                Ok(json!({"saved": true}))
            }
            "again" => { let (report, out) = audit(&input)?; panel(&report, &out) }
            other => Err(format!("unknown panel control \"{other}\"")),
        };
    }
    let (report, out) = audit(&input)?;
    match input.command.as_str() {
        "panel" => panel(&report, &out),
        "report" => {
            save_file("design-lint-report.txt", "text/plain", report.as_bytes())?;
            notify(&summary(&out));
            Ok(json!({"floor": out.floor.len(), "reflex": out.reflex.len(),
                      "finish": out.finish.len(), "report": report}))
        }
        "audit" => {
            notify(&summary(&out));
            Ok(json!({"floor": out.floor, "reflex": out.reflex, "finish": out.finish,
                      "nodes": out.nodes, "truncated": out.truncated,
                      "contrastChecked": out.contrast_checked,
                      "contrastUnchecked": out.contrast_unchecked, "report": report}))
        }
        other => Err(format!("unknown command \"{other}\" (use audit, panel or report)")),
    }
}

entry!(run);

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn vanity_copy_is_flagged() {
        assert!(vanity("2M+ happy customers"));
        assert!(vanity("Trusted by millions"));
        assert!(vanity("4.9/5 from users"));
        assert!(!vanity("SAR 62,400.00"));
        assert!(!vanity("Send money"));
    }

    #[test]
    fn purple_blue_hues() {
        let purple = json!({"r": 0.43, "g": 0.16, "b": 0.85});
        let blue = json!({"r": 0.15, "g": 0.39, "b": 0.92});
        assert!((240.0..=300.0).contains(&hue(&purple).unwrap_or_default()));
        assert!((190.0..=245.0).contains(&hue(&blue).unwrap_or_default()));
    }
}
