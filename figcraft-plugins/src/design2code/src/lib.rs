//! Design to code v3.3: export the selected frame (or the first frame on the page) as a
//! single file: React TSX split by runtime (Vite SPA / Next App Router server
//! component / React Router framework route), React + Tailwind CSS v4, Astro,
//! Alpine.js CSP build (x-data component, x-for/x-text rows, no x-html,
//! no inline expressions — Alpine.data registration in-file),
//! HTML+CSS, Vue SFC, Svelte, SwiftUI, server templates (Jinja / Twig / Tera /
//! Askama / Nunjucks / Blade / Liquid / Go templ), or Manifest JSON. Also
//! registers a Developer Mode codegen language.
//! Template targets are escaping-safe by construction: interpolated fields use
//! each engine's autoescaped form (Liquid, which does not autoescape, gets an
//! explicit `| escape`); no raw-output construct is ever emitted — see
//! tools/stack_lint.py, which floors raw output in generated files too.
//!
//! What v3 changes over v2 (output shape changes, hence the major bump):
//! - Full-palette tokens: every colour used in the frame gets a definition. Bound
//!   variables win first (`boundVariables` on the layer), then exact value-match
//!   against a variable, then a systematic palette token (`--color-green-300`,
//!   `--color-white`, …) synthesised for colours with no variable. No raw hex
//!   outside token definitions, in any target.
//! - Flow layout: auto-layout props (`layout.mode/gap/padding/align`) map to
//!   flex/grid; frames without auto-layout (the common case) get geometry
//!   inference — XY-cut banding into rows/columns with exact gaps, insets as
//!   padding/margins, stretch/grow instead of fixed widths where the design
//!   allows. Absolute positioning remains only for true overlays: icon
//!   drawings, badges/indicators, edge dividers, progress fills.
//! - Semantics: action containers and action labels become `<button type=button>`
//!   (destinations are unknown in a design file, so no href is invented), nav
//!   items are buttons with `aria-current` on the active item, lists are valid
//!   `<ul><li>`, icon-only buttons get `aria-label`, decorative shapes and
//!   device chrome get `aria-hidden`, progress bars get `role=progressbar`.
//!   SwiftUI mirrors this with `Button` and accessibility traits/labels.
//! - Repeated rows (same structure, different copy) dedupe into a typed data
//!   array mapped over one template component in React/Tailwind/Vue/Svelte
//!   (buttons inside rows no longer block dedupe; identical copy stays literal
//!   unless it is a labelled placeholder the agent must fill).
//! - Scene/artwork subtrees (`Scene · dashboard.svg`, shape-only drawings)
//!   collapse to one `<figure data-asset>` placeholder at the exact design
//!   box instead of dozens of absolute shape divs the agent would delete.
//! - Flat page frames get landmarks: header (with nav list), hero + named
//!   sections split at h2/band boundaries, footer; React/Tailwind emit those
//!   as named section components. Headings come from `h1`–`h6` layer names,
//!   nav/card-link/FAQ/tab/toggle/burger labels become real buttons, and an
//!   email pill becomes a `<form>` with a labelled `<input type=email>`.
//! - RTL/responsive: logical properties throughout (`margin-inline-start`,
//!   Tailwind `ms-`/`ps-`/`start-`), `dir`/`lang` from Arabic content,
//!   fluid `clamp()` display type, wrapping card rows, centred max-width
//!   columns instead of symmetric mega-margins, no fixed page min-height.
//! - Spacing/type/radius values repeated in CSS targets become rem tokens
//!   (`--space-18`, `--text-62`); a Manifest JSON target emits the layer
//!   tree + tokens so two exports can be diffed without reading code.
//! - Tailwind: spacing/type/radius map to v4 scale utilities or `@theme`
//!   tokens defined from design values; arbitrary values only where Tailwind
//!   has no equivalent (e.g. a 1.5px border width).
//!
//! Architecture: the frame is lowered once into a small IR (semantic tag, layer
//! name, geometry, token-aware fill/stroke, text style, children), annotated
//! with semantics, arranged into flow/absolute placements, then emitted per
//! target. Web targets share one markup walker; React/HTML/Vue/Svelte use
//! generated CSS classes, Tailwind uses utilities.

extern crate alloc;

use alloc::collections::BTreeMap;
use alloc::format;
use alloc::string::{String, ToString};
use alloc::vec;
use alloc::vec::Vec;

use figcraft_plugin_sdk::{Input, Result, Value, call, entry, json, notify, save_file, serde_json};

fn s<'a>(v: &'a Value, k: &str) -> &'a str {
    v[k].as_str().unwrap_or_default()
}
fn f(v: &Value, k: &str) -> f64 {
    v[k].as_f64().unwrap_or_default()
}
fn px(v: f64) -> String {
    if (v - v.round()).abs() < 0.05 { format!("{}px", v.round() as i64) } else { format!("{v:.1}px") }
}
/// Bare number for SwiftUI / unitless contexts.
fn num(v: f64) -> String {
    if (v - v.round()).abs() < 0.05 { format!("{}", v.round() as i64) } else { format!("{v:.1}") }
}
fn near(a: f64, b: f64, tol: f64) -> bool {
    (a - b).abs() <= tol
}

fn pascal(name: &str) -> String {
    let mut out = String::new();
    for word in name.split(|c: char| !c.is_alphanumeric()) {
        let mut chars = word.chars();
        if let Some(first) = chars.next() {
            out.extend(first.to_uppercase());
            out.extend(chars);
        }
    }
    if out.is_empty() || out.chars().next().map(|c| c.is_ascii_digit()).unwrap_or(false) {
        format!("Frame{out}")
    } else {
        out
    }
}

fn kebab(name: &str) -> String {
    let mut out = String::new();
    for c in name.chars() {
        if c.is_alphanumeric() {
            out.extend(c.to_lowercase());
        } else if !out.ends_with('-') && !out.is_empty() {
            out.push('-');
        }
    }
    out.trim_matches('-').to_string()
}

fn camel(name: &str) -> String {
    let mut out = String::new();
    let mut upper = false;
    for c in name.chars() {
        if c == '-' || c == '_' || c == ' ' {
            upper = true;
        } else if upper {
            out.extend(c.to_uppercase());
            upper = false;
        } else {
            out.push(c);
        }
    }
    out
}

/// Escape text for JSX / Vue / Svelte / HTML (braces matter for the first three).
/// `@` as an entity wherever Blade would read a directive: not after a
/// word character, except the raw blocks it matches anywhere. Ordinary
/// email addresses keep their `@`.
fn esc_at(text: &str) -> String {
    let mut out = String::new();
    let mut prev = ' ';
    for (i, c) in text.char_indices() {
        let next: String = text[i + c.len_utf8()..].chars().take(11).collect();
        let raw = ["php", "endphp", "verbatim", "endverbatim"].iter().any(|d| next.starts_with(d));
        if c == '@' && (raw || !(prev.is_ascii_alphanumeric() || prev == '_')) {
            out.push_str("&#64;");
        } else {
            out.push(c);
        }
        prev = c;
    }
    out
}

fn esc_text(text: &str) -> String {
    esc_at(&text.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;")
        .replace('{', "&#123;").replace('}', "&#125;"))
}

/// Double-quoted attribute value (JSX decodes `&quot;` too).
fn esc_attr(text: &str) -> String {
    esc_text(text).replace('"', "&quot;")
}

/// Colour from the design: a hex value or a numeric rgb()/hsl() form.
/// These also land in class names, `//` comments and template literals,
/// so anything else becomes `transparent` instead of being cleaned up.
fn css_colour(text: &str) -> String {
    let text = text.trim();
    let hex = text.strip_prefix('#').is_some_and(|h|
        matches!(h.len(), 3 | 4 | 6 | 8) && h.chars().all(|c| c.is_ascii_hexdigit()));
    let numeric = ["rgb(", "rgba(", "hsl(", "hsla("].iter().any(|f|
        text.strip_prefix(f).and_then(|r| r.strip_suffix(')')).is_some_and(|args|
            args.chars().all(|c| c.is_ascii_digit() || " .,%/-".contains(c))
                && !args.contains("//")));
    if text.is_empty() || hex || numeric { text.to_string() } else { "transparent".into() }
}

/// Font family from the design: letters, digits, space, `-`, `_`, `,`.
fn css_font(text: &str) -> String {
    text.chars().filter(|c| c.is_alphanumeric() || " -_,".contains(*c)).collect()
}

fn esc_swift(text: &str) -> String {
    text.replace('\\', "\\\\").replace('"', "\\\"").replace('\n', "\\n")
}

/// Body of a double-quoted JS/TS/Go/JSON string. `<` and `>` are escaped
/// because these strings also sit inside inline scripts, where the HTML
/// parser ends the script at `</script` before any JS quoting applies.
fn esc_js(text: &str) -> String {
    text.replace('\\', "\\\\").replace('"', "\\\"")
        .replace('\n', "\\n").replace('\r', "\\r")
        .replace('\u{2028}', "\\u2028").replace('\u{2029}', "\\u2029")
        .replace('<', "\\u003c").replace('>', "\\u003e")
}

/// Design text quoted inside a generated comment. Every target's comment
/// closer needs one of these characters (`-->`, `#}`, `--}}`, `*/`, or a
/// newline for `//`), so none survives.
fn comment_text(text: &str) -> String {
    text.replace(['<', '>', '{', '}', '\n', '\r', '\u{2028}', '\u{2029}'], " ")
        .replace("*/", "* /").replace('@', "(at)")
}

// ---------------------------------------------------------------- tokens

/// A colour that knows its token. `Hex` only survives when the user turned
/// token definitions off; otherwise every colour is tokenised (see `Tokens`).
#[derive(Clone, PartialEq)]
enum Colour {
    /// CSS variable name, e.g. `--color-pine`.
    Token(String),
    Hex(String),
}

impl Colour {
    fn css(&self) -> String {
        match self {
            Colour::Token(var) => format!("var({var})"),
            Colour::Hex(hex) => hex.clone(),
        }
    }
    /// Tailwind v4 utility suffix: `--color-pine` in `@theme` generates `bg-pine`.
    fn tailwind(&self, prefix: &str) -> String {
        match self {
            Colour::Token(var) => match var.strip_prefix("--color-") {
                Some(name) => format!("{prefix}-{name}"),
                None => format!("{prefix}-({var})"),
            },
            Colour::Hex(hex) => format!("{prefix}-[{hex}]"),
        }
    }
    /// SwiftUI colour expression. Token `--color-pine` becomes `.pine`
    /// (defined in the emitted `extension Color`).
    fn swift(&self) -> String {
        match self {
            Colour::Token(var) => format!(".{}", swift_token_name(var)),
            Colour::Hex(hex) => swift_hex(hex),
        }
    }
}

fn swift_token_name(var: &str) -> String {
    let base = var.strip_prefix("--color-").unwrap_or(var.trim_start_matches('-'));
    let name = camel(base);
    if name.is_empty() { "token".to_string() } else { name }
}

fn swift_hex(hex: &str) -> String {
    let h = hex.trim_start_matches('#');
    let byte = |i: usize| u8::from_str_radix(h.get(i..i + 2).unwrap_or("00"), 16).unwrap_or(0) as f64 / 255.0;
    if h.len() >= 8 {
        format!("Color(red: {:.3}, green: {:.3}, blue: {:.3}, opacity: {:.3})",
            byte(0), byte(2), byte(4), byte(6))
    } else if h.len() >= 6 {
        format!("Color(red: {:.3}, green: {:.3}, blue: {:.3})", byte(0), byte(2), byte(4))
    } else {
        "Color.clear".to_string()
    }
}

/// Systematic palette name for a colour with no variable: hue family + a
/// lightness step on the familiar 50–950 scale (`green-300`, `amber-800`),
/// with `white`/`black`/`gray-*` for neutrals. Deterministic for a given
/// hex; collisions get a numeric suffix. These are placeholders a human
/// should rename to real tokens — they exist so no hex leaks into code.
fn palette_name(hex: &str) -> String {
    let h = hex.trim_start_matches('#');
    let byte = |i: usize| u8::from_str_radix(h.get(i..i + 2).unwrap_or("00"), 16).unwrap_or(0) as f64 / 255.0;
    let (r, g, b) = (byte(0), byte(2), byte(4));
    if r > 0.995 && g > 0.995 && b > 0.995 {
        return "white".to_string();
    }
    if r < 0.005 && g < 0.005 && b < 0.005 {
        return "black".to_string();
    }
    let max = r.max(g).max(b);
    let min = r.min(g).min(b);
    let light = (max + min) / 2.0;
    let delta = max - min;
    let sat = if delta < 0.001 {
        0.0
    } else if light > 0.5 {
        delta / (2.0 - max - min)
    } else {
        delta / (max + min)
    };
    let step = match light {
        l if l >= 0.95 => 50,
        l if l >= 0.90 => 100,
        l if l >= 0.82 => 200,
        l if l >= 0.72 => 300,
        l if l >= 0.60 => 400,
        l if l >= 0.48 => 500,
        l if l >= 0.38 => 600,
        l if l >= 0.29 => 700,
        l if l >= 0.20 => 800,
        l if l >= 0.12 => 900,
        _ => 950,
    };
    if sat < 0.08 {
        return format!("gray-{step}");
    }
    let hue = 60.0 * if max == r {
        ((g - b) / delta) % 6.0
    } else if max == g {
        (b - r) / delta + 2.0
    } else {
        (r - g) / delta + 4.0
    };
    let hue = if hue < 0.0 { hue + 360.0 } else { hue };
    let family = match hue {
        h if h < 15.0 || h >= 345.0 => "red",
        h if h < 32.0 => "orange",
        h if h < 55.0 => "amber",
        h if h < 75.0 => "yellow",
        h if h < 160.0 => "green",
        h if h < 195.0 => "teal",
        h if h < 255.0 => "blue",
        h if h < 290.0 => "violet",
        _ => "pink",
    };
    format!("{family}-{step}")
}

#[derive(Clone, Copy, PartialEq)]
enum Origin {
    Variable,
    Palette,
}

struct Tokens {
    enabled: bool,
    /// (variable, hex, origin) definitions: variables first, then palette.
    defs: Vec<(String, String, Origin)>,
    /// Uppercase hex -> variable, for value-matching layer colours.
    by_hex: BTreeMap<String, String>,
    /// Variable id (`VariableID:4`) -> CSS variable, for bound layers.
    by_id: BTreeMap<String, String>,
}

impl Tokens {
    fn empty(enabled: bool) -> Tokens {
        Tokens { enabled, defs: Vec::new(), by_hex: BTreeMap::new(), by_id: BTreeMap::new() }
    }

    /// Resolve a layer colour. Precedence: the layer's real variable binding
    /// (so duplicate-value variables resolve to the one actually bound),
    /// then exact value-match, then the synthesised palette token.
    fn colour(&self, hex: &str, bound: Option<&str>) -> Colour {
        let hex = &css_colour(hex);
        if !self.enabled {
            return Colour::Hex(hex.to_string());
        }
        if let Some(id) = bound {
            if let Some(var) = self.by_id.get(id) {
                return Colour::Token(var.clone());
            }
        }
        match self.by_hex.get(&hex.to_uppercase()) {
            Some(var) => Colour::Token(var.clone()),
            None => Colour::Hex(hex.to_string()),
        }
    }

    fn add_def(&mut self, var: String, hex: String, origin: Origin) {
        if self.defs.iter().any(|(v, _, _)| *v == var) {
            return;
        }
        let hex = css_colour(&hex);
        self.by_hex.entry(hex.to_uppercase()).or_insert_with(|| var.clone());
        self.defs.push((var, hex, origin));
    }

    /// Register a palette token for a used colour that matched no variable.
    fn register_palette(&mut self, hex: &str) {
        if !self.enabled || hex.is_empty() || self.by_hex.contains_key(&hex.to_uppercase()) {
            return;
        }
        let base = format!("--color-{}", palette_name(hex));
        let mut var = base.clone();
        let mut n = 2;
        while self.defs.iter().any(|(v, _, _)| *v == var) {
            var = format!("{base}-{n}");
            n += 1;
        }
        self.add_def(var, hex.to_uppercase(), Origin::Palette);
    }

    fn palette_count(&self) -> usize {
        self.defs.iter().filter(|(_, _, o)| *o == Origin::Palette).count()
    }

    /// `:root { … }` with every definition; palette tokens are grouped under
    /// a comment so a human knows which names to replace with real tokens.
    fn css_root_extra(&self, extra: &[(String, String)]) -> String {
        let mut out = String::from(":root {\n");
        let mut palette_comment = false;
        for (var, hex, origin) in &self.defs {
            if *origin == Origin::Palette && !palette_comment {
                out.push_str("  /* palette: colours used in the design with no variable — rename to real tokens */\n");
                palette_comment = true;
            }
            out.push_str(&format!("  {var}: {hex};\n"));
        }
        for (var, value) in extra {
            out.push_str(&format!("  {var}: {value};\n"));
        }
        out.push('}');
        out
    }

    /// Tailwind v4 theme block: colour tokens plus caller-supplied extra
    /// theme tokens (type/radius/container/font), so utilities resolve.
    fn theme_css(&self, extra: &[(String, String)]) -> String {
        let mut out = String::from("@theme static {\n");
        let mut palette_comment = false;
        for (var, hex, origin) in &self.defs {
            if *origin == Origin::Palette && !palette_comment {
                out.push_str("  /* palette: colours used in the design with no variable — rename to real tokens */\n");
                palette_comment = true;
            }
            out.push_str(&format!("  {var}: {hex};\n"));
        }
        for (var, value) in extra {
            out.push_str(&format!("  {var}: {value};\n"));
        }
        out.push('}');
        out
    }
}

/// CSS variable name for a FigCraft variable name: `color/ink` -> `--color-ink`,
/// `brand/primary` -> `--color-brand-primary` (Tailwind colour utilities need
/// the `--color-` namespace). Prefers a name `variable.export` already emitted.
fn var_name_for(name: &str, exported: &[String]) -> String {
    let path = kebab(&name.replace('/', "-"));
    for cand in [format!("--{path}"), format!("--color-{path}")] {
        if exported.iter().any(|e| *e == cand) {
            return cand;
        }
    }
    if path.starts_with("color-") {
        format!("--{path}")
    } else {
        format!("--color-{path}")
    }
}

/// Every visible colour used in the frame (fills, strokes, gradient stops),
/// so the palette covers the whole design, not just the first fill per layer.
fn scan_colours(node: &Value, out: &mut Vec<String>) {
    for key in ["fills", "strokes"] {
        for paint in node[key].as_array().into_iter().flatten() {
            if paint["visible"].as_bool() == Some(false) || paint["opacity"].as_f64() == Some(0.0) {
                continue;
            }
            let hex = s(paint, "color");
            if hex.starts_with('#') && !out.iter().any(|h| h.eq_ignore_ascii_case(hex)) {
                out.push(hex.to_string());
            }
            for stop in paint["stops"].as_array().into_iter().flatten() {
                let c = &stop["color"];
                if c.is_object() {
                    let hex = format!("#{:02X}{:02X}{:02X}",
                        (f(c, "r") * 255.0).round() as u8,
                        (f(c, "g") * 255.0).round() as u8,
                        (f(c, "b") * 255.0).round() as u8);
                    if !out.iter().any(|h| *h == hex) {
                        out.push(hex);
                    }
                }
            }
        }
    }
    for child in node["children"].as_array().into_iter().flatten() {
        scan_colours(child, out);
    }
}

fn load_tokens(frame: &Value, enabled: bool) -> Tokens {
    let mut t = Tokens::empty(enabled);
    if !enabled {
        return t;
    }
    // Variable definitions from the CSS export (canonical names + values).
    let mut exported: Vec<String> = Vec::new();
    if let Ok(r) = call("variable.export", &json!({"format": "css"})) {
        for line in s(&r, "text").lines() {
            let line = line.trim();
            if let Some((var, value)) = line.trim_end_matches(';').split_once(':') {
                let (var, value) = (var.trim(), value.trim());
                let plain = var.chars().all(|c| c.is_alphanumeric() || c == '-' || c == '_');
                if var.starts_with("--") && plain && value.starts_with('#') {
                    exported.push(var.to_string());
                    t.add_def(var.to_string(), value.to_uppercase(), Origin::Variable);
                }
            }
        }
    }
    // Variable ids -> CSS names, so bound layers resolve by binding, not value.
    if let Ok(r) = call("variable.list", &json!({})) {
        for var in r["variables"].as_array().into_iter().flatten() {
            if s(var, "resolvedType") != "color" {
                continue;
            }
            let css = var_name_for(s(var, "name"), &exported);
            t.by_id.insert(s(var, "id").to_string(), css.clone());
            // A bound variable missing from the export (e.g. library copy)
            // still needs a definition; take its first mode's colour value.
            if !t.defs.iter().any(|(v, _, _)| *v == css) {
                if let Some(modes) = var["values"].as_object() {
                    for mode in modes.values() {
                        let c = &mode["value"];
                        if c.is_object() && c["r"].is_number() {
                            let hex = format!("#{:02X}{:02X}{:02X}",
                                (f(c, "r") * 255.0).round() as u8,
                                (f(c, "g") * 255.0).round() as u8,
                                (f(c, "b") * 255.0).round() as u8);
                            t.add_def(css.clone(), hex, Origin::Variable);
                            break;
                        }
                    }
                }
            }
        }
    }
    // Full palette: tokenise every remaining colour the frame actually uses.
    let mut used = Vec::new();
    scan_colours(frame, &mut used);
    used.sort();
    for hex in &used {
        t.register_palette(hex);
    }
    t
}

// ---------------------------------------------------------------- IR

#[derive(Clone)]
enum Fill {
    Solid(Colour),
    Gradient(Vec<(Colour, f64)>),
}

impl Fill {
    fn css(&self) -> String {
        match self {
            Fill::Solid(c) => c.css(),
            Fill::Gradient(stops) => format!("linear-gradient(180deg, {})",
                stops.iter().map(|(c, p)| format!("{} {:.0}%", c.css(), p * 100.0))
                    .collect::<Vec<_>>().join(", ")),
        }
    }
    fn solid(&self) -> Option<&Colour> {
        match self {
            Fill::Solid(c) => Some(c),
            Fill::Gradient(_) => None,
        }
    }
}

#[derive(Clone, Copy, PartialEq)]
enum Dir {
    Row,
    Column,
}

#[derive(Clone, Copy, PartialEq)]
enum Align {
    Start,
    Center,
    End,
    Stretch,
}

impl Align {
    fn css(self) -> &'static str {
        match self {
            Align::Start => "flex-start",
            Align::Center => "center",
            Align::End => "flex-end",
            Align::Stretch => "stretch",
        }
    }
}

/// How a container lays out its flow children.
#[derive(Clone)]
enum Layout {
    /// No flow children (leaf, or all children absolute overlays).
    None,
    Flex { dir: Dir, gap: f64, pad: [f64; 4], align: Align, justify: Align, wrap: bool },
    Grid { cols: usize, gap: f64, cross_gap: f64, pad: [f64; 4] },
    /// Children keep design coordinates (icon drawings, complex overlaps).
    Absolute,
}

#[derive(Clone, Copy, PartialEq)]
enum Size {
    Auto,
    Fixed(f64),
    Min(f64),
    Pct(f64),
    Full,
}

/// How a parent placed this node.
#[derive(Clone)]
enum Place {
    Root,
    Flow {
        mt: f64,
        ml: f64,
        mr: f64,
        mb: f64,
        ml_auto: bool,
        mt_auto: bool,
        centered: bool,
        grow: bool,
        shrink0: bool,
        align_self: Option<Align>,
        w: Size,
        h: Size,
    },
    Absolute { x: f64, y: f64, w: Size, h: Size, right: Option<f64>, bottom: Option<f64> },
}

impl Place {
    fn flow() -> Place {
        Place::Flow {
            mt: 0.0, ml: 0.0, mr: 0.0, mb: 0.0,
            ml_auto: false, mt_auto: false, centered: false, grow: false, shrink0: false,
            align_self: None, w: Size::Auto, h: Size::Auto,
        }
    }
    fn is_absolute(&self) -> bool {
        matches!(self, Place::Absolute { .. })
    }
}

#[derive(Clone)]
struct Ir {
    id: usize,
    tag: &'static str,
    layer: String,
    name: String,
    text: Option<String>,
    root: bool,
    synthetic: bool,
    chrome: bool,
    x: f64,
    y: f64,
    w: f64,
    h: f64,
    fill: Option<Fill>,
    /// Text colour when it differs from the background fill (flattened buttons).
    fg: Option<Colour>,
    radius: f64,
    ellipse: bool,
    stroke: Option<(f64, Colour)>,
    border_top: Option<(f64, Colour)>,
    clip: bool,
    font_family: String,
    font_size: f64,
    font_weight: f64,
    line_height: f64,
    text_align: String,
    aria_hidden: bool,
    aria_label: Option<String>,
    aria_current: bool,
    progress: Option<(i64, String)>,
    /// Collapsed scene/artwork asset name (`dashboard.svg`), if any.
    asset: Option<String>,
    /// Extra attributes (data-action, aria-expanded, role, …) in order.
    extra_attrs: Vec<(String, String)>,
    layout: Layout,
    place: Place,
    layout_hint: Option<Value>,
    sizing_h: String,
    sizing_v: String,
    arranged: bool,
    class_name: String,
    children: Vec<Ir>,
}

impl Ir {
    fn is_text(&self) -> bool {
        self.text.is_some()
    }
    fn is_shape(&self) -> bool {
        self.text.is_none() && self.children.is_empty()
    }
    /// Estimated rendered text width, for banding: design text boxes are
    /// often far wider than their copy, which would hide column cuts.
    fn eff_w(&self) -> f64 {
        if self.is_text() {
            let est = self.text.as_deref().unwrap_or_default().chars().count() as f64
                * self.font_size * 0.52;
            est.min(self.w).max(8.0)
        } else {
            self.w
        }
    }
    fn eff_x(&self) -> f64 {
        if self.is_text() && self.text_align == "right" {
            self.x + self.w - self.eff_w()
        } else if self.is_text() && self.text_align == "center" {
            self.x + (self.w - self.eff_w()) / 2.0
        } else {
            self.x
        }
    }
    fn eff_right(&self) -> f64 {
        self.eff_x() + self.eff_w()
    }
}

/// Bound variable id for a paint field, e.g. `fills/0/color`. Also accepts
/// the `fill`/`stroke` shorthands some hosts emit.
fn bound_id<'a>(node: &'a Value, field: &str) -> Option<&'a str> {
    let bound = &node["boundVariables"];
    bound[field].as_str()
        .or_else(|| bound[field.split('/').next().unwrap_or_default()].as_str())
}

/// First visible solid/gradient fill, resolved bound-first, then value-match,
/// then palette token.
fn fill_of(node: &Value, tokens: &Tokens) -> Option<Fill> {
    for (i, fill) in node["fills"].as_array().into_iter().flatten().enumerate() {
        if fill["visible"].as_bool() == Some(false) || fill["opacity"].as_f64() == Some(0.0) {
            continue;
        }
        match s(fill, "type") {
            "solid" => {
                let bound = bound_id(node, &format!("fills/{i}/color"));
                return Some(Fill::Solid(tokens.colour(s(fill, "color"), bound)));
            }
            "gradient" | "linearGradient" => {
                let stops: Vec<(Colour, f64)> = fill["stops"].as_array().map(|ss| {
                    ss.iter().enumerate().map(|(j, st)| {
                        let c = &st["color"];
                        let (hex, bound) = if c.is_object() {
                            (format!("#{:02X}{:02X}{:02X}",
                                (f(c, "r") * 255.0).round() as u8,
                                (f(c, "g") * 255.0).round() as u8,
                                (f(c, "b") * 255.0).round() as u8),
                             bound_id(node, &format!("fills/{i}/stops/{j}/color")))
                        } else {
                            (c.as_str().unwrap_or_default().to_string(), None)
                        };
                        (tokens.colour(&hex, bound), f(st, "position"))
                    }).collect()
                }).unwrap_or_default();
                if stops.len() >= 2 {
                    return Some(Fill::Gradient(stops));
                }
            }
            _ => {}
        }
    }
    None
}

fn name_has(name: &str, keys: &[&str]) -> bool {
    keys.iter().any(|k| name.contains(k))
}

/// Semantic tag from layer name + type. Heuristics (documented in the file
/// header of generated code): nav/header/footer/section/list names map to
/// landmarks and lists; action names map to buttons in `annotate`, which
/// also sees parent context. Headings are decided frame-wide in `annotate`.
fn base_tag(node: &Value) -> &'static str {
    let name = s(node, "name").to_lowercase();
    if s(node, "type") == "TEXT" {
        return "p";
    }
    for (keys, tag) in [
        (&["bottom nav", "tab bar", "navbar", "navigation"][..], "nav"),
        (&["header", "app bar", "top bar"][..], "header"),
        (&["footer"][..], "footer"),
        (&["list", "activity", "ledger", "feed", "transactions", "accounts"][..], "ul"),
        (&["form", "email pill", "newsletter", "signup", "sign up form"][..], "form"),
        (&["card", "testimonial", "plan ", "article", "post "][..], "article"),
        (&["panel", "section", "hero", "band"][..], "section"),
    ] {
        if name_has(&name, keys) {
            return tag;
        }
    }
    "div"
}

fn lower(node: &Value, tokens: &Tokens, root: bool, next_id: &mut usize) -> Ir {
    let is_text = s(node, "type") == "TEXT";
    let stroke = node["strokes"].as_array().and_then(|ss| ss.iter().enumerate()
        .find(|(_, st)| !s(st, "color").is_empty() && st["visible"].as_bool() != Some(false)))
        .map(|(i, st)| (f(node, "strokeWeight").max(1.0),
            tokens.colour(s(st, "color"), bound_id(node, &format!("strokes/{i}/color")))));
    let id = *next_id;
    *next_id += 1;
    Ir {
        id,
        tag: base_tag(node),
        layer: kebab(s(node, "name")),
        name: s(node, "name").to_string(),
        text: is_text.then(|| s(node, "characters").to_string()),
        root,
        synthetic: false,
        chrome: false,
        x: f(node, "x"),
        y: f(node, "y"),
        w: f(node, "width"),
        h: f(node, "height"),
        fill: fill_of(node, tokens),
        fg: None,
        radius: f(node, "cornerRadius"),
        ellipse: s(node, "type") == "ELLIPSE",
        stroke,
        border_top: None,
        clip: node["clip"].as_bool() == Some(true),
        font_family: css_font(s(node, "fontFamily")),
        font_size: f(node, "fontSize"),
        font_weight: f(node, "fontWeight"),
        line_height: s(node, "lineHeight").parse::<f64>().unwrap_or(0.0),
        text_align: s(node, "textAlign").to_string(),
        aria_hidden: false,
        aria_label: None,
        aria_current: false,
        progress: None,
        asset: None,
        extra_attrs: Vec::new(),
        layout: Layout::None,
        place: if root { Place::Root } else { Place::flow() },
        layout_hint: if node["layout"].is_object() { Some(node["layout"].clone()) } else { None },
        sizing_h: s(&node["sizing"], "horizontal").to_string(),
        sizing_v: s(&node["sizing"], "vertical").to_string(),
        arranged: false,
        class_name: String::new(),
        children: node["children"].as_array()
            .map(|cs| cs.iter().map(|c| lower(c, tokens, false, next_id)).collect())
            .unwrap_or_default(),
    }
}

// ---------------------------------------------------------------- semantics

const ACTION_WORDS: &[&str] = &[
    "button", "cta", "send", "pay", "buy", "checkout", "continue", "confirm",
    "submit", "save", "sign in", "sign up", "log in", "get started", "subscribe",
];
const ACTION_LABELS: &[&str] = &[
    "see all", "view all", "show all", "more", "edit", "add", "request",
    "exchange", "top up", "topup", "transfer", "withdraw", "deposit",
];
const ICON_BUTTONS: &[(&str, &str)] = &[
    ("bell", "Notifications"),
    ("notification", "Notifications"),
    ("search", "Search"),
    ("settings", "Settings"),
    ("close", "Close"),
    ("menu", "Menu"),
    ("back", "Back"),
    ("share", "Share"),
    ("favourite", "Favourite"),
    ("favorite", "Favourite"),
    ("like", "Like"),
];
const CHROME_WORDS: &[&str] = &["time", "signal", "wifi", "battery", "status bar", "notch"];

fn humanize(layer: &str) -> String {
    let mut out = layer.replace('-', " ");
    if let Some(first) = out.get_mut(0..1) {
        first.make_ascii_uppercase();
    }
    out
}

/// Frame-wide heading choice: an `h1`–`h6` token in the layer name wins
/// (`features h2` is an h2 however it is sized); otherwise the largest text
/// is the h1 and bold title-ish text at section scale is h2. Exactly one h1
/// survives — later named h1s demote to h2.
fn mark_headings(ir: &mut Ir, max_size: f64, seen_h1: &mut bool) {
    if ir.is_text() && ir.tag == "p" {
        let name = ir.name.to_lowercase();
        let named = name.split(|c: char| !c.is_alphanumeric())
            .find(|w| matches!(*w, "h1" | "h2" | "h3" | "h4" | "h5" | "h6"));
        if let Some(level) = named {
            ir.tag = match level {
                "h1" if !*seen_h1 => { *seen_h1 = true; "h1" }
                "h1" => "h2",
                "h2" => "h2",
                "h3" => "h3",
                "h4" => "h4",
                "h5" => "h5",
                _ => "h6",
            };
        } else if near(ir.font_size, max_size, 0.5) && max_size >= 28.0 && !*seen_h1 {
            *seen_h1 = true;
            ir.tag = "h1";
        } else if ir.font_weight >= 600.0 && ir.font_size >= 17.0
            && name_has(&name, &["title", "heading", "headline"])
        {
            ir.tag = "h2";
        }
    }
    for child in &mut ir.children {
        mark_headings(child, max_size, seen_h1);
    }
}

fn max_font_size(ir: &Ir) -> f64 {
    ir.children.iter().map(max_font_size).fold(
        if ir.is_text() { ir.font_size } else { 0.0 }, f64::max)
}

/// Semantic annotation pass. Rules, in order:
/// - nav text children -> buttons in a `<ul>` (active item = the one whose
///   weight/colour differs from its siblings -> `aria-current="page"`);
///   destinations are unknown, so buttons, never invented hrefs.
/// - text inside an actions container, or action-labelled text -> button.
/// - a wide, short container holding one label (+ background) with an
///   action name -> button; a small square icon container with a known
///   icon name -> icon-only button with `aria-label`.
/// - list children -> `<li>`; decorative shapes, glyphs inside icon boxes,
///   avatars (name text sits beside them) and device chrome -> aria-hidden.
/// - progress/goal bars -> `role=progressbar` with value from fill ratio
///   (or a % in the preceding label).
fn set_extra(ir: &mut Ir, key: &str, value: &str) {
    if let Some(slot) = ir.extra_attrs.iter_mut().find(|(k, _)| k == key) {
        slot.1 = value.to_string();
    } else {
        ir.extra_attrs.push((key.to_string(), value.to_string()));
    }
}

/// Labelled placeholder copy (`[Price placeholder …]`, layer named
/// placeholder): fact the agent must replace, marked in the artefact.
fn is_placeholder(ir: &Ir) -> bool {
    ir.name.to_lowercase().contains("placeholder")
        || ir.text.as_deref().map(|t| {
            let t = t.to_lowercase();
            t.contains('[') && t.contains("placeholder")
        }).unwrap_or(false)
}

fn annotate(ir: &mut Ir, parent_name: &str) {
    let name = ir.name.to_lowercase();
    let parent = parent_name.to_lowercase();

    if ir.root {
        for child in &mut ir.children {
            if name_has(&child.name.to_lowercase(), CHROME_WORDS) {
                child.chrome = true;
            }
        }
    }

    if ir.tag == "nav" {
        // Wrap nav labels in ul > li > button; keep decorations as siblings.
        let mut items: Vec<Ir> = Vec::new();
        let mut rest: Vec<Ir> = Vec::new();
        for mut child in core::mem::take(&mut ir.children) {
            if child.is_text() {
                child.tag = "button";
                items.push(child);
            } else {
                rest.push(child);
            }
        }
        if !items.is_empty() {
            // Active item: uniquely heaviest label.
            let max_w = items.iter().map(|i| i.font_weight).fold(0.0, f64::max);
            let heavy: Vec<usize> = items.iter().enumerate()
                .filter(|(_, i)| near(i.font_weight, max_w, 1.0)).map(|(i, _)| i).collect();
            if heavy.len() == 1 && items.len() > 1 {
                items[heavy[0]].aria_current = true;
            }
            let (x, y) = (items.iter().map(|i| i.x).fold(f64::MAX, f64::min),
                          items.iter().map(|i| i.y).fold(f64::MAX, f64::min));
            let (r, b) = (items.iter().map(|i| i.x + i.w).fold(0.0, f64::max),
                           items.iter().map(|i| i.y + i.h).fold(0.0, f64::max));
            let lis: Vec<Ir> = items.into_iter().map(|mut btn| {
                let mut li = btn.clone();
                li.tag = "li";
                li.layer = String::new();
                li.aria_current = false;
                li.text = None;
                li.fill = None;
                li.x -= x;
                li.y -= y;
                btn.x = 0.0;
                btn.y = 0.0;
                li.children = vec![btn];
                li
            }).collect();
            let mut ul = lis[0].clone();
            ul.tag = "ul";
            ul.layer = "nav-items".to_string();
            ul.name = "Nav items".to_string();
            ul.synthetic = true;
            ul.aria_current = false;
            ul.text = None;
            ul.fill = None;
            ul.x = x; ul.y = y; ul.w = r - x; ul.h = b - y;
            ul.children = lis;
            // Keep visual order: decorations before/after by y.
            let mut children: Vec<Ir> = Vec::new();
            let mut inserted = false;
            for child in rest {
                if !inserted && child.y > y {
                    children.push(ul.clone());
                    inserted = true;
                }
                children.push(child);
            }
            if !inserted {
                children.push(ul);
            }
            ir.children = children;
        }
    }

    if ir.is_text() {
        let label = ir.text.as_deref().unwrap_or_default().trim().to_lowercase();
        let in_actions = name_has(&parent, &["actions", "action bar", "toolbar"]);
        let email_like = label.contains('@') && label.contains('.')
            && !label.contains(' ');
        if email_like || (name.contains("placeholder")
            && name_has(&parent, &["email", "form", "newsletter", "pill"]))
        {
            // Placeholder copy in a form pill is an input, not a paragraph.
            ir.tag = "input";
            set_extra(ir, "type", if email_like || parent.contains("email") {
                "email"
            } else {
                "text"
            });
            set_extra(ir, "name", if parent.contains("email") { "email" } else { "value" });
            if parent.contains("email") {
                set_extra(ir, "autocomplete", "email");
                ir.aria_label = Some("Email address".to_string());
            }
        } else if ir.tag == "p" && name.contains("label") && name_has(&parent, &["email", "form", "pill"]) {
            ir.tag = "label";
        } else if ir.tag == "p" && (name.starts_with("nav ") || name.starts_with("nav-")) {
            ir.tag = "button";
            set_extra(ir, "data-action",
                &format!("nav-{}", kebab(label.trim())));
        } else if ir.tag == "p" && (name.contains("faq q") || name.contains("question")) {
            ir.tag = "button";
            set_extra(ir, "aria-expanded", "false");
            set_extra(ir, "data-action", "faq-toggle");
        } else if ir.tag == "p" && name.contains("toggle") {
            ir.tag = "button";
            set_extra(ir, "role", "switch");
            set_extra(ir, "aria-checked", "false");
            set_extra(ir, "data-action", &ir.layer.clone());
        } else if ir.tag == "p" && (name.contains("carousel") || name.contains("arrows")) {
            ir.tag = "button";
            ir.aria_label = Some("Previous and next".to_string());
            set_extra(ir, "data-action", "carousel");
        } else if ir.tag == "p" && (name.contains("burger") || name.contains("hamburger")) {
            ir.tag = "button";
            ir.aria_label = Some("Menu".to_string());
            set_extra(ir, "aria-expanded", "false");
            set_extra(ir, "data-action", "menu");
        } else if ir.tag == "p" && (in_actions
            || name.contains("link")
            || name_has(&name, ACTION_LABELS)
            || ACTION_LABELS.iter().any(|a| label == *a || label.ends_with(a)))
        {
            ir.tag = "button";
            if name.contains("link") {
                set_extra(ir, "data-action", &ir.layer.clone());
            }
        }
        if name.contains("chevron") || name_has(&parent, &["icon"]) {
            ir.aria_hidden = true;
        }
        if is_placeholder(ir) && ir.tag != "input" {
            set_extra(ir, "data-placeholder", "true");
        }
    } else if !ir.root && !ir.children.is_empty() {
        let text_children = ir.children.iter().filter(|c| c.is_text()).count();
        let shape_children = ir.children.iter().filter(|c| c.is_shape()).count();
        // A button is a small labelled control. A wide/tall container named
        // "CTA band" is a section, however action-y its name sounds.
        let button_sized = ir.h <= 96.0 && ir.w <= 640.0 && ir.children.len() <= 3
            && !ir.children.iter().any(|c| matches!(c.tag, "h1" | "h2" | "h3"));
        if button_sized && (name_has(&name, &["button", "cta", "tab "])
            || (text_children == 1 && ir.children.len() <= 2
                && ir.w >= 120.0 && (36.0..=72.0).contains(&ir.h)
                && name_has(&name, ACTION_WORDS)))
        {
            ir.tag = "button";
            if name.contains("tab") {
                set_extra(ir, "role", "tab");
                set_extra(ir, "aria-selected", "false");
                set_extra(ir, "data-action", &ir.layer.clone());
            }
        }
        if is_placeholder(ir) {
            set_extra(ir, "data-placeholder", "true");
        } else if ir.w <= 64.0 && ir.h <= 64.0 && near(ir.w, ir.h, 8.0)
            && text_children == 0 && shape_children >= 1
        {
            if let Some((_, label)) = ICON_BUTTONS.iter().find(|(k, _)| name.contains(k)) {
                ir.tag = "button";
                ir.aria_label = Some(label.to_string());
                for child in &mut ir.children {
                    child.aria_hidden = true;
                }
            }
        }
        if name_has(&name, &["avatar"]) {
            ir.aria_hidden = true;
        }
        if name_has(&name, &["progress", "goal bar", "progress bar"]) {
            ir.progress = Some((0, humanize(&ir.layer)));
        }
        if ir.tag == "form" {
            // A form pill whose only field is a label layer is an input
            // with that label as placeholder (common in RTL pills).
            let has_input = ir.children.iter().any(|c| c.tag == "input"
                || c.text.as_deref().map(|t| t.contains('@')).unwrap_or(false));
            if !has_input {
                for child in &mut ir.children {
                    if child.is_text() && child.name.to_lowercase().contains("label") {
                        child.tag = "input";
                        set_extra(child, "type", "email");
                        set_extra(child, "name", "email");
                        set_extra(child, "autocomplete", "email");
                        child.aria_label = child.text.clone();
                    }
                }
            }
        }
    }

    if ir.tag == "ul" {
        for child in &mut ir.children {
            if child.tag == "div" || child.tag == "section" {
                child.tag = "li";
            }
        }
    }
    if ir.is_shape() && !ir.root {
        ir.aria_hidden = true;
    }
    let my_name = ir.name.clone();
    for child in &mut ir.children {
        annotate(child, &my_name);
    }
    if ir.tag == "form" {
        for child in &mut ir.children {
            if child.tag == "button" {
                set_extra(child, "type", "submit");
            }
        }
    }
    // Headings inside articles sit under the section h2.
    if ir.tag == "article" {
        for child in &mut ir.children {
            if child.tag == "h2" {
                child.tag = "h3";
            }
        }
    }
    // Active tab: the one whose fill differs from its tab siblings.
    let tabs: Vec<usize> = ir.children.iter().enumerate()
        .filter(|(_, c)| c.extra_attrs.iter().any(|(k, v)| k == "role" && v == "tab"))
        .map(|(i, _)| i).collect();
    if tabs.len() > 1 {
        let fills: Vec<String> = tabs.iter().map(|&i| {
            ir.children[i].fill.as_ref()
                .or_else(|| ir.children[i].children.first()
                    .and_then(|c| c.fill.as_ref()))
                .map(|f| f.css()).unwrap_or_default()
        }).collect();
        for (pos, &i) in tabs.iter().enumerate() {
            if fills.iter().filter(|f| **f == fills[pos]).count() == 1 {
                set_extra(&mut ir.children[i], "aria-selected", "true");
            }
        }
    }
    // Progress label/value from a preceding sibling label containing a %.
    for i in 1..ir.children.len() {
        if ir.children[i].progress.is_some() {
            if let Some(prev) = ir.children[i - 1].text.clone() {
                if let Some(pct) = prev.split('%').next()
                    .and_then(|head| head.rsplit(|c: char| !c.is_ascii_digit()).next())
                    .and_then(|n| n.parse::<i64>().ok())
                {
                    ir.children[i].progress = Some((pct, prev));
                }
            }
        }
    }
}

// ---------------------------------------------------------------- layout

/// Absorb a full-bleed background child into its container (the classic
/// "bg rectangle" layer): fill/stroke/radius move up, the div disappears.
fn absorb_bg(ir: &mut Ir) {
    if ir.children.is_empty() || ir.progress.is_some() {
        return;
    }
    let bg = &ir.children[0];
    let covers = bg.is_shape() && bg.x <= 1.0 && bg.y <= 1.0
        && bg.w >= ir.w - 2.0 && bg.h >= ir.h - 2.0
        && (bg.fill.is_some() || bg.stroke.is_some());
    if !covers {
        return;
    }
    let bg = ir.children.remove(0);
    if ir.fill.is_none() {
        ir.fill = bg.fill;
    }
    if ir.stroke.is_none() {
        ir.stroke = bg.stroke;
    }
    if bg.ellipse {
        ir.radius = ir.radius.max(bg.w.min(bg.h) / 2.0);
    } else if ir.radius <= 0.0 {
        ir.radius = bg.radius;
    }
}


/// Count shape leaves in a subtree (scene/artwork detection).
fn shape_count(ir: &Ir) -> usize {
    (if ir.is_shape() { 1 } else { 0 })
        + ir.children.iter().map(shape_count).sum::<usize>()
}
fn has_text(ir: &Ir) -> bool {
    ir.is_text() || ir.children.iter().any(has_text)
}

/// Collapse scene/artwork subtrees to one asset placeholder. A layer named
/// `Scene · dashboard.svg` (or any `*.svg`/`*.png` name, or a text-free
/// drawing of 10+ shapes) is an asset the agent will drop in as a file;
/// emitting its 45 absolute shape divs only creates deletion work. The
/// placeholder keeps the exact design box, radius and background, carries
/// `data-asset`, and is `role=img` with a label — or aria-hidden when a
/// neighbouring label already names it (glyph/avatar scenes).
fn collapse_scenes(ir: &mut Ir) {
    if !ir.root && !ir.children.is_empty() {
        let name = ir.name.to_lowercase();
        let asset_name = ir.name.rsplit(['·', '/']).next().unwrap_or_default().trim().to_string();
        let named_scene = name.starts_with("scene")
            || [".svg", ".png", ".jpg", ".jpeg", ".webp", ".avif"]
                .iter().any(|ext| name.ends_with(ext));
        let drawing = !has_text(ir) && shape_count(ir) >= 10 && ir.w >= 48.0;
        if named_scene || drawing {
            absorb_bg(ir);
            ir.asset = Some(if named_scene && asset_name.contains('.') {
                asset_name.to_string()
            } else {
                format!("{}.svg", ir.layer)
            });
            ir.children.clear();
            ir.tag = "figure";
            ir.layout = Layout::None;
            ir.arranged = true;
            if name_has(&name, &["avatar", "glyph", "icon", "logo", "mark"]) {
                ir.aria_hidden = true;
            } else {
                let label = humanize(&kebab(
                    asset_name.rsplit_once('.').map(|(stem, _)| stem)
                        .unwrap_or(&asset_name)));
                ir.aria_label = Some(label);
                set_extra(ir, "role", "img");
            }
            return;
        }
    }
    for child in &mut ir.children {
        collapse_scenes(child);
    }
}

/// Wrap a flat page frame in landmarks/sections. Page designs are usually
/// one flat child list (nav labels, h1, cards, h2, …); without structure
/// the agent hand-wraps header/hero/sections/footer before anything else.
/// Splits at the h1 (header above it, nav labels become a nav list), at
/// each h2 or band rectangle (named section), and trailing footer layers.
/// Structured frames (app screens with real containers) are left alone:
/// this only fires with 2+ direct-child h2s or nav labels + an h1.
fn wrap_landmarks(root: &mut Ir) {
    let h2s = root.children.iter().filter(|c| c.tag == "h2").count();
    let navs = root.children.iter()
        .filter(|c| c.extra_attrs.iter().any(|(k, v)| k == "data-action"
            && v.starts_with("nav-")))
        .count();
    let has_h1 = root.children.iter().any(|c| c.tag == "h1");
    if root.children.len() < 8 || !(h2s >= 2 || (navs >= 2 && has_h1)) {
        return;
    }
    let children = core::mem::take(&mut root.children);
    let mut groups: Vec<(String, String, Vec<Ir>, Option<(Fill, f64, f64)>)> = Vec::new();
    // (tag, layer, children, band fill)
    let h1_y = children.iter().find(|c| c.tag == "h1").map(|c| c.y);
    let mut current: Option<(String, String, Vec<Ir>, Option<(Fill, f64, f64)>)> = None;
    let push = |groups: &mut Vec<(String, String, Vec<Ir>, Option<(Fill, f64, f64)>)>,
                    current: &mut Option<(String, String, Vec<Ir>, Option<(Fill, f64, f64)>)>| {
        if let Some(group) = current.take() {
            if !group.2.is_empty() {
                groups.push(group);
            }
        }
    };
    for child in children {
        let name = child.name.to_lowercase();
        let is_band = child.is_shape() && child.w >= root.w - 2.0 && child.h >= 120.0
            && child.fill.is_some();
        let footerish = name.starts_with("footer");
        if footerish && current.as_ref().map(|g| g.0.as_str()) != Some("footer") {
            push(&mut groups, &mut current);
            current = Some(("footer".into(), "footer".into(), vec![child], None));
            continue;
        }
        if child.tag == "section" && child.w >= root.w - 2.0
            && child.children.iter().any(|c| c.tag == "h2")
        {
            push(&mut groups, &mut current);
            let layer = child.layer.trim_end_matches("-band").to_string();
            groups.push(("section".into(), layer, vec![child], None));
            continue;
        }
        if is_band {
            // Background band: opens a section and becomes its fill.
            push(&mut groups, &mut current);
            let layer = child.layer.trim_end_matches("-band").to_string();
            current = Some(("section".into(), layer, Vec::new(),
                child.fill.clone().map(|fill| (fill, child.y, child.h))));
            continue;
        }
        if child.tag == "h2" {
            let layer = child.layer.trim_end_matches("-h2").to_string();
            let in_band_section = current.as_ref()
                .map(|g| g.0 == "section" && g.2.is_empty()).unwrap_or(false);
            if !in_band_section {
                push(&mut groups, &mut current);
                current = Some(("section".into(), layer, Vec::new(), None));
            } else if let Some(group) = &mut current {
                group.1 = layer;
            }
        }
        if current.is_none() {
            let header = h1_y.map(|y| child.y + child.h <= y + 1.0).unwrap_or(false);
            current = Some(if header {
                ("header".into(), "header".into(), Vec::new(), None)
            } else {
                ("section".into(), "hero".into(), Vec::new(), None)
            });
        } else if current.as_ref().map(|g| g.0.as_str()) == Some("header")
            && h1_y.map(|y| child.y >= y - 1.0).unwrap_or(false)
        {
            push(&mut groups, &mut current);
            current = Some(("section".into(), "hero".into(), Vec::new(), None));
        }
        if let Some(group) = &mut current {
            group.2.push(child);
        }
    }
    push(&mut groups, &mut current);
    if groups.len() < 2 {
        // Nothing gained; restore flat children.
        root.children = groups.into_iter().flat_map(|g| g.2).collect();
        return;
    }
    root.children = groups.into_iter().map(|(tag, layer, mut items, band_fill)| {
        // Header: nav labels become nav > ul > li > button.
        if tag == "header" {
            let (nav_items, rest): (Vec<Ir>, Vec<Ir>) = items.into_iter().partition(|c| {
                c.extra_attrs.iter().any(|(k, v)| k == "data-action"
                    && v.starts_with("nav-"))
            });
            items = rest;
            if nav_items.len() >= 2 {
                let (nx, ny) = (nav_items.iter().map(|i| i.x).fold(f64::MAX, f64::min),
                                nav_items.iter().map(|i| i.y).fold(f64::MAX, f64::min));
                let (nr, nb) = (nav_items.iter().map(|i| i.x + i.w).fold(0.0, f64::max),
                                nav_items.iter().map(|i| i.y + i.h).fold(0.0, f64::max));
                let lis: Vec<Ir> = nav_items.into_iter().map(|mut btn| {
                    let mut li = btn.clone();
                    li.tag = "li";
                    li.layer = String::new();
                    li.text = None;
                    li.fill = None;
                    li.extra_attrs.clear();
                    li.x = btn.x - nx;
                    li.y = btn.y - ny;
                    btn.x = 0.0;
                    btn.y = 0.0;
                    li.children = vec![btn];
                    li
                }).collect();
                let mut ul = lis[0].clone();
                ul.tag = "ul";
                ul.layer = "nav-items".to_string();
                ul.name = "Nav items".to_string();
                ul.synthetic = true;
                ul.text = None;
                ul.fill = None;
                ul.extra_attrs.clear();
                ul.x = 0.0; ul.y = 0.0; ul.w = nr - nx; ul.h = nb - ny;
                ul.children = lis;
                let mut nav = ul.clone();
                nav.tag = "nav";
                nav.layer = "nav".to_string();
                nav.name = "Nav".to_string();
                nav.synthetic = true;
                nav.x = nx; nav.y = ny; nav.w = nr - nx; nav.h = nb - ny;
                nav.children = vec![ul];
                items.push(nav);
                items.sort_by(|a, b| a.x.partial_cmp(&b.x)
                    .unwrap_or(core::cmp::Ordering::Equal));
            } else {
                items.extend(nav_items);
            }
        }
        if items.len() == 1 && items[0].tag == "section" {
            let mut node = items.remove(0);
            node.layer = layer;
            return node;
        }
        let items_y = items.iter().map(|i| i.y).fold(f64::MAX, f64::min);
        let bottom = items.iter().map(|i| i.y + i.h).fold(0.0, f64::max);
        let y = band_fill.as_ref().map(|(_, band_y, _)| *band_y).unwrap_or(items_y);
        for item in &mut items {
            item.y -= y;
        }
        let mut node = items[0].clone();
        node.tag = match tag.as_str() {
            "header" => "header",
            "footer" => "footer",
            _ => "section",
        };
        node.layer = layer.clone();
        node.name = humanize(&layer);
        node.text = None;
        node.fill = band_fill.as_ref().map(|(fill, _, _)| fill.clone());
        node.fg = None;
        node.stroke = None;
        node.border_top = None;
        node.radius = 0.0;
        node.clip = false;
        node.synthetic = true;
        node.chrome = false;
        node.aria_hidden = false;
        node.aria_label = None;
        node.aria_current = false;
        node.progress = None;
        node.asset = None;
        node.extra_attrs.clear();
        node.layout = Layout::None;
        node.layout_hint = None;
        node.arranged = false;
        node.root = false;
        node.x = 0.0;
        node.y = y;
        node.w = root.w;
        node.h = band_fill.as_ref().map(|(_, _, band_h)| *band_h)
            .unwrap_or(0.0).max(bottom - y);
        node.children = items;
        node
    }).collect();
}

/// Extract true overlays before flow inference:
/// - a hairline across the top edge becomes `border-top` (nav rule);
/// - edge decorations (indicators, row dividers) stay absolute;
/// - a child contained in a sibling shape (glyph in icon box, progress
///   fill in track) becomes that shape's content.
fn extract_overlays(ir: &mut Ir) {
    // Top hairline -> border-top.
    if let Some(pos) = ir.children.iter().position(|c| {
        c.is_shape() && c.h <= 2.0 && c.y <= 1.0 && c.w >= ir.w - 2.0 && c.fill.is_some()
    }) {
        let line = ir.children.remove(pos);
        if let Some(Fill::Solid(colour)) = line.fill {
            ir.border_top = Some((line.h.max(1.0), colour));
        }
    }
    // Contained child -> content of the containing shape.
    let mut i = 0;
    while i < ir.children.len() {
        let a = &ir.children[i];
        let host = ir.children.iter().enumerate().position(|(j, b)| {
            j != i && !b.is_text() && b.children.is_empty()
                && a.w * a.h < b.w * b.h
                && a.x >= b.x - 1.0 && a.y >= b.y - 1.0
                && a.x + a.w <= b.x + b.w + 1.0 && a.y + a.h <= b.y + b.h + 1.0
                && (a.is_text() || a.is_shape())
        });
        if let Some(j) = host {
            let mut child = ir.children.remove(i);
            let host_idx = if j > i { j - 1 } else { j };
            let host = &mut ir.children[host_idx];
            host.aria_hidden = true;
            if child.is_text() {
                child.aria_hidden = true;
                child.place = Place::flow();
                host.layout = Layout::Flex {
                    dir: Dir::Row, gap: 0.0, pad: [0.0; 4],
                    align: Align::Center, justify: Align::Center, wrap: false,
                };
            } else {
                let pct = if host.w > 0.0 { child.w / host.w * 100.0 } else { 100.0 };
                if ir.progress.is_some() {
                    if let Some((value, _)) = &mut ir.progress {
                        if *value == 0 {
                            *value = pct.round() as i64;
                        }
                    }
                }
                child.aria_hidden = true;
                let mut place = Place::flow();
                if let Place::Flow { w, .. } = &mut place {
                    *w = Size::Pct((pct * 10.0).round() / 10.0);
                }
                child.place = place;
                host.layout = Layout::Flex {
                    dir: Dir::Row, gap: 0.0, pad: [0.0; 4],
                    align: Align::Stretch, justify: Align::Start, wrap: false,
                };
                if host.radius > 0.0 {
                    host.clip = true;
                }
            }
            host.arranged = true;
            host.children.push(child);
        } else {
            i += 1;
        }
    }
    // Edge decorations stay absolute at their design position.
    for child in &mut ir.children {
        let edge = child.is_shape()
            && ((child.h <= 3.0 && (child.y <= 1.0 || child.y + child.h >= ir.h - 1.0))
                || (child.w <= 3.0 && (child.x <= 1.0 || child.x + child.w >= ir.w - 1.0)));
        if edge && child.w < ir.w - 2.0 {
            child.place = Place::Absolute {
                x: child.x, y: child.y,
                w: Size::Fixed(child.w), h: Size::Fixed(child.h),
                right: if child.x + child.w >= ir.w - 1.0 && child.x > 0.0 {
                    Some(0.0)
                } else {
                    None
                },
                bottom: None,
            };
        }
    }
}

struct Band {
    items: Vec<Ir>,
    /// Main-axis start/end (design coordinates), cross-axis bounds.
    start: f64,
    end: f64,
    cross_start: f64,
    cross_end: f64,
}

/// Group children into bands along an axis. A child joins the current band
/// while it starts above the band's bottom (4px tolerance, so rows that
/// overlap by a divider's width still split). Text uses effective bounds.
fn bands(children: Vec<Ir>, vertical: bool) -> Vec<Band> {
    let mut sorted = children;
    sorted.sort_by(|a, b| {
        let (ka, kb) = if vertical { (a.y, b.y) } else { (a.eff_x(), b.eff_x()) };
        ka.partial_cmp(&kb).unwrap_or(core::cmp::Ordering::Equal)
    });
    let mut out: Vec<Band> = Vec::new();
    for child in sorted {
        let (start, end, cross_start, cross_end) = if vertical {
            (child.y, child.y + child.h, child.x, child.x + child.w)
        } else {
            (child.eff_x(), child.eff_right(), child.y, child.y + child.h)
        };
        match out.last_mut() {
            Some(band) if start < band.end - 4.0 => {
                band.end = band.end.max(end);
                band.cross_start = band.cross_start.min(cross_start);
                band.cross_end = band.cross_end.max(cross_end);
                band.items.push(child);
            }
            _ => out.push(Band {
                items: vec![child], start, end, cross_start, cross_end,
            }),
        }
    }
    out
}

fn synthetic(items: Vec<Ir>, layout: Layout, x: f64, y: f64, w: f64, h: f64) -> Ir {
    let mut node = items[0].clone();
    node.tag = "div";
    node.layer = String::new();
    node.name = String::new();
    node.text = None;
    node.fill = None;
    node.fg = None;
    node.stroke = None;
    node.border_top = None;
    node.radius = 0.0;
    node.clip = false;
    node.synthetic = true;
    node.chrome = items.iter().all(|i| i.chrome);
    node.aria_hidden = node.chrome;
    node.aria_label = None;
    node.aria_current = false;
    node.progress = None;
    node.asset = None;
    node.extra_attrs.clear();
    node.layout = layout;
    node.layout_hint = None;
    node.arranged = true;
    node.x = x;
    node.y = y;
    node.w = w;
    node.h = h;
    node.children = items;
    node
}

/// Height a flow-placed container should claim: design height as a minimum
/// for panels/bars/buttons (content may grow), auto for plain groups.
fn container_height(ir: &Ir) -> Size {
    if ir.is_shape() {
        Size::Fixed(ir.h)
    } else if ir.is_text() {
        Size::Auto
    } else if ir.arranged && ir.children.len() == 1 {
        // Icon box / progress track hosting one contained child: fixed size.
        Size::Fixed(ir.h)
    } else if ir.clip || matches!(ir.tag, "section" | "article" | "figure" | "form" | "nav" | "ul" | "button" | "header" | "footer") {
        Size::Min(ir.h)
    } else {
        Size::Auto
    }
}

/// XY-cut grouping: split children into horizontal bands (a column) or
/// vertical bands (a row), recursing into multi-child bands. Gaps and
/// insets are preserved exactly as padding/margins; widths stretch or grow
/// where the design box is wider than its content. Children that overlap
/// on both axes (icon drawings) fall back to absolute positioning.
/// `rect` is (x, y, w, h) of the containing box in child coordinates.
fn group(children: Vec<Ir>, rect: (f64, f64, f64, f64), depth: usize) -> (Layout, Vec<Ir>) {
    let (rx, ry, rw, rh) = rect;
    if children.len() == 1 {
        let mut child = children.into_iter().next().unwrap();
        let pad = [
            (child.y - ry).max(0.0),
            (rx + rw - (child.x + child.w)).max(0.0),
            (ry + rh - (child.y + child.h)).max(0.0),
            (child.x - rx).max(0.0),
        ];
        let mut place = Place::flow();
        if let Place::Flow { w, h, align_self, shrink0, .. } = &mut place {
            *h = container_height(&child);
            if child.is_shape() && child.w < rw - pad[1] - pad[3] - 2.0 {
                *w = Size::Fixed(child.w);
                *shrink0 = true;
                if near(pad[1], pad[3], 2.0) && pad[3] > 8.0 {
                    *align_self = Some(Align::Center);
                }
            }
        }
        child.place = place;
        return (Layout::Flex {
            dir: Dir::Column, gap: 0.0, pad,
            align: Align::Stretch, justify: Align::Start, wrap: false,
        }, vec![child]);
    }

    let h_bands = bands(children.clone(), true);
    let v_bands = bands(children, false);
    if depth > 8 || (h_bands.len() <= 1 && v_bands.len() <= 1) {
        // Overlap on both axes: keep design coordinates.
        let placed = h_bands.into_iter().flat_map(|b| b.items).map(|mut child| {
            child.place = Place::Absolute {
                x: child.x - rx, y: child.y - ry,
                w: Size::Fixed(child.w),
                h: if child.is_text() { Size::Auto } else { Size::Fixed(child.h) },
                right: None, bottom: None,
            };
            child
        }).collect();
        return (Layout::Absolute, placed);
    }

    if h_bands.len() > 1 && h_bands.len() >= v_bands.len() {
        // Column of horizontal bands.
        let mut items: Vec<Ir> = Vec::new();
        let mut band_geo: Vec<(f64, f64, f64, f64)> = Vec::new(); // x, y, right, bottom
        for band in h_bands {
            let (bx, by) = (band.cross_start, band.start);
            let (bw, bh) = (band.cross_end - bx, band.end - by);
            band_geo.push((bx, by, band.cross_end, band.end));
            if band.items.len() == 1 {
                items.push(band.items.into_iter().next().unwrap());
            } else {
                let (layout, grouped) = group(band.items, (bx, by, bw, bh), depth + 1);
                items.push(synthetic(grouped, layout, bx, by, bw, bh));
            }
        }
        let pad_top = (band_geo[0].1 - ry).max(0.0);
        let pad_bottom = (ry + rh - band_geo[band_geo.len() - 1].3).max(0.0);
        let mls: Vec<f64> = band_geo.iter().map(|g| g.0 - rx).collect();
        let mrs: Vec<f64> = band_geo.iter().map(|g| rx + rw - g.2).collect();
        let common_ml = mls.iter().all(|m| near(*m, mls[0], 1.0)) && mls[0] > 0.0;
        let pad_left = if common_ml { mls[0] } else { 0.0 };
        // Symmetric padding is the design intent when the left inset is common.
        let pad_right = if common_ml {
            pad_left
        } else if mrs.iter().all(|m| near(*m, mrs[0], 1.0)) && mrs[0] > 0.0 {
            mrs[0]
        } else {
            0.0
        };
        let mut prev_bottom: Option<f64> = None;
        for i in 0..items.len() {
            let (_, by, _, bottom) = band_geo[i];
            let mut mt = match prev_bottom {
                None => 0.0,
                Some(prev) => by - prev,
            };
            if mt < 0.0 {
                // Overlapping rows (divider overlap): previous row's height
                // becomes the row step so the stack stays in flow.
                if i > 0 {
                    let prev_h = items[i - 1].h + mt;
                    if let Place::Flow { h, .. } = &mut items[i - 1].place {
                        *h = Size::Fixed(prev_h.max(0.0));
                    }
                    items[i - 1].clip = false;
                }
                mt = 0.0;
            }
            let ml = (mls[i] - pad_left).max(0.0);
            let avail = rw - pad_left - pad_right - ml;
            // Symmetric large insets are a centred max-width column, not
            // fixed margins that overflow a narrow viewport.
            let centred = ml > 40.0 && near(mls[i], mrs[i], 2.0)
                && !items[i].is_shape();
            let mut place = Place::flow();
            if let Place::Flow { mt: pmt, ml: pml, mr, centered, w, h, align_self, shrink0, .. } = &mut place {
                *pmt = mt;
                *pml = if centred { 0.0 } else { ml };
                *centered = centred;
                if centred {
                    *w = Size::Fixed(items[i].w);
                }
                *h = container_height(&items[i]);
                if bottom > ry + rh + 1.0 && !items[i].is_text() && !items[i].is_shape() {
                    *h = Size::Fixed((ry + rh - by).max(0.0));
                    items[i].clip = false;
                }
                if items[i].is_shape() && items[i].w < avail * 0.9 {
                    *w = Size::Fixed(items[i].w);
                    *shrink0 = true;
                    if near(mls[i], mrs[i], 2.0) && mls[i] > 8.0 {
                        *align_self = Some(Align::Center);
                        *pml = 0.0;
                    }
                } else if !items[i].synthetic && items[i].children.len() > 0 && items[i].w <= 64.0
                    && items[i].w < avail * 0.5
                {
                    *w = Size::Fixed(items[i].w);
                    *shrink0 = true;
                } else if !items[i].is_text() && !centred {
                    *mr = (mrs[i] - pad_right).max(0.0);
                }
            }
            items[i].place = place;
            prev_bottom = Some(bottom);
        }
        (Layout::Flex {
            dir: Dir::Column, gap: 0.0,
            pad: [pad_top, pad_right, pad_bottom, pad_left],
            align: Align::Stretch, justify: Align::Start, wrap: false,
        }, items)
    } else {
        // Row of vertical bands.
        let mut items: Vec<Ir> = Vec::new();
        let mut band_geo: Vec<(f64, f64, f64, f64)> = Vec::new(); // x, y, right, bottom
        for band in v_bands {
            let (bx, by) = (band.items.iter().map(|i| i.x).fold(f64::MAX, f64::min),
                            band.cross_start);
            let right = band.items.iter().map(|i| i.x + i.w).fold(0.0, f64::max);
            let bottom = band.cross_end;
            let (bw, bh) = (right - bx, bottom - by);
            band_geo.push((bx, by, right, bottom));
            if band.items.len() == 1 {
                items.push(band.items.into_iter().next().unwrap());
            } else {
                let (layout, grouped) = group(band.items, (bx, by, bw, bh), depth + 1);
                items.push(synthetic(grouped, layout, bx, by, bw, bh));
            }
        }
        let band_y = band_geo.iter().map(|g| g.1).fold(f64::MAX, f64::min);
        let band_bottom = band_geo.iter().map(|g| g.3).fold(0.0, f64::max);
        let has_buttons = items.iter().any(|i| i.tag == "button");
        let stretch_buttons = has_buttons && rh >= 44.0;
        let pad_left = (band_geo[0].0 - rx).max(0.0);
        let pad_right = (rx + rw - band_geo[band_geo.len() - 1].2).max(0.0);
        let (pad_top, pad_bottom) = if stretch_buttons {
            (0.0, 0.0)
        } else {
            ((band_y - ry).max(0.0), (ry + rh - band_bottom).max(0.0))
        };
        // Gaps between bands, from real boxes.
        let mut gaps: Vec<f64> = vec![0.0; items.len()];
        for i in 1..items.len() {
            gaps[i] = band_geo[i].0 - band_geo[i - 1].2;
        }
        // Grow candidates: text boxes wider than their copy, text columns,
        // nav list items. Equal-width candidates all grow (equal columns);
        // otherwise the leftmost grows. A large gap also grows its left item.
        let candidate = |item: &Ir| -> bool {
            (item.is_text() && item.eff_w() < item.w * 0.8)
                || (item.synthetic && item.children.iter().any(|c| c.is_text()))
                || (item.tag == "li" && has_button(item))
        };
        let cands: Vec<usize> = items.iter().enumerate()
            .filter(|(_, i)| candidate(i)).map(|(i, _)| i).collect();
        let equal_cands = cands.len() > 1
            && cands.iter().all(|&i| near(items[i].w, items[cands[0]].w, 2.0));
        let mut grow: Vec<bool> = vec![false; items.len()];
        if equal_cands {
            for &i in &cands {
                grow[i] = true;
            }
        } else if let Some(&first) = cands.first() {
            grow[first] = true;
        }
        for i in 1..items.len() {
            if gaps[i] > 32.0 && !items[i - 1].is_shape() {
                grow[i - 1] = true;
                gaps[i] = 16.0;
            }
        }
        // Uniform gaps become the container gap.
        let uniform_gap = items.len() > 1
            && gaps[1..].iter().all(|g| near(*g, gaps[1], 0.5)) && gaps[1] > 0.0;
        for (i, item) in items.iter_mut().enumerate() {
            let mut place = Place::flow();
            if let Place::Flow { mt, ml, w, h, grow: g, shrink0, align_self, .. } = &mut place {
                *g = grow[i];
                *h = container_height(item);
                if item.is_shape() || (!grow[i] && !item.is_text() && !item.synthetic) {
                    *w = Size::Fixed(item.w);
                    *shrink0 = true;
                }
                if i > 0 && !uniform_gap {
                    *ml = if gaps[i] >= 0.0 {
                        gaps[i]
                    } else if grow[i - 1] && gaps[i] < -16.0 {
                        8.0
                    } else {
                        0.0
                    };
                }
                if stretch_buttons && item.tag == "button" {
                    *align_self = Some(Align::Stretch);
                } else if stretch_buttons {
                    *mt = (item.y - ry).max(0.0);
                    *align_self = Some(Align::Start);
                } else {
                    let offset = item.y - band_y;
                    let centre_offset = (band_bottom - band_y - item.h) / 2.0;
                    if item.h < band_bottom - band_y - 2.0 && near(offset, centre_offset, 1.0) {
                        *align_self = Some(Align::Center);
                    } else {
                        *mt = offset.max(0.0);
                    }
                }
            }
            item.place = place;
        }
        // Card rows wrap on narrow viewports instead of overflowing.
        let wrap = items.len() >= 3
            && items.iter().all(|i| i.w >= 180.0)
            && band_geo[band_geo.len() - 1].2 - band_geo[0].0 > 720.0;
        (Layout::Flex {
            dir: Dir::Row,
            gap: if uniform_gap { gaps[1] } else { 0.0 },
            pad: [pad_top, pad_right, pad_bottom, pad_left],
            align: Align::Start, justify: Align::Start, wrap,
        }, items)
    }
}

fn align_of(value: &str) -> Align {
    match value {
        "center" => Align::Center,
        "max" | "end" => Align::End,
        "spaceBetween" | "spaceAround" | "spaceEvenly" => Align::Start,
        _ => Align::Start,
    }
}

/// Auto-layout props -> flex/grid, honouring gap, padding [top,right,bottom,
/// left], main/cross alignment, wrap, and fill sizing on children.
fn auto_layout(ir: &mut Ir, hint: &Value) -> bool {
    let mode = s(hint, "mode");
    if mode != "vertical" && mode != "horizontal" && mode != "grid" {
        return false;
    }
    let pad_arr = hint["padding"].as_array();
    let pad = [0, 1, 2, 3].map(|i| pad_arr
        .and_then(|a| a.get(i)).and_then(|v| v.as_f64()).unwrap_or(0.0));
    let gap = f(hint, "gap");
    if mode == "grid" {
        let cols = hint["gridColumns"].as_u64().unwrap_or(2).max(1) as usize;
        ir.layout = Layout::Grid { cols, gap, cross_gap: f(hint, "crossGap"), pad };
        for child in &mut ir.children {
            let mut place = Place::flow();
            if let Place::Flow { h, .. } = &mut place {
                *h = container_height(child);
            }
            child.place = place;
        }
        return true;
    }
    let dir = if mode == "vertical" { Dir::Column } else { Dir::Row };
    let justify = align_of(s(hint, "mainAlign"));
    let align = match s(hint, "crossAlign") {
        "center" => Align::Center,
        "max" | "end" => Align::End,
        "baseline" => Align::Start,
        _ => Align::Stretch,
    };
    ir.layout = Layout::Flex {
        dir, gap: if s(hint, "mainAlign").starts_with("space") { 0.0 } else { gap },
        pad, align, justify,
        wrap: hint["wrap"].as_bool() == Some(true),
    };
    let content_w = ir.w - pad[1] - pad[3];
    for child in &mut ir.children {
        let mut place = Place::flow();
        if let Place::Flow { w, h, grow, shrink0, .. } = &mut place {
            *h = container_height(child);
            match dir {
                Dir::Column => {
                    if child.sizing_v.contains("fill") {
                        *grow = true;
                    }
                    if child.is_shape() && child.w < content_w - 2.0
                        && !child.sizing_h.contains("fill")
                    {
                        *w = Size::Fixed(child.w);
                        *shrink0 = true;
                    }
                }
                Dir::Row => {
                    if child.sizing_h.contains("fill") {
                        *grow = true;
                    } else if !child.is_text() {
                        *w = Size::Fixed(child.w);
                        *shrink0 = true;
                    }
                }
            }
        }
        child.place = place;
    }
    true
}

fn arrange(ir: &mut Ir) {
    if ir.children.is_empty() {
        return;
    }
    absorb_bg(ir);
    ir.children.retain(|c| !(c.children.is_empty() && c.text.is_none()
        && (c.w <= 0.5 || c.h <= 0.5)));
    if ir.children.is_empty() {
        return;
    }
    // Flatten a button holding one label: text styles move onto the button.
    if ir.tag == "button" && ir.children.len() == 1 && ir.children[0].is_text() {
        let label = ir.children.remove(0);
        ir.text = label.text;
        ir.fg = label.fill.and_then(|fill| fill.solid().cloned());
        ir.font_family = label.font_family;
        ir.font_size = label.font_size;
        ir.font_weight = label.font_weight;
        ir.line_height = label.line_height;
        ir.text_align = label.text_align;
        ir.layout = Layout::Flex {
            dir: Dir::Row, gap: 0.0, pad: [0.0, 16.0, 0.0, 16.0],
            align: Align::Center, justify: Align::Center, wrap: false,
        };
        ir.arranged = true;
        return;
    }
    extract_overlays(ir);
    if !ir.arranged {
        let hint = ir.layout_hint.clone();
        let used_hint = hint.as_ref().map(|h| auto_layout(ir, h)).unwrap_or(false);
        if !used_hint {
            let (absolute, flow): (Vec<Ir>, Vec<Ir>) = core::mem::take(&mut ir.children)
                .into_iter().partition(|c| c.place.is_absolute());
            if flow.is_empty() {
                ir.layout = Layout::Absolute;
                ir.children = absolute;
            } else {
                let (layout, grouped) = group(flow, (0.0, 0.0, ir.w, ir.h), 0);
                ir.layout = layout;
                ir.children = grouped;
                ir.children.extend(absolute);
            }
        }
    }
    // Root: a trailing nav/footer sticks to the bottom of taller viewports.
    if ir.root {
        if let Some(last) = ir.children.iter_mut().rev()
            .find(|c| !c.place.is_absolute())
        {
            if matches!(last.tag, "nav" | "footer") {
                if let Place::Flow { mt, mt_auto, .. } = &mut last.place {
                    *mt = 0.0;
                    *mt_auto = true;
                }
            }
        }
    }
    for child in &mut ir.children {
        arrange(child);
    }
}

// ---------------------------------------------------------------- web props

struct Prop {
    name: &'static str,
    value: String,
}

fn prop(name: &'static str, value: String) -> Prop {
    Prop { name, value }
}

fn first_font(ir: &Ir) -> String {
    if ir.is_text() && !ir.font_family.is_empty() {
        return ir.font_family.clone();
    }
    for child in &ir.children {
        let font = first_font(child);
        if !font.is_empty() {
            return font;
        }
    }
    String::new()
}

/// CSS declarations for a node from its placement, layout and paint.
/// Tailwind utilities are derived from the same declarations, so geometry
/// cannot drift between targets.
/// Fluid display type: a 104px h1 on a 1440 frame becomes
/// `clamp(2.75rem, 7.2vw, 6.5rem)` so it scales down instead of overflowing.
/// Returns (css value, vw coefficient) for headings at display sizes.
fn fluid_type(size: f64, frame_w: f64) -> Option<String> {
    if size < 40.0 || frame_w < 700.0 {
        return None;
    }
    let vw = size / frame_w * 100.0;
    let min_rem = (size * 0.42 / 16.0).max(1.75);
    Some(format!("clamp({min_rem:.2}rem, {vw:.1}vw, {:.2}rem)", size / 16.0))
}

fn web_props(ir: &Ir, font_family: &str, rtl: bool, frame_w: f64) -> Vec<Prop> {
    // Logical inline sides: physical left is inline-start in an LTR design,
    // inline-end in an RTL-authored one.
    let (start, end) = if rtl { ("end", "start") } else { ("start", "end") };
    let mut style = Vec::new();
    match &ir.place {
        Place::Root => {
            style.push(prop("width", "100%".into()));
            if ir.w <= 430.0 && ir.w > 0.0 && ir.h >= 600.0 && ir.h <= 1600.0 {
                style.push(prop("min-height", format!("max(100dvh, {})", px(ir.h))));
            } else if ir.h > 1600.0 {
                // A tall page frame: content height, not a fixed 5981px.
                style.push(prop("min-height", "100dvh".into()));
            } else {
                style.push(prop("min-height", px(ir.h)));
            }
            style.push(prop("position", "relative".into()));
            if !font_family.is_empty() {
                style.push(prop("font-family", format!("{font_family}, system-ui, sans-serif")));
            }
        }
        Place::Flow { mt, ml, mr, mb, ml_auto, mt_auto, centered, grow, shrink0, align_self, w, h } => {
            if *mt_auto {
                style.push(prop("margin-top", "auto".into()));
            } else if *mt != 0.0 {
                style.push(prop("margin-top", px(*mt)));
            }
            if *centered {
                style.push(prop("margin-inline", "auto".into()));
            } else {
                if *ml_auto {
                    style.push(prop("margin-inline-start", "auto".into()));
                } else if *ml != 0.0 {
                    style.push(prop(
                        if start == "start" { "margin-inline-start" } else { "margin-inline-end" },
                        px(*ml)));
                }
                if *mr != 0.0 {
                    style.push(prop(
                        if end == "end" { "margin-inline-end" } else { "margin-inline-start" },
                        px(*mr)));
                }
            }
            if *mb != 0.0 {
                style.push(prop("margin-bottom", px(*mb)));
            }
            if *grow {
                style.push(prop("flex", "1".into()));
                style.push(prop("min-width", "0".into()));
            }
            if *shrink0 {
                style.push(prop("flex-shrink", "0".into()));
            }
            if let Some(align) = align_self {
                style.push(prop("align-self", align.css().into()));
            }
            match w {
                Size::Fixed(v) => style.push(prop("width",
                    if *v > 320.0 { format!("min({}, 100%)", px(*v)) } else { px(*v) })),
                Size::Pct(v) => style.push(prop("width", format!("{v}%"))),
                Size::Full => style.push(prop("width", "100%".into())),
                _ => {}
            }
            match h {
                Size::Fixed(v) => style.push(prop("height", px(*v))),
                Size::Min(v) => style.push(prop("min-height", px(*v))),
                Size::Pct(v) => style.push(prop("height", format!("{v}%"))),
                Size::Full => style.push(prop("height", "100%".into())),
                Size::Auto => {}
            }
        }
        Place::Absolute { x, y, w, h, right, bottom } => {
            style.push(prop("position", "absolute".into()));
            match right {
                Some(r) => style.push(prop(
                    if end == "end" { "inset-inline-end" } else { "inset-inline-start" },
                    px(*r))),
                None => style.push(prop(
                    if start == "start" { "inset-inline-start" } else { "inset-inline-end" },
                    px(*x))),
            }
            match bottom {
                Some(b) => style.push(prop("bottom", px(*b))),
                None => style.push(prop("top", px(*y))),
            }
            if let Size::Fixed(v) = w {
                style.push(prop("width", px(*v)));
            }
            if let Size::Fixed(v) = h {
                style.push(prop("height", px(*v)));
            }
        }
    }
    let has_absolute = ir.children.iter().any(|c| c.place.is_absolute());
    match &ir.layout {
        Layout::Flex { dir, gap, pad, align, justify, wrap } => {
            style.push(prop("display", "flex".into()));
            if *dir == Dir::Column {
                style.push(prop("flex-direction", "column".into()));
            }
            if *wrap {
                style.push(prop("flex-wrap", "wrap".into()));
            }
            if *gap > 0.0 {
                style.push(prop("gap", px(*gap)));
            }
            if pad.iter().any(|p| *p != 0.0) {
                // pad is [top, right, bottom, left]; emit logical inline.
                if near(pad[0], pad[2], 0.01) && pad[0] != 0.0 {
                    style.push(prop("padding-block", px(pad[0])));
                } else {
                    if pad[0] != 0.0 { style.push(prop("padding-top", px(pad[0]))); }
                    if pad[2] != 0.0 { style.push(prop("padding-bottom", px(pad[2]))); }
                }
                let (inline_start, inline_end) =
                    if rtl { (pad[1], pad[3]) } else { (pad[3], pad[1]) };
                if near(inline_start, inline_end, 0.01) && inline_start != 0.0 {
                    style.push(prop("padding-inline", px(inline_start)));
                } else {
                    if inline_start != 0.0 {
                        style.push(prop("padding-inline-start", px(inline_start)));
                    }
                    if inline_end != 0.0 {
                        style.push(prop("padding-inline-end", px(inline_end)));
                    }
                }
            }
            if *align != Align::Stretch {
                style.push(prop("align-items", align.css().into()));
            }
            if *justify != Align::Start {
                style.push(prop("justify-content", justify.css().into()));
            }
            if has_absolute && !ir.root {
                style.push(prop("position", "relative".into()));
            }
        }
        Layout::Grid { cols, gap, cross_gap, pad } => {
            style.push(prop("display", "grid".into()));
            style.push(prop("grid-template-columns",
                format!("repeat({cols}, minmax(0, 1fr))")));
            style.push(prop("gap", format!("{} {}", px(*cross_gap), px(*gap))));
            if pad.iter().any(|p| *p != 0.0) {
                // pad is [top, right, bottom, left]; emit logical inline.
                if near(pad[0], pad[2], 0.01) && pad[0] != 0.0 {
                    style.push(prop("padding-block", px(pad[0])));
                } else {
                    if pad[0] != 0.0 { style.push(prop("padding-top", px(pad[0]))); }
                    if pad[2] != 0.0 { style.push(prop("padding-bottom", px(pad[2]))); }
                }
                let (inline_start, inline_end) =
                    if rtl { (pad[1], pad[3]) } else { (pad[3], pad[1]) };
                if near(inline_start, inline_end, 0.01) && inline_start != 0.0 {
                    style.push(prop("padding-inline", px(inline_start)));
                } else {
                    if inline_start != 0.0 {
                        style.push(prop("padding-inline-start", px(inline_start)));
                    }
                    if inline_end != 0.0 {
                        style.push(prop("padding-inline-end", px(inline_end)));
                    }
                }
            }
            if has_absolute && !ir.root {
                style.push(prop("position", "relative".into()));
            }
        }
        Layout::Absolute => {
            if !ir.root {
                style.push(prop("position", "relative".into()));
            }
        }
        Layout::None => {}
    }
    if ir.fg.is_some() {
        if let Some(fill) = &ir.fill {
            style.push(prop("background", fill.css()));
        }
        if let Some(fg) = &ir.fg {
            style.push(prop("color", fg.css()));
        }
    } else if ir.is_text() {
        if let Some(fill) = &ir.fill {
            style.push(prop("color", fill.css()));
        }
    } else {
        if let Some(fill) = &ir.fill {
            style.push(prop("background", fill.css()));
        }
    }
    if ir.ellipse && ir.is_shape() {
        style.push(prop("border-radius", "50%".into()));
    } else if ir.radius > 0.0 {
        style.push(prop("border-radius", px(ir.radius)));
    }
    // Design strokes sit inside the box; an inset shadow ring preserves
    // the geometry a CSS border would shrink.
    if let Some((weight, colour)) = &ir.stroke {
        style.push(prop("box-shadow",
            format!("inset 0 0 0 {} {}", px(*weight), colour.css())));
    }
    if let Some((weight, colour)) = &ir.border_top {
        style.push(prop("box-shadow",
            format!("inset 0 {} 0 {}", px(*weight), colour.css())));
    }
    if ir.clip && !ir.children.is_empty() || ir.root && ir.clip {
        style.push(prop("overflow", "hidden".into()));
    }
    if ir.text.is_some() {
        match fluid_type(ir.font_size, frame_w) {
            Some(clamp) if matches!(ir.tag, "h1" | "h2") => {
                style.push(prop("font-size", clamp));
            }
            _ => style.push(prop("font-size", px(ir.font_size))),
        }
        if ir.font_weight > 0.0 {
            style.push(prop("font-weight", format!("{}", ir.font_weight as i64)));
        }
        if ir.line_height > 0.0 {
            style.push(prop("line-height", px(ir.line_height)));
        }
        let align = match ir.text_align.as_str() {
            "left" if rtl => "end",
            "left" => "start",
            "right" if rtl => "start",
            "right" => "end",
            "center" => "center",
            _ => "",
        };
        if align == "center" || align == "end" {
            style.push(prop("text-align", align.into()));
        }
        if matches!(ir.tag, "h1" | "h2" | "h3") {
            style.push(prop("text-wrap", "balance".into()));
        }
        // Only short control labels keep their line; copy may reflow so
        // longer translations / zoom do not overflow.
        let label_len = ir.text.as_deref().unwrap_or_default().chars().count();
        let single_line = (ir.tag == "button" || label_len <= 24)
            && (ir.line_height <= 0.0 || ir.h <= ir.line_height * 1.5);
        style.push(prop("white-space",
            if single_line { "nowrap".into() } else { "pre-wrap".into() }));
    }
    style
}

fn props_key(props: &[Prop]) -> String {
    props.iter().map(|p| format!("{}:{}", p.name, p.value)).collect::<Vec<_>>().join(";")
}

/// Assign CSS class names (layer-derived; identical declarations share a
/// class) and collect the rules in first-use order.
fn assign_classes(ir: &mut Ir, font_family: &str, rtl: bool, frame_w: f64,
                  rules: &mut Vec<(String, Vec<Prop>)>,
                  by_props: &mut BTreeMap<String, String>,
                  counter: &mut usize)
{
    let props = web_props(ir, font_family, rtl, frame_w);
    let key = props_key(&props);
    if let Some(existing) = by_props.get(&key) {
        ir.class_name = existing.clone();
    } else {
        let base = if !ir.layer.is_empty() {
            ir.layer.clone()
        } else {
            match &ir.layout {
                Layout::Flex { dir: Dir::Row, .. } => "row".to_string(),
                Layout::Flex { dir: Dir::Column, .. } => "col".to_string(),
                _ => "group".to_string(),
            }
        };
        let mut name = base.clone();
        let mut n = 2;
        while rules.iter().any(|(c, _)| *c == name) {
            name = format!("{base}-{n}");
            n += 1;
        }
        *counter += 1;
        by_props.insert(key, name.clone());
        rules.push((name.clone(), props));
        ir.class_name = name;
    }
    for child in &mut ir.children {
        assign_classes(child, font_family, rtl, frame_w, rules, by_props, counter);
    }
}

fn css_rules(rules: &[(String, Vec<Prop>)]) -> String {
    let mut out = String::new();
    for (name, props) in rules {
        let decls: Vec<String> = props.iter()
            .map(|p| format!("{}: {}", p.name, p.value)).collect();
        out.push_str(&format!(".{name} {{ {}; }}\n", decls.join("; ")));
    }
    out
}

/// Repeated spacing/type/radius values in CSS targets become rem tokens
/// (`--space-18: 4.5rem`, `--text-62: 3.875rem`) defined once in `:root`;
/// one-off layout sizes (width/height) stay literal. Returns definitions.
fn tokenize_rules(rules: &mut [(String, Vec<Prop>)]) -> Vec<(String, String)> {
    let token_for = |name: &str, value: &str| -> Option<(String, String)> {
        let n = parse_px(value)?;
        if n < 4.0 || (n - n.round()).abs() > 0.01 {
            return None;
        }
        let kind = match name {
            "margin-top" | "margin-bottom" | "margin-inline-start"
            | "margin-inline-end" | "padding-top" | "padding-bottom"
            | "padding-block" | "padding-inline" | "padding-inline-start"
            | "padding-inline-end" | "gap" => "space",
            "font-size" => "text",
            "line-height" => "leading",
            "border-radius" => "radius",
            _ => return None,
        };
        Some((format!("--{kind}-{}", n.round() as i64),
              format!("{}rem", format!("{:.4}", n / 16.0)
                  .trim_end_matches('0').trim_end_matches('.'))))
    };
    let mut counts: BTreeMap<String, usize> = BTreeMap::new();
    for (_, props) in rules.iter() {
        for prop in props {
            if let Some((var, _)) = token_for(prop.name, &prop.value) {
                *counts.entry(var).or_default() += 1;
            }
        }
    }
    let mut defs: Vec<(String, String)> = Vec::new();
    for (_, props) in rules.iter_mut() {
        for prop in props.iter_mut() {
            if let Some((var, value)) = token_for(prop.name, &prop.value) {
                if counts.get(&var).copied().unwrap_or(0) >= 2 {
                    if !defs.iter().any(|(v, _)| *v == var) {
                        defs.push((var.clone(), value));
                    }
                    prop.value = format!("var({var})");
                }
            }
        }
    }
    defs.sort();
    defs
}

const GLOBAL_CSS: &str = "\
* { box-sizing: border-box; }\n\
ul { list-style: none; margin: 0; padding: 0; }\n\
h1, h2, h3, p, figure { margin: 0; }\n\
input { font: inherit; color: inherit; background: none; border: 0; outline: none; min-width: 0; }\n\
input:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }\n\
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }\n\
button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; display: inline-flex; align-items: center; justify-content: center; }\n\
button:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }\n\
button:hover { opacity: 0.92; }\n\
button:active { opacity: 0.85; }\n";

// ---------------------------------------------------------------- Tailwind

/// Tailwind v4 spacing utilities are derived from `--spacing` (0.25rem), so
/// any design px value maps to a scale multiple: 24px -> `6`, 14px -> `3.5`,
/// 5px -> `1.25`. No arbitrary values needed for spacing.
fn spacing(v: f64) -> String {
    let n = v / 4.0;
    if near(n, n.round(), 0.001) {
        format!("{}", n.round() as i64)
    } else {
        let text = format!("{n:.2}");
        text.trim_end_matches('0').trim_end_matches('.').to_string()
    }
}

fn spacing_util(prefix: &str, v: f64) -> String {
    if v < 0.0 {
        format!("-{prefix}-{}", spacing(-v))
    } else {
        format!("{prefix}-{}", spacing(v))
    }
}

/// (font-size px, utility, default line-height px) for the v4 type scale.
const TEXT_SCALE: &[(f64, &str, f64)] = &[
    (12.0, "text-xs", 16.0), (14.0, "text-sm", 20.0), (16.0, "text-base", 24.0),
    (18.0, "text-lg", 28.0), (20.0, "text-xl", 28.0), (24.0, "text-2xl", 32.0),
    (30.0, "text-3xl", 36.0), (36.0, "text-4xl", 40.0), (48.0, "text-5xl", 48.0),
];

fn text_token_name(size: f64, line_height: f64, multi_lh: bool) -> String {
    if multi_lh {
        format!("text-s{}-{}", num(size), num(line_height))
    } else {
        format!("text-s{}", num(size))
    }
}

/// Radius scale (px -> utility); off-scale radii get `--radius-r{px}` tokens.
const RADIUS_SCALE: &[(f64, &str)] = &[
    (2.0, "rounded-xs"), (4.0, "rounded-sm"), (6.0, "rounded-md"),
    (8.0, "rounded-lg"), (12.0, "rounded-xl"), (16.0, "rounded-2xl"),
    (24.0, "rounded-3xl"), (32.0, "rounded-4xl"),
];

fn collect_theme(ir: &Ir, font_family: &str, frame_w: f64) -> Vec<(String, String)> {
    let mut sizes: BTreeMap<String, Vec<f64>> = BTreeMap::new();
    fn walk(ir: &Ir, sizes: &mut BTreeMap<String, Vec<f64>>, radii: &mut Vec<f64>) {
        if ir.text.is_some() && ir.font_size > 0.0
            && !TEXT_SCALE.iter().any(|(s, _, _)| near(*s, ir.font_size, 0.5))
        {
            let entry = sizes.entry(num(ir.font_size)).or_default();
            if !entry.iter().any(|lh| near(*lh, ir.line_height, 0.5)) {
                entry.push(ir.line_height);
            }
        }
        if ir.radius > 0.0 && !RADIUS_SCALE.iter().any(|(r, _)| near(*r, ir.radius, 0.5))
            && !(ir.ellipse && ir.is_shape())
            && !radii.iter().any(|r| near(*r, ir.radius, 0.5))
        {
            radii.push(ir.radius);
        }
        for child in &ir.children {
            walk(child, sizes, radii);
        }
    }
    let mut radii = Vec::new();
    walk(ir, &mut sizes, &mut radii);
    let mut extra = Vec::new();
    if !font_family.is_empty() {
        extra.push(("--font-sans".to_string(),
            format!("{font_family}, system-ui, sans-serif")));
    }
    extra.push(("--container-shell".to_string(), px(frame_w)));
    for (size, lhs) in &sizes {
        let multi = lhs.len() > 1;
        for lh in lhs {
            let name = text_token_name(size.parse().unwrap_or(0.0), *lh, multi);
            extra.push((format!("--{name}"), format!("{size}px")));
            if *lh > 0.0 {
                extra.push((format!("--{name}--line-height"), px(*lh)));
            }
        }
    }
    // Fluid display sizes used by h1/h2 (see fluid_type).
    fn fluid_walk(ir: &Ir, frame_w: f64, out: &mut Vec<f64>) {
        if matches!(ir.tag, "h1" | "h2") && fluid_type(ir.font_size, frame_w).is_some()
            && !out.iter().any(|v| near(*v, ir.font_size, 0.5))
        {
            out.push(ir.font_size);
        }
        for child in &ir.children {
            fluid_walk(child, frame_w, out);
        }
    }
    let mut fluid = Vec::new();
    fluid_walk(ir, frame_w, &mut fluid);
    for size in fluid {
        if let Some(clamp) = fluid_type(size, frame_w) {
            extra.push((format!("--text-fluid-{}", num(size)), clamp));
        }
    }
    radii.sort_by(|a, b| a.partial_cmp(b).unwrap_or(core::cmp::Ordering::Equal));
    for radius in radii {
        extra.push((format!("--radius-r{}", num(radius)), px(radius)));
    }
    extra
}

fn multi_lh_sizes(ir: &Ir) -> Vec<f64> {
    let mut map: BTreeMap<String, Vec<f64>> = BTreeMap::new();
    fn walk(ir: &Ir, map: &mut BTreeMap<String, Vec<f64>>) {
        if ir.text.is_some() && ir.font_size > 0.0 {
            let entry = map.entry(num(ir.font_size)).or_default();
            if !entry.iter().any(|lh| near(*lh, ir.line_height, 0.5)) {
                entry.push(ir.line_height);
            }
        }
        for child in &ir.children {
            walk(child, map);
        }
    }
    walk(ir, &mut map);
    map.iter().filter(|(_, lhs)| lhs.len() > 1)
        .filter_map(|(size, _)| size.parse::<f64>().ok()).collect()
}

fn parse_px(value: &str) -> Option<f64> {
    value.trim().trim_end_matches("px").parse::<f64>().ok()
}

/// One CSS declaration as Tailwind v4 utilities. Arbitrary values remain
/// only where v4 has no equivalent: fractional border widths and the
/// root's `max(100dvh, …)` minimum height.
fn tailwind_prop(ir: &Ir, p: &Prop, multi_lh: &[f64], skip_colour: bool) -> Vec<String> {
    let v = &p.value;
    let one = |s: String| vec![s];
    match p.name {
        "display" => one(v.clone()),
        "flex-direction" => one("flex-col".into()),
        "flex-wrap" => one("flex-wrap".into()),
        "align-items" => one(match v.as_str() {
            "center" => "items-center".into(),
            "flex-end" => "items-end".into(),
            "stretch" => "items-stretch".into(),
            _ => "items-start".into(),
        }),
        "justify-content" => one(match v.as_str() {
            "center" => "justify-center".into(),
            "flex-end" => "justify-end".into(),
            "space-between" => "justify-between".into(),
            _ => "justify-start".into(),
        }),
        "gap" => {
            let parts: Vec<&str> = v.split_whitespace().collect();
            if parts.len() == 2 {
                vec![spacing_util("gap-y", parse_px(parts[0]).unwrap_or(0.0)),
                     spacing_util("gap-x", parse_px(parts[1]).unwrap_or(0.0))]
            } else {
                one(spacing_util("gap", parse_px(v).unwrap_or(0.0)))
            }
        }
        "padding-block" => one(spacing_util("py", parse_px(v).unwrap_or(0.0))),
        "padding-inline" => one(spacing_util("px", parse_px(v).unwrap_or(0.0))),
        "padding-inline-start" => one(spacing_util("ps", parse_px(v).unwrap_or(0.0))),
        "padding-inline-end" => one(spacing_util("pe", parse_px(v).unwrap_or(0.0))),
        "padding-top" => one(spacing_util("pt", parse_px(v).unwrap_or(0.0))),
        "padding-bottom" => one(spacing_util("pb", parse_px(v).unwrap_or(0.0))),
        "margin-inline" if v == "auto" => one("mx-auto".into()),
        "margin-top" | "margin-inline-start" | "margin-inline-end" | "margin-bottom" => {
            let prefix = match p.name {
                "margin-top" => "mt", "margin-inline-start" => "ms",
                "margin-inline-end" => "me", _ => "mb",
            };
            if v == "auto" {
                one(format!("{prefix}-auto"))
            } else {
                one(spacing_util(prefix, parse_px(v).unwrap_or(0.0)))
            }
        }
        "flex" => one("flex-1".into()),
        "min-width" => one("min-w-0".into()),
        "flex-shrink" => one("shrink-0".into()),
        "align-self" => one(match v.as_str() {
            "center" => "self-center".into(),
            "flex-end" => "self-end".into(),
            "stretch" => "self-stretch".into(),
            _ => "self-start".into(),
        }),
        "position" => one(v.clone()),
        "inset-inline-start" | "inset-inline-end" | "top" | "bottom" => {
            let prefix = match p.name {
                "inset-inline-start" => "start",
                "inset-inline-end" => "end",
                other => other,
            };
            one(spacing_util(prefix, parse_px(v).unwrap_or(0.0)))
        }
        "width" if v == "100%" => one("w-full".into()),
        "width" => {
            // `min(414px, 100%)` -> w-103.5 max-w-full.
            let inner = v.trim_start_matches("min(").split(',').next().unwrap_or(v);
            match parse_px(inner) {
                Some(n) if v.starts_with("min(") => {
                    vec![spacing_util("w", n), "max-w-full".to_string()]
                }
                Some(n) => one(spacing_util("w", n)),
                None => vec![], // percentage widths ride in an inline style
            }
        }
        "height" if v == "100%" => one("h-full".into()),
        "height" => match parse_px(v) {
            Some(n) => one(spacing_util("h", n)),
            None => vec![],
        },
        "max-width" => one("max-w-shell".into()),
        "min-height" if v.starts_with("max(") => {
            one(format!("min-h-[{}]", v.replace(' ', "")))
        }
        "min-height" if v == "100dvh" => one("min-h-dvh".into()),
        "min-height" => one(spacing_util("min-h", parse_px(v).unwrap_or(0.0))),
        "background" => match &ir.fill {
            Some(Fill::Solid(c)) => one(c.tailwind("bg")),
            _ => one(format!("bg-[{}]", v.replace(' ', "_"))),
        },
        "color" => {
            if skip_colour {
                vec![]
            } else {
                match if ir.is_text() { ir.fill.as_ref() } else { None }
                    .and_then(|fill| fill.solid())
                    .or(ir.fg.as_ref())
                {
                    Some(c) => one(c.tailwind("text")),
                    None => vec![],
                }
            }
        }
        "box-shadow" => {
            // Inset ring -> ring utilities; inset top rule -> arbitrary shadow.
            if let Some((weight, colour)) = &ir.stroke {
                vec![format!("ring-[{}]", px(*weight)),
                     "ring-inset".to_string(), colour.tailwind("ring")]
            } else if let Some((weight, colour)) = &ir.border_top {
                let var = match colour {
                    Colour::Token(var) => format!("var({var})"),
                    Colour::Hex(hex) => hex.clone(),
                };
                vec![format!("shadow-[inset_0_{}_0_{}]", px(*weight), var)]
            } else {
                vec![]
            }
        }
        "border-radius" => {
            if v == "50%" {
                one("rounded-full".into())
            } else {
                let n = parse_px(v).unwrap_or(0.0);
                match RADIUS_SCALE.iter().find(|(r, _)| near(*r, n, 0.5)) {
                    Some((_, util)) => one(util.to_string()),
                    None => one(format!("rounded-r{}", num(n))),
                }
            }
        }
        "overflow" => one(format!("overflow-{v}")),
        "font-family" => one("font-sans".into()),
        "font-size" if v.starts_with("clamp(") => {
            one(format!("text-fluid-{}", num(ir.font_size)))
        }
        "text-wrap" => one("text-balance".into()),
        "font-size" => {
            let size = parse_px(v).unwrap_or(0.0);
            match TEXT_SCALE.iter().find(|(s, _, _)| near(*s, size, 0.5)) {
                Some((_, util, default_lh)) => {
                    let mut out = vec![util.to_string()];
                    if ir.line_height > 0.0 && !near(ir.line_height, *default_lh, 0.5) {
                        out.push(spacing_util("leading", ir.line_height));
                    }
                    out
                }
                None => one(text_token_name(size, ir.line_height,
                    multi_lh.iter().any(|s| near(*s, size, 0.5)))),
            }
        }
        "line-height" => vec![], // folded into the font-size utility/token
        "font-weight" => one(match v.as_str() {
            "100" => "font-thin".into(),
            "200" => "font-extralight".into(),
            "300" => "font-light".into(),
            "400" => "font-normal".into(),
            "500" => "font-medium".into(),
            "600" => "font-semibold".into(),
            "700" => "font-bold".into(),
            "800" => "font-extrabold".into(),
            "900" => "font-black".into(),
            _ => format!("font-[{v}]"),
        }),
        "text-align" => one(format!("text-{v}")),
        "white-space" => one(format!("whitespace-{}", v.replace(' ', "-"))),
        "grid-template-columns" => {
            let cols = v.trim_start_matches("repeat(")
                .split(',').next().unwrap_or("2").trim();
            one(format!("grid-cols-{cols}"))
        }
        _ => vec![],
    }
}

fn tailwind_classes(ir: &Ir, font_family: &str, multi_lh: &[f64], skip_colour: bool,
                    rtl: bool, frame_w: f64)
    -> Vec<String>
{
    let mut out: Vec<String> = Vec::new();
    for p in web_props(ir, font_family, rtl, frame_w) {
        for util in tailwind_prop(ir, &p, multi_lh, skip_colour) {
            if !out.contains(&util) {
                out.push(util);
            }
        }
    }
    if ir.tag == "button" {
        if !out.iter().any(|u| u == "flex") {
            for util in ["inline-flex", "items-center", "justify-center"] {
                out.push(util.to_string());
            }
        }
        for util in ["cursor-pointer", "focus-visible:outline-2",
                     "focus-visible:outline-solid", "focus-visible:outline-offset-2",
                     "hover:opacity-90", "active:opacity-80"] {
            out.push(util.to_string());
        }
    }
    if ir.tag == "ul" {
        out.push("list-none".to_string());
    }
    out
}

// ---------------------------------------------------------------- dedupe

#[derive(Clone, Copy, PartialEq)]
enum Web {
    /// React TSX, Vite SPA flavour (the historical default target).
    React,
    /// React TSX, Next App Router: server component, no event handlers.
    ReactNext,
    /// React TSX, React Router framework mode: route module with meta().
    ReactRouter,
    Tailwind,
    Html,
    Vue,
    Svelte,
    Astro,
    Alpine,
    Jinja,
    Twig,
    Tera,
    Askama,
    Nunjucks,
    Blade,
    Liquid,
    Templ,
}

impl Web {
    fn is_jsx(self) -> bool {
        matches!(self, Web::React | Web::ReactNext | Web::ReactRouter | Web::Tailwind)
    }
    /// Server-template engines sharing the HTML markup walker.
    fn is_template(self) -> bool {
        matches!(self, Web::Jinja | Web::Twig | Web::Tera | Web::Askama
            | Web::Nunjucks | Web::Blade | Web::Liquid | Web::Templ)
    }
    /// Jinja-syntax family: `{{ row.field }}`, `{% for %}`, `{# comment #}`.
    fn is_jinja_family(self) -> bool {
        matches!(self, Web::Jinja | Web::Twig | Web::Tera | Web::Askama | Web::Nunjucks)
    }
    fn label(self) -> &'static str {
        match self {
            Web::React => "React TSX (Vite)",
            Web::ReactNext => "React TSX (Next App Router)",
            Web::ReactRouter => "React TSX (React Router)",
            Web::Tailwind => "React + Tailwind CSS v4",
            Web::Html => "HTML + CSS",
            Web::Vue => "Vue SFC",
            Web::Svelte => "Svelte",
            Web::Astro => "Astro",
            Web::Alpine => "Alpine.js (CSP build)",
            Web::Jinja => "Jinja template",
            Web::Twig => "Twig template",
            Web::Tera => "Tera template",
            Web::Askama => "Askama template",
            Web::Nunjucks => "Nunjucks template",
            Web::Blade => "Blade template",
            Web::Liquid => "Liquid section",
            Web::Templ => "Go templ component",
        }
    }
    /// Field access on a deduped row, in the engine's escaped form.
    fn row_field(self, field: &str) -> String {
        match self {
            Web::Blade => format!("$row['{field}']"),
            Web::Templ => format!("row.{}", pascal(field)),
            _ => format!("row.{field}"),
        }
    }
    /// Escaped interpolation of a row field as element text.
    fn row_text(self, field: &str) -> String {
        match self {
            // Alpine: text rides x-text="row.<field>" (attrs), which
            // escapes — never x-html. Content stays empty.
            Web::Alpine => String::new(),
            Web::Vue | Web::Jinja | Web::Twig | Web::Tera | Web::Askama
            | Web::Nunjucks => format!("{{{{ row.{field} }}}}"),
            // Liquid does NOT autoescape: the filter is the safety.
            Web::Liquid => format!("{{{{ row.{field} | escape }}}}"),
            Web::Blade => format!("{{{{ $row['{field}'] }}}}"),
            Web::Templ => format!("{{ row.{} }}", pascal(field)),
            _ => format!("{{row.{field}}}"),
        }
    }
    /// Dictionary lookup for a text node named `i18n:<key>` — one
    /// canvas serves every locale (tools/i18n.py dictionaries).
    fn i18n_text(self, key: &str) -> String {
        match self {
            Web::Vue | Web::Jinja | Web::Twig | Web::Tera | Web::Askama
            | Web::Nunjucks => format!("{{{{ t('{key}') }}}}"),
            Web::Liquid => format!("{{{{ '{key}' | t | escape }}}}"),
            Web::Blade => format!("{{{{ __('{key}') }}}}"),
            Web::Templ => format!("{{ i18n.T(ctx, \"{key}\") }}"),
            Web::React | Web::ReactNext | Web::ReactRouter | Web::Tailwind
            | Web::Svelte | Web::Astro => format!("{{t('{key}')}}"),
            _ => format!("{{{{t:{key}}}}}"),
        }
    }
}

#[derive(Clone)]
enum FieldVal {
    Str(String),
    Bool(bool),
}

struct ArrayDef {
    name: String,
    key_field: String,
    rows: Vec<Vec<(String, FieldVal)>>,
    /// TS type + component names for the row (`Feature`, `FeatureCard`).
    type_name: String,
    component_name: String,
    fields: Vec<(String, &'static str)>,
}

#[derive(Clone)]
struct Template {
    text_fields: BTreeMap<usize, String>,
    colour_fields: BTreeMap<usize, String>,
    divider_id: Option<usize>,
}

struct Dedupe {
    array: ArrayDef,
    template: Template,
    child: Ir,
}

fn is_divider(ir: &Ir) -> bool {
    ir.is_shape() && ir.h <= 2.0 && ir.aria_hidden
}

fn signature(ir: &Ir) -> String {
    // Geometry bucketed to 16px: rows whose copy wraps a line taller still
    // dedupe; structure/tag/type must match exactly.
    let bucket = |v: f64| (v / 16.0).round() as i64;
    let mut sig = format!("{}:{}x{}:{}:{};", ir.tag,
        bucket(ir.w), bucket(ir.h),
        ir.font_size as i64, ir.font_weight as i64);
    for child in &ir.children {
        if !is_divider(child) {
            sig.push_str(&signature(child));
        }
    }
    sig
}

fn node_count(ir: &Ir) -> usize {
    1 + ir.children.iter().map(node_count).sum::<usize>()
}

fn has_button(ir: &Ir) -> bool {
    ir.tag == "button" || ir.children.iter().any(has_button)
}

/// Detect repeated rows: >=3 siblings with identical structure, differing
/// only in copy and colour (an optional trailing divider may be present on
/// some rows; buttons inside rows are fine — their label is a field when it
/// varies, literal when it does not). Returns a data array + template row.
fn detect_dedupe(ir: &Ir, web: Web, taken: &[String]) -> Option<Dedupe> {
    if ir.children.len() < 3 || ir.layer == "nav-items" {
        return None;
    }
    let first = &ir.children[0];
    if node_count(first) < 3 {
        return None;
    }
    let sig = signature(first);
    if !ir.children.iter().all(|c| c.tag == first.tag && signature(c) == sig) {
        return None;
    }
    let rows: Vec<&Ir> = ir.children.iter().collect();
    let mut template = Template {
        text_fields: BTreeMap::new(),
        colour_fields: BTreeMap::new(),
        divider_id: None,
    };
    let mut field_names: Vec<String> = Vec::new();
    let mut field_values: Vec<Vec<FieldVal>> = Vec::new();
    fn unique_name(base: &str, names: &[String]) -> String {
        let mut name = if base.is_empty() { "value".to_string() } else { base.to_string() };
        let mut n = 2;
        while names.contains(&name) {
            name = format!("{base}{n}");
            n += 1;
        }
        name
    }
    fn walk(template_node: &Ir, row_nodes: &[&Ir], web: Web,
            template: &mut Template,
            field_names: &mut Vec<String>,
            field_values: &mut Vec<Vec<FieldVal>>)
    {
        if template_node.is_text() {
            let values: Vec<String> = row_nodes.iter()
                .map(|r| r.text.clone().unwrap_or_default()).collect();
            // Identical copy stays literal in the template (a shared
            // "Choose" button label is not data) unless it is a labelled
            // placeholder each row must fill with real content.
            let varies = values.iter().any(|v| *v != values[0]);
            if varies || is_placeholder(template_node) {
                let name = unique_name(&camel(&template_node.layer), field_names);
                template.text_fields.insert(template_node.id, name.clone());
                field_names.push(name);
                field_values.push(values.into_iter().map(FieldVal::Str).collect());
            }
        }
        let colour_of = |node: &Ir| -> Option<Colour> {
            node.fill.as_ref().and_then(|fill| fill.solid().cloned())
        };
        if let Some(template_colour) = colour_of(template_node) {
            let colours: Vec<Option<Colour>> = row_nodes.iter().map(|r| colour_of(r)).collect();
            if colours.iter().any(|c| c.as_ref() != Some(&template_colour)) {
                let suffix = if web == Web::Tailwind { "Class" } else { "Color" };
                let base = format!("{}{suffix}", camel(&template_node.layer));
                let name = unique_name(&base, field_names);
                template.colour_fields.insert(template_node.id, name.clone());
                field_names.push(name);
                field_values.push(colours.iter().map(|c| {
                    let value = match c {
                        Some(colour) if web == Web::Tailwind => colour.tailwind(
                            if template_node.is_text() { "text" } else { "bg" }),
                        Some(colour) => colour.css(),
                        None => String::new(),
                    };
                    FieldVal::Str(value)
                }).collect());
            }
        }
        let template_children: Vec<&Ir> = template_node.children.iter()
            .filter(|c| !is_divider(c)).collect();
        for (index, child) in template_children.iter().enumerate() {
            let row_children: Vec<&Ir> = row_nodes.iter().map(|r| {
                r.children.iter().filter(|c| !is_divider(c)).nth(index).unwrap_or(r)
            }).collect();
            walk(child, &row_children, web, template, field_names, field_values);
        }
    }
    walk(first, &rows, web, &mut template, &mut field_names, &mut field_values);
    // Optional divider present on some rows only.
    if let Some(divider) = first.children.iter().find(|c| is_divider(c)) {
        let presence: Vec<bool> = rows.iter()
            .map(|r| r.children.iter().any(is_divider)).collect();
        if presence.iter().any(|p| !p) {
            template.divider_id = Some(divider.id);
            let name = unique_name("divider", &field_names);
            field_names.push(name);
            field_values.push(presence.into_iter().map(FieldVal::Bool).collect());
        }
    }
    if field_names.is_empty() {
        return None;
    }
    let key_field = ["title", "name", "label", "code", "id"].iter()
        .find(|pref| field_names.iter().any(|n| n == *pref))
        .map(|pref| pref.to_string())
        .filter(|pref| {
            let i = field_names.iter().position(|n| n == pref).unwrap();
            let values: Vec<String> = field_values[i].iter().map(|v| match v {
                FieldVal::Str(s) => s.clone(),
                FieldVal::Bool(b) => b.to_string(),
            }).collect();
            let mut unique = values.clone();
            unique.sort();
            unique.dedup();
            unique.len() == values.len()
        })
        .or_else(|| field_names.iter().enumerate().find(|(i, _)| {
        let values: Vec<String> = field_values[*i].iter().map(|v| match v {
            FieldVal::Str(s) => s.clone(),
            FieldVal::Bool(b) => b.to_string(),
        }).collect();
        let mut unique = values.clone();
        unique.sort();
        unique.dedup();
        unique.len() == values.len()
    }).map(|(_, name)| name.clone()))
        .unwrap_or_else(|| field_names[0].clone());
    // Component/type names from the siblings' common layer prefix:
    // feature-card-pipeline/reporting/… -> FeatureCard, plan-* -> Plan.
    let layers: Vec<Vec<&str>> = ir.children.iter()
        .map(|c| c.layer.split('-').collect()).collect();
    let mut prefix: Vec<&str> = Vec::new();
    if let Some(first_words) = layers.first() {
        for (i, word) in first_words.iter().enumerate() {
            if layers.iter().all(|l| l.get(i) == Some(word)) {
                prefix.push(word);
            } else {
                break;
            }
        }
    }
    if prefix.is_empty() {
        prefix.push("row");
    }
    let component_name = pascal(&prefix.join("-"));
    let type_name = component_name.clone();
    let mut array_name = camel(&ir.layer);
    if array_name.is_empty() || ir.synthetic {
        array_name = format!("{}s", camel(&prefix.join("-")));
    }
    let mut n = 2;
    let base = array_name.clone();
    while taken.contains(&array_name) {
        array_name = format!("{base}{n}");
        n += 1;
    }
    let rows: Vec<Vec<(String, FieldVal)>> = (0..rows.len()).map(|row| {
        field_names.iter().enumerate()
            .map(|(i, name)| (name.clone(), field_values[i][row].clone())).collect()
    }).collect();
    // No unique field (identical placeholder rows): add a stable id so
    // React keys / Vue :key are not duplicates.
    let key_values: Vec<String> = {
        let i = field_names.iter().position(|n| *n == key_field).unwrap_or(0);
        field_values[i].iter().map(|v| match v {
            FieldVal::Str(s) => s.clone(),
            FieldVal::Bool(b) => b.to_string(),
        }).collect()
    };
    let mut unique_keys = key_values.clone();
    unique_keys.sort();
    unique_keys.dedup();
    let (key_field, rows) = if unique_keys.len() == key_values.len() {
        (key_field, rows)
    } else {
        let ids: Vec<FieldVal> = ir.children.iter()
            .map(|c| FieldVal::Str(c.layer.clone())).collect();
        field_names.insert(0, "id".to_string());
        field_values.insert(0, ids);
        let rows: Vec<Vec<(String, FieldVal)>> = (0..rows.len()).map(|row| {
            field_names.iter().enumerate()
                .map(|(i, name)| (name.clone(), field_values[i][row].clone())).collect()
        }).collect();
        ("id".to_string(), rows)
    };
    let fields = field_names.iter().enumerate().map(|(i, name)| {
        (name.clone(), match field_values[i].first() {
            Some(FieldVal::Bool(_)) => "boolean",
            _ => "string",
        })
    }).collect();
    Some(Dedupe {
        array: ArrayDef { name: array_name, key_field, rows,
            type_name, component_name, fields },
        template,
        child: first.clone(),
    })
}

fn array_js(array: &ArrayDef, typed: bool) -> String {
    let mut out = String::new();
    if typed {
        let fields: Vec<String> = array.fields.iter()
            .map(|(name, kind)| format!("{name}: {kind}")).collect();
        out.push_str(&format!("interface {} {{ {} }}\n\n",
            array.type_name, fields.join("; ")));
        out.push_str(&format!("const {}: {}[] = [\n", array.name, array.type_name));
    } else {
        out.push_str(&format!("const {} = [\n", array.name));
    }
    for row in &array.rows {
        let fields: Vec<String> = row.iter().map(|(name, value)| match value {
            FieldVal::Str(s) => format!("{name}: \"{}\"", esc_js(s)),
            FieldVal::Bool(b) => format!("{name}: {b}"),
        }).collect();
        out.push_str(&format!("  {{ {} }},\n", fields.join(", ")));
    }
    out.push_str("];\n");
    out
}

// ---------------------------------------------------------------- markup

struct Ctx {
    web: Web,
    font_family: String,
    multi_lh: Vec<f64>,
    arrays: Vec<ArrayDef>,
    template: Option<Template>,
    rtl: bool,
    frame_w: f64,
    /// Extracted React/Tailwind components (sections + dedupe templates).
    components: Vec<String>,
    component_names: Vec<String>,
    /// Depth of the root frame node; its named children become components.
    root_depth: usize,
    extracting: bool,
}

fn attrs(ctx: &Ctx, ir: &Ir, extra: &str) -> String {
    let mut out = String::new();
    let colour_field = ctx.template.as_ref()
        .and_then(|t| t.colour_fields.get(&ir.id));
    if ctx.web == Web::Tailwind {
        let classes = tailwind_classes(ir, &ctx.font_family, &ctx.multi_lh,
            colour_field.is_some(), ctx.rtl, ctx.frame_w);
        match colour_field {
            Some(field) => out.push_str(&format!(
                " className={{`{} ${{row.{field}}}`}}", classes.join(" "))),
            None => out.push_str(&format!(" className=\"{}\"", classes.join(" "))),
        }
        // Percentage widths (progress fills) ride in an inline style.
        if let Place::Flow { w: Size::Pct(pct), .. } = ir.place {
            out.push_str(&format!(" style={{{{ width: \"{pct}%\" }}}}"));
        }
    } else if ctx.web.is_jsx() {
        out.push_str(&format!(" className=\"{}\"", ir.class_name));
        if let Some(field) = colour_field {
            out.push_str(&format!(" style={{{{ color: row.{field} }}}}"));
        }
    } else {
        out.push_str(&format!(" class=\"{}\"", ir.class_name));
        if let Some(field) = colour_field {
            // Colour fields carry design-token values (var(--color-…))
            // from the export itself; interpolation stays escaped.
            match ctx.web {
                Web::Alpine => out.push_str(&format!(
                    " x-bind:style=\"row.{field}\"")),
                Web::Vue => out.push_str(&format!(
                    " :style=\"{{ color: row.{field} }}\"")),
                Web::Svelte => out.push_str(&format!(" style:color={{row.{field}}}")),
                Web::Astro => out.push_str(&format!(
                    " style={{`color: ${{row.{field}}}`}}")),
                Web::Blade => out.push_str(&format!(
                    " style=\"color: {{{{ $row['{field}'] }}}}\"")),
                Web::Liquid => out.push_str(&format!(
                    " style=\"color: {{{{ row.{field} | escape }}}}\"")),
                Web::Templ => out.push_str(&format!(
                    " style={{ \"color: \" + row.{} }}", pascal(field))),
                _ if ctx.web.is_jinja_family() => out.push_str(&format!(
                    " style=\"color: {{{{ row.{field} }}}}\"")),
                _ => {}
            }
        }
    }
    if ctx.web == Web::Alpine {
        if let Some(field) = ctx.template.as_ref()
            .and_then(|t| t.text_fields.get(&ir.id))
        {
            out.push_str(&format!(" x-text=\"row.{field}\""));
        }
    }
    if !ir.layer.is_empty() && !ir.synthetic {
        out.push_str(&format!(" data-layer=\"{}\"", ir.layer));
    }
    if ir.tag == "button" && !ir.extra_attrs.iter().any(|(k, _)| k == "type") {
        out.push_str(" type=\"button\"");
    }
    if ir.aria_hidden {
        out.push_str(" aria-hidden=\"true\"");
    }
    if let Some(label) = &ir.aria_label {
        out.push_str(&format!(" aria-label=\"{}\"", esc_attr(label)));
    }
    if ir.aria_current {
        out.push_str(" aria-current=\"page\"");
    }
    if let Some(asset) = &ir.asset {
        out.push_str(&format!(" data-asset=\"{}\"", esc_attr(asset)));
    }
    if ir.tag == "input" {
        if let Some(text) = &ir.text {
            out.push_str(&format!(" placeholder=\"{}\"", esc_attr(text.trim())));
        }
    }
    for (key, value) in &ir.extra_attrs {
        let key = if ctx.web.is_jsx() && key == "autocomplete" {
            "autoComplete"
        } else { key.as_str() };
        out.push_str(&format!(" {key}=\"{}\"", esc_attr(value)));
    }
    if ir.tag == "form" {
        match ctx.web {
            // Client runtimes: placeholder handler so the form never
            // reloads the page before wiring. Next is a server
            // component (no handlers); Astro/templates post natively.
            Web::React | Web::ReactRouter | Web::Tailwind => {
                out.push_str(" onSubmit={(event) => event.preventDefault()}");
            }
            Web::Astro | Web::ReactNext => {
                out.push_str(" method=\"post\" data-form-todo=\"wire action/handler\"");
            }
            _ if ctx.web.is_template() || ctx.web == Web::Alpine => {
                out.push_str(" method=\"post\" action=\"\" data-form-todo=\"wire endpoint\"");
            }
            _ => {}
        }
    }
    if let Some((value, label)) = &ir.progress {
        out.push_str(&format!(
            " role=\"progressbar\" aria-valuenow=\"{value}\" aria-valuemin=\"0\" aria-valuemax=\"100\" aria-label=\"{}\"",
            esc_attr(label)));
    }
    out.push_str(extra);
    out
}

fn text_content(ctx: &Ctx, ir: &Ir) -> String {
    if let Some(field) = ctx.template.as_ref()
        .and_then(|t| t.text_fields.get(&ir.id))
    {
        return ctx.web.row_text(field);
    }
    if let Some(key) = ir.name.strip_prefix("i18n:") {
        let key = key.trim();
        if !key.is_empty() && key.chars().all(|c| c.is_alphanumeric() || "._-".contains(c)) {
            return ctx.web.i18n_text(key);
        }
    }
    esc_text(ir.text.as_deref().unwrap_or_default())
}

fn unique_component(ctx: &mut Ctx, base: &str) -> String {
    let mut name = base.to_string();
    let mut n = 2;
    while ctx.component_names.contains(&name) {
        name = format!("{base}{n}");
        n += 1;
    }
    ctx.component_names.push(name.clone());
    name
}

fn markup(ctx: &mut Ctx, ir: &Ir, depth: usize, out: &mut String, extra: &str) {
    let indent = "  ".repeat(depth);
    // Named top-level sections become components (React/Tailwind), so the
    // page file reads as Header/Hero/Features/… and diffs stay local.
    if ctx.web.is_jsx() && !ctx.extracting
        && ctx.template.is_none() && depth == ctx.root_depth + 1
        && matches!(ir.tag, "header" | "footer" | "section")
        && !ir.layer.is_empty() && node_count(ir) >= if ir.tag == "section" { 4 } else { 2 }
    {
        let base = match ir.tag {
            "header" => "Header".to_string(),
            "footer" => "Footer".to_string(),
            _ => format!("{}Section", pascal(&ir.layer)),
        };
        let name = unique_component(ctx, &base);
        let mut body = String::new();
        ctx.extracting = true;
        markup_node(ctx, ir, 2, &mut body, "");
        ctx.extracting = false;
        ctx.components.push(format!(
            "function {name}() {{\n  return (\n{body}  );\n}}\n"));
        out.push_str(&format!("{indent}<{name} />\n"));
        return;
    }
    // Optional divider inside a deduped template row.
    let is_template_divider = ctx.template.as_ref()
        .map(|t| t.divider_id == Some(ir.id)).unwrap_or(false);
    if is_template_divider {
        match ctx.web {
            _ if ctx.web.is_jsx() || ctx.web == Web::Astro => {
                out.push_str(&format!("{indent}{{row.divider && (\n"));
                markup_node(ctx, ir, depth + 1, out, extra);
                out.push_str(&format!("{indent})}}\n"));
                return;
            }
            Web::Svelte => {
                out.push_str(&format!("{indent}{{#if row.divider}}\n"));
                markup_node(ctx, ir, depth + 1, out, extra);
                out.push_str(&format!("{indent}{{/if}}\n"));
                return;
            }
            Web::Vue => {
                markup_node(ctx, ir, depth, out, " v-if=\"row.divider\"");
                return;
            }
            Web::Alpine => {
                markup_node(ctx, ir, depth, out,
                    " x-show=\"row.divider\" x-cloak");
                return;
            }
            Web::Blade => {
                out.push_str(&format!("{indent}@if($row['divider'])\n"));
                markup_node(ctx, ir, depth + 1, out, extra);
                out.push_str(&format!("{indent}@endif\n"));
                return;
            }
            Web::Templ => {
                out.push_str(&format!("{indent}if row.Divider {{\n"));
                markup_node(ctx, ir, depth + 1, out, extra);
                out.push_str(&format!("{indent}}}\n"));
                return;
            }
            _ if ctx.web.is_jinja_family() || ctx.web == Web::Liquid => {
                out.push_str(&format!("{indent}{{% if row.divider %}}\n"));
                markup_node(ctx, ir, depth + 1, out, extra);
                out.push_str(&format!("{indent}{{% endif %}}\n"));
                return;
            }
            Web::Html => {}
            _ => {}
        }
    }
    // Repeated rows -> data array + mapped template.
    if ctx.template.is_none() && ctx.web != Web::Html && ir.children.len() >= 3 {
        let taken: Vec<String> = ctx.arrays.iter().map(|a| a.name.clone()).collect();
        if let Some(dedupe) = detect_dedupe(ir, ctx.web, &taken) {
            let array_name = dedupe.array.name.clone();
            let key_field = dedupe.array.key_field.clone();
            let component_name = dedupe.array.component_name.clone();
            let type_name = dedupe.array.type_name.clone();
            ctx.arrays.push(dedupe.array);
            out.push_str(&format!("{indent}<{}{}>\n", ir.tag, attrs(ctx, ir, extra)));
            let saved = ctx.template.replace(dedupe.template);
            match ctx.web {
                _ if ctx.web.is_jsx() => {
                    // Template becomes a typed row component.
                    let name = unique_component(ctx, &component_name);
                    let mut body = String::new();
                    markup_node(ctx, &dedupe.child, 2, &mut body, "");
                    ctx.components.push(format!(
                        "function {name}({{ row }}: {{ row: {type_name} }}) {{\n  return (\n{body}  );\n}}\n"));
                    out.push_str(&format!(
                        "{indent}  {{{array_name}.map((row) => <{name} key={{row.{key_field}}} row={{row}} />)}}\n"));
                }
                Web::Vue => {
                    markup_node(ctx, &dedupe.child, depth + 1, out,
                        &format!(" v-for=\"row in {array_name}\" :key=\"row.{key_field}\""));
                }
                Web::Alpine => {
                    // CSP build: x-for expression is a plain property
                    // path on the registered component; key binds the
                    // row field. Row text via x-text (escaped).
                    out.push_str(&format!(
                        "{indent}  <template x-for=\"row in {array_name}\" x-bind:key=\"row.{key_field}\">\n"));
                    markup_node(ctx, &dedupe.child, depth + 2, out, "");
                    out.push_str(&format!("{indent}  </template>\n"));
                }
                Web::Svelte => {
                    out.push_str(&format!("{indent}  {{#each {array_name} as row (row.{key_field})}}\n"));
                    markup_node(ctx, &dedupe.child, depth + 2, out, "");
                    out.push_str(&format!("{indent}  {{/each}}\n"));
                }
                Web::Astro => {
                    // Static render: no key, no hydration directive —
                    // islands are a human decision (stack_lint flags
                    // client:* on likely-static components).
                    out.push_str(&format!("{indent}  {{{array_name}.map((row) => (\n"));
                    markup_node(ctx, &dedupe.child, depth + 2, out, "");
                    out.push_str(&format!("{indent}  ))}}\n"));
                }
                Web::Blade => {
                    out.push_str(&format!("{indent}  @foreach(${array_name} as $row)\n"));
                    markup_node(ctx, &dedupe.child, depth + 2, out, "");
                    out.push_str(&format!("{indent}  @endforeach\n"));
                }
                Web::Templ => {
                    out.push_str(&format!(
                        "{indent}  for _, row := range {} {{\n", pascal(&array_name)));
                    markup_node(ctx, &dedupe.child, depth + 2, out, "");
                    out.push_str(&format!("{indent}  }}\n"));
                }
                _ if ctx.web.is_jinja_family() || ctx.web == Web::Liquid => {
                    out.push_str(&format!("{indent}  {{% for row in {array_name} %}}\n"));
                    markup_node(ctx, &dedupe.child, depth + 2, out, "");
                    out.push_str(&format!("{indent}  {{% endfor %}}\n"));
                }
                Web::Html => {}
                _ => {}
            }
            ctx.template = saved;
            out.push_str(&format!("{indent}</{}>\n", ir.tag));
            return;
        }
    }
    markup_node(ctx, ir, depth, out, extra);
}

fn markup_node(ctx: &mut Ctx, ir: &Ir, depth: usize, out: &mut String, extra: &str) {
    let indent = "  ".repeat(depth);
    if let Some(asset) = &ir.asset {
        match ctx.web {
            _ if ctx.web.is_jsx() || ctx.web == Web::Astro => out.push_str(&format!(
                "{indent}{{/* TODO(asset): replace with {asset} */}}\n")),
            Web::Blade => out.push_str(&format!(
                "{indent}{{{{-- TODO(asset): replace with {asset} --}}}}\n")),
            Web::Liquid => out.push_str(&format!(
                "{indent}{{% comment %}} TODO(asset): replace with {asset} {{% endcomment %}}\n")),
            Web::Templ => out.push_str(&format!(
                "{indent}// TODO(asset): replace with {asset}\n")),
            _ if ctx.web.is_jinja_family() => out.push_str(&format!(
                "{indent}{{# TODO(asset): replace with {asset} #}}\n")),
            _ => out.push_str(&format!(
                "{indent}<!-- TODO(asset): replace with {asset} -->\n")),
        }
    }
    let attr = attrs(ctx, ir, extra);
    if ir.tag == "input" {
        out.push_str(&format!("{indent}<input{attr} />\n"));
        return;
    }
    if ir.text.is_some() && ir.children.is_empty() {
        out.push_str(&format!("{indent}<{}{attr}>{}</{}>\n",
            ir.tag, text_content(ctx, ir), ir.tag));
        return;
    }
    if ir.children.is_empty() {
        if ctx.web.is_jsx() {
            out.push_str(&format!("{indent}<{}{attr} />\n", ir.tag));
        } else {
            out.push_str(&format!("{indent}<{}{attr}></{}>\n", ir.tag, ir.tag));
        }
        return;
    }
    out.push_str(&format!("{indent}<{}{attr}>\n", ir.tag));
    if ir.tag == "form" && ctx.web == Web::Blade {
        out.push_str(&format!("{indent}  @csrf\n"));
    }
    for child in &ir.children {
        markup(ctx, child, depth + 1, out, "");
    }
    out.push_str(&format!("{indent}</{}>\n", ir.tag));
}

/// Arabic-script share of the frame's copy: an RTL-authored frame exports
/// with dir=rtl and logical properties mapped from its physical geometry.
fn is_rtl(ir: &Ir) -> bool {
    fn count(ir: &Ir, arabic: &mut usize, total: &mut usize) {
        if let Some(text) = &ir.text {
            for c in text.chars() {
                if c.is_alphabetic() {
                    *total += 1;
                    if ('\u{0600}'..='\u{06FF}').contains(&c) {
                        *arabic += 1;
                    }
                }
            }
        }
        for child in &ir.children {
            count(child, arabic, total);
        }
    }
    let (mut arabic, mut total) = (0, 0);
    count(ir, &mut arabic, &mut total);
    total > 0 && arabic * 2 > total
}

fn generated_note(frame: &Value, target: &str, ir: &Ir) -> String {
    let assets = count_where(ir, &|n| n.asset.is_some());
    let placeholders = count_where(ir, &|n| is_placeholder(n));
    let actions = count_where(ir, &|n| n.tag == "button");
    let forms = count_where(ir, &|n| n.tag == "form");
    format!("Generated by design2code v3.3 (FigCraft plugin) from frame \"{}\" — {target}.\n\
             Tokens: every colour is a defined token (bound variable first, then value-match,\n\
             then a palette token to rename); repeated spacing/type/radius are rem tokens.\n\
             Layout: flow inferred from auto-layout or geometry, logical properties for RTL,\n\
             fluid display type, wrapping card rows; absolute only for overlays.\n\
             TODO(agent): {assets} asset placeholder(s) [data-asset], {placeholders} labelled\n\
             placeholder(s) [data-placeholder], wire {actions} button(s) [data-action where\n\
             named; no href invented], {forms} form(s) need a submit handler; verify\n\
             breakpoints, tab/switch wiring and hover states against the real product.",
        comment_text(s(frame, "name")))
}

/// Plain-text context contract for template targets: which variables the
/// host must supply (deduped rows), their fields, and the escaping rule
/// that makes the emitted interpolation safe. Wrapped in the engine's
/// comment syntax by emit_web; comment terminators are neutralised.
fn context_contract(web: Web, arrays: &[ArrayDef], name: &str, frame_name: &str) -> String {
    let mut out = String::new();
    if arrays.is_empty() {
        out.push_str("Context: no repeated rows detected — static template, no variables required.\n");
    } else {
        out.push_str("Context contract — the host MUST supply:\n");
        for array in arrays {
            let fields: Vec<String> = array.fields.iter()
                .map(|(field, kind)| format!("{field}: {kind}")).collect();
            let var = match web {
                Web::Blade => format!("${}", array.name),
                Web::Templ => pascal(&array.name),
                _ => array.name.clone(),
            };
            out.push_str(&format!("  {var}: list of {{ {} }}\n", fields.join(", ")));
            if let Some(row) = array.rows.first() {
                let example: Vec<String> = row.iter().map(|(field, value)| match value {
                    FieldVal::Str(s) => format!("{field}={:?}", comment_text(s)),
                    FieldVal::Bool(b) => format!("{field}={b}"),
                }).collect();
                out.push_str(&format!("    e.g. first row: {}\n", example.join(", ")));
            }
        }
        out.push_str("Design copy above is placeholder data from the frame; replace with real content.\n");
    }
    out.push_str(match web {
        Web::Jinja => "Escaping: interpolation relies on Jinja autoescape — enable it for this template (select_autoescape([\"html\", \"jinja\"]) or autoescape=True). Never add the safe filter to these fields.\n",
        Web::Twig => "Escaping: Twig autoescape (html strategy, by .html.twig filename) escapes every interpolation. Never add the raw filter to these fields.\n",
        Web::Tera => "Escaping: Tera autoescapes only .html/.htm/.xml by default and .html.tera does NOT match (verified: fields render raw without it) — call tera.autoescape_on(vec![\".html.tera\"]) or rename the file to .html. Never add the safe filter.\n",
        Web::Askama => "Escaping: Askama escapes .html templates by default. Never use the safe filter on these fields.\n",
        Web::Nunjucks => "Escaping: set autoescape: true in the Nunjucks Environment (explicitly — do not rely on defaults). Never add the safe filter. NOTE: Nunjucks maintenance risk (frontend-landscape.md); prefer Jinja/Tera for new work.\n",
        Web::Blade => "Escaping: Blade {{ }} echoes are escaped (e()). Never convert these to raw echoes. Forms carry @csrf; wire the action/endpoint.\n",
        Web::Liquid => "Escaping: Liquid does NOT autoescape — every interpolation above carries the escape filter; keep it on any field you add. Schema block = Shopify section; delete it for a snippet.\n",
        Web::Templ => "Escaping: templ escapes text/attribute expressions. Never pass these fields through the templ Raw helper or URL helper without validation.\n",
        _ => "",
    });
    if web == Web::Askama {
        out.push_str(&format!(
            "Rust side (place beside your handlers; template path = this file):\n\
             use askama::Template;\n\
             #[derive(Template)] #[template(path = \"{}.html\")]\n\
             pub struct {name}Template {{ {} }}\n",
            kebab(frame_name),
            arrays.iter().map(|a| format!("pub {}: Vec<{}>", a.name, a.type_name))
                .collect::<Vec<_>>().join(", ")));
        for array in arrays {
            let fields: Vec<String> = array.fields.iter().map(|(field, kind)| {
                format!("pub {field}: {}", if *kind == "boolean" { "bool" } else { "String" })
            }).collect();
            out.push_str(&format!(
                "#[allow(non_snake_case)] pub struct {} {{ {} }}\n",
                array.type_name, fields.join(", ")));
        }
    }
    out
}

/// Go type + data declarations for the templ target (exported names).
fn templ_decls(arrays: &[ArrayDef]) -> String {
    let mut out = String::new();
    for array in arrays {
        out.push_str(&format!("type {} struct {{\n", array.type_name));
        for (field, kind) in &array.fields {
            out.push_str(&format!("\t{} {}\n", pascal(field),
                if *kind == "boolean" { "bool" } else { "string" }));
        }
        out.push_str("}\n\n");
        out.push_str(&format!("var {} = []{}{{\n", pascal(&array.name), array.type_name));
        for row in &array.rows {
            let fields: Vec<String> = row.iter().map(|(field, value)| match value {
                FieldVal::Str(s) => format!("{}: \"{}\"", pascal(field), esc_js(s)),
                FieldVal::Bool(b) => format!("{}: {b}", pascal(field)),
            }).collect();
            out.push_str(&format!("\t{{ {} }},\n", fields.join(", ")));
        }
        out.push_str("}\n\n");
    }
    out
}

fn emit_web(web: Web, frame: &Value, ir: &Ir, tokens: &Tokens) -> String {
    let font_family = first_font(ir);
    let rtl = is_rtl(ir);
    let mut root = ir.clone();
    let mut rules: Vec<(String, Vec<Prop>)> = Vec::new();
    let mut scale_tokens: Vec<(String, String)> = Vec::new();
    if web != Web::Tailwind {
        rules.push(("shell".to_string(), vec![
            prop("width", "100%".into()),
            prop("max-width", px(f(frame, "width"))),
            prop("margin-inline", "auto".into()),
        ]));
        let mut by_props = BTreeMap::new();
        let mut counter = 0;
        assign_classes(&mut root, &font_family, rtl, f(frame, "width"),
            &mut rules, &mut by_props, &mut counter);
        scale_tokens = tokenize_rules(&mut rules[1..]);
        if !font_family.is_empty() {
            scale_tokens.push(("--font-sans".to_string(),
                format!("{font_family}, system-ui, sans-serif")));
            for (_, props) in rules.iter_mut() {
                for prop in props.iter_mut() {
                    if prop.name == "font-family" {
                        prop.value = "var(--font-sans)".to_string();
                    }
                }
            }
        }
    }
    let depth = match web {
        Web::Svelte => 1,
        _ if web.is_jsx() => 3,
        _ => 2,
    };
    let mut ctx = Ctx {
        web,
        font_family: font_family.clone(),
        multi_lh: multi_lh_sizes(ir),
        arrays: Vec::new(),
        template: None,
        rtl,
        frame_w: f(frame, "width"),
        components: Vec::new(),
        component_names: Vec::new(),
        root_depth: depth,
        extracting: false,
    };
    let mut body = String::new();
    markup(&mut ctx, &root, depth, &mut body, "");
    let typed = web.is_jsx() || matches!(web, Web::Vue | Web::Svelte | Web::Astro);
    let arrays_js: String = ctx.arrays.iter()
        .map(|a| array_js(a, typed)).collect::<Vec<_>>().join("\n");
    // Section components before row components: heading order reads
    // correctly top-to-bottom (function declarations hoist either way).
    let mut ordered: Vec<&String> = ctx.components.iter()
        .filter(|c| !c.contains("{ row }")).collect();
    ordered.extend(ctx.components.iter().filter(|c| c.contains("{ row }")));
    let components_js = ordered.iter().map(|c| c.as_str())
        .collect::<Vec<_>>().join("\n");
    let name = pascal(s(frame, "name"));
    let note = generated_note(frame, web.label(), ir);
    let dir_attr = if rtl { " dir=\"rtl\" lang=\"ar\"" } else { "" };
    let css_block = |global_root: bool| -> String {
        let root_css = if tokens.enabled && (!tokens.defs.is_empty() || !scale_tokens.is_empty()) {
            let css = tokens.css_root_extra(&scale_tokens);
            if global_root {
                css.replacen(":root", ":global(:root)", 1)
            } else {
                css
            }
        } else {
            String::new()
        };
        format!("{root_css}\n{GLOBAL_CSS}{}", css_rules(&rules))
    };
    // Astro: tokens + globals must be is:global (scoped styles cannot
    // reach :root or *); component rules stay scoped to this file.
    let astro_global_css = {
        let root_css = if tokens.enabled && (!tokens.defs.is_empty() || !scale_tokens.is_empty()) {
            tokens.css_root_extra(&scale_tokens)
        } else { String::new() };
        format!("{root_css}\n{GLOBAL_CSS}")
    };
    let arrays_block = if arrays_js.is_empty() { String::new() } else { format!("\n{arrays_js}") };
    let components_block = if components_js.is_empty() {
        String::new()
    } else { format!("\n{components_js}") };
    match web {
        Web::React => {
            let arrays = &arrays_block;
            let components = &components_block;
            format!(
                "// {}\n// Runtime: Vite SPA (client component; hooks/handlers allowed here).\nimport React from \"react\";\n{arrays}{components}\n\
                 export interface {name}Props {{ className?: string }}\n\n\
                 export default function {name}({{ className }}: {name}Props) {{\n  return (\n    <main className={{className ? `shell ${{className}}` : \"shell\"}}{dir_attr}>\n\
                 \x20     <style>{{`{}`}}</style>\n{body}    </main>\n  );\n}}\n",
                note.replace('\n', "\n// "), css_block(false).replace('`', ""))
        }
        Web::Tailwind => {
            // Line-commented: a /* */ wrapper would be closed early by the
            // palette comment inside the theme block.
            let theme = tokens.theme_css(&collect_theme(ir, &font_family, f(frame, "width")))
                .lines().map(|line| format!("// {line}"))
                .collect::<Vec<_>>().join("\n");
            let arrays = &arrays_block;
            let components = &components_block;
            format!(
                "// {}\n// Tailwind CSS v4: uncomment this into your CSS entry (with @import \"tailwindcss\";)\n\
                 // so token colours, type and radius resolve as theme utilities:\n{theme}\n\
                 import React from \"react\";\n{arrays}{components}\n\
                 export interface {name}Props {{ className?: string }}\n\n\
                 export default function {name}({{ className }}: {name}Props) {{\n  return (\n\
                 \x20   <main className={{`w-full max-w-shell mx-auto ${{className ?? \"\"}}`}}{dir_attr}>\n{body}    </main>\n  );\n}}\n",
                note.replace('\n', "\n// "))
        }
        Web::ReactNext => {
            format!(
                "// {}\n// Runtime: Next App Router SERVER component — no hooks, no event handlers,\n\
                 // no 'use client' (add it only to a small interactive island you extract).\n\
                 // Place as app/<route>/page.tsx or components/{name}.tsx. If it is a page,\n\
                 // uncomment: export const metadata = {{ title: \"{}\" }};\n\
                 // Move the <style> block into globals.css / a CSS module for production;\n\
                 // it is inlined here only to keep the export single-file. Forms post\n\
                 // natively (method=post) until wired to a Server Action / route handler.\n\
                 {arrays_block}{components_block}\n\
                 export interface {name}Props {{ className?: string }}\n\n\
                 export default function {name}({{ className }}: {name}Props) {{\n  return (\n    <main className={{className ? `shell ${{className}}` : \"shell\"}}{dir_attr}>\n\
                 \x20     <style>{{`{}`}}</style>\n{body}    </main>\n  );\n}}\n",
                note.replace('\n', "\n// "), esc_js(s(frame, "name")),
                css_block(false).replace('`', ""))
        }
        Web::ReactRouter => {
            format!(
                "// {}\n// Runtime: React Router framework mode route module — place under\n\
                 // app/routes/ and register in app/routes.ts. Add loader/action for data\n\
                 // and mutations; swap the placeholder form handler for <Form> from\n\
                 // \"react-router\" when wiring. Types: import type {{ Route }} from\n\
                 // \"./+types/<route>\" (generated; path depends on the route file).\n\
                 {arrays_block}{components_block}\n\
                 export function meta() {{\n  return [{{ title: \"{}\" }}];\n}}\n\n\
                 export interface {name}Props {{ className?: string }}\n\n\
                 export default function {name}({{ className }}: {name}Props) {{\n  return (\n    <main className={{className ? `shell ${{className}}` : \"shell\"}}{dir_attr}>\n\
                 \x20     <style>{{`{}`}}</style>\n{body}    </main>\n  );\n}}\n",
                note.replace('\n', "\n// "), esc_js(s(frame, "name")),
                css_block(false).replace('`', ""))
        }
        Web::Astro => {
            // Static by default: no client:* directive is emitted —
            // hydration is a human decision per island (stack_lint
            // reflex-flags client:load/idle/visible on static markup).
            // lang/dir belong on <html> in the layout (see the Astro
            // adapter scaffold); dir_attr here only mirrors an
            // RTL-authored frame inside an LTR page.
            format!(
                "---\n// {}\n// Astro component: static HTML, zero JS shipped. Extract interactive\n\
                 // islands into framework components and hydrate deliberately.\n\
                 interface Props {{ class?: string }}\n\
                 const {{ class: className }} = Astro.props;\n{arrays_block}---\n\
                 <main class:list={{[\"shell\", className]}}{dir_attr}>\n{body}</main>\n\n\
                 <style is:global>\n{astro_global_css}</style>\n\n\
                 <style>\n{}</style>\n",
                note.replace('\n', "\n// "), css_rules(&rules))
        }
        Web::Jinja | Web::Twig | Web::Tera | Web::Askama | Web::Nunjucks
        | Web::Blade | Web::Liquid | Web::Templ => {
            let contract = context_contract(web, &ctx.arrays, &name, s(frame, "name"));
            // Neutralise comment terminators that frame copy could carry.
            let text = format!("{note}\n{contract}")
                .replace("#}", "# }").replace("--}}", "-- }}")
                .replace("%}", "% }").replace("-->", "-- >");
            let css = css_block(false);
            match web {
                Web::Blade => format!(
                    "{{{{-- {text}--}}}}\n<main class=\"shell\"{dir_attr}>\n{body}</main>\n\n<style>\n{css}</style>\n"),
                Web::Liquid => {
                    let schema_name: String = s(frame, "name").chars().take(25).collect();
                    format!(
                        "{{% comment %}}\n{text}{{% endcomment %}}\n<main class=\"shell\"{dir_attr}>\n{body}</main>\n\n<style>\n{css}</style>\n\n\
                         {{% schema %}}\n{{\n  \"name\": \"{}\",\n  \"settings\": [],\n  \"presets\": [{{ \"name\": \"{}\" }}]\n}}\n{{% endschema %}}\n",
                        esc_js(&schema_name), esc_js(&schema_name))
                }
                Web::Templ => format!(
                    "// {}\n// TODO: rename package to the component package this file joins.\n\
                     package components\n\n{}\ntempl {name}() {{\n\t<main class=\"shell\"{dir_attr}>\n{body}\t</main>\n\t<style>\n{css}\t</style>\n}}\n",
                    text.replace('\n', "\n// "), templ_decls(&ctx.arrays)),
                _ => format!(
                    "{{# {text}#}}\n<main class=\"shell\"{dir_attr}>\n{body}</main>\n\n<style>\n{css}</style>\n"),
            }
        }
        Web::Html => {
            let (lang, dir) = if rtl { ("ar", " dir=\"rtl\"") } else { ("en", "") };
            format!(
                "<!doctype html>\n<!-- {note} -->\n<html lang=\"{lang}\"{dir}>\n<head>\n\
                 \x20 <meta charset=\"utf-8\" />\n\
                 \x20 <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />\n\
                 \x20 <title>{}</title>\n  <style>\n    body {{ margin: 0; }}\n{}  </style>\n</head>\n<body>\n\
                 \x20 <main class=\"shell\">\n{body}  </main>\n</body>\n</html>\n",
                esc_text(s(frame, "name")), css_block(false))
        }
        Web::Alpine => {
            // Alpine CSP lane: component registered with Alpine.data
            // (no inline expressions, no unsafe-eval), rows are data
            // on the component, text via x-text (escaped, no x-html).
            // Runtime is NOT inlined: vendor @alpinejs/csp pinned
            // exact offline and load it after this registration.
            let (lang, dir) = if rtl { ("ar", " dir=\"rtl\"") } else { ("en", "") };
            let component = { let mut c = name.chars(); match c.next() { Some(first) => first.to_lowercase().collect::<String>() + c.as_str(), None => "frame".to_string() } };
            let data_fields: String = ctx.arrays.iter()
                .map(|a| {
                    let rows: Vec<String> = a.rows.iter().map(|row| {
                        let fields: Vec<String> = row.iter().map(|(n, v)| match v {
                            FieldVal::Str(s) if n.ends_with("Color") => format!("{n}: \"color: {}\"", esc_js(s)),
                            FieldVal::Str(s) => format!("{n}: \"{}\"", esc_js(s)),
                            FieldVal::Bool(b) => format!("{n}: {b}"),
                        }).collect();
                        format!("      {{ {} }}", fields.join(", "))
                    }).collect();
                    format!("    {}: [\n{},\n    ],\n", a.name, rows.join(",\n"))
                }).collect();
            format!(
                "<!doctype html>\n<!-- {note} -->\n<!-- Alpine CSP lane: vendor @alpinejs/csp pinned exact (3.17.6 proven) offline with its MIT licence; move the registration script below into an external .js file (inline script would break script-src 'self') and load it BEFORE the CSP runtime; page CSP script-src 'self' (standard build would force unsafe-eval). Enhance, never gate: content/forms work with JS off. -->\n<html lang=\"{lang}\"{dir}>\n<head>\n\
                 \x20 <meta charset=\"utf-8\" />\n\
                 \x20 <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />\n\
                 \x20 <title>{}</title>\n  <style>\n    body {{ margin: 0; }}\n    [x-cloak] {{ display: none !important; }}\n{}  </style>\n</head>\n<body>\n\
                 \x20 <main class=\"shell\" x-data=\"{component}\">\n{body}  </main>\n\
                 \x20 <script>\n\
                 \x20 document.addEventListener(\"alpine:init\", function () {{\n\
                 \x20   Alpine.data(\"{component}\", function () {{\n\
                 \x20     return {{\n{data_fields}\
                 \x20     }};\n  }});\n}});\n  </script>\n\
                 \x20 <!-- TODO(agent): extract registration above to external .js, then load vendored @alpinejs/csp pinned script after it. -->\n</body>\n</html>\n",
                esc_text(s(frame, "name")), css_block(false))
        }
        Web::Vue => {
            let script = if arrays_js.is_empty() {
                String::new()
            } else {
                format!("<script setup lang=\"ts\">\n{arrays_js}</script>\n\n")
            };
            format!(
                "<!-- {note} -->\n{script}<template>\n  <main class=\"shell\"{dir_attr}>\n{body}  </main>\n</template>\n\n\
                 <style scoped>\n{}</style>\n",
                css_block(true))
        }
        Web::Svelte => {
            let script = if arrays_js.is_empty() {
                String::new()
            } else {
                format!("<script lang=\"ts\">\n{arrays_js}</script>\n\n")
            };
            format!(
                "<!-- {note} -->\n{script}<main class=\"shell\"{dir_attr}>\n{body}</main>\n\n\
                 <style>\n{}</style>\n",
                css_block(true))
        }
    }
}

// ---------------------------------------------------------------- SwiftUI

fn swift_fill(fill: &Fill) -> String {
    match fill {
        Fill::Solid(c) => c.swift(),
        Fill::Gradient(stops) => format!(
            "LinearGradient(gradient: Gradient(stops: [{}]), startPoint: .top, endPoint: .bottom)",
            stops.iter().map(|(c, p)| format!(".init(color: {}, location: {:.2})", c.swift(), p))
                .collect::<Vec<_>>().join(", ")),
    }
}

fn swift_weight(weight: f64) -> &'static str {
    match weight as i64 {
        0..=250 => ".ultraLight",
        251..=350 => ".light",
        351..=450 => ".regular",
        451..=550 => ".medium",
        551..=650 => ".semibold",
        651..=750 => ".bold",
        751..=850 => ".heavy",
        _ => ".black",
    }
}

fn swift_alignment(text_align: &str) -> &'static str {
    match text_align {
        "center" => ".center",
        "right" => ".trailing",
        _ => ".leading",
    }
}

/// Placement modifiers: margins as padding, fixed/min sizes, grow/stretch
/// as maxWidth. Absolute overlays use offset (no `.position` anywhere).
fn swift_place_mods(ir: &Ir, parent_dir: Option<Dir>) -> String {
    let mut mods = String::new();
    match &ir.place {
        Place::Root => {
            mods.push_str(" .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)");
        }
        Place::Flow { mt, ml, mr, mb, grow, align_self, w, h, .. } => {
            match w {
                Size::Fixed(v) => mods.push_str(&format!(" .frame(width: {})", num(*v))),
                Size::Pct(pct) => mods.push_str(&format!(
                    " .containerRelativeFrame(.horizontal) {{ length, _ in length * {:.3} }}",
                    pct / 100.0)),
                Size::Full => mods.push_str(" .frame(maxWidth: .infinity)"),
                _ => {
                    let stretch = *grow
                        || (parent_dir == Some(Dir::Column) && !ir.is_shape());
                    if stretch {
                        mods.push_str(&format!(
                            " .frame(maxWidth: .infinity, alignment: {})",
                            swift_alignment(&ir.text_align)));
                    }
                }
            }
            match h {
                Size::Fixed(v) => mods.push_str(&format!(" .frame(height: {})", num(*v))),
                Size::Min(v) => mods.push_str(&format!(" .frame(minHeight: {})", num(*v))),
                _ => {}
            }
            if matches!(ir.place, Place::Flow { centered: true, .. })
                && parent_dir == Some(Dir::Column) {
                mods.push_str(" .frame(maxWidth: .infinity, alignment: .center)");
            }
            if *align_self == Some(Align::Center) && parent_dir == Some(Dir::Column) {
                mods.push_str(" .frame(maxWidth: .infinity, alignment: .center)");
            }
            if *align_self == Some(Align::Stretch) && parent_dir == Some(Dir::Row) {
                mods.push_str(" .frame(maxHeight: .infinity)");
            }
            if *mt != 0.0 {
                mods.push_str(&format!(" .padding(.top, {})", num(*mt)));
            }
            if *ml != 0.0 {
                mods.push_str(&format!(" .padding(.leading, {})", num(*ml)));
            }
            if *mr != 0.0 {
                mods.push_str(&format!(" .padding(.trailing, {})", num(*mr)));
            }
            if *mb != 0.0 {
                mods.push_str(&format!(" .padding(.bottom, {})", num(*mb)));
            }
        }
        Place::Absolute { x, y, w, h, .. } => {
            if let Size::Fixed(v) = w {
                mods.push_str(&format!(" .frame(width: {})", num(*v)));
            }
            if let Size::Fixed(v) = h {
                mods.push_str(&format!(" .frame(height: {})", num(*v)));
            }
            mods.push_str(&format!(" .offset(x: {}, y: {})", num(*x), num(*y)));
        }
    }
    mods
}

fn swift_text(ir: &Ir) -> String {
    let mut mods = format!(".font(.custom(\"{}\", size: {}).weight({}))",
        esc_swift(&ir.font_family), num(ir.font_size), swift_weight(ir.font_weight));
    let colour = ir.fg.as_ref()
        .or_else(|| ir.fill.as_ref().and_then(|fill| fill.solid()));
    if let Some(colour) = colour {
        mods.push_str(&format!(" .foregroundStyle({})", colour.swift()));
    }
    match ir.text_align.as_str() {
        "center" => mods.push_str(" .multilineTextAlignment(.center)"),
        "right" => mods.push_str(" .multilineTextAlignment(.trailing)"),
        _ => {}
    }
    if ir.line_height <= 0.0 || ir.h <= ir.line_height * 1.5 {
        mods.push_str(" .lineLimit(1)");
    }
    format!("Text(\"{}\") {mods}", esc_swift(ir.text.as_deref().unwrap_or_default()))
}

fn swift_node(ir: &Ir, depth: usize, parent_dir: Option<Dir>, out: &mut String) {
    let indent = "    ".repeat(depth);
    let layer_comment = if ir.layer.is_empty() || ir.synthetic {
        String::new()
    } else {
        format!(" // {}", comment_text(&ir.layer))
    };
    let place = swift_place_mods(ir, parent_dir);
    let mut a11y = String::new();
    if ir.aria_hidden {
        a11y.push_str(" .accessibilityHidden(true)");
    }
    if let Some(label) = &ir.aria_label {
        a11y.push_str(&format!(" .accessibilityLabel(\"{}\")", esc_swift(label)));
    }
    if ir.aria_current {
        a11y.push_str(" .accessibilityAddTraits(.isSelected)");
    }
    if matches!(ir.tag, "h1" | "h2") {
        a11y.push_str(" .accessibilityAddTraits(.isHeader)");
    }
    if let Some((value, label)) = &ir.progress {
        a11y.push_str(&format!(
            " .accessibilityElement(children: .ignore) .accessibilityLabel(\"{}\") .accessibilityValue(\"{}%\")",
            esc_swift(label), value));
    }

    // Text leaf, or a flattened button label.
    if ir.tag == "input" {
        out.push_str(&format!(
            "{indent}TextField(\"{}\", text: .constant(\"\")){place}{a11y}{layer_comment}\n",
            esc_swift(ir.text.as_deref().unwrap_or_default().trim())));
        return;
    }
    if ir.text.is_some() && ir.children.is_empty() {
        if ir.tag == "button" {
            // Only a flattened button (fg set) has a background fill; a text
            // button's fill is its text colour.
            let bg = match (&ir.fg, &ir.fill) {
                (Some(_), Some(fill)) => format!(
                    " .frame(minHeight: {}) .background(RoundedRectangle(cornerRadius: {}).fill({}))",
                    num(ir.h), num(ir.radius), swift_fill(fill)),
                _ => String::new(),
            };
            out.push_str(&format!(
                "{indent}Button(action: {{}}) {{ {} .frame(maxWidth: .infinity){bg} }} .buttonStyle(.plain){place}{a11y}{layer_comment}\n",
                swift_text(ir)));
        } else {
            out.push_str(&format!("{indent}{}{place}{a11y}{layer_comment}\n", swift_text(ir)));
        }
        return;
    }

    // Shape leaf.
    if ir.is_shape() {
        let shape = if ir.ellipse {
            "Ellipse()".to_string()
        } else {
            format!("RoundedRectangle(cornerRadius: {})", num(ir.radius))
        };
        let mut view = shape.clone();
        match &ir.fill {
            Some(fill) => view.push_str(&format!(".fill({})", swift_fill(fill))),
            None => view.push_str(".fill(Color.clear)"),
        }
        if let Some((weight, colour)) = &ir.stroke {
            view.push_str(&format!(" .overlay({shape}.stroke({}, lineWidth: {}))",
                colour.swift(), num(*weight)));
        }
        out.push_str(&format!("{indent}{view}{place}{a11y}{layer_comment}\n"));
        return;
    }

    // Container: stack of flow children, absolute children as overlays.
    let (flow, absolute): (Vec<&Ir>, Vec<&Ir>) = ir.children.iter()
        .partition(|c| !c.place.is_absolute());
    let dir = match &ir.layout {
        Layout::Flex { dir, .. } => Some(*dir),
        _ => None,
    };
    let stack_open = match &ir.layout {
        Layout::Flex { dir: Dir::Column, align, .. } => {
            let alignment = match align {
                Align::Center => ".center",
                Align::End => ".trailing",
                _ => ".leading",
            };
            format!("VStack(alignment: {alignment}, spacing: 0) {{")
        }
        Layout::Flex { dir: Dir::Row, .. } => {
            let centred = flow.iter().any(|c| matches!(c.place,
                Place::Flow { align_self: Some(Align::Center), .. }));
            format!("HStack(alignment: {}, spacing: 0) {{",
                if centred { ".center" } else { ".top" })
        }
        Layout::Grid { cols, gap, cross_gap, .. } => format!(
            "LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: {}), count: {cols}), spacing: {}) {{",
            num(*gap), num(*cross_gap)),
        _ => "ZStack(alignment: .topLeading) {".to_string(),
    };
    let gap = match &ir.layout {
        Layout::Flex { gap, .. } => *gap,
        _ => 0.0,
    };
    let mut body = String::new();
    let child_indent = "    ".repeat(depth + 1);
    for (index, child) in flow.iter().enumerate() {
        if matches!(child.place, Place::Flow { mt_auto: true, .. }) {
            body.push_str(&format!("{child_indent}Spacer(minLength: 8)\n"));
        }
        if matches!(child.place, Place::Flow { ml_auto: true, .. }) {
            body.push_str(&format!("{child_indent}Spacer(minLength: 8)\n"));
        }
        if index > 0 && gap > 0.0 {
            // Container gap as a fixed spacer keeps child margins exact.
            match dir {
                Some(Dir::Column) => body.push_str(&format!(
                    "{child_indent}Spacer().frame(height: {})\n", num(gap))),
                Some(Dir::Row) => body.push_str(&format!(
                    "{child_indent}Spacer().frame(width: {})\n", num(gap))),
                None => {}
            }
        }
        swift_node(child, depth + 1, dir, &mut body);
    }
    let mut stack = format!("{stack_open}\n{body}{indent}}}");
    if !absolute.is_empty() && !matches!(ir.layout, Layout::Absolute) {
        let mut overlays = String::new();
        for child in &absolute {
            swift_node(child, depth + 2, None, &mut overlays);
        }
        stack = format!(
            "ZStack(alignment: .topLeading) {{\n{indent}    {stack}\n{overlays}{indent}}}");
    } else if matches!(ir.layout, Layout::Absolute) {
        let mut overlays = String::new();
        for child in &absolute {
            swift_node(child, depth + 1, None, &mut overlays);
        }
        stack = format!("ZStack(alignment: .topLeading) {{\n{overlays}{indent}}}");
    }
    // Container padding, background, border, clip.
    let mut mods = String::new();
    if let Layout::Flex { pad, .. } | Layout::Grid { pad, .. } = &ir.layout {
        if pad.iter().any(|p| *p != 0.0) {
            mods.push_str(&format!(
                " .padding(EdgeInsets(top: {}, leading: {}, bottom: {}, trailing: {}))",
                num(pad[0]), num(pad[3]), num(pad[2]), num(pad[1])));
        }
    }
    if let Some(fill) = &ir.fill {
        mods.push_str(&format!(
            " .background(RoundedRectangle(cornerRadius: {}).fill({}))",
            num(ir.radius), swift_fill(fill)));
    }
    if let Some((weight, colour)) = &ir.stroke {
        mods.push_str(&format!(
            " .overlay(RoundedRectangle(cornerRadius: {}).stroke({}, lineWidth: {}))",
            num(ir.radius), colour.swift(), num(*weight)));
    }
    if let Some((weight, colour)) = &ir.border_top {
        mods.push_str(&format!(
            " .overlay(alignment: .top) {{ Rectangle().fill({}).frame(height: {}) }}",
            colour.swift(), num(*weight)));
    }
    if ir.clip && ir.radius > 0.0 {
        mods.push_str(&format!(
            " .clipShape(RoundedRectangle(cornerRadius: {}))", num(ir.radius)));
    }
    if ir.tag == "button" {
        out.push_str(&format!(
            "{indent}Button(action: {{}}) {{\n{indent}    {stack}{mods}\n{indent}}} .buttonStyle(.plain){place}{a11y}{layer_comment}\n"));
    } else {
        out.push_str(&format!("{indent}{stack}{mods}{place}{a11y}{layer_comment}\n"));
    }
}

fn emit_swiftui(frame: &Value, ir: &Ir, tokens: &Tokens) -> String {
    let name = pascal(s(frame, "name"));
    let mut body = String::new();
    swift_node(ir, 2, None, &mut body);
    let colours = if tokens.defs.is_empty() {
        String::new()
    } else {
        let mut lines = String::new();
        let mut palette_comment = false;
        for (var, hex, origin) in &tokens.defs {
            if *origin == Origin::Palette && !palette_comment {
                lines.push_str("    // palette: colours used in the design with no variable — rename to real tokens\n");
                palette_comment = true;
            }
            lines.push_str(&format!("    static let {} = {}\n",
                swift_token_name(var), swift_hex(hex)));
        }
        format!("\nextension Color {{\n{lines}}}\n")
    };
    format!(
        "// {}\nimport SwiftUI\n{colours}\nstruct {name}View: View {{\n    var body: some View {{\n{body}    }}\n}}\n",
        generated_note(frame, "SwiftUI", ir)
            .replace("button elements", "Button")
            .replace("aria-hidden", "accessibilityHidden")
            .replace('\n', "\n// "))
}

/// Manifest JSON: the semantic layer tree + tokens, for diffing two
/// exports (what changed in the design?) without reading generated code.
/// Stable key order and rounded geometry keep diffs minimal.
fn emit_manifest(frame: &Value, ir: &Ir, tokens: &Tokens) -> String {
    fn node(ir: &Ir) -> Value {
        let mut map = serde_json::Map::new();
        map.insert("layer".into(), json!(ir.layer));
        map.insert("tag".into(), json!(ir.tag));
        if let Some(text) = &ir.text {
            map.insert("text".into(), json!(text));
        }
        if let Some(asset) = &ir.asset {
            map.insert("asset".into(), json!(asset));
        }
        if is_placeholder(ir) {
            map.insert("placeholder".into(), json!(true));
        }
        map.insert("box".into(), json!([
            ir.x.round() as i64, ir.y.round() as i64,
            ir.w.round() as i64, ir.h.round() as i64]));
        if !ir.children.is_empty() {
            map.insert("children".into(),
                json!(ir.children.iter().map(node).collect::<Vec<_>>()));
        }
        Value::Object(map)
    }
    let manifest = json!({
        "generator": concat!("design2code ", env!("CARGO_PKG_VERSION")),
        "frame": s(frame, "name"),
        "rtl": is_rtl(ir),
        "tokens": tokens.defs.iter().map(|(var, hex, origin)| json!({
            "name": var, "value": hex,
            "origin": if *origin == Origin::Palette { "palette" } else { "variable" },
        })).collect::<Vec<_>>(),
        "counts": {
            "buttons": count_where(ir, &|n| n.tag == "button"),
            "assets": count_where(ir, &|n| n.asset.is_some()),
            "placeholders": count_where(ir, &|n| is_placeholder(n)),
            "absolute": count_where(ir, &|n| n.place.is_absolute()),
        },
        "tree": node(ir),
    });
    format!("{}\n", serde_json::to_string_pretty(&manifest).unwrap_or_default())
}

// ---------------------------------------------------------------- targets / entry

#[derive(Clone, Copy, Debug, PartialEq)]
enum Target {
    React,
    ReactNext,
    ReactRouter,
    Html,
    Tailwind,
    Vue,
    Svelte,
    Astro,
    Alpine,
    Jinja,
    Twig,
    Tera,
    Askama,
    Nunjucks,
    Blade,
    Liquid,
    Templ,
    SwiftUi,
    Manifest,
}

impl Target {
    /// Accepts the manifest select labels and short slugs (headless params).
    fn parse(value: &str) -> Target {
        match value.trim().to_lowercase().as_str() {
            "html" | "html + css" => Target::Html,
            "tailwind" | "react + tailwind css v4" | "react + tailwind" => Target::Tailwind,
            "vue" | "vue sfc" => Target::Vue,
            "svelte" => Target::Svelte,
            "astro" => Target::Astro,
            "alpine" | "alpine.js" | "alpine.js (csp build)" | "alpine csp" => Target::Alpine,
            "next" | "react next" | "react tsx (next app router)" | "next app router" => Target::ReactNext,
            "react-router" | "react router" | "react tsx (react router)" => Target::ReactRouter,
            "jinja" | "jinja2" | "jinja template" => Target::Jinja,
            "twig" | "twig template" => Target::Twig,
            "tera" | "tera template" => Target::Tera,
            "askama" | "askama template" => Target::Askama,
            "nunjucks" | "nunjucks template" => Target::Nunjucks,
            "blade" | "blade template" => Target::Blade,
            "liquid" | "liquid section" => Target::Liquid,
            "templ" | "go templ" | "go templ component" => Target::Templ,
            "swiftui" | "swift" => Target::SwiftUi,
            "manifest" | "manifest json" => Target::Manifest,
            // "react", "react tsx", "react tsx (vite)", "vite", unknown.
            _ => Target::React,
        }
    }
    fn slug(self) -> &'static str {
        match self {
            Target::React => "react",
            Target::ReactNext => "react-next",
            Target::ReactRouter => "react-router",
            Target::Html => "html",
            Target::Tailwind => "tailwind",
            Target::Vue => "vue",
            Target::Svelte => "svelte",
            Target::Astro => "astro",
            Target::Alpine => "alpine",
            Target::Jinja => "jinja",
            Target::Twig => "twig",
            Target::Tera => "tera",
            Target::Askama => "askama",
            Target::Nunjucks => "nunjucks",
            Target::Blade => "blade",
            Target::Liquid => "liquid",
            Target::Templ => "templ",
            Target::SwiftUi => "swiftui",
            Target::Manifest => "manifest",
        }
    }
    fn extension(self) -> &'static str {
        match self {
            Target::React | Target::ReactNext | Target::ReactRouter
            | Target::Tailwind => "tsx",
            Target::Html | Target::Askama | Target::Alpine => "html",
            Target::Vue => "vue",
            Target::Svelte => "svelte",
            Target::Astro => "astro",
            // .html.* keeps each engine's filename-based autoescape on.
            Target::Jinja => "html.jinja",
            Target::Twig => "html.twig",
            Target::Tera => "html.tera",
            Target::Nunjucks => "njk",
            Target::Blade => "blade.php",
            Target::Liquid => "liquid",
            Target::Templ => "templ",
            Target::SwiftUi => "swift",
            Target::Manifest => "json",
        }
    }
    fn mime(self) -> &'static str {
        match self {
            Target::Html | Target::Alpine => "text/html",
            Target::Manifest => "application/json",
            _ => "text/plain",
        }
    }
    fn emit(self, frame: &Value, ir: &Ir, tokens: &Tokens) -> String {
        match self {
            Target::React => emit_web(Web::React, frame, ir, tokens),
            Target::ReactNext => emit_web(Web::ReactNext, frame, ir, tokens),
            Target::ReactRouter => emit_web(Web::ReactRouter, frame, ir, tokens),
            Target::Html => emit_web(Web::Html, frame, ir, tokens),
            Target::Tailwind => emit_web(Web::Tailwind, frame, ir, tokens),
            Target::Vue => emit_web(Web::Vue, frame, ir, tokens),
            Target::Svelte => emit_web(Web::Svelte, frame, ir, tokens),
            Target::Astro => emit_web(Web::Astro, frame, ir, tokens),
            Target::Alpine => emit_web(Web::Alpine, frame, ir, tokens),
            Target::Jinja => emit_web(Web::Jinja, frame, ir, tokens),
            Target::Twig => emit_web(Web::Twig, frame, ir, tokens),
            Target::Tera => emit_web(Web::Tera, frame, ir, tokens),
            Target::Askama => emit_web(Web::Askama, frame, ir, tokens),
            Target::Nunjucks => emit_web(Web::Nunjucks, frame, ir, tokens),
            Target::Blade => emit_web(Web::Blade, frame, ir, tokens),
            Target::Liquid => emit_web(Web::Liquid, frame, ir, tokens),
            Target::Templ => emit_web(Web::Templ, frame, ir, tokens),
            Target::SwiftUi => emit_swiftui(frame, ir, tokens),
            Target::Manifest => emit_manifest(frame, ir, tokens),
        }
    }
}

fn count_where(ir: &Ir, pred: &dyn Fn(&Ir) -> bool) -> usize {
    (if pred(ir) { 1 } else { 0 })
        + ir.children.iter().map(|c| count_where(c, pred)).sum::<usize>()
}

fn root_frame(input: &Input) -> Result<Value> {
    if let Some(id) = input.selection.first() {
        return call("node.get", &json!({"id": id, "depth": 64}));
    }
    let pages = call("page.list", &json!({}))?;
    let page = pages.as_array()
        .and_then(|ps| ps.iter().find(|p| p["current"].as_bool() == Some(true)).or_else(|| ps.first()))
        .and_then(|p| p["id"].as_u64())
        .ok_or("no page to export")?;
    let node = call("node.get", &json!({"id": page, "depth": 1}))?;
    let id = node["children"].as_array()
        .and_then(|cs| cs.first()).and_then(|c| c["id"].as_u64())
        .ok_or("select a frame to export")?;
    call("node.get", &json!({"id": id, "depth": 64}))
}

fn run(input: Input) -> Result<Value> {
    if input.command == "codegen" {
        // Developer Mode single-layer snippet (API 15): name, size, semantic tag.
        let layer = &input.params["layer"];
        let mut next_id = 0;
        let mut ir = lower(layer, &Tokens::empty(false), false, &mut next_id);
        annotate(&mut ir, "");
        let class = kebab(s(layer, "name"));
        let button = if ir.tag == "button" { " type=\"button\"" } else { "" };
        return Ok(json!(format!(
            "<{tag}{button} data-layer=\"{class}\" style={{{{ width: \"{}\", height: \"{}\" }}}} />",
            px(f(layer, "width")), px(f(layer, "height")), tag = ir.tag)));
    }
    let target = Target::parse(input.str("target").unwrap_or("react"));
    let frame = root_frame(&input)?;
    let tokens = load_tokens(&frame, input.bool("tokens").unwrap_or(true));
    let mut next_id = 0;
    let mut ir = lower(&frame, &tokens, true, &mut next_id);
    let max_size = max_font_size(&ir);
    let mut seen_h1 = false;
    mark_headings(&mut ir, max_size, &mut seen_h1);
    annotate(&mut ir, "");
    collapse_scenes(&mut ir);
    wrap_landmarks(&mut ir);
    arrange(&mut ir);
    let code = target.emit(&frame, &ir, &tokens);
    let file = format!("{}.{}", kebab(s(&frame, "name")), target.extension());
    save_file(&file, target.mime(), code.as_bytes())?;
    notify(&format!("Exporting {file} ({} token colours, {} palette)",
        tokens.defs.len(), tokens.palette_count()));
    Ok(json!({
        "file": file,
        "target": target.slug(),
        "bytes": code.len(),
        "tokens": tokens.defs.len(),
        "paletteTokens": tokens.palette_count(),
        "absolute": count_where(&ir, &|n| n.place.is_absolute()),
        "buttons": count_where(&ir, &|n| n.tag == "button"),
        "code": code,
    }))
}

entry!(run);

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names_convert() {
        assert_eq!(pascal("Mobile app — Home"), "MobileAppHome");
        assert_eq!(kebab("Mobile app — Home"), "mobile-app-home");
        assert_eq!(esc_text("a<b>{c}"), "a&lt;b&gt;&#123;c&#125;");
        assert_eq!(swift_token_name("--color-pine"), "pine");
        assert_eq!(swift_token_name("--color-on-surface"), "onSurface");
        assert_eq!(camel("see-all"), "seeAll");
    }

    #[test]
    fn palette_names_are_systematic() {
        assert_eq!(palette_name("#FFFFFF"), "white");
        assert_eq!(palette_name("#000000"), "black");
        assert_eq!(palette_name("#B9D2C4"), "green-300");
        assert_eq!(palette_name("#E3EFE8"), "green-100");
        assert_eq!(palette_name("#E8C87A"), "amber-400");
        assert_eq!(palette_name("#8A5A00"), "amber-800");
        assert_eq!(palette_name("#808080"), "gray-500");
    }

    #[test]
    fn bound_variable_wins_over_value_match() {
        // Two variables share a value; the bound one must win.
        let mut t = Tokens::empty(true);
        t.add_def("--color-pine".into(), "#0B3D2E".into(), Origin::Variable);
        t.add_def("--color-brand-alt".into(), "#0B3D2E".into(), Origin::Variable);
        t.by_id.insert("VariableID:9".into(), "--color-brand-alt".into());
        assert_eq!(t.colour("#0B3D2E", Some("VariableID:9")).css(),
            "var(--color-brand-alt)");
        assert_eq!(t.colour("#0B3D2E", None).css(), "var(--color-pine)");
        // Unmatched colours get palette tokens, never raw hex.
        t.register_palette("#FFFFFF");
        assert_eq!(t.colour("#FFFFFF", None).css(), "var(--color-white)");
        assert_eq!(t.colour("#FFFFFF", None).tailwind("bg"), "bg-white");
        assert_eq!(t.palette_count(), 1);
    }

    #[test]
    fn spacing_scale_mapping() {
        assert_eq!(spacing(24.0), "6");
        assert_eq!(spacing(14.0), "3.5");
        assert_eq!(spacing(5.0), "1.25");
        assert_eq!(spacing(342.0), "85.5");
        assert_eq!(spacing_util("mt", -4.0), "-mt-1");
        assert_eq!(spacing_util("w", 52.0), "w-13");
    }

    #[test]
    fn target_parses_labels_and_slugs() {
        assert_eq!(Target::parse("React TSX"), Target::React);
        assert_eq!(Target::parse("HTML + CSS"), Target::Html);
        assert_eq!(Target::parse("tailwind"), Target::Tailwind);
        assert_eq!(Target::parse("Vue SFC"), Target::Vue);
        assert_eq!(Target::parse("Svelte"), Target::Svelte);
        assert_eq!(Target::parse("SwiftUI"), Target::SwiftUi);
        assert_eq!(Target::parse("nonsense"), Target::React);
        assert_eq!(Target::Vue.extension(), "vue");
        assert_eq!(Target::SwiftUi.extension(), "swift");
        assert_eq!(Target::parse("Manifest JSON"), Target::Manifest);
        assert_eq!(Target::Manifest.extension(), "json");
        assert_eq!(Target::parse("Astro"), Target::Astro);
        assert_eq!(Target::parse("Alpine.js (CSP build)"), Target::Alpine);
        assert_eq!(Target::parse("alpine"), Target::Alpine);
        assert_eq!(Target::Alpine.extension(), "html");
        assert_eq!(Target::Alpine.slug(), "alpine");
        assert_eq!(Target::Astro.extension(), "astro");
        assert_eq!(Target::parse("React TSX (Next App Router)"), Target::ReactNext);
        assert_eq!(Target::parse("react-router"), Target::ReactRouter);
        assert_eq!(Target::parse("Jinja template"), Target::Jinja);
        assert_eq!(Target::Jinja.extension(), "html.jinja");
        assert_eq!(Target::Tera.extension(), "html.tera");
        assert_eq!(Target::Blade.extension(), "blade.php");
        assert_eq!(Target::parse("go templ"), Target::Templ);
    }

    /// Golden frame: heading + hostile copy + three repeated cards
    /// (dedupe) + email form. Every web target must render the loop in
    /// its own syntax, escape the hostile copy, and emit no raw-output
    /// construct (stack_lint floors those in generated files).
    fn golden_frame() -> Value {
        let card = |i: usize, title: &str, body: &str| json!({
            "name": format!("feature-card-{i}"), "type": "FRAME",
            "x": 40 + i * 320, "y": 200, "width": 280, "height": 140,
            "children": [
                {"name": "title", "type": "TEXT", "characters": title,
                 "x": 56 + i * 320, "y": 216, "width": 200, "height": 24,
                 "fontSize": 20, "fontWeight": 700},
                {"name": "body", "type": "TEXT", "characters": body,
                 "x": 56 + i * 320, "y": 248, "width": 240, "height": 48,
                 "fontSize": 16, "fontWeight": 400},
            ],
        });
        json!({
            "name": "Golden Page", "type": "FRAME",
            "x": 0, "y": 0, "width": 1100, "height": 700,
            "children": [
                {"name": "hero h1", "type": "TEXT",
                 "characters": "Ship <script>{{evil}}</script> safely",
                 "x": 40, "y": 40, "width": 700, "height": 56,
                 "fontSize": 48, "fontWeight": 700},
                {"name": "features", "type": "FRAME",
                 "x": 40, "y": 200, "width": 1020, "height": 140,
                 "children": [
                     card(0, "Fast", "First body"),
                     card(1, "Safe", "Second body"),
                     card(2, "Typed", "Third body"),
                 ]},
            ],
        })
    }

    fn emit_golden(target: Target) -> String {
        emit_frame(target, golden_frame())
    }

    fn emit_frame(target: Target, frame: Value) -> String {
        let tokens = Tokens::empty(true);
        let mut next_id = 0;
        let mut ir = lower(&frame, &tokens, true, &mut next_id);
        let max_size = max_font_size(&ir);
        let mut seen_h1 = false;
        mark_headings(&mut ir, max_size, &mut seen_h1);
        annotate(&mut ir, "");
        collapse_scenes(&mut ir);
        wrap_landmarks(&mut ir);
        arrange(&mut ir);
        target.emit(&frame, &ir, &tokens)
    }

    #[test]
    fn golden_targets_escape_and_loop() {
        // (target, loop marker, field marker)
        let cases: &[(Target, &str, &str)] = &[
            (Target::React, ".map((row)", "{row.title}"),
            (Target::ReactNext, ".map((row)", "{row.title}"),
            (Target::ReactRouter, ".map((row)", "{row.title}"),
            (Target::Astro, ".map((row)", "{row.title}"),
            (Target::Jinja, "{% for row in", "{{ row.title }}"),
            (Target::Twig, "{% for row in", "{{ row.title }}"),
            (Target::Tera, "{% for row in", "{{ row.title }}"),
            (Target::Askama, "{% for row in", "{{ row.title }}"),
            (Target::Nunjucks, "{% for row in", "{{ row.title }}"),
            (Target::Blade, "@foreach($", "{{ $row['title'] }}"),
            (Target::Liquid, "{% for row in", "{{ row.title | escape }}"),
            (Target::Templ, "for _, row := range", "{ row.Title }"),
        ];
        for (target, loop_marker, field_marker) in cases {
            let code = emit_golden(*target);
            assert!(code.contains(loop_marker),
                "{target:?} missing loop {loop_marker:?}:\n{code}");
            assert!(code.contains(field_marker),
                "{target:?} missing field {field_marker:?}:\n{code}");
            // Hostile design copy is entity-escaped, never live markup
            // or a template expression.
            assert!(!code.contains("<script>{{evil}}"),
                "{target:?} leaked hostile copy:\n{code}");
            assert!(code.contains("&lt;script&gt;"),
                "{target:?} hostile copy not escaped:\n{code}");
            // No raw-output construct in any generated file. The
            // contract comments name the filters in prose ("safe
            // filter") without the pipe syntax stack_lint floors.
            for raw in ["|safe", "| safe", "|raw", "| raw", "{!!", "{{{",
                        "templ.Raw", "autoescape false", "html_safe"] {
                assert!(!code.contains(raw),
                    "{target:?} emitted raw construct {raw:?}:\n{code}");
            }
        }
    }

    /// Copy and names come from whoever drew the design. None of it may
    /// open or close a script element or end the comment it sits in, so
    /// hostile text must add no such token over harmless text.
    #[test]
    fn design_text_cannot_escape_scripts_or_comments() {
        let framed = |text: &str| {
            let card = |i: usize| json!({
                "name": format!("feature-card-{i}"), "type": "FRAME",
                "x": 40 + i * 320, "y": 200, "width": 280, "height": 140,
                "children": [
                    {"name": "title", "type": "TEXT", "characters": format!("{text} {i}"),
                     "x": 56 + i * 320, "y": 216, "width": 200, "height": 24,
                     "fontSize": 20, "fontWeight": 700},
                    {"name": "body", "type": "TEXT", "characters": format!("Body {i} {text}"),
                     "x": 56 + i * 320, "y": 248, "width": 240, "height": 48,
                     "fontSize": 16, "fontWeight": 400},
                ],
            });
            json!({
                "name": format!("Page {text}"), "type": "FRAME",
                "x": 0, "y": 0, "width": 1100, "height": 700,
                "children": [
                    {"name": format!("photo {text}"), "type": "RECTANGLE",
                     "x": 40, "y": 40, "width": 300, "height": 120},
                    {"name": "features", "type": "FRAME",
                     "x": 40, "y": 200, "width": 1020, "height": 140,
                     "children": [card(0), card(1), card(2)]},
                ],
            })
        };
        let hostile = "a</script><script>alert(1)</script> --> --!> */ #} --}} %} \r\u{2028}z";
        for target in [Target::React, Target::ReactNext, Target::ReactRouter, Target::Html,
                       Target::Tailwind, Target::Astro, Target::Alpine, Target::Vue, Target::Svelte,
                       Target::Jinja, Target::Twig, Target::Tera, Target::Askama, Target::Nunjucks,
                       Target::Blade, Target::Liquid, Target::Templ] {
            let bad = emit_frame(target, framed(hostile)).to_lowercase();
            let good = emit_frame(target, framed("plain")).to_lowercase();
            let mut tokens = vec!["<script", "</script", "-->", "--!>"];
            if matches!(target, Target::Jinja | Target::Twig | Target::Tera | Target::Askama
                | Target::Nunjucks | Target::Blade | Target::Liquid) {
                tokens.extend(["#}", "--}}", "%}"]);
            }
            for token in tokens {
                assert_eq!(bad.matches(token).count(), good.matches(token).count(),
                    "{target:?}: design text produced {token:?}:\n{bad}");
            }
        }
    }

    /// Same rule for attribute values and CSS: a quote in a label must
    /// not start a new attribute, a font or colour must not end the CSS.
    #[test]
    fn design_text_cannot_escape_attributes_or_css() {
        let framed = |text: &str, css: &str| json!({
            "name": "Signup", "type": "FRAME",
            "x": 0, "y": 0, "width": 1100, "height": 700,
            "children": [
                {"name": "hero h1", "type": "TEXT", "characters": "Join us",
                 "fontFamily": format!("Inter{css}"),
                 "fills": [{"type": "solid", "color": format!("#112233{css}")}],
                 "x": 40, "y": 40, "width": 700, "height": 56,
                 "fontSize": 48, "fontWeight": 700},
                {"name": "signup form", "type": "FRAME",
                 "x": 40, "y": 200, "width": 400, "height": 200,
                 "children": [
                    {"name": "email input", "type": "FRAME",
                     "x": 40, "y": 200, "width": 400, "height": 48,
                     "children": [
                        {"name": "placeholder", "type": "TEXT", "characters": format!("you@mail {text}"),
                         "x": 56, "y": 212, "width": 300, "height": 24,
                         "fontSize": 16, "fontWeight": 400}]},
                    {"name": format!("submit button {text}"), "type": "FRAME",
                     "x": 40, "y": 260, "width": 200, "height": 48,
                     "children": [
                        {"name": "label", "type": "TEXT", "characters": format!("Go {text}"),
                         "x": 56, "y": 272, "width": 100, "height": 24,
                         "fontSize": 16, "fontWeight": 600}]}]},
                {"name": format!("photo {text}"), "type": "RECTANGLE",
                 "x": 40, "y": 450, "width": 300, "height": 120},
            ],
        });
        for target in [Target::React, Target::ReactNext, Target::ReactRouter, Target::Html,
                       Target::Tailwind, Target::Astro, Target::Alpine, Target::Vue, Target::Svelte,
                       Target::Jinja, Target::Twig, Target::Tera, Target::Askama, Target::Nunjucks,
                       Target::Blade, Target::Liquid, Target::Templ] {
            let bad = emit_frame(target, framed("x\" onfocus=\"alert(1)", "}</style><script>;x:y"));
            assert!(bad.contains("placeholder=\"you@mail"), "{target:?}: no input to test:\n{bad}");
            for (at, _) in bad.match_indices("x\" onfocus") {
                let inside_tag = bad[..at].rfind('<') > bad[..at].rfind('>');
                assert!(!inside_tag, "{target:?}: label broke out of its attribute:\n{bad}");
            }
            assert!(["</style><script>", "Inter}", "#112233}"].iter().all(|x| !bad.contains(x)),
                "{target:?}: font or colour broke out of the CSS:\n{bad}");
        }
    }

    #[test]
    fn colours_and_fonts_are_allowlisted() {
        let page = |font: &str, colour: &str| json!({
            "name": "Page", "type": "FRAME", "x": 0, "y": 0, "width": 800, "height": 400,
            "children": [{"name": "hero h1", "type": "TEXT", "characters": "Hi",
                "fontFamily": font, "fills": [{"type": "solid", "color": colour}],
                "x": 40, "y": 40, "width": 600, "height": 56, "fontSize": 48, "fontWeight": 700}],
        });
        let evil = ["\"", "`", "${", "url(", "\u{2028}", "@import", "/**/"];
        for target in [Target::Tailwind, Target::React, Target::Html, Target::Vue, Target::Blade] {
            let plain = emit_frame(target, page("Inter", "#112233"));
            for bad in evil {
                for (font, colour) in [(format!("Inter{bad}EVIL"), "#112233".to_string()),
                                       ("Inter".to_string(), format!("#112233{bad}EVIL"))] {
                    let out = emit_frame(target, page(&font, &colour));
                    assert!(!out.contains(&format!("{bad}EVIL")), "{target:?} kept {bad:?}:\n{out}");
                    assert_eq!(out.matches('`').count(), plain.matches('`').count(), "{target:?} {bad:?}");
                }
            }
        }
        for ok in ["#fff", "#112233", "#11223344", "rgba(1, 2, 3, 0.5)", "hsl(120 50% 50% / 0.5)"] {
            assert_eq!(css_colour(ok), ok);
        }
        assert_eq!(css_colour("#112233url(//x)"), "transparent");
        assert_eq!(css_font("IBM Plex Sans, Noto_Naskh-Arabic"), "IBM Plex Sans, Noto_Naskh-Arabic");
    }

    /// Blade compiles `@name(...)` anywhere in the file, text included,
    /// and `@php ... @endphp` even right after a letter.
    #[test]
    fn design_text_cannot_add_blade_directives() {
        let evil = "@php(system('id')) x@php evil() x@endphp @@if @include('x')";
        let out = emit_frame(Target::Blade, json!({
            "name": format!("Page {evil}"), "type": "FRAME",
            "x": 0, "y": 0, "width": 800, "height": 400,
            "children": [
                {"name": "hero h1", "type": "TEXT", "characters": evil,
                 "x": 40, "y": 40, "width": 600, "height": 56, "fontSize": 48, "fontWeight": 700},
                {"name": "email input", "type": "FRAME", "x": 40, "y": 200, "width": 400, "height": 48,
                 "children": [{"name": "placeholder", "type": "TEXT", "characters": format!("you {evil}"),
                    "x": 56, "y": 212, "width": 300, "height": 24, "fontSize": 16, "fontWeight": 400}]}],
        }));
        for directive in ["@php", "@endphp", "@if", "@include"] {
            assert!(!out.contains(directive), "{directive} survived:\n{out}");
        }
        assert_eq!(esc_text("you@mail.com"), "you@mail.com");
    }

    #[test]
    fn js_strings_stay_on_one_line_and_out_of_markup() {
        assert_eq!(esc_js("a\r\n\u{2028}\u{2029}</script>\"\\"),
            "a\\r\\n\\u2028\\u2029\\u003c/script\\u003e\\\"\\\\");
        let comment = comment_text("a --> b --!> c */ d #} e --}} f %} g\nh\ri");
        for closer in ["-->", "--!>", "*/", "#}", "}}", "%}", "\n", "\r"] {
            assert!(!comment.contains(closer), "{closer:?} survived: {comment}");
        }
    }

    #[test]
    fn manifest_reports_the_crate_version() {
        let out: Value = serde_json::from_str(&emit_golden(Target::Manifest)).unwrap();
        assert_eq!(out["generator"], format!("design2code {}", env!("CARGO_PKG_VERSION")));
        let plugin: Value = serde_json::from_str(include_str!("../figcraft-plugin.json")).unwrap();
        assert_eq!(plugin["version"], env!("CARGO_PKG_VERSION"));
    }

    #[test]
    fn golden_runtime_variants_differ() {
        let vite = emit_golden(Target::React);
        assert!(vite.contains("Vite SPA") && vite.contains("import React"));
        let next = emit_golden(Target::ReactNext);
        assert!(next.contains("SERVER component"));
        assert!(!next.contains("onSubmit"), "Next server component must not emit handlers:\n{next}");
        assert!(!next.contains("'use client'\n"), "{next}");
        let rr = emit_golden(Target::ReactRouter);
        assert!(rr.contains("export function meta()"));
        assert!(rr.contains("React Router framework mode"));
        let astro = emit_golden(Target::Astro);
        assert!(astro.starts_with("---\n"));
        assert!(astro.contains("Astro.props"));
        assert!(astro.contains("<style is:global>"));
        assert!(!astro.contains("client:"), "Astro must not hydrate by default:\n{astro}");
        assert!(!astro.contains("className="), "{astro}");
        let askama = emit_golden(Target::Askama);
        assert!(askama.contains("#[derive(Template)]"));
        assert!(askama.contains("pub struct GoldenPageTemplate"));
        let liquid = emit_golden(Target::Liquid);
        assert!(liquid.contains("{% schema %}") && liquid.contains("{% endschema %}"));
        let alpine = emit_golden(Target::Alpine);
        assert!(alpine.contains("x-data=\"goldenPage\""),
            "Alpine must emit x-data component:\n{alpine}");
        assert!(alpine.contains("Alpine.data(\"goldenPage\""),
            "Alpine CSP registration missing:\n{alpine}");
        assert!(alpine.contains("<template x-for=\"row in "),
            "Alpine rows must loop with x-for:\n{alpine}");
        assert!(alpine.contains("x-text=\"row.title\""),
            "Alpine row text must ride x-text:\n{alpine}");
        assert!(!alpine.contains("x-html"),
            "Alpine must never emit x-html:\n{alpine}");
        assert!(!alpine.contains("unsafe-eval") || alpine.contains("would force unsafe-eval"),
            "Alpine must not require unsafe-eval:\n{alpine}");
        assert!(!alpine.contains("<script>{{evil}}"),
            "Alpine leaked hostile copy:\n{alpine}");
        assert!(alpine.contains("&lt;script&gt;"),
            "Alpine hostile copy not escaped:\n{alpine}");
        assert!(alpine.contains("@alpinejs/csp"),
            "Alpine must name the CSP build:\n{alpine}");
        let templ = emit_golden(Target::Templ);
        assert!(templ.contains("package components"));
        assert!(templ.contains("templ GoldenPage()"));
        assert!(templ.contains("type FeatureCard struct"));
    }

    #[test]
    fn fluid_display_type() {
        assert_eq!(fluid_type(104.0, 1440.0).as_deref(),
            Some("clamp(2.73rem, 7.2vw, 6.50rem)"));
        assert_eq!(fluid_type(19.0, 1440.0), None);
        assert_eq!(fluid_type(104.0, 390.0), None);
    }

    #[test]
    fn repeated_sizes_become_rem_tokens() {
        let mut rules = vec![
            ("a".to_string(), vec![prop("margin-top", "72px".into()),
                                   prop("width", "414px".into())]),
            ("b".to_string(), vec![prop("margin-inline-start", "72px".into()),
                                   prop("font-size", "62px".into())]),
            ("c".to_string(), vec![prop("font-size", "62px".into()),
                                   prop("margin-top", "13px".into())]),
        ];
        let defs = tokenize_rules(&mut rules);
        assert!(defs.contains(&("--space-72".to_string(), "4.5rem".to_string())));
        assert!(defs.contains(&("--text-62".to_string(), "3.875rem".to_string())));
        assert_eq!(rules[0].1[0].value, "var(--space-72)");
        assert_eq!(rules[0].1[1].value, "414px"); // layout size stays literal
        assert_eq!(rules[2].1[1].value, "13px"); // one-off stays literal
    }
}
