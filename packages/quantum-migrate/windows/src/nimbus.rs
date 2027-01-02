//! Estilo Nimbus para las apps de Windows de Quantum (egui): colores, fuentes, fondo de estrellas,
//! pastillas, botones con «líquido», tarjetas de acción, sello estrella, chips y barra del disco.
//! Sigue la guía de estilo Nimbus (solo oscuro, un único acento menta, todo entra suave con rebote).
#![allow(dead_code)]

use eframe::egui::{self, Color32, FontFamily, FontId, Pos2, Rect, Sense, Stroke, StrokeKind, Vec2};
use std::sync::Arc;

// ------------------------------------------------------------------ colores (tokens de la guía)
pub const NIGHT: Color32 = Color32::from_rgb(0x0b, 0x0f, 0x14);
pub const NIGHT2: Color32 = Color32::from_rgb(0x0e, 0x13, 0x17);
pub const PANEL: Color32 = Color32::from_rgb(0x15, 0x1c, 0x1f);
pub const PANEL2: Color32 = Color32::from_rgb(0x1e, 0x27, 0x29);
pub const PANEL3: Color32 = Color32::from_rgb(0x26, 0x31, 0x33);
pub const LINE: Color32 = Color32::from_rgb(0x26, 0x32, 0x34);
pub const LINE2: Color32 = Color32::from_rgb(0x33, 0x41, 0x3f);
pub const MINT: Color32 = Color32::from_rgb(0x5c, 0xe1, 0xb9);
pub const MINT2: Color32 = Color32::from_rgb(0x8a, 0xec, 0xcd);
pub const INK: Color32 = Color32::from_rgb(0x0f, 0x1a, 0x17);
pub const FG: Color32 = Color32::from_rgb(0xe8, 0xf0, 0xee);
pub const FG2: Color32 = Color32::from_rgb(0xc3, 0xd0, 0xcc);
pub const MUTED: Color32 = Color32::from_rgb(0x8b, 0x9c, 0x97);
pub const DANGER: Color32 = Color32::from_rgb(0xff, 0x6b, 0x6b);
pub const WARN: Color32 = Color32::from_rgb(0xff, 0xc7, 0x6b);
pub const VIOLET: Color32 = Color32::from_rgb(0x7b, 0x5c, 0xff);
pub fn mint_soft() -> Color32 { Color32::from_rgba_unmultiplied(0x5c, 0xe1, 0xb9, 31) }
pub fn danger_soft() -> Color32 { Color32::from_rgba_unmultiplied(0xff, 0x6b, 0x6b, 31) }
pub fn warn_soft() -> Color32 { Color32::from_rgba_unmultiplied(0xff, 0xc7, 0x6b, 31) }

// ------------------------------------------------------------------ íconos de línea (make-fonts-nimbus.py)
pub mod ic {
    pub const USB: &str = "\u{e1e0}";
    pub const HARD_DRIVE: &str = "\u{f80e}";
    pub const CHECK: &str = "\u{e668}";
    pub const ARROW_FORWARD: &str = "\u{e5c8}";
    pub const ARROW_BACK: &str = "\u{e5c4}";
    pub const LOCK: &str = "\u{e899}";
    pub const SHIELD: &str = "\u{e9e0}";
    pub const MEMORY: &str = "\u{e322}";
    pub const DOWNLOAD: &str = "\u{f090}";
    pub const POWER: &str = "\u{f8c7}";
    pub const DELETE: &str = "\u{e92e}";
    pub const INFO: &str = "\u{e88e}";
    pub const WARNING: &str = "\u{f083}";
    pub const WINDOWS: &str = "\u{e30c}";
    pub const CLOSE: &str = "\u{e5cd}";
    pub const BOLT: &str = "\u{ea0b}";
    pub const SCHEDULE: &str = "\u{efd6}";
    pub const RESTART: &str = "\u{f053}";
    pub const VERIFIED: &str = "\u{f013}";
    pub const STORAGE: &str = "\u{e1db}";
    pub const FOLDER: &str = "\u{e2c7}";
    pub const COMPUTER: &str = "\u{e31e}";
    pub const WIFI: &str = "\u{e63e}";
    pub const ERROR: &str = "\u{f8b6}";
    pub const KEYBOARD: &str = "\u{e312}";
    pub const COPY: &str = "\u{e14d}";
    pub const ROCKET: &str = "\u{eb9b}";
    pub const TUNE: &str = "\u{e429}";
    pub const HELP: &str = "\u{e8fd}";
}

// ------------------------------------------------------------------ fuentes
pub fn title() -> FontFamily { FontFamily::Name("manrope-xb".into()) }   // Manrope 800
pub fn head() -> FontFamily { FontFamily::Name("manrope-b".into()) }     // Manrope 700
pub fn semi() -> FontFamily { FontFamily::Name("inter-semi".into()) }    // Inter 600
pub fn mono() -> FontFamily { FontFamily::Name("jbm".into()) }           // JetBrains Mono 500
pub fn icons() -> FontFamily { FontFamily::Name("icons".into()) }
pub fn f(size: f32, fam: FontFamily) -> FontId { FontId::new(size, fam) }
pub fn body(size: f32) -> FontId { FontId::new(size, FontFamily::Proportional) }

pub fn setup(ctx: &egui::Context) {
    let mut fonts = egui::FontDefinitions::default();
    let mut add = |n: &str, b: &'static [u8]| { fonts.font_data.insert(n.into(), Arc::new(egui::FontData::from_static(b))); };
    add("inter", include_bytes!("../assets/Inter-Regular.ttf"));
    add("inter-semi", include_bytes!("../assets/Inter-SemiBold.ttf"));
    add("manrope-b", include_bytes!("../assets/Manrope-Bold.ttf"));
    add("manrope-xb", include_bytes!("../assets/Manrope-ExtraBold.ttf"));
    add("jbm", include_bytes!("../assets/JBMono-Medium.ttf"));
    add("icons", include_bytes!("../assets/IconsLine.ttf"));
    fonts.families.insert(FontFamily::Proportional, vec!["inter".into(), "icons".into()]);
    fonts.families.insert(FontFamily::Monospace, vec!["jbm".into()]);
    for (fam, file) in [("inter-semi", "inter-semi"), ("manrope-b", "manrope-b"), ("manrope-xb", "manrope-xb"), ("jbm", "jbm")] {
        fonts.families.insert(FontFamily::Name(fam.into()), vec![file.into(), "inter".into(), "icons".into()]);
    }
    fonts.families.insert(icons(), vec!["icons".into()]);
    ctx.set_fonts(fonts);

    let mut v = egui::Visuals::dark();
    v.panel_fill = Color32::TRANSPARENT;
    v.window_fill = PANEL;
    v.override_text_color = Some(FG);
    v.selection.bg_fill = MINT.gamma_multiply(0.45);
    v.selection.stroke = Stroke::new(1.0, MINT);
    v.text_cursor.stroke = Stroke::new(2.0, MINT);
    v.extreme_bg_color = NIGHT2;
    ctx.options_mut(|o| o.theme_preference = egui::ThemePreference::Dark);
    ctx.set_visuals_of(egui::Theme::Dark, v.clone());
    ctx.set_visuals_of(egui::Theme::Light, v.clone());
    ctx.set_visuals(v);
    ctx.style_mut(|s| {
        s.spacing.item_spacing = Vec2::new(10.0, 10.0);
        s.text_styles.insert(egui::TextStyle::Body, body(14.0));
        s.spacing.scroll = egui::style::ScrollStyle::thin();
    });
}

// ------------------------------------------------------------------ curvas y tiempo
pub fn clamp01(x: f32) -> f32 { x.clamp(0.0, 1.0) }
pub fn ease_out(x: f32) -> f32 { let x = clamp01(x); 1.0 - (1.0 - x).powi(3) }
/// Aparece con rebote (escala .6 → 1.12 → 1, como `pop` de la guía)
pub fn pop(x: f32) -> f32 {
    let x = clamp01(x);
    if x < 0.55 { 0.6 + 0.52 * ease_out(x / 0.55) } else { 1.12 - 0.12 * ease_out((x - 0.55) / 0.45) }
}
pub fn lerp(a: f32, b: f32, k: f32) -> f32 { a + (b - a) * k }

/// Resorte con un poco de rebote (para el indicador de pasos): avanza `pos` hacia `target`.
#[derive(Default, Clone, Copy)]
pub struct Spring { pub pos: f32, pub vel: f32, pub init: bool }
impl Spring {
    pub fn step(&mut self, target: f32, dt: f32) -> f32 {
        if !self.init { self.pos = target; self.init = true; }
        let dt = dt.min(0.05);
        let (k, d) = (170.0, 17.0);
        let a = k * (target - self.pos) - d * self.vel;
        self.vel += a * dt;
        self.pos += self.vel * dt;
        self.pos
    }
    pub fn moving(&self, target: f32) -> bool { (self.pos - target).abs() > 0.3 || self.vel.abs() > 0.3 }
}

// ------------------------------------------------------------------ fondo: noche, brillo violeta abajo y estrellas que titilan
fn radial(p: &egui::Painter, c: Pos2, rx: f32, ry: f32, col: Color32) {
    let mut m = egui::Mesh::default();
    m.colored_vertex(c, col);
    let n = 64;
    for i in 0..=n {
        let a = i as f32 / n as f32 * std::f32::consts::TAU;
        m.colored_vertex(c + Vec2::new(a.cos() * rx, a.sin() * ry), Color32::TRANSPARENT);
        if i > 0 { m.add_triangle(0, i as u32, i as u32 + 1); }
    }
    p.add(egui::Shape::mesh(m));
}

pub fn background(ctx: &egui::Context, t: f32) {
    let r = ctx.screen_rect();
    let p = ctx.layer_painter(egui::LayerId::background());
    p.rect_filled(r, 0.0, NIGHT);
    // brillo violeta: elipse grande centrada bajo el borde inferior
    radial(&p, Pos2::new(r.center().x, r.bottom() + r.height() * 0.15), r.width() * 0.7, r.height() * 0.6,
           Color32::from_rgba_unmultiplied(0x7b, 0x5c, 0xff, 46));
    // estrellas (posiciones fijas, brillo que respira)
    let mut s: u32 = 7;
    let mut rnd = || { s = s.wrapping_mul(1_103_515_245).wrapping_add(12_345); ((s >> 8) & 0xffff) as f32 / 65535.0 };
    let n = (r.area() / 9000.0) as usize;
    for _ in 0..n {
        let (x, y, z, k, ph, sp) = (rnd(), rnd(), rnd(), rnd(), rnd() * 6.28, 0.4 + rnd() * 1.4);
        let a = (0.10 + 0.45 * z) * (0.55 + 0.45 * (ph + t * sp).sin());
        let base = if k < 0.75 { Color32::from_rgb(0xe8, 0xf0, 0xee) } else if k < 0.9 { MINT } else { VIOLET };
        p.circle_filled(Pos2::new(r.left() + x * r.width(), r.top() + y * r.height()), 0.5 + 1.2 * z, base.gamma_multiply(a));
    }
}

// ------------------------------------------------------------------ piezas básicas
pub fn text(p: &egui::Painter, pos: Pos2, align: egui::Align2, s: &str, font: FontId, c: Color32) -> Rect { p.text(pos, align, s, font, c) }

/// Texto con salto de línea, desde una esquina; devuelve el alto.
pub fn wrapped(p: &egui::Painter, pos: Pos2, s: &str, font: FontId, c: Color32, w: f32) -> f32 {
    let g = p.layout(s.to_string(), font, c, w);
    let h = g.size().y;
    p.galley(pos, g, c);
    h
}

/// Etiqueta con salto de línea que ocupa su espacio en el layout.
pub fn label(ui: &mut egui::Ui, s: &str, font: FontId, c: Color32) {
    let w = ui.available_width();
    let g = ui.painter().layout(s.to_string(), font, c, w);
    let (r, _) = ui.allocate_exact_size(Vec2::new(w, g.size().y), Sense::hover());
    ui.painter().galley(r.min, g, c);
}

pub fn h1(ui: &mut egui::Ui, s: &str) { label(ui, s, f(34.0, title()), FG); }
pub fn sub(ui: &mut egui::Ui, s: &str) { label(ui, s, body(15.0), MUTED); }

/// Cuadro de ícono de 42 px (mint-soft con ícono menta; «on»: menta sólido con ícono oscuro)
pub fn icon_box(p: &egui::Painter, r: Rect, glyph: &str, on: bool) {
    p.rect_filled(r, 12.0, if on { MINT } else { mint_soft() });
    p.text(r.center(), egui::Align2::CENTER_CENTER, glyph, f(r.height() * 0.55, icons()), if on { INK } else { MINT });
}

/// Sello estrella de 12 puntas (24 vértices, radios 50/44) que gira, con un ícono encima.
pub fn seal(p: &egui::Painter, c: Pos2, size: f32, glyph: &str, angle: f32, color: Color32, glow: f32) {
    let r = size / 2.0;
    if glow > 0.0 { radial(p, c, r * 1.35, r * 1.35, color.gamma_multiply(0.30 * glow)); }
    let mut m = egui::Mesh::default();
    m.colored_vertex(c, color);
    for i in 0..=24 {
        let rad = if i % 2 == 1 { 0.88 } else { 1.0 } * r * 0.96;
        let a = std::f32::consts::PI * i as f32 / 12.0 - std::f32::consts::FRAC_PI_2 + angle;
        m.colored_vertex(c + Vec2::new(a.cos(), a.sin()) * rad, color);
        if i > 0 { m.add_triangle(0, i as u32, i as u32 + 1); }
    }
    p.add(egui::Shape::mesh(m));
    if !glyph.is_empty() { p.text(c, egui::Align2::CENTER_CENTER, glyph, f(size * 0.42, icons()), INK); }
}

/// Pastilla de estado: ok (menta), aviso (amarillo) o error (rojo). Devuelve su ancho.
#[derive(Clone, Copy, PartialEq)]
pub enum Tone { Ok, Warn, Bad, Plain }
pub fn chip(ui: &mut egui::Ui, glyph: &str, s: &str, tone: Tone) {
    let (bg, fg) = match tone { Tone::Ok => (mint_soft(), MINT), Tone::Warn => (warn_soft(), WARN), Tone::Bad => (danger_soft(), DANGER), Tone::Plain => (PANEL3, FG2) };
    let font = f(12.5, semi());
    let g = ui.painter().layout_no_wrap(s.to_string(), font, fg);
    let iw = if glyph.is_empty() { 0.0 } else { 20.0 };
    let (r, _) = ui.allocate_exact_size(Vec2::new(g.size().x + iw + 26.0, 30.0), Sense::hover());
    ui.painter().rect_filled(r, 15.0, bg);
    if !glyph.is_empty() { ui.painter().text(Pos2::new(r.left() + 20.0, r.center().y), egui::Align2::CENTER_CENTER, glyph, f(16.0, icons()), fg); }
    ui.painter().galley(Pos2::new(r.left() + 13.0 + iw, r.center().y - g.size().y / 2.0), g, fg);
}

// ------------------------------------------------------------------ botones con «líquido»
/// Botón líquido (guía §6.1): al hacer clic sube una ola desde abajo y, recién al llenarse (340 ms),
/// se ejecuta la acción. `Liquid` guarda qué botón se está llenando.
#[derive(Default)]
pub struct Liquid { id: Option<egui::Id>, t0: f64, fired: bool }

#[derive(Clone, Copy, PartialEq)]
pub enum Kind { Primary, Normal, Ghost, Danger }

pub fn button(ui: &mut egui::Ui, liq: &mut Liquid, id: &str, label: &str, glyph: &str, kind: Kind, enabled: bool) -> bool {
    let id = egui::Id::new(("btn", id));
    let font = f(14.0, semi());
    let fg = match kind { Kind::Primary => INK, Kind::Danger => DANGER, Kind::Ghost => MUTED, Kind::Normal => FG };
    let g = ui.painter().layout_no_wrap(label.to_string(), font, fg);
    let iw = if glyph.is_empty() { 0.0 } else { 24.0 };
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(g.size().x + iw + 36.0, 44.0), if enabled { Sense::click() } else { Sense::hover() });
    let now = ui.input(|i| i.time);
    let hovered = enabled && resp.hovered();
    let pressed = enabled && resp.is_pointer_button_down_on();
    let r = rect.translate(Vec2::new(0.0, if pressed { 1.0 } else if hovered { -1.0 } else { 0.0 }));
    let alpha = if enabled { 1.0 } else { 0.4 };
    let bg = match kind {
        Kind::Primary => if hovered { MINT2 } else { MINT },
        Kind::Normal => if hovered { PANEL3 } else { PANEL2 },
        Kind::Ghost => if hovered { PANEL2 } else { Color32::TRANSPARENT },
        Kind::Danger => danger_soft(),
    };
    let p = ui.painter();
    if kind == Kind::Primary && hovered {
        p.rect_filled(r.translate(Vec2::new(0.0, 8.0)).shrink2(Vec2::new(8.0, 6.0)), 13.0, MINT.gamma_multiply(0.22));
    }
    p.rect_filled(r, 13.0, bg.gamma_multiply(alpha));
    // el líquido
    let mut fire = false;
    if liq.id == Some(id) {
        let e = (now - liq.t0) as f32;
        let fill = clamp01(e / 0.34);
        let drain = clamp01((e - 0.34) / 0.35);
        let col = match kind { Kind::Primary => Color32::from_rgba_unmultiplied(255, 255, 255, 97), _ => MINT.gamma_multiply(0.45) };
        let h = r.height() * (fill * 1.15);
        let lr = Rect::from_min_max(Pos2::new(r.left(), r.bottom() - h), r.max).intersect(r);
        if lr.height() > 0.5 {
            let wave = (e * 9.0).sin() * 3.0;
            p.with_clip_rect(r).rect_filled(lr.expand2(Vec2::new(0.0, 0.0)).translate(Vec2::new(0.0, wave * (1.0 - fill))), 13.0, col.gamma_multiply(1.0 - drain));
        }
        if fill >= 1.0 && !liq.fired { liq.fired = true; fire = true; }
        if drain >= 1.0 { liq.id = None; }
        ui.ctx().request_repaint();
    }
    let x0 = r.center().x - (g.size().x + iw) / 2.0;
    if !glyph.is_empty() {
        let gx = if kind == Kind::Primary { x0 + g.size().x + 20.0 } else { x0 + 8.0 };
        p.text(Pos2::new(gx, r.center().y), egui::Align2::CENTER_CENTER, glyph, f(19.0, icons()), fg.gamma_multiply(alpha));
    }
    let tx = if kind == Kind::Primary || glyph.is_empty() { x0 } else { x0 + iw };
    p.galley(Pos2::new(tx, r.center().y - g.size().y / 2.0), g, fg.gamma_multiply(alpha));
    // un líquido viejo (de un botón que ya no se dibuja, por ejemplo al cambiar de página) no bloquea
    if resp.clicked() && (liq.id.is_none() || now - liq.t0 > 0.7) {
        liq.id = Some(id); liq.t0 = now; liq.fired = false;
        ui.ctx().request_repaint();
    }
    if hovered { ui.ctx().set_cursor_icon(egui::CursorIcon::PointingHand); }
    fire
}

// ------------------------------------------------------------------ tarjeta de acción seleccionable
pub struct Card<'a> { pub glyph: &'a str, pub title: &'a str, pub desc: &'a str, pub bullets: &'a [&'a str], pub tag: Option<&'a str>, pub note: Option<(&'a str, Tone)> }

pub fn card(ui: &mut egui::Ui, w: f32, h: f32, c: &Card, on: bool, enabled: bool) -> bool {
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(w, h), if enabled { Sense::click() } else { Sense::hover() });
    let hovered = enabled && resp.hovered();
    let r = rect.translate(Vec2::new(0.0, if hovered && !on { -3.0 } else { 0.0 }));
    let p = ui.painter();
    let a = if enabled { 1.0 } else { 0.45 };
    if on || hovered { p.rect_filled(r.translate(Vec2::new(0.0, 10.0)).shrink(10.0), 24.0, if on { MINT.gamma_multiply(0.10) } else { Color32::from_black_alpha(90) }); }
    p.rect(r, 24.0, PANEL, Stroke::new(2.0, if on { MINT } else { Color32::TRANSPARENT }), StrokeKind::Inside);
    let x = r.left() + 22.0;
    let mut y = r.top() + 22.0;
    icon_box(p, Rect::from_min_size(Pos2::new(x, y), Vec2::splat(44.0)), c.glyph, on || hovered);
    if let Some(tag) = c.tag {
        let g = p.layout_no_wrap(tag.to_uppercase(), f(11.0, semi()), INK);
        let tr = Rect::from_min_size(Pos2::new(r.right() - 22.0 - g.size().x - 20.0, r.top() + 22.0), Vec2::new(g.size().x + 20.0, 24.0));
        p.rect_filled(tr, 12.0, MINT.gamma_multiply(a));
        p.galley(Pos2::new(tr.left() + 10.0, tr.center().y - g.size().y / 2.0), g, INK);
    }
    y += 58.0;
    p.text(Pos2::new(x, y), egui::Align2::LEFT_TOP, c.title, f(19.0, head()), FG.gamma_multiply(a));
    y += 30.0;
    y += wrapped(p, Pos2::new(x, y), c.desc, body(13.5), MUTED.gamma_multiply(a), w - 44.0 - 30.0) + 10.0;
    for b in c.bullets {
        p.text(Pos2::new(x + 8.0, y + 9.0), egui::Align2::CENTER_CENTER, ic::CHECK, f(16.0, icons()), MINT.gamma_multiply(a));
        p.text(Pos2::new(x + 24.0, y + 9.0), egui::Align2::LEFT_CENTER, b, body(13.5), FG2.gamma_multiply(a));
        y += 24.0;
    }
    if let Some((n, tone)) = c.note {
        let col = match tone { Tone::Bad => DANGER, Tone::Warn => WARN, _ => MINT };
        wrapped(p, Pos2::new(x, y + 6.0), n, f(12.5, semi()), col, w - 44.0 - 30.0);
    }
    // círculo de selección abajo a la derecha
    if enabled {
        let rc = Pos2::new(r.right() - 30.0, r.bottom() - 30.0);
        p.circle_stroke(rc, 11.0, Stroke::new(2.0, if on { MINT } else { LINE2 }));
        if on { p.circle_filled(rc, 5.5, MINT); }
    }
    if hovered { ui.ctx().set_cursor_icon(egui::CursorIcon::PointingHand); }
    resp.clicked()
}

/// Fila seleccionable más chica (pendrives): ícono, título, detalle y círculo.
pub fn row_choice(ui: &mut egui::Ui, w: f32, glyph: &str, t: &str, d: &str, on: bool, enabled: bool) -> bool {
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(w, 64.0), if enabled { Sense::click() } else { Sense::hover() });
    let hovered = enabled && resp.hovered();
    let p = ui.painter();
    let a = if enabled { 1.0 } else { 0.45 };
    p.rect(rect, 18.0, if hovered { PANEL2 } else { PANEL }, Stroke::new(2.0, if on { MINT } else { Color32::TRANSPARENT }), StrokeKind::Inside);
    icon_box(p, Rect::from_center_size(Pos2::new(rect.left() + 36.0, rect.center().y), Vec2::splat(38.0)), glyph, on);
    p.text(Pos2::new(rect.left() + 68.0, rect.center().y - 9.0), egui::Align2::LEFT_CENTER, t, f(15.0, head()), FG.gamma_multiply(a));
    p.text(Pos2::new(rect.left() + 68.0, rect.center().y + 11.0), egui::Align2::LEFT_CENTER, d, body(12.5), if enabled { MUTED } else { WARN });
    if enabled {
        let rc = Pos2::new(rect.right() - 28.0, rect.center().y);
        p.circle_stroke(rc, 10.0, Stroke::new(2.0, if on { MINT } else { LINE2 }));
        if on { p.circle_filled(rc, 5.0, MINT); }
    }
    if hovered { ui.ctx().set_cursor_icon(egui::CursorIcon::PointingHand); }
    resp.clicked()
}

/// Control segmentado (fondo panel-2; la opción activa en panel-3). Devuelve el índice elegido si cambia.
pub fn segmented(ui: &mut egui::Ui, opts: &[&str], cur: usize) -> Option<usize> {
    let font = f(13.5, semi());
    let ws: Vec<f32> = opts.iter().map(|o| ui.painter().layout_no_wrap(o.to_string(), font.clone(), FG).size().x + 32.0).collect();
    let (rect, _) = ui.allocate_exact_size(Vec2::new(ws.iter().sum::<f32>() + 8.0, 44.0), Sense::hover());
    ui.painter().rect_filled(rect, 14.0, PANEL2);
    let mut x = rect.left() + 4.0;
    let mut out = None;
    for (i, o) in opts.iter().enumerate() {
        let r = Rect::from_min_size(Pos2::new(x, rect.top() + 4.0), Vec2::new(ws[i], 36.0));
        let resp = ui.interact(r, ui.id().with(("seg", i)), Sense::click());
        if i == cur { ui.painter().rect_filled(r, 11.0, PANEL3); }
        ui.painter().text(r.center(), egui::Align2::CENTER_CENTER, *o, font.clone(), if i == cur { FG } else if resp.hovered() { FG2 } else { MUTED });
        if resp.clicked() && i != cur { out = Some(i); }
        if resp.hovered() { ui.ctx().set_cursor_icon(egui::CursorIcon::PointingHand); }
        x += ws[i];
    }
    out
}

/// Aviso destacado: fila sobre panel-2 con sello, título y descripción.
pub fn callout(ui: &mut egui::Ui, glyph: &str, t: &str, d: &str, tone: Tone, angle: f32) {
    let w = ui.available_width();
    let dg = ui.painter().layout(d.to_string(), body(12.5), MUTED, w - 100.0);
    let h = (dg.size().y + 44.0).max(70.0);
    let (r, _) = ui.allocate_exact_size(Vec2::new(w, h), Sense::hover());
    let p = ui.painter();
    p.rect_filled(r, 20.0, PANEL2);
    let col = match tone { Tone::Bad => DANGER, Tone::Warn => WARN, _ => MINT };
    seal(p, Pos2::new(r.left() + 38.0, r.center().y), 44.0, glyph, angle, col, 0.0);
    p.text(Pos2::new(r.left() + 74.0, r.center().y - dg.size().y / 2.0 - 4.0), egui::Align2::LEFT_BOTTOM, t, f(15.0, head()), FG);
    p.galley(Pos2::new(r.left() + 74.0, r.center().y - dg.size().y / 2.0 + 2.0), dg, MUTED);
}

/// Barra de progreso menta con brillo
pub fn progress(p: &egui::Painter, r: Rect, k: f32) {
    p.rect_filled(r, r.height() / 2.0, PANEL3);
    if k > 0.0 {
        let fr = Rect::from_min_size(r.min, Vec2::new((r.width() * clamp01(k)).max(r.height()), r.height()));
        p.rect_filled(fr.expand(3.0), r.height(), MINT.gamma_multiply(0.15));
        p.rect_filled(fr, r.height() / 2.0, MINT);
    }
}

/// Indicador «trabajando»: arco menta que gira
pub fn spinner(p: &egui::Painter, c: Pos2, r: f32, t: f32) {
    let start = t * 5.0;
    let pts: Vec<Pos2> = (0..=24).map(|i| { let a = start + i as f32 / 24.0 * 4.4; c + Vec2::new(a.cos(), a.sin()) * r }).collect();
    p.add(egui::Shape::line(pts, Stroke::new(2.5, MINT)));
}

/// Deslizador propio (pista panel-3, relleno menta, perilla clara). Devuelve el valor nuevo.
pub fn slider(ui: &mut egui::Ui, w: f32, v: f32, min: f32, max: f32) -> f32 {
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(w, 28.0), Sense::click_and_drag());
    let mut v = v;
    if let Some(pos) = resp.interact_pointer_pos() {
        if resp.dragged() || resp.clicked() { v = lerp(min, max, clamp01((pos.x - rect.left()) / rect.width())); }
    }
    let k = if max > min { (v - min) / (max - min) } else { 1.0 };
    let track = Rect::from_center_size(rect.center(), Vec2::new(rect.width(), 8.0));
    let p = ui.painter();
    p.rect_filled(track, 4.0, PANEL3);
    p.rect_filled(Rect::from_min_size(track.min, Vec2::new(track.width() * k, 8.0)), 4.0, MINT);
    let kc = Pos2::new(track.left() + track.width() * k, track.center().y);
    p.circle_filled(kc + Vec2::new(0.0, 2.0), 12.0, Color32::from_black_alpha(110));
    p.circle_filled(kc, if resp.dragged() || resp.hovered() { 12.0 } else { 11.0 }, FG);
    if resp.hovered() || resp.dragged() { ui.ctx().set_cursor_icon(egui::CursorIcon::Grab); }
    v
}
