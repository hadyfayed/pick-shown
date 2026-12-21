//! Token binder: bulk-bind hard-coded layer values to existing variables by
//! exact value match. Classification comes from the host's `variable.suggest`
//! (mode-aware, exact vs near), so this plugin never invents a match:
//! - exactly one exact variable  -> bindable (applied by the apply command)
//! - two or more exact variables -> ambiguous, reported, never guessed
//! - only near matches / a style -> reported, not bound
//! - no suggestion at all        -> unmatched (found by scanning the layers,
//!   because variable.suggest omits values nothing matches)
//! Covered properties are the ones variable.suggest covers: solid fill and
//! stroke colours (text colour is a fill), corner radii, auto-layout gap and
//! padding, font size, line height and letter spacing. Gradient stops are
//! counted and reported; suggest does not offer them, so default apply leaves
//! them alone.
//!
//! Opt-in create mode (`createMissing`, off by default; the applyCreate
//! command or the panel toggle) additionally creates variables for the
//! truly unmatched values — never for ambiguous, near-only or style-only
//! properties, where an existing token is probably intended — in a
//! "Created tokens" collection, with systematic names (color/ffffff,
//! radius/16, font-size/14, spacing/8, …), deduplicated by category+value,
//! then binds them, gradient stops included (variable.bind accepts
//! fills/<i>/stops/<j>/color even though suggest never offers stops).
//! One plugin run is one undo step, so apply (creation included) is a
//! single undo.

extern crate alloc;

use alloc::collections::{BTreeMap, BTreeSet};
use alloc::format;
use alloc::string::{String, ToString};
use alloc::vec::Vec;

use figcraft_plugin_sdk::{
    Input, Result, Value, call, close_ui, entry, json, notify, save_file, set_setting, setting,
    show_ui,
};

/// Collection created variables land in (reused when it already exists), so
/// they are easy to review, rename, move or delete as a group instead of
/// polluting the file's curated token collection.
const CREATE_COLLECTION: &str = "Created tokens";
/// Guardrail against a pathological file minting thousands of variables in
/// one run; groups past the cap are reported as still unmatched.
const MAX_CREATE: usize = 500;

fn s<'a>(v: &'a Value, k: &str) -> &'a str {
    v[k].as_str().unwrap_or_default()
}

/// Panel note labels reject control characters, so flatten any that layer
/// names carried into a line.
fn one_line(text: &str) -> String {
    text.chars().map(|c| if c.is_control() { ' ' } else { c }).collect()
}

fn fmt_value(v: &Value) -> String {
    match v {
        Value::String(t) => t.clone(),
        Value::Number(n) => match n.as_f64() {
            Some(x) if x == x.trunc() && x.abs() < 1e15 => format!("{}", x as i64),
            Some(x) => format!("{x}"),
            None => n.to_string(),
        },
        _ => v.to_string(),
    }
}

/// "fills/0/color" -> "fill", "strokes/1/color" -> "stroke", else as-is.
fn property_kind(property: &str) -> String {
    if property.starts_with("fills/") {
        "fill".into()
    } else if property.starts_with("strokes/") {
        "stroke".into()
    } else {
        property.into()
    }
}

#[derive(Default)]
struct Binding {
    node: u64,
    name: String,
    property: String,
    value: String,
    variable: String,
    variable_id: String,
}

#[derive(Default)]
struct Flagged {
    node: u64,
    name: String,
    property: String,
    value: String,
    detail: String,
}

/// An existing local variable, reduced to what create mode needs: identity,
/// type, its value when every mode agrees (otherwise reuse could change a
/// layer's rendered value in some mode), for exact-value reuse checks.
#[derive(Default, Clone)]
struct ExistingVar {
    id: String,
    name: String,
    ty: String,
    color: Option<[u8; 4]>,
    number: Option<f64>,
    modes_equal: bool,
}

#[derive(Default)]
struct Analysis {
    scope: String,
    variables: usize,
    layers: usize,
    scanned: usize,
    already_bound: usize,
    gradient_stops: usize,
    percent_skipped: usize,
    transparent_skipped: usize,
    gradient_opacity_skipped: usize,
    bindable: Vec<Binding>,
    ambiguous: Vec<Flagged>,
    near: Vec<Flagged>,
    style_only: Vec<Flagged>,
    unmatched: Vec<(String, String, usize)>, // (kind, value, count)
    unmatched_total: usize,
    unmatched_entries: Vec<Flagged>,
    gradient_entries: Vec<Flagged>,
    existing_vars: Vec<ExistingVar>,
    collections: Vec<(String, String)>, // (id, name)
}

/// Split variable.suggest output into bindable / ambiguous / near / style-only.
/// Returns also the set of (node, property) keys suggest said anything about.
fn classify(
    suggestions: &[Value],
) -> (Vec<Binding>, Vec<Flagged>, Vec<Flagged>, Vec<Flagged>, BTreeSet<(u64, String)>) {
    let (mut bindable, mut ambiguous, mut near, mut style_only) =
        (Vec::new(), Vec::new(), Vec::new(), Vec::new());
    let mut keys = BTreeSet::new();
    for sug in suggestions {
        let node = sug["node"].as_u64().unwrap_or_default();
        let property = s(sug, "property").to_string();
        if !keys.insert((node, property.clone())) {
            continue; // duplicate suggestion for one property: first wins
        }
        let matches: Vec<&Value> = sug["matches"].as_array().map(|a| a.iter().collect()).unwrap_or_default();
        let exact_vars: Vec<&Value> = matches
            .iter()
            .copied()
            .filter(|m| s(m, "type") == "variable" && m["exact"].as_bool() == Some(true))
            .collect();
        let exact_styles: Vec<&Value> = matches
            .iter()
            .copied()
            .filter(|m| s(m, "type") == "style" && m["exact"].as_bool() == Some(true))
            .collect();
        let base = Flagged {
            node,
            name: s(sug, "name").to_string(),
            property: property.clone(),
            value: fmt_value(&sug["value"]),
            detail: String::new(),
        };
        match exact_vars.len() {
            1 => bindable.push(Binding {
                node,
                name: base.name,
                property,
                value: base.value,
                variable: s(exact_vars[0], "name").to_string(),
                variable_id: s(exact_vars[0], "id").to_string(),
            }),
            0 if !exact_styles.is_empty() => style_only.push(Flagged {
                detail: exact_styles.iter().map(|m| s(m, "name")).collect::<Vec<_>>().join(", "),
                ..base
            }),
            0 => near.push(Flagged {
                detail: matches
                    .iter()
                    .map(|m| format!("{} ({})", s(m, "name"), fmt_value(&m["value"])))
                    .collect::<Vec<_>>()
                    .join(", "),
                ..base
            }),
            _ => ambiguous.push(Flagged {
                detail: exact_vars.iter().map(|m| s(m, "name")).collect::<Vec<_>>().join(", "),
                ..base
            }),
        }
    }
    (bindable, ambiguous, near, style_only, keys)
}

struct Scan {
    props: BTreeMap<(u64, String), String>,
    names: BTreeMap<u64, String>,
    layers: BTreeSet<u64>,
    already_bound: usize,
    gradient_entries: Vec<Flagged>,
    percent_skipped: usize,
    transparent_skipped: usize,
    gradient_opacity_skipped: usize,
    /// (node, property) -> alpha-accurate "#RRGGBBAA" for 0<opacity<1 paints.
    translucent: BTreeMap<(u64, String), String>,
}

/// Properties this plugin scans/binds; boundVariables keys outside this set
/// (width, opacity, …) are not "already bound" for our report.
fn is_scanned_property(property: &str) -> bool {
    matches!(
        property,
        "cornerRadius" | "gap" | "crossGap" | "paddingTop" | "paddingRight" | "paddingBottom"
            | "paddingLeft" | "fontSize" | "lineHeight" | "letterSpacing"
    ) || ((property.starts_with("fills/") || property.starts_with("strokes/"))
        && property.ends_with("/color"))
}

/// "#RRGGBB" (or "#RRGGBBAA" when translucent) from an {r,g,b,a} 0..1 object.
fn hex_of(c: &Value) -> Option<String> {
    let byte = |k: &str| c[k].as_f64().map(|v| (v.clamp(0.0, 1.0) * 255.0).round() as u8);
    let (r, g, b) = (byte("r")?, byte("g")?, byte("b")?);
    let a = byte("a").unwrap_or(255);
    Some(if a == 255 {
        format!("#{r:02X}{g:02X}{b:02X}")
    } else {
        format!("#{r:02X}{g:02X}{b:02X}{a:02X}")
    })
}

fn scan_node(node: &Value, scan: &mut Scan) {
    let id = node["id"].as_u64().unwrap_or_default();
    let ty = s(node, "type");
    if ty != "PAGE" && id != 0 {
        scan.layers.insert(id);
    }
    scan.names.entry(id).or_insert_with(|| s(node, "name").to_string());
    let bound: BTreeSet<&str> = node["boundVariables"]
        .as_object()
        .map(|o| o.keys().map(String::as_str).collect())
        .unwrap_or_default();
    scan.already_bound += bound.iter().filter(|p| is_scanned_property(p)).count();
    let put = |scan: &mut Scan, property: String, value: String| {
        if !bound.contains(property.as_str()) {
            scan.props.entry((id, property)).or_insert(value);
        }
    };
    for kind in ["fills", "strokes"] {
        for (i, paint) in node[kind].as_array().into_iter().flatten().enumerate() {
            match s(paint, "type") {
                "solid" if !s(paint, "color").is_empty() => {
                    // Binding a colour variable folds paint opacity into the
                    // variable's alpha (host behaviour, verified): an opaque
                    // token bound to a translucent paint makes it opaque.
                    // Opacity-0 paints are invisible placeholders (container
                    // frames) — never scan/bind them. Translucent paints
                    // carry their alpha in the value, so create mode mints
                    // an alpha-accurate token and exact-match binding of an
                    // opaque token is intercepted in analyze().
                    let opacity = paint["opacity"].as_f64().unwrap_or(1.0);
                    let property = format!("{kind}/{i}/color");
                    if opacity <= 0.0 {
                        if !bound.contains(property.as_str()) {
                            scan.transparent_skipped += 1;
                        }
                    } else if opacity < 1.0 {
                        if !bound.contains(property.as_str()) {
                            let color = s(paint, "color");
                            let (rgb, base_alpha) = match parse_hex(color) {
                                Some([r, g, b, a]) => (format!("#{r:02X}{g:02X}{b:02X}"), a as f64 / 255.0),
                                None => (color.to_string(), 1.0),
                            };
                            let alpha = (base_alpha * opacity * 255.0).round() as u8;
                            let value = format!("{rgb}{alpha:02X}");
                            scan.translucent.insert((id, property.clone()), value.clone());
                            put(scan, property, value);
                        }
                    } else {
                        put(scan, property, s(paint, "color").to_string())
                    }
                }
                "gradient" => {
                    // Suggest never offers stops, but variable.bind accepts
                    // them; record unbound stops for create mode. A gradient
                    // paint with opacity != 1 is skipped: how binding a stop
                    // interacts with whole-paint opacity is unverified, and
                    // guessing could double-apply or drop the alpha.
                    if paint["opacity"].as_f64().unwrap_or(1.0) != 1.0 {
                        scan.gradient_opacity_skipped +=
                            paint["stops"].as_array().map_or(0, Vec::len);
                        continue;
                    }
                    for (j, stop) in paint["stops"].as_array().into_iter().flatten().enumerate() {
                        let property = format!("{kind}/{i}/stops/{j}/color");
                        if !bound.contains(property.as_str()) {
                            if let Some(hex) = hex_of(&stop["color"]) {
                                scan.gradient_entries.push(Flagged {
                                    node: id,
                                    name: s(node, "name").to_string(),
                                    property,
                                    value: hex,
                                    detail: String::new(),
                                });
                            }
                        }
                    }
                }
                _ => {}
            }
        }
    }
    if let Some(r) = node["cornerRadius"].as_f64().filter(|r| *r > 0.0) {
        put(scan, "cornerRadius".into(), fmt_value(&json!(r)));
    }
    if let Some(layout) = node["layout"].as_object() {
        if let Some(gap) = layout.get("gap").and_then(Value::as_f64).filter(|g| *g > 0.0) {
            put(scan, "gap".into(), fmt_value(&json!(gap)));
        }
        if layout.get("mode").and_then(Value::as_str) == Some("grid") {
            if let Some(g) = layout.get("crossGap").and_then(Value::as_f64).filter(|g| *g > 0.0) {
                put(scan, "crossGap".into(), fmt_value(&json!(g)));
            }
        }
        if let Some(padding) = layout.get("padding").and_then(Value::as_array) {
            for (i, side) in ["paddingTop", "paddingRight", "paddingBottom", "paddingLeft"]
                .iter()
                .enumerate()
            {
                if let Some(p) = padding.get(i).and_then(Value::as_f64).filter(|p| *p > 0.0) {
                    put(scan, side.to_string(), fmt_value(&json!(p)));
                }
            }
        }
    }
    if ty == "TEXT" {
        if let Some(size) = node["fontSize"].as_f64().filter(|v| *v > 0.0) {
            put(scan, "fontSize".into(), fmt_value(&json!(size)));
        }
        // lineHeight / letterSpacing arrive as strings ("20", "-0.5", "Auto",
        // "0%"); suggest only covers pixel values, so skip Auto and percents.
        for key in ["lineHeight", "letterSpacing"] {
            let raw = s(node, key);
            if let Ok(v) = raw.parse::<f64>() {
                if v != 0.0 {
                    put(scan, key.into(), fmt_value(&json!(v)));
                }
            } else if let Some(pct) = raw.strip_suffix('%').and_then(|p| p.parse::<f64>().ok()) {
                // Percent values are relative to font size; a number
                // variable would change their meaning, so never bind/create.
                if pct != 0.0 {
                    scan.percent_skipped += 1;
                }
            }
        }
    }
    for child in node["children"].as_array().into_iter().flatten() {
        scan_node(child, scan);
    }
}

fn resolve_scope(input: &Input, requested: &str) -> Result<String> {
    match requested {
        "auto" | "" => Ok(if input.selection.is_empty() { "page" } else { "selection" }.into()),
        "selection" | "page" | "file" => Ok(requested.into()),
        other => Err(format!("unknown scope \"{other}\" (use auto, selection, page or file)")),
    }
}

fn analyze(input: &Input, requested: &str) -> Result<Analysis> {
    let scope = resolve_scope(input, requested)?;
    if scope == "selection" && input.selection.is_empty() {
        return Err("scope is selection but nothing is selected".into());
    }
    let suggest_params = match scope.as_str() {
        "selection" => json!({"ids": input.selection}),
        other => json!({"scope": other}),
    };
    let suggested = call("variable.suggest", &suggest_params)?;
    let suggestions: Vec<Value> =
        suggested["suggestions"].as_array().cloned().unwrap_or_default();
    let (mut bindable, mut ambiguous, mut near, mut style_only, suggested_keys) =
        classify(&suggestions);

    // Scan the same layers to find hard-coded values suggest stayed silent on.
    let roots: Vec<u64> = match scope.as_str() {
        "selection" => input.selection.clone(),
        _ => {
            let pages = call("page.list", &json!({}))?;
            let pages = pages.as_array().cloned().unwrap_or_default();
            if scope == "file" {
                pages.iter().filter_map(|p| p["id"].as_u64()).collect()
            } else {
                pages
                    .iter()
                    .find(|p| p["current"].as_bool() == Some(true))
                    .or_else(|| pages.first())
                    .and_then(|p| p["id"].as_u64())
                    .map(|id| alloc::vec![id])
                    .ok_or("no page to scan")?
            }
        }
    };
    let mut scan = Scan {
        props: BTreeMap::new(),
        names: BTreeMap::new(),
        layers: BTreeSet::new(),
        already_bound: 0,
        gradient_entries: Vec::new(),
        percent_skipped: 0,
        transparent_skipped: 0,
        gradient_opacity_skipped: 0,
        translucent: BTreeMap::new(),
    };
    for root in roots {
        let node = call("node.get", &json!({"id": root, "depth": 64}))?;
        scan_node(&node, &mut scan);
    }
    // Reconcile: a suggestion for a property the scan skipped (e.g. a zero
    // radius matched by a zero variable) still counts as scanned.
    for sug in &suggestions {
        let key = (sug["node"].as_u64().unwrap_or_default(), s(sug, "property").to_string());
        scan.props.entry(key).or_insert_with(|| fmt_value(&sug["value"]));
    }
    // Translucent paints: suggest matches the RGB ignoring paint opacity, so
    // its bindable/ambiguous/near verdicts would bind an opaque token and
    // change the rendering. Move them to unmatched with alpha-accurate
    // values; create mode then mints color/rrggbbaa tokens for them.
    if !scan.translucent.is_empty() {
        let is_translucent = |node: u64, property: &str| {
            scan.translucent.contains_key(&(node, property.to_string()))
        };
        bindable.retain(|b| !is_translucent(b.node, &b.property));
        ambiguous.retain(|f| !is_translucent(f.node, &f.property));
        near.retain(|f| !is_translucent(f.node, &f.property));
        style_only.retain(|f| !is_translucent(f.node, &f.property));
    }
    let mut groups: BTreeMap<(String, String), usize> = BTreeMap::new();
    let mut unmatched_entries = Vec::new();
    for (key, value) in &scan.props {
        if !suggested_keys.contains(key) || scan.translucent.contains_key(key) {
            *groups.entry((property_kind(&key.1), value.clone())).or_default() += 1;
            unmatched_entries.push(Flagged {
                node: key.0,
                name: scan.names.get(&key.0).cloned().unwrap_or_default(),
                property: key.1.clone(),
                value: value.clone(),
                detail: String::new(),
            });
        }
    }
    let unmatched_total = unmatched_entries.len();
    let mut unmatched: Vec<(String, String, usize)> =
        groups.into_iter().map(|((k, v), n)| (k, v, n)).collect();
    unmatched.sort_by(|a, b| b.2.cmp(&a.2).then(a.0.cmp(&b.0)).then(a.1.cmp(&b.1)));

    let listed = call("variable.list", &json!({}))?;
    let (existing_vars, collections) = parse_variables(&listed);
    Ok(Analysis {
        scope,
        variables: existing_vars.len(),
        layers: scan.layers.len(),
        scanned: scan.props.len(),
        already_bound: scan.already_bound,
        gradient_stops: scan.gradient_entries.len(),
        percent_skipped: scan.percent_skipped,
        transparent_skipped: scan.transparent_skipped,
        gradient_opacity_skipped: scan.gradient_opacity_skipped,
        bindable,
        ambiguous,
        near,
        style_only,
        unmatched,
        unmatched_total,
        unmatched_entries,
        gradient_entries: scan.gradient_entries,
        existing_vars,
        collections,
    })
}

fn parse_variables(listed: &Value) -> (Vec<ExistingVar>, Vec<(String, String)>) {
    let collections = listed["collections"]
        .as_array()
        .map(|cs| {
            cs.iter()
                .map(|c| (s(c, "id").to_string(), s(c, "name").to_string()))
                .collect()
        })
        .unwrap_or_default();
    let vars = listed["variables"]
        .as_array()
        .map(|vs| {
            vs.iter()
                .map(|v| {
                    let values: Vec<&Value> = v["values"]
                        .as_object()
                        .map(|o| o.values().collect())
                        .unwrap_or_default();
                    let modes_equal = values.windows(2).all(|w| w[0] == w[1]);
                    let first = values.first().copied();
                    let (mut color, mut number) = (None, None);
                    if let Some(f) = first {
                        match s(f, "type") {
                            "color" => {
                                if let Some(hex) = hex_of(&f["value"]) {
                                    color = parse_hex(&hex);
                                }
                            }
                            "number" => number = f["value"].as_f64(),
                            _ => {}
                        }
                    }
                    ExistingVar {
                        id: s(v, "id").to_string(),
                        name: s(v, "name").to_string(),
                        ty: s(v, "resolvedType").to_string(),
                        color,
                        number,
                        modes_equal,
                    }
                })
                .collect()
        })
        .unwrap_or_default();
    (vars, collections)
}

/// "#RRGGBB" / "#RRGGBBAA" -> bytes.
fn parse_hex(hex: &str) -> Option<[u8; 4]> {
    let h = hex.strip_prefix('#')?;
    if h.len() != 6 && h.len() != 8 {
        return None;
    }
    let byte = |i: usize| u8::from_str_radix(&h[i..i + 2], 16).ok();
    Some([byte(0)?, byte(2)?, byte(4)?, if h.len() == 8 { byte(6)? } else { 255 }])
}

/// (name prefix, variable type) for a property: color/…, radius/…,
/// font-size/…, line-height/…, letter-spacing/…, spacing/… (gap+padding
/// share one spacing scale). Same value in different categories stays
/// separate variables (radius/16 is not font-size/16).
fn category(property: &str) -> (&'static str, &'static str) {
    if property.starts_with("fills/") || property.starts_with("strokes/") {
        ("color", "color")
    } else {
        match property {
            "cornerRadius" => ("radius", "number"),
            "fontSize" => ("font-size", "number"),
            "lineHeight" => ("line-height", "number"),
            "letterSpacing" => ("letter-spacing", "number"),
            _ => ("spacing", "number"), // gap, crossGap, padding*
        }
    }
}

struct PlannedVar {
    name: String,
    ty: String,
    value: String,
    create_value: Value,
    reuse_id: Option<String>,
    entries: Vec<Flagged>,
}

impl PlannedVar {
    fn kinds(&self) -> String {
        let mut by: BTreeMap<String, usize> = BTreeMap::new();
        for e in &self.entries {
            let kind = if e.property.contains("/stops/") {
                "gradient stop".to_string()
            } else {
                property_kind(&e.property)
            };
            *by.entry(kind).or_default() += 1;
        }
        by.iter().map(|(k, n)| format!("{k} x{n}")).collect::<Vec<_>>().join(", ")
    }
}

#[derive(Default)]
struct CreatePlan {
    vars: Vec<PlannedVar>,
    /// (value label, count, reason) groups deliberately not created/bound.
    skipped: Vec<(String, usize, String)>,
    skipped_total: usize,
}

impl CreatePlan {
    fn to_create(&self) -> usize {
        self.vars.iter().filter(|v| v.reuse_id.is_none()).count()
    }
    fn to_reuse(&self) -> usize {
        self.vars.len() - self.to_create()
    }
    fn bindings(&self) -> usize {
        self.vars.iter().map(|v| v.entries.len()).sum()
    }
}

/// Plan create mode from the unmatched + gradient-stop entries only.
/// Ambiguous/near/style-only properties are never in here by construction.
fn plan_create(a: &Analysis) -> CreatePlan {
    let mut groups: BTreeMap<(String, String), Vec<Flagged>> = BTreeMap::new();
    for e in a.unmatched_entries.iter().chain(a.gradient_entries.iter()) {
        let (prefix, _) = category(&e.property);
        let value = if prefix == "color" { e.value.to_uppercase() } else { e.value.clone() };
        groups.entry((prefix.to_string(), value)).or_default().push(Flagged {
            node: e.node,
            name: e.name.clone(),
            property: e.property.clone(),
            value: e.value.clone(),
            detail: String::new(),
        });
    }
    // Largest groups first so the cap, if hit, keeps the most-used values.
    let mut ordered: Vec<((String, String), Vec<Flagged>)> = groups.into_iter().collect();
    ordered.sort_by(|x, y| y.1.len().cmp(&x.1.len()).then(x.0.cmp(&y.0)));

    let mut plan = CreatePlan::default();
    let mut taken: BTreeSet<String> = a.existing_vars.iter().map(|v| v.name.clone()).collect();
    for ((prefix, value), entries) in ordered {
        let ty = if prefix == "color" { "color" } else { "number" };
        let has_stop = entries.iter().any(|e| e.property.contains("/stops/"));
        let exact: Vec<&ExistingVar> = a
            .existing_vars
            .iter()
            .filter(|v| {
                v.ty == ty
                    && v.modes_equal
                    && if ty == "color" {
                        v.color.is_some() && v.color == parse_hex(&value)
                    } else {
                        v.number.is_some()
                            && v.number == value.parse::<f64>().ok()
                    }
            })
            .collect();
        let skip = |plan: &mut CreatePlan, reason: String| {
            plan.skipped_total += entries.len();
            plan.skipped.push((format!("{prefix} {value}"), entries.len(), reason));
        };
        if exact.len() > 1 {
            skip(&mut plan, format!(
                "ambiguous: {} existing variables hold this value ({})",
                exact.len(),
                exact.iter().map(|v| v.name.as_str()).collect::<Vec<_>>().join(", ")
            ));
            continue;
        }
        if let Some(existing) = exact.first() {
            if has_stop {
                // Suggest is blind to stops, so an exact variable is the
                // intended token: reuse it instead of minting a duplicate.
                plan.vars.push(PlannedVar {
                    name: existing.name.clone(),
                    ty: ty.into(),
                    value,
                    create_value: Value::Null,
                    reuse_id: Some(existing.id.clone()),
                    entries,
                });
            } else {
                // Suggest would have offered an exact variable; that it
                // didn't means modes/library state differ. Don't duplicate.
                skip(&mut plan, format!(
                    "exact variable {} exists but suggest did not offer it (mode mismatch?)",
                    existing.name
                ));
            }
            continue;
        }
        if plan.to_create() >= MAX_CREATE {
            skip(&mut plan, format!("create cap of {MAX_CREATE} variables per run reached"));
            continue;
        }
        let leaf = if ty == "color" {
            value.trim_start_matches('#').to_lowercase()
        } else {
            value.clone()
        };
        let mut name = format!("{prefix}/{leaf}");
        // Host allows duplicate names; we don't mint confusing ones.
        let mut n = 2;
        while taken.contains(&name) {
            name = format!("{prefix}/{leaf}-{n}");
            n += 1;
        }
        taken.insert(name.clone());
        let create_value = if ty == "color" {
            match parse_hex(&value) {
                Some([r, g, b, alpha]) if alpha != 255 => json!({
                    "r": r as f64 / 255.0, "g": g as f64 / 255.0,
                    "b": b as f64 / 255.0, "a": alpha as f64 / 255.0}),
                _ => json!(value),
            }
        } else {
            json!(value.parse::<f64>().unwrap_or_default())
        };
        plan.vars.push(PlannedVar {
            name,
            ty: ty.into(),
            value,
            create_value,
            reuse_id: None,
            entries,
        });
    }
    plan.vars.sort_by(|x, y| x.name.cmp(&y.name));
    plan
}

/// Bind many properties, grouping ids per (variable, field) into one host
/// call; a failed group retries per node so failures stay attributable.
/// Returns per-binding success, aligned with `bindings`.
fn bind_grouped(bindings: &[Binding]) -> (Vec<bool>, Vec<String>) {
    let mut ok = alloc::vec![false; bindings.len()];
    let mut failures = Vec::new();
    let mut groups: BTreeMap<(&str, &str), Vec<usize>> = BTreeMap::new();
    for (i, b) in bindings.iter().enumerate() {
        groups.entry((&b.variable_id, &b.property)).or_default().push(i);
    }
    for ((variable_id, field), idxs) in groups {
        let ids: Vec<u64> = idxs.iter().map(|&i| bindings[i].node).collect();
        if call("variable.bind", &json!({"ids": ids, "field": field, "variable": variable_id}))
            .is_ok()
        {
            for &i in &idxs {
                ok[i] = true;
            }
            continue;
        }
        for &i in &idxs {
            let b = &bindings[i];
            match call(
                "variable.bind",
                &json!({"ids": [b.node], "field": b.property, "variable": b.variable_id}),
            ) {
                Ok(_) => ok[i] = true,
                Err(e) => failures.push(format!(
                    "\"{}\" {} = {} -> {}: {e}",
                    b.name, b.property, b.value, b.variable
                )),
            }
        }
    }
    (ok, failures)
}

struct CreatedInfo {
    name: String,
    id: String,
    value: String,
    reused: bool,
    bindings: usize,
}

#[derive(Default)]
struct ApplyOutcome {
    exact_applied: usize,
    additional_applied: usize,
    failures: Vec<String>,
    create_missing: bool,
    created: Vec<CreatedInfo>,
    collection: Option<String>,
    skipped: Vec<(String, usize, String)>,
    still_unmatched: usize,
}

impl ApplyOutcome {
    fn total(&self) -> usize {
        self.exact_applied + self.additional_applied
    }
    fn created_count(&self) -> usize {
        self.created.iter().filter(|c| !c.reused).count()
    }
    fn reused_count(&self) -> usize {
        self.created.len() - self.created_count()
    }
}

fn apply_all(a: &Analysis, create_missing: bool) -> ApplyOutcome {
    let (ok, mut failures) = bind_grouped(&a.bindable);
    let mut out = ApplyOutcome {
        exact_applied: ok.iter().filter(|&&x| x).count(),
        create_missing,
        still_unmatched: a.ambiguous.len() + a.near.len() + a.style_only.len()
            + a.unmatched_total + a.gradient_stops,
        ..Default::default()
    };
    if !create_missing {
        out.failures = failures;
        return out;
    }
    let plan = plan_create(a);
    out.skipped = plan.skipped.clone();
    // Ensure the collection only when something will actually be created.
    let mut collection_id: Option<String> = None;
    if plan.to_create() > 0 {
        match a.collections.iter().find(|(_, name)| name == CREATE_COLLECTION) {
            Some((id, _)) => collection_id = Some(id.clone()),
            None => match call("variable.createCollection", &json!({"name": CREATE_COLLECTION})) {
                Ok(r) => collection_id = r["id"].as_str().map(ToString::to_string),
                Err(e) => failures.push(format!("create collection \"{CREATE_COLLECTION}\": {e}")),
            },
        }
        if collection_id.is_some() {
            out.collection = Some(CREATE_COLLECTION.into());
        }
    }
    let mut bindings: Vec<Binding> = Vec::new();
    let mut binding_var: Vec<usize> = Vec::new(); // index into out.created
    for planned in &plan.vars {
        let id = match &planned.reuse_id {
            Some(id) => Some(id.clone()),
            None => match &collection_id {
                Some(collection) => match call(
                    "variable.create",
                    &json!({"collection": collection, "name": planned.name,
                            "type": planned.ty, "value": planned.create_value,
                            "description": format!(
                                "Created by Token binder for unmatched {} value {}",
                                planned.name.split('/').next().unwrap_or_default(),
                                planned.value)}),
                ) {
                    Ok(r) => r["id"].as_str().map(ToString::to_string),
                    Err(e) => {
                        failures.push(format!("create variable {}: {e}", planned.name));
                        None
                    }
                },
                None => None,
            },
        };
        let Some(id) = id else { continue };
        let var_idx = out.created.len();
        out.created.push(CreatedInfo {
            name: planned.name.clone(),
            id: id.clone(),
            value: planned.value.clone(),
            reused: planned.reuse_id.is_some(),
            bindings: 0,
        });
        for e in &planned.entries {
            binding_var.push(var_idx);
            bindings.push(Binding {
                node: e.node,
                name: e.name.clone(),
                property: e.property.clone(),
                value: e.value.clone(),
                variable: planned.name.clone(),
                variable_id: id.clone(),
            });
        }
    }
    let (ok, bind_failures) = bind_grouped(&bindings);
    failures.extend(bind_failures);
    for (i, &success) in ok.iter().enumerate() {
        if success {
            out.additional_applied += 1;
            out.created[binding_var[i]].bindings += 1;
        }
    }
    out.still_unmatched = a.ambiguous.len()
        + a.near.len()
        + a.style_only.len()
        + plan.skipped_total
        + (plan.bindings() - out.additional_applied);
    out.failures = failures;
    out
}

fn summary(a: &Analysis, applied: Option<&ApplyOutcome>) -> String {
    match applied {
        Some(out) if out.create_missing => format!(
            "Token binder: bound {} ({} exact + {} to {} created variables; {} left)",
            out.total(),
            out.exact_applied,
            out.additional_applied,
            out.created_count(),
            out.still_unmatched
        ),
        Some(out) => format!(
            "Token binder: bound {} exact matches ({} ambiguous, {} unmatched left)",
            out.exact_applied,
            a.ambiguous.len(),
            a.unmatched_total
        ),
        None => format!(
            "Token binder ({}): {} bindable, {} ambiguous, {} near, {} unmatched",
            a.scope,
            a.bindable.len(),
            a.ambiguous.len(),
            a.near.len(),
            a.unmatched_total
        ),
    }
}

fn report(
    a: &Analysis,
    applied: Option<&ApplyOutcome>,
    preview: Option<&CreatePlan>,
) -> String {
    let mut out = format!(
        "Token binder — {} scope, {} layers, {} variables\n\
         {} hard-coded properties scanned, {} already bound, {} unbound gradient stops\n",
        a.scope, a.layers, a.variables, a.scanned, a.already_bound, a.gradient_stops
    );
    if a.transparent_skipped > 0 {
        out.push_str(&format!(
            "{} transparent (opacity 0) paints skipped — binding a colour variable would make them opaque\n",
            a.transparent_skipped
        ));
    }
    if a.gradient_opacity_skipped > 0 {
        out.push_str(&format!(
            "{} gradient stops under translucent gradient paint skipped (alpha interaction unverified)\n",
            a.gradient_opacity_skipped
        ));
    }
    if a.percent_skipped > 0 {
        out.push_str(&format!(
            "{} percent line-height/letter-spacing values skipped (relative to font size; px only)\n",
            a.percent_skipped
        ));
    }
    if let Some(outcome) = applied {
        out.push_str(&format!(
            "\nAPPLIED — {} bindings (one undo step{})\n",
            outcome.total(),
            if outcome.create_missing {
                format!(
                    ": {} exact + {} to created/reused variables",
                    outcome.exact_applied, outcome.additional_applied
                )
            } else {
                String::new()
            }
        ));
        for f in &outcome.failures {
            out.push_str(&format!("  FAILED {f}\n"));
        }
        if outcome.create_missing {
            out.push_str(&format!(
                "\nCREATED VARIABLES — {} created{} in \"{}\", {} existing reused for gradient stops\n",
                outcome.created_count(),
                if outcome.collection.is_some() { "" } else { " (no collection needed)" },
                outcome.collection.as_deref().unwrap_or(CREATE_COLLECTION),
                outcome.reused_count()
            ));
            for c in &outcome.created {
                out.push_str(&format!(
                    "  {} = {} ({} bindings{})\n",
                    c.name,
                    c.value,
                    c.bindings,
                    if c.reused { ", reused" } else { "" }
                ));
            }
            out.push_str(&format!(
                "\nSTILL UNMATCHED — {} properties ({} ambiguous, {} near only, {} style only, \
                 {} skipped by create guardrails, {} failed to bind)\n",
                outcome.still_unmatched,
                a.ambiguous.len(),
                a.near.len(),
                a.style_only.len(),
                outcome.skipped.iter().map(|(_, n, _)| n).sum::<usize>(),
                outcome.still_unmatched
                    .saturating_sub(a.ambiguous.len() + a.near.len() + a.style_only.len()
                        + outcome.skipped.iter().map(|(_, n, _)| n).sum::<usize>())
            ));
            for (label, n, reason) in &outcome.skipped {
                out.push_str(&format!("  {label} x{n} — {reason}\n"));
            }
        }
    }
    if let Some(plan) = preview {
        out.push_str(&format!(
            "\nWOULD CREATE (preview, nothing changed) — {} variables in \"{CREATE_COLLECTION}\" \
             + {} existing reused for gradient stops, {} additional bindings\n",
            plan.to_create(),
            plan.to_reuse(),
            plan.bindings()
        ));
        for v in &plan.vars {
            out.push_str(&format!(
                "  {} = {} ({} bindings: {}{})\n",
                v.name,
                v.value,
                v.entries.len(),
                v.kinds(),
                if v.reuse_id.is_some() { ", reused" } else { "" }
            ));
        }
        for (label, n, reason) in &plan.skipped {
            out.push_str(&format!("  SKIPPED {label} x{n} — {reason}\n"));
        }
    }
    let mut by_var: BTreeMap<(&str, String), usize> = BTreeMap::new();
    for b in &a.bindable {
        *by_var.entry((&b.variable, property_kind(&b.property))).or_default() += 1;
    }
    out.push_str(&format!("\nBINDABLE (exact, unambiguous) — {}\n", a.bindable.len()));
    for ((var, kind), n) in &by_var {
        out.push_str(&format!("  {var} ({kind}) x{n}\n"));
    }
    out.push_str(&format!("\nAMBIGUOUS (never guessed) — {}\n", a.ambiguous.len()));
    for f in &a.ambiguous {
        out.push_str(&format!(
            "  \"{}\" {} = {} matches {}\n",
            f.name, f.property, f.value, f.detail
        ));
    }
    out.push_str(&format!("\nNEAR ONLY (not bound) — {}\n", a.near.len()));
    for f in &a.near {
        out.push_str(&format!(
            "  \"{}\" {} = {} nearest {}\n",
            f.name, f.property, f.value, f.detail
        ));
    }
    out.push_str(&format!("\nSTYLE ONLY (exact style, no variable) — {}\n", a.style_only.len()));
    for f in &a.style_only {
        out.push_str(&format!(
            "  \"{}\" {} = {} matches style {}\n",
            f.name, f.property, f.value, f.detail
        ));
    }
    out.push_str(&format!("\nUNMATCHED VALUES — {} properties\n", a.unmatched_total));
    for (kind, value, n) in &a.unmatched {
        out.push_str(&format!("  {kind} {value} x{n}\n"));
    }
    let create_shown = preview.is_some() || applied.map(|o| o.create_missing).unwrap_or(false);
    if !create_shown && (a.unmatched_total > 0 || a.gradient_stops > 0) {
        out.push_str(
            "\nTip: opt-in create mode (applyCreate, or apply with createMissing) creates \
             variables for unmatched values and gradient stops in a \"Created tokens\" \
             collection; ambiguous/near/style-only values are never auto-created.\n",
        );
    }
    out
}

fn flagged_json(items: &[Flagged]) -> Value {
    Value::Array(
        items
            .iter()
            .map(|f| {
                json!({"node": f.node, "name": f.name, "property": f.property,
                       "value": f.value, "detail": f.detail})
            })
            .collect(),
    )
}

fn output(
    a: &Analysis,
    applied: Option<&ApplyOutcome>,
    preview: Option<&CreatePlan>,
) -> Value {
    json!({
        "scope": a.scope,
        "variables": a.variables,
        "layers": a.layers,
        "scanned": a.scanned,
        "alreadyBound": a.already_bound,
        "gradientStops": a.gradient_stops,
        "percentSkipped": a.percent_skipped,
        "transparentSkipped": a.transparent_skipped,
        "gradientOpacitySkipped": a.gradient_opacity_skipped,
        "bindable": a.bindable.len(),
        "bindings": a.bindable.iter().map(|b| json!({
            "node": b.node, "name": b.name, "property": b.property, "value": b.value,
            "variable": b.variable, "variableId": b.variable_id})).collect::<Vec<_>>(),
        "ambiguous": flagged_json(&a.ambiguous),
        "near": flagged_json(&a.near),
        "styleOnly": flagged_json(&a.style_only),
        "unmatchedTotal": a.unmatched_total,
        "unmatched": a.unmatched.iter().map(|(k, v, n)| json!({
            "property": k, "value": v, "count": n})).collect::<Vec<_>>(),
        "createMissing": applied.map(|o| o.create_missing).unwrap_or(preview.is_some()),
        "applied": applied.map(|o| o.total()),
        "exactApplied": applied.map(|o| o.exact_applied),
        "additionalApplied": applied.map(|o| o.additional_applied),
        "createdCount": applied.map(|o| o.created_count()),
        "reusedCount": applied.map(|o| o.reused_count()),
        "collection": applied.and_then(|o| o.collection.clone()),
        "createdVariables": applied.map(|o| o.created.iter().map(|c| json!({
            "name": c.name, "id": c.id, "value": c.value,
            "reused": c.reused, "bindings": c.bindings})).collect::<Vec<_>>()),
        "stillUnmatched": applied.map(|o| o.still_unmatched),
        "createSkipped": applied.map(|o| o.skipped.iter().map(|(label, n, reason)| json!({
            "value": label, "count": n, "reason": reason})).collect::<Vec<_>>())
            .or_else(|| preview.map(|p| p.skipped.iter().map(|(label, n, reason)| json!({
                "value": label, "count": n, "reason": reason})).collect::<Vec<_>>())),
        "wouldCreateCount": preview.map(|p| p.to_create()),
        "wouldReuseCount": preview.map(|p| p.to_reuse()),
        "wouldBindAdditional": preview.map(|p| p.bindings()),
        "wouldCreate": preview.map(|p| p.vars.iter().map(|v| json!({
            "name": v.name, "value": v.value, "type": v.ty,
            "reused": v.reuse_id.is_some(), "bindings": v.entries.len(),
            "kinds": v.kinds()})).collect::<Vec<_>>()),
        "failures": applied.map(|o| o.failures.clone()).unwrap_or_default(),
        "report": report(a, applied, preview),
    })
}

fn panel(a: &Analysis, applied: Option<&ApplyOutcome>, create_missing: bool) -> Result<Value> {
    let mut lines = alloc::vec![summary(a, applied)];
    if applied.is_none() && !a.bindable.is_empty() {
        lines.push(format!("Bind applies {} exact matches as one undo step.", a.bindable.len()));
    }
    if applied.is_none() && create_missing {
        let plan = plan_create(a);
        lines.push(format!(
            "Create mode: would create {} variables in \"{CREATE_COLLECTION}\" and bind {} more properties.",
            plan.to_create(),
            plan.bindings()
        ));
        lines.push("Ambiguous, near and style-only values are never auto-created.".into());
    }
    if let Some(outcome) = applied {
        for c in outcome.created.iter().take(4) {
            lines.push(format!("Created {} = {} ({} bindings)", c.name, c.value, c.bindings));
        }
        if outcome.created.len() > 4 {
            lines.push(format!("…and {} more created/reused variables.", outcome.created.len() - 4));
        }
        for f in outcome.failures.iter().take(2) {
            lines.push(format!("Failed: {f}"));
        }
    }
    if a.transparent_skipped > 0 {
        lines.push(format!(
            "{} transparent paints skipped (binding would make them opaque).",
            a.transparent_skipped
        ));
    }
    for f in a.ambiguous.iter().take(4) {
        lines.push(format!("Ambiguous: \"{}\" {} = {} ({})", f.name, f.property, f.value, f.detail));
    }
    for (kind, value, n) in a.unmatched.iter().take(4) {
        lines.push(format!("Unmatched: {kind} {value} x{n}"));
    }
    if a.ambiguous.is_empty() && a.unmatched_total == 0 && a.gradient_stops == 0 {
        lines.push("No ambiguous or unmatched values.".into());
    }
    // Note labels reject control characters, so one note control per line.
    let mut controls: Vec<Value> = lines
        .iter()
        .map(|line| json!({"type": "note", "label": one_line(line)}))
        .collect();
    controls.push(json!({"type": "boolean", "name": "createMissing",
                         "label": "Create variables for unmatched values",
                         "value": create_missing}));
    controls.push(json!({"type": "button", "name": "apply",
                         "label": if create_missing { "Bind + create variables" } else { "Bind exact matches" }}));
    controls.push(json!({"type": "button", "name": "save", "label": "Save full report"}));
    controls.push(json!({"type": "button", "name": "close", "label": "Close"}));
    show_ui(&json!({"title": "Token binder", "controls": controls}))?;
    Ok(json!({"bindable": a.bindable.len(), "ambiguous": a.ambiguous.len(),
              "near": a.near.len(), "unmatchedTotal": a.unmatched_total,
              "gradientStops": a.gradient_stops, "createMissing": create_missing,
              "applied": applied.map(|o| o.total()),
              "exactApplied": applied.map(|o| o.exact_applied),
              "additionalApplied": applied.map(|o| o.additional_applied),
              "createdCount": applied.map(|o| o.created_count()),
              "stillUnmatched": applied.map(|o| o.still_unmatched)}))
}

fn run(input: Input) -> Result<Value> {
    if let Some(event) = &input.event {
        let scope = setting("panelScope")
            .and_then(|v| v.as_str().map(ToString::to_string))
            .unwrap_or_else(|| "auto".into());
        // The toggle is panel-session state (off unless switched on in this
        // panel); it is deliberately not persisted across panel opens.
        let create_missing = event.values["createMissing"].as_bool().unwrap_or(false);
        return match event.control.as_str() {
            "close" => {
                close_ui();
                Ok(Value::Null)
            }
            "createMissing" => panel(&analyze(&input, &scope)?, None, create_missing),
            "save" => {
                let a = analyze(&input, &scope)?;
                let plan = create_missing.then(|| plan_create(&a));
                save_file(
                    "token-binder-report.txt",
                    "text/plain",
                    report(&a, None, plan.as_ref()).as_bytes(),
                )?;
                notify(&summary(&a, None));
                Ok(json!({"saved": true}))
            }
            "apply" => {
                let a = analyze(&input, &scope)?;
                let outcome = apply_all(&a, create_missing);
                notify(&summary(&a, Some(&outcome)));
                let after = analyze(&input, &scope)?;
                let mut out = panel(&after, Some(&outcome), create_missing)?;
                out["failures"] = json!(outcome.failures);
                out["createdVariables"] = json!(outcome.created.iter().map(|c| json!({
                    "name": c.name, "id": c.id, "value": c.value,
                    "reused": c.reused, "bindings": c.bindings})).collect::<Vec<_>>());
                Ok(out)
            }
            other => Err(format!("unknown panel control \"{other}\"")),
        };
    }
    let scope = input.str("scope").unwrap_or("auto");
    let create_missing = input.bool("createMissing").unwrap_or(false);
    match input.command.as_str() {
        "panel" => {
            let _ = set_setting("panelScope", &json!(scope));
            panel(&analyze(&input, scope)?, None, create_missing)
        }
        "apply" | "applyCreate" => {
            let create = create_missing || input.command == "applyCreate";
            let a = analyze(&input, scope)?;
            let outcome = apply_all(&a, create);
            notify(&summary(&a, Some(&outcome)));
            Ok(output(&a, Some(&outcome), None))
        }
        "report" => {
            let a = analyze(&input, scope)?;
            let plan = create_missing.then(|| plan_create(&a));
            if input.bool("saveReport").unwrap_or(false) {
                save_file(
                    "token-binder-report.txt",
                    "text/plain",
                    report(&a, None, plan.as_ref()).as_bytes(),
                )?;
            }
            notify(&summary(&a, None));
            Ok(output(&a, None, plan.as_ref()))
        }
        other => Err(format!(
            "unknown command \"{other}\" (use report, panel, apply or applyCreate)"
        )),
    }
}

entry!(run);

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn classify_exact_ambiguous_near_style() {
        let suggestions = alloc::vec![
            json!({"node": 1, "name": "a", "property": "fills/0/color", "value": "#111111",
                   "matches": [{"type": "variable", "id": "VariableID:1", "name": "color/ink", "exact": true}]}),
            json!({"node": 2, "name": "b", "property": "fills/0/color", "value": "#222222",
                   "matches": [{"type": "variable", "id": "VariableID:2", "name": "color/x", "exact": true},
                               {"type": "variable", "id": "VariableID:3", "name": "color/y", "exact": true}]}),
            json!({"node": 3, "name": "c", "property": "cornerRadius", "value": 15.0,
                   "matches": [{"type": "variable", "id": "VariableID:4", "name": "radius/md", "value": 16.0, "exact": false}]}),
            json!({"node": 4, "name": "d", "property": "fills/0/color", "value": "#333333",
                   "matches": [{"type": "style", "id": "S:1", "name": "Ink", "exact": true}]}),
        ];
        let (bindable, ambiguous, near, style_only, keys) = classify(&suggestions);
        assert_eq!(bindable.len(), 1);
        assert_eq!(bindable[0].variable, "color/ink");
        assert_eq!(ambiguous.len(), 1);
        assert_eq!(ambiguous[0].detail, "color/x, color/y");
        assert_eq!(near.len(), 1);
        assert_eq!(style_only.len(), 1);
        assert_eq!(keys.len(), 4);
    }

    fn entry(node: u64, property: &str, value: &str) -> Flagged {
        Flagged {
            node,
            name: format!("n{node}"),
            property: property.into(),
            value: value.into(),
            detail: String::new(),
        }
    }

    #[test]
    fn plan_create_dedupes_names_and_categories() {
        let mut a = Analysis::default();
        a.unmatched_entries = alloc::vec![
            entry(1, "fills/0/color", "#FFFFFF"),
            entry(2, "strokes/0/color", "#ffffff"),
            entry(3, "cornerRadius", "16"),
            entry(4, "fontSize", "16"),
            entry(5, "gap", "8"),
            entry(6, "paddingTop", "8"),
            entry(7, "letterSpacing", "-0.5"),
        ];
        a.gradient_entries = alloc::vec![entry(8, "fills/0/stops/0/color", "#FFFFFF")];
        let plan = plan_create(&a);
        let names: Vec<&str> = plan.vars.iter().map(|v| v.name.as_str()).collect();
        assert_eq!(
            names,
            ["color/ffffff", "font-size/16", "letter-spacing/-0.5", "radius/16", "spacing/8"]
        );
        assert_eq!(plan.to_create(), 5);
        assert_eq!(plan.bindings(), 8);
        let white = &plan.vars[0];
        assert_eq!(white.entries.len(), 3); // fill + stroke + gradient stop
    }

    #[test]
    fn plan_create_reuses_exact_for_stops_and_skips_duplicates() {
        let mut a = Analysis::default();
        a.existing_vars = alloc::vec![
            ExistingVar {
                id: "VariableID:1".into(),
                name: "color/pine".into(),
                ty: "color".into(),
                color: parse_hex("#0B3D2E"),
                number: None,
                modes_equal: true,
            },
            ExistingVar {
                id: "VariableID:2".into(),
                name: "color/ffffff".into(),
                ty: "color".into(),
                color: parse_hex("#FEFEFE"),
                number: None,
                modes_equal: true,
            },
        ];
        // Gradient stop matching color/pine: reuse, don't mint color/0b3d2e.
        a.gradient_entries = alloc::vec![entry(1, "fills/0/stops/1/color", "#0B3D2E")];
        // White fill: name color/ffffff is taken by a different value.
        a.unmatched_entries = alloc::vec![entry(2, "fills/0/color", "#FFFFFF")];
        let plan = plan_create(&a);
        assert_eq!(plan.to_reuse(), 1);
        assert_eq!(plan.to_create(), 1);
        assert!(plan.vars.iter().any(|v| v.name == "color/pine" && v.reuse_id.is_some()));
        assert!(plan.vars.iter().any(|v| v.name == "color/ffffff-2"));
    }

    #[test]
    fn plan_create_skips_exact_existing_for_unmatched() {
        // An exact variable exists but suggest stayed silent (mode issue):
        // never mint a duplicate token for it.
        let mut a = Analysis::default();
        a.existing_vars = alloc::vec![ExistingVar {
            id: "VariableID:1".into(),
            name: "radius/md".into(),
            ty: "number".into(),
            color: None,
            number: Some(16.0),
            modes_equal: true,
        }];
        a.unmatched_entries = alloc::vec![entry(1, "cornerRadius", "16")];
        let plan = plan_create(&a);
        assert_eq!(plan.vars.len(), 0);
        assert_eq!(plan.skipped_total, 1);
    }

    #[test]
    fn values_and_kinds_format() {
        assert_eq!(fmt_value(&json!(16.0)), "16");
        assert_eq!(fmt_value(&json!(-0.5)), "-0.5");
        assert_eq!(fmt_value(&json!("#0B3D2E")), "#0B3D2E");
        assert_eq!(property_kind("fills/0/color"), "fill");
        assert_eq!(property_kind("strokes/1/color"), "stroke");
        assert_eq!(property_kind("cornerRadius"), "cornerRadius");
    }
}
