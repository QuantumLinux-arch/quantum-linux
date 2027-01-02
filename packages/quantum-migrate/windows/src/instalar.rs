//! «Instalar Quantum Linux» (estilo Nimbus): prepara el instalador de Quantum sin pendrive (en un espacio
//! temporal de 5 GB del mismo disco) o en un pendrive, deja espacio junto a Windows y reinicia.
//! Al arrancar sigue el instalador de siempre (Calamares): idioma, cuenta y dónde instalar.
//! El espacio temporal y la entrada de arranque se borran al terminar de instalar Quantum.
#![cfg_attr(windows, windows_subsystem = "windows")]
#![allow(float_literal_f32_fallback)]

mod nimbus;
#[allow(dead_code, unused_mut)]
mod platform;
mod setup;

use eframe::egui::{self, Color32, Margin, Pos2, Rect, Sense, Stroke, Vec2};
use nimbus::*;
use setup::{Disk, PcInfo, TempStep, GB};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

const TMP: u64 = 5 * GB;          // espacio temporal del instalador (la ISO pesa 3,8 GB)
const ISO: u64 = 4 * GB;          // lo que ocupa la descarga mientras se copia
const KEEP: u64 = 15 * GB;        // lo mínimo que Windows se queda libre
const MOK_PASSWORD: &str = "quantum";

#[derive(PartialEq, Clone, Copy, Debug)]
enum Step { Welcome, How, Space, Work, Done }

#[derive(PartialEq, Clone, Copy)]
enum How { Disk, Usb }

#[derive(Default)]
struct WorkState {
    step: usize,
    frac: f32,
    action: String,
    detail: String,
    deadline: Option<Instant>,
    idle_deadline: Option<Instant>,
    changes: Vec<&'static str>,
    error: Option<String>,
    done: bool,
}

impl WorkState {
    fn expired(&self) -> bool {
        let now = Instant::now();
        [self.deadline, self.idle_deadline].into_iter().flatten().any(|deadline| now >= deadline)
    }

    fn cancellable(&self, labels: usize) -> bool { self.step == 0 && labels > 1 }
}

fn check_work(work: &Arc<Mutex<WorkState>>, cancel: &AtomicBool) -> Result<(), String> {
    let expired = work.lock().unwrap().expired();
    if expired { return Err("Se agotó el tiempo de espera. Windows puede seguir procesando la operación.".into()); }
    if cancel.load(Ordering::Relaxed) { return Err("Preparación cancelada.".into()); }
    Ok(())
}

struct App {
    step: Step,
    page_t0: f64,
    pc: Arc<Mutex<Option<Result<PcInfo, String>>>>,
    how: How,
    usb: Option<Disk>,
    usb_error: Arc<Mutex<Option<String>>>,
    beside: bool,                 // dejar espacio para Quantum junto a Windows
    qgb: f32,                     // GB para Quantum (deslizador)
    qgb_set: bool,
    labels: Vec<&'static str>,
    work: Arc<Mutex<WorkState>>,
    cancel: Arc<AtomicBool>,
    room: Arc<Mutex<Option<Result<(), String>>>>,
    making_room: Arc<AtomicBool>,
    liq: Liquid,
    ind_x: Spring,
    ind_w: Spring,
    first: String,
    logo: egui::TextureHandle,
}

// ------------------------------------------------------------- cuentas de espacio
fn tmp_for(how: How) -> u64 { if how == How::Disk { TMP } else { 0 } }
/// El disco ya tiene espacio sin usar suficiente: no hace falta achicar Windows
fn temp_extent() -> u64 { setup::partition_bytes(TMP) + setup::ALIGN }
fn temp_shrink() -> u64 { temp_extent() - setup::ALIGN + setup::PARTITION_MARGIN }
fn uses_unallocated(pc: &PcInfo, how: How) -> bool {
    pc.unallocated >= setup::MIN_QUANTUM + if how == How::Disk { temp_extent() } else { 0 }
}
/// Cuánto se le puede dar a Quantum como máximo (achicando Windows)
fn q_max(pc: &PcInfo, how: How) -> u64 {
    if uses_unallocated(pc, how) { return pc.unallocated - tmp_for(how); }
    if !pc.system_disk().is_some_and(|disk| disk.gpt) { return 0; }
    let temp = if how == How::Disk && pc.unallocated < temp_extent() { temp_shrink() } else { 0 };
    let by_shrink = pc.c_shrinkable.saturating_sub(GB + temp);
    let by_free = pc.c_free.saturating_sub(KEEP + temp);
    by_shrink.min(by_free) / GB * GB
}

/// Por qué no se puede instalar sin pendrive en este PC.
fn disk_problem(pc: &PcInfo, iso_reserve: u64) -> Option<String> {
    let Some(sd) = pc.system_disk() else { return Some("Windows no identificó el disco de C:.".into()); };
    if !sd.gpt { return Some("Tu disco usa MBR. Para este PC usa un pendrive y elige las particiones en el instalador de Quantum.".into()); }
    if pc.unallocated >= temp_extent() { return None; }
    if pc.c_free < temp_shrink() + iso_reserve + 5 * GB {
        return Some(format!("Hace falta tener al menos {} libres en Windows.", gb(temp_shrink() + iso_reserve + 5 * GB)));
    }
    if let Some(error) = &pc.shrink_error {
        return Some(format!("Windows no pudo calcular cuánto puede achicar C:. {}", error.chars().take(220).collect::<String>()));
    }
    if pc.c_shrinkable < temp_shrink() {
        return Some(format!("Windows solo permite achicar C: {}. La hibernación, el archivo de paginación o los puntos de restauración pueden limitar el espacio.", gb(pc.c_shrinkable)));
    }
    None
}

pub fn gb(b: u64) -> String {
    let g = b as f64 / 1e9;
    (if g >= 100.0 { format!("{g:.0} GB") } else if g >= 1.0 { format!("{g:.1} GB") } else { format!("{:.0} MB", b as f64 / 1e6) }).replace('.', ",")
}

impl App {
    fn new(cc: &eframe::CreationContext) -> Self {
        nimbus::setup(&cc.egui_ctx);
        let img = image::load_from_memory(include_bytes!("../assets/logo.png")).map(|i| i.to_rgba8()).unwrap_or_else(|_| image::RgbaImage::new(1, 1));
        let logo = cc.egui_ctx.load_texture("logo", egui::ColorImage::from_rgba_unmultiplied([img.width() as usize, img.height() as usize], img.as_raw()), egui::TextureOptions::LINEAR);
        let pc = Arc::new(Mutex::new(None));
        { let pc = pc.clone(); std::thread::spawn(move || { let i = setup::pc_info(); *pc.lock().unwrap() = Some(i); }); }
        let (_, name) = platform::user();
        App {
            step: Step::Welcome, page_t0: 0.0, pc, how: How::Disk, usb: None, usb_error: Arc::new(Mutex::new(None)), beside: true, qgb: 0.0, qgb_set: false, labels: vec![],
            work: Arc::new(Mutex::new(WorkState::default())), cancel: Arc::new(AtomicBool::new(false)), room: Arc::new(Mutex::new(None)), making_room: Arc::new(AtomicBool::new(false)),
            liq: Liquid::default(), ind_x: Spring::default(), ind_w: Spring::default(),
            first: name.split_whitespace().next().unwrap_or("").to_string(), logo,
        }
    }

    fn pc(&self) -> Option<PcInfo> { self.pc.lock().unwrap().as_ref()?.as_ref().ok().cloned() }
    fn selected_usb(&self) -> Option<Disk> {
        if self.usb_error.lock().unwrap().is_some() { return None; }
        let selected = self.usb.as_ref()?;
        self.usb_disks().into_iter().find(|d| d.number == selected.number && d.size == selected.size
            && d.serial == selected.serial && d.name == selected.name && d.size >= setup::MIN_USB)
    }
    fn usb_disks(&self) -> Vec<Disk> { self.pc().map(|p| p.disks.into_iter().filter(|d| d.usb && !d.system).collect()).unwrap_or_default() }
    fn blocker(&self) -> Option<String> {
        let pc = self.pc()?;
        (!pc.uefi).then(|| "Tu PC arranca en modo antiguo (BIOS). Para instalar Quantum, descarga el ISO y grábalo en un pendrive con Rufus o Ventoy.".to_string())
    }
    fn go(&mut self, s: Step, now: f64) { if self.step != s { self.step = s; self.page_t0 = now; } }

    fn can_next(&self) -> bool {
        let Some(pc) = self.pc() else { return false };
        if self.making_room.load(Ordering::Relaxed) { return false; }
        match self.step {
            Step::Welcome => self.blocker().is_none(),
            Step::How => match self.how { How::Disk => disk_problem(&pc, ISO).is_none(), How::Usb => self.selected_usb().is_some() },
            Step::Space => !self.beside || uses_unallocated(&pc, self.how) || q_max(&pc, self.how) >= setup::MIN_QUANTUM,
            _ => false,
        }
    }

    // ------------------------------------------------------------- el trabajo (en otro hilo)
    fn start(&mut self) {
        let how = self.how;
        let usb = self.selected_usb();
        let beside = self.beside;
        let shrink_q = beside && self.pc().is_some_and(|pc| !uses_unallocated(&pc, how));
        let qsize = (self.qgb as u64) * GB;
        let mut labels = vec!["Descargando Quantum"];
        labels.push(if how == How::Disk { "Creando el espacio del instalador" } else { "Preparando el pendrive" });
        labels.push("Copiando el instalador");
        if shrink_q { labels.push("Haciendo espacio para Quantum"); }
        labels.push("Preparando el arranque");
        self.labels = labels.clone();
        let work = self.work.clone();
        let cancel = self.cancel.clone();
        std::thread::spawn(move || {
            let check = || check_work(&work, &cancel);
            let stage = |i: usize, d: &str, seconds: u64, change: Option<&'static str>| -> Result<(), String> {
                check()?;
                {
                    let mut w = work.lock().unwrap();
                    w.step = i;
                    w.frac = 0.0;
                    w.action = d.to_string();
                    w.detail = d.to_string();
                    w.deadline = Some(Instant::now() + Duration::from_secs(seconds));
                    w.idle_deadline = None;
                    if let Some(change) = change {
                        if !w.changes.contains(&change) { w.changes.push(change); }
                    }
                }
                setup::log(d);
                check()
            };
            let progress = |f: f32, d: &str| {
                let mut w = work.lock().unwrap();
                if w.error.is_none() && !w.expired() {
                    w.frac = f.clamp(0.0, 1.0);
                    w.detail = d.to_string();
                    w.idle_deadline = Some(Instant::now() + Duration::from_secs(90));
                }
            };
            let run = || -> Result<(), String> {
                stage(0, "Buscando la versión de Quantum…", 90, None)?;
                let local = std::env::var("QUANTUM_ISO").ok().map(PathBuf::from).filter(|p| p.is_file()).or_else(|| {
                    let dir = std::env::current_exe().ok()?.parent()?.to_path_buf();
                    std::fs::read_dir(dir).ok()?.flatten().map(|e| e.path())
                        .find(|p| p.extension().is_some_and(|x| x.eq_ignore_ascii_case("iso")) && p.to_string_lossy().to_lowercase().contains("quantum"))
                });
                let (iso, downloaded) = match local {
                    Some(p) => (p, false),
                    None => {
                        let l = setup::latest().map_err(|e| format!("No se pudo consultar la versión de Quantum. {e}"))?;
                        let dst = std::env::temp_dir().join("quantum").join(format!("quantumlinux-{}.iso", l.version));
                        stage(0, "Descargando Quantum…", 3 * 3600, None)?;
                        progress(0.0, "Descargando Quantum…");
                        setup::download(&l, &dst, &check, &|h, t| progress(h as f32 / t.max(1) as f32,
                            &format!("Descargando Quantum… {} de {}", gb(h), gb(t))), &|m| progress(0.0, m))?;
                        (dst, true)
                    }
                };
                let iso = std::path::absolute(iso).map_err(|e| e.to_string())?;
                stage(1, "Volviendo a comprobar el espacio disponible…", 90, None)?;
                let pc = setup::pc_info()?;
                if !pc.uefi { return Err("Windows está en modo BIOS. Este instalador requiere UEFI.".into()); }
                if how == How::Disk {
                    if let Some(e) = disk_problem(&pc, 0) { return Err(e); }
                }
                let still_unallocated = uses_unallocated(&pc, how);
                let mut available = q_max(&pc, how);
                if downloaded && shrink_q && !still_unallocated && iso.to_string_lossy().get(..2).is_some_and(|drive| drive.eq_ignore_ascii_case("C:")) {
                    // El ISO descargado se quita antes del achicado final. El límite de Windows se vuelve a medir.
                    let mut released = pc.clone();
                    released.c_free = released.c_free.saturating_add(std::fs::metadata(&iso).map_or(0, |m| m.len()));
                    available = q_max(&released, how);
                }
                if beside && ((!shrink_q && !still_unallocated) || (shrink_q && (qsize < setup::MIN_QUANTUM || qsize > available))) {
                    return Err(format!("El espacio disponible cambió. Ahora puedes preparar hasta {} para Quantum. Vuelve a abrir el instalador y revisa el espacio.", gb(available)));
                }

                // BitLocker se comprueba antes de modificar C: y antes de cambiar el arranque.
                let bitlocker = "BitLocker pudo haber quedado en pausa. Si cancelas la instalación, revisa su estado en Windows.";
                if how == How::Disk || shrink_q {
                    stage(1, "Comprobando BitLocker antes de tocar el disco…", 90, Some(bitlocker))?;
                    if !setup::suspend_bitlocker()? { work.lock().unwrap().changes.retain(|c| *c != bitlocker); }
                }

                let boot = if how == How::Disk {
                    setup::make_temp_partition(TMP, pc.unallocated >= temp_extent(), &|step| {
                        let (detail, change) = match step {
                            TempStep::Check => ("Revisando el espacio y las letras de unidad…", None),
                            TempStep::Shrink => ("Achicando el disco C: para el instalador…",
                                Some("C: pudo haber quedado más pequeña. Revisa el espacio sin asignar en Administración de discos.")),
                            TempStep::Create => ("Creando y dando formato a la partición temporal…",
                                Some("Puede haber una partición temporal QUANTUMINST o sin formato. Revisa el disco de C: en Administración de discos antes de reintentar.")),
                        };
                        stage(1, detail, 330, change)
                    })?
                } else {
                    let u = usb.ok_or("El pendrive elegido ya no está disponible.")?;
                    stage(1, "Borrando y dando formato al pendrive…", 450,
                        Some("El pendrive pudo haber quedado borrado o con una copia incompleta."))?;
                    setup::prepare_usb(&u, &iso)?.0
                };
                setup::log(&format!("Destino del instalador: {boot}"));
                let iso_change = "El ISO puede haber quedado montado. Si aparece como una unidad en el Explorador, expúlsalo desde allí.";
                stage(2, "Abriendo el archivo de Quantum…", 90, Some(iso_change))?;
                let (src, mounted) = setup::mount_iso(&iso)?;
                if !mounted { work.lock().unwrap().changes.retain(|c| *c != iso_change); }
                stage(2, "Revisando los archivos del instalador…", 1800, None)?;
                progress(0.0, "Revisando los archivos del instalador…");
                let copied = setup::copy_tree(&src, &PathBuf::from(&boot), &check, &|h, t| {
                    let f = h as f32 / t.max(1) as f32;
                    progress(f, &format!("Copiando Quantum ({:.0} %)… {} de {}", f * 100.0, gb(h), gb(t)));
                });
                if mounted {
                    if copied.is_ok() { stage(2, "Cerrando el archivo de Quantum…", 90, None)?; }
                    match setup::unmount_iso(&iso) {
                        Ok(()) => work.lock().unwrap().changes.retain(|c| *c != iso_change),
                        Err(e) if copied.is_ok() => return Err(e),
                        Err(e) => setup::log(&format!("También falló desmontar el ISO: {e}")),
                    }
                }
                copied?;
                stage(2, "Guardando la llave del instalador…", 90, None)?;
                let dir = PathBuf::from(&boot).join("quantum-install");
                std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
                check()?;
                std::fs::write(dir.join("quantum.cer"), setup::QUANTUM_CER).map_err(|e| e.to_string())?;
                if downloaded {
                    check()?;
                    if let Err(e) = std::fs::remove_file(&iso) { setup::log(&format!("El ISO descargado quedó en {}: {e}", iso.display())); }
                }
                if shrink_q && !still_unallocated {
                    stage(3, &format!("Achicando el disco C: {} para Quantum…", gb(qsize)), 330,
                        Some("C: pudo haber quedado más pequeña. Revisa el espacio sin asignar en Administración de discos."))?;
                    setup::shrink_c(qsize, KEEP)?;
                }
                let b = labels.len() - 1;
                if how == How::Usb && !shrink_q {
                    stage(b, "Comprobando BitLocker antes de preparar el arranque…", 90, Some(bitlocker))?;
                    if !setup::suspend_bitlocker()? { work.lock().unwrap().changes.retain(|c| *c != bitlocker); }
                }
                stage(b, "Apagando el inicio rápido de Windows…", 90, Some("El inicio rápido de Windows pudo haber quedado desactivado."))?;
                setup::disable_fast_startup()?;
                if pc.secureboot {
                    stage(b, "Pidiendo registrar la llave de arranque seguro…", 90,
                        Some("Puede haber una solicitud pendiente para registrar la llave de Quantum en el firmware."))?;
                    setup::request_mok(&[setup::QUANTUM_CER.to_vec()], MOK_PASSWORD)?;
                }
                stage(b, "Dejando el instalador como el próximo arranque…", 120,
                    Some("El firmware pudo haber guardado una entrada de Quantum o cambiado el orden de arranque."))?;
                setup::boot_next_usb(&boot)?;
                if how == How::Disk {
                    stage(b, "Quitando la letra del instalador temporal…", 90, None)?;
                    setup::hide_partition(&boot)?;
                }
                check()
            };
            let result = run();
            let failure = result.err().map(|e| {
                let action = work.lock().unwrap().action.clone();
                let message = format!("{action}\n{e}");
                setup::log(&format!("Falló: {message}"));
                message
            });
            let mut w = work.lock().unwrap();
            if let Some(message) = failure {
                if w.error.is_none() { w.error = Some(message); }
            } else if w.error.is_none() {
                w.step = labels.len();
                w.done = true;
            }
        });
    }
}

// ------------------------------------------------------------- barra superior: marca y pasos
const STEPS: [&str; 4] = ["Inicio", "Cómo", "Espacio", "Preparar"];

impl App {
    fn top(&mut self, ui: &mut egui::Ui) {
        let full = ui.available_rect_before_wrap();
        let (bar, _) = ui.allocate_exact_size(Vec2::new(full.width(), 52.0), Sense::hover());
        let p = ui.painter().clone();
        // marca
        let title_g = p.layout_no_wrap("Quantum Linux".into(), f(16.0, head()), FG);
        let bw = 14.0 + 36.0 + 10.0 + title_g.size().x.max(130.0) + 18.0;
        let br = Rect::from_min_size(bar.min, Vec2::new(bw, 52.0));
        p.rect_filled(br, 18.0, PANEL);
        let lg = Rect::from_min_size(br.min + Vec2::new(6.0, 4.0), Vec2::splat(44.0));
        p.image(self.logo.id(), lg, Rect::from_min_max(Pos2::ZERO, Pos2::new(1.0, 1.0)), Color32::WHITE);
        p.galley(Pos2::new(lg.right() + 10.0, br.top() + 9.0), title_g, FG);
        p.text(Pos2::new(lg.right() + 10.0, br.top() + 30.0), egui::Align2::LEFT_TOP, "Instalador para Windows", body(11.5), MUTED);
        // pasos con el indicador menta que se desliza
        let cur = match self.step { Step::Welcome => 0, Step::How => 1, Step::Space => 2, _ => 3 };
        let font = f(12.5, semi());
        let ws: Vec<f32> = STEPS.iter().map(|s| p.layout_no_wrap(s.to_string(), font.clone(), FG).size().x + 40.0).collect();
        let total: f32 = ws.iter().sum::<f32>() + 14.0;
        let sr = Rect::from_min_size(Pos2::new(bar.right() - total, bar.top()), Vec2::new(total, 52.0));
        p.rect_filled(sr, 18.0, PANEL);
        let mut x = sr.left() + 7.0;
        let xs: Vec<f32> = ws.iter().map(|w| { let x0 = x; x += w; x0 }).collect();
        let dt = ui.input(|i| i.stable_dt);
        let ix = self.ind_x.step(xs[cur], dt);
        let iw = self.ind_w.step(ws[cur], dt);
        if self.ind_x.moving(xs[cur]) || self.ind_w.moving(ws[cur]) { ui.ctx().request_repaint(); }
        let ir = Rect::from_min_size(Pos2::new(ix, sr.top() + 7.0), Vec2::new(iw, 38.0));
        p.rect_filled(ir.translate(Vec2::new(0.0, 5.0)).shrink2(Vec2::new(6.0, 4.0)), 12.0, MINT.gamma_multiply(0.22));
        p.rect_filled(ir, 12.0, MINT);
        for (i, s) in STEPS.iter().enumerate() {
            let inside = ir.contains(Pos2::new(xs[i] + ws[i] / 2.0, ir.center().y));
            let col = if inside { INK } else if i < cur { FG2 } else { MUTED };
            let c = Pos2::new(xs[i] + 20.0, sr.center().y);
            if i < cur && !inside { p.text(c - Vec2::new(4.0, 0.0), egui::Align2::CENTER_CENTER, ic::CHECK, f(15.0, icons()), MINT); }
            else { p.text(c - Vec2::new(4.0, 0.0), egui::Align2::CENTER_CENTER, (i + 1).to_string(), f(11.0, mono()), col); }
            p.text(Pos2::new(xs[i] + 28.0, sr.center().y), egui::Align2::LEFT_CENTER, *s, font.clone(), col);
        }
    }

    // ------------------------------------------------------------- páginas
    fn welcome(&mut self, ui: &mut egui::Ui, t: f32) {
        let scan_error = self.pc.lock().unwrap().as_ref().and_then(|r| r.as_ref().err()).cloned();
        if let Some(error) = scan_error {
            show_error(ui, "No se pudo revisar tu PC", &error, &[], t);
            return;
        }
        let w = ui.available_width();
        let left_w = (w - 300.0).max(420.0);
        ui.horizontal_top(|ui| {
            ui.vertical(|ui| {
                ui.set_width(left_w);
                ui.add_space(26.0);
                label(ui, &if self.first.is_empty() { "¡Hola!".to_string() } else { format!("¡Hola, {}!", self.first) }, f(16.0, semi()), MINT);
                label(ui, "Instala Quantum Linux\nsin complicarte", f(40.0, title()), FG);
                ui.add_space(2.0);
                label(ui, "Preparamos el instalador de Quantum en tu PC y lo dejamos listo para arrancar. Después sigues el instalador de siempre, paso a paso.", body(15.0), MUTED);
                ui.add_space(12.0);
                for (g, title, d) in [
                    (ic::HARD_DRIVE, "Sin pendrive", "Usamos 5 GB de tu disco solo mientras instalas."),
                    (ic::WINDOWS, "Junto a Windows", "Tus archivos no se tocan. Al encender eliges cuál usar."),
                    (ic::ROCKET, "El instalador de siempre", "Al reiniciar eliges idioma, cuenta y dónde instalar."),
                ] {
                    let (r, _) = ui.allocate_exact_size(Vec2::new(left_w, 52.0), Sense::hover());
                    let p = ui.painter();
                    icon_box(p, Rect::from_min_size(r.min + Vec2::new(0.0, 5.0), Vec2::splat(42.0)), g, false);
                    p.text(Pos2::new(r.left() + 56.0, r.top() + 8.0), egui::Align2::LEFT_TOP, title, f(16.0, head()), FG);
                    p.text(Pos2::new(r.left() + 56.0, r.top() + 29.0), egui::Align2::LEFT_TOP, d, body(13.0), MUTED);
                }
                ui.add_space(12.0);
                match (self.pc(), self.blocker()) {
                    (None, _) => {
                        let (r, _) = ui.allocate_exact_size(Vec2::new(240.0, 30.0), Sense::hover());
                        spinner(ui.painter(), Pos2::new(r.left() + 12.0, r.center().y), 8.0, t);
                        ui.painter().text(Pos2::new(r.left() + 30.0, r.center().y), egui::Align2::LEFT_CENTER, "Revisando tu PC…", body(13.5), MUTED);
                    }
                    (Some(_), Some(b)) => callout(ui, ic::WARNING, "Este PC necesita un pendrive", &b, Tone::Warn, t * 0.17),
                    (Some(p), None) => {
                        ui.horizontal_wrapped(|ui| {
                            ui.spacing_mut().item_spacing = Vec2::new(8.0, 8.0);
                            chip(ui, ic::MEMORY, "UEFI", Tone::Ok);
                            chip(ui, ic::STORAGE, &format!("{} de RAM", gb(p.ram)), Tone::Ok);
                            chip(ui, ic::SHIELD, if p.secureboot { "Arranque seguro: lo preparamos" } else { "Arranque seguro desactivado" }, Tone::Ok);
                            if p.bitlocker { chip(ui, ic::LOCK, "BitLocker: se pausa temporalmente", Tone::Warn); }
                        });
                    }
                }
            });
            // el sello grande con el logo
            let (rect, _) = ui.allocate_exact_size(Vec2::new(w - left_w - 10.0, 420.0), Sense::hover());
            let c = rect.center();
            let p = ui.painter();
            let breathe = 1.0 + 0.015 * (t * 1.3).sin();
            seal(p, c, 250.0 * breathe, "", t * std::f32::consts::TAU / 38.0, MINT, 1.0);
            p.circle_filled(c, 96.0 * breathe, NIGHT);
            p.image(self.logo.id(), Rect::from_center_size(c, Vec2::splat(178.0 * breathe)), Rect::from_min_max(Pos2::ZERO, Pos2::new(1.0, 1.0)), Color32::WHITE);
        });
    }

    fn how_page(&mut self, ui: &mut egui::Ui, t: f32) {
        let Some(pc) = self.pc() else { return };
        h1(ui, "¿Cómo quieres instalar Quantum?");
        sub(ui, "Sin pendrive es lo más fácil. Con pendrive sirve también para instalar en otro PC.");
        ui.add_space(8.0);
        let problem = disk_problem(&pc, ISO);
        let w = ui.available_width();
        let cw = (w - 16.0) / 2.0;
        let mut pick = None;
        ui.horizontal_top(|ui| {
            ui.spacing_mut().item_spacing.x = 16.0;
            let disk = Card { glyph: ic::HARD_DRIVE, title: "Sin pendrive", desc: "Usamos un espacio de tu disco como si fuera el pendrive.",
                bullets: &["Ocupa 5 GB solo mientras instalas", "Se borra solo al terminar", "Windows queda igual que antes"],
                tag: problem.is_none().then_some("Recomendado"), note: problem.as_deref().map(|n| (n, Tone::Warn)) };
            if card(ui, cw, 250.0, &disk, self.how == How::Disk && problem.is_none(), problem.is_none()) { pick = Some(How::Disk); }
            let usb = Card { glyph: ic::USB, title: "Con un pendrive", desc: "De 8 GB o más. Lo puedes usar después para instalar en otros PCs.",
                bullets: &["Se borra todo lo que tiene el pendrive"], tag: None, note: None };
            if card(ui, cw, 250.0, &usb, self.how == How::Usb || problem.is_some(), true) { pick = Some(How::Usb); }
        });
        if problem.is_some() { self.how = How::Usb; }
        if let Some(h) = pick { self.how = h; self.qgb_set = false; }
        ui.add_space(6.0);
        // cuando Windows no deja achicar: ordenar el disco y volver a medir
        let making_room = self.making_room.load(Ordering::Relaxed);
        let room_result = self.room.lock().unwrap().clone();
        if let Some(Err(e)) = room_result.as_ref() {
            callout(ui, ic::ERROR, "No se pudo hacer espacio", e, Tone::Bad, t * 0.17);
            sub(ui, "Comprueba el estado de la hibernación en Windows, porque pudo haber quedado desactivada.");
            sub(ui, &format!("Registro en {}", setup::log_path().display()));
        }
        if making_room || (problem.is_some() && pc.system_disk().is_some_and(|d| d.gpt)) {
            if making_room {
                sub(ui, "Ordenando el disco de Windows… puede tardar varios minutos.");
            } else if matches!(room_result, Some(Ok(()))) {
                sub(ui, "Listo. Si sigue sin alcanzar, reinicia Windows y vuelve a abrir el instalador.");
            } else if button(ui, &mut self.liq, "room", "Hacer espacio", ic::BOLT, Kind::Normal, true) {
                self.making_room.store(true, Ordering::Relaxed);
                let (room, pcs, busy) = (self.room.clone(), self.pc.clone(), self.making_room.clone());
                std::thread::spawn(move || {
                    let result = setup::make_room().and_then(|_| setup::pc_info().map(|info| {
                        *pcs.lock().unwrap() = Some(Ok(info));
                    }));
                    setup::log(&format!("Hacer espacio: {result:?}"));
                    *room.lock().unwrap() = Some(result);
                    busy.store(false, Ordering::Relaxed);
                });
            } else {
                sub(ui, "Apaga la hibernación y junta el espacio libre.");
            }
        }
        if self.how == How::Usb {
            // Vuelve a revisar las unidades cuando se conecta un pendrive.
            static BUSY: AtomicBool = AtomicBool::new(false);
            if !making_room && !BUSY.swap(true, Ordering::Relaxed) {
                let (pcs, usb_error) = (self.pc.clone(), self.usb_error.clone());
                std::thread::spawn(move || {
                    std::thread::sleep(Duration::from_secs(3));
                    let error = match setup::pc_info() {
                        Ok(i) => { *pcs.lock().unwrap() = Some(Ok(i)); None }
                        Err(e) => { setup::log(&format!("Actualizar unidades: {e}")); Some(e) }
                    };
                    *usb_error.lock().unwrap() = error;
                    BUSY.store(false, Ordering::Relaxed);
                });
            }
            let usb_error = self.usb_error.lock().unwrap().clone();
            if let Some(error) = usb_error {
                callout(ui, ic::ERROR, "No se pudieron revisar los pendrives", &error, Tone::Bad, t * 0.17);
                sub(ui, &format!("Registro en {}", setup::log_path().display()));
                return;
            }
            let disks = self.usb_disks();
            if disks.is_empty() {
                let (r, _) = ui.allocate_exact_size(Vec2::new(300.0, 34.0), Sense::hover());
                spinner(ui.painter(), Pos2::new(r.left() + 12.0, r.center().y), 8.0, t);
                ui.painter().text(Pos2::new(r.left() + 30.0, r.center().y), egui::Align2::LEFT_CENTER, "Conecta un pendrive…", body(14.0), MUTED);
            }
            for d in disks {
                let ok = d.size >= setup::MIN_USB;
                let det = if ok { format!("{} · se borrará todo lo que tiene", gb(d.size)) } else { format!("{} · es muy chico (mínimo 8 GB)", gb(d.size)) };
                if row_choice(ui, w.min(620.0), ic::USB, if d.name.is_empty() { "Pendrive" } else { &d.name }, &det, self.selected_usb().is_some_and(|u| u.number == d.number), ok) { self.usb = Some(d); }
            }
        } else {
            ui.horizontal_wrapped(|ui| {
                ui.spacing_mut().item_spacing = Vec2::new(8.0, 8.0);
                chip(ui, ic::MEMORY, "UEFI", Tone::Ok);
                chip(ui, ic::SHIELD, if pc.secureboot { "Arranque seguro: lo preparamos" } else { "Arranque seguro desactivado" }, Tone::Ok);
                if pc.bitlocker { chip(ui, ic::LOCK, "BitLocker: se pausa temporalmente", Tone::Warn); }
            });
        }
    }

    fn space_page(&mut self, ui: &mut egui::Ui, t: f32) {
        let Some(pc) = self.pc() else { return };
        let unalloc = uses_unallocated(&pc, self.how);
        let max = q_max(&pc, self.how);
        if !self.qgb_set {
            let def = (pc.c_free / 2).min(max).max(setup::MIN_QUANTUM.min(max));
            self.qgb = (def / GB) as f32; self.qgb_set = true;
        }
        h1(ui, "Hagamos espacio para Quantum");
        sub(ui, if unalloc { "Tu disco ya tiene espacio sin usar: Windows no se toca." } else { "Achicamos Windows sin borrar tus archivos. Ese espacio lo eliges después en el instalador." });
        ui.add_space(6.0);
        if let Some(i) = segmented(ui, &["Junto a Windows", "Lo decido en el instalador"], if self.beside { 0 } else { 1 }) { self.beside = i == 0; }
        ui.add_space(4.0);
        let w = ui.available_width();
        let tmp = tmp_for(self.how);
        let q = if !self.beside { 0 } else if unalloc { pc.unallocated - tmp } else { (self.qgb as u64) * GB };
        // la barra del disco
        let (rect, _) = ui.allocate_exact_size(Vec2::new(w, if self.beside && !unalloc { 196.0 } else { 150.0 }), Sense::hover());
        let p = ui.painter();
        p.rect_filled(rect, 24.0, PANEL);
        let bar = Rect::from_min_size(rect.min + Vec2::new(20.0, 20.0), Vec2::new(w - 40.0, 64.0));
        let disk = pc.system_disk().map(|d| d.size).unwrap_or(500 * GB).max(1);
        let mut segs: Vec<(&str, String, Color32, f32, bool)> = vec![];
        let from_c = if tmp > 0 && pc.unallocated < temp_extent() { temp_shrink() } else { 0 };
        let win_free = pc.c_free.saturating_sub(from_c + if unalloc { 0 } else { q });
        segs.push(("Windows (C:)", format!("{} libres", gb(win_free)), Color32::from_rgb(0x24, 0x32, 0x4a), 0.0, false));
        if q > 0 { segs.push(("Quantum", gb(q), MINT, (q as f32 / disk as f32 * bar.width()).max(120.0), false)); }
        if tmp > 0 { segs.push(("Instalador", gb(tmp), PANEL2, 96.0, true)); }
        let fixed: f32 = segs.iter().skip(1).map(|s| s.3 + 3.0).sum();
        segs[0].3 = bar.width() - fixed;
        let mut x = bar.left();
        for (name, det, col, sw, striped) in &segs {
            let r = Rect::from_min_size(Pos2::new(x, bar.top()), Vec2::new(*sw, bar.height()));
            p.rect_filled(r, 14.0, *col);
            if *striped {
                let cp = p.with_clip_rect(r.shrink(1.0));
                let mut k = r.left() - r.height();
                while k < r.right() { cp.line_segment([Pos2::new(k, r.bottom()), Pos2::new(k + r.height(), r.top())], Stroke::new(5.0, Color32::from_rgb(0x2a, 0x24, 0x40))); k += 13.0; }
                p.rect_stroke(r, 14.0, Stroke::new(1.0, VIOLET), egui::StrokeKind::Inside);
            }
            let fg = if *col == MINT { INK } else { FG };
            p.text(Pos2::new(r.left() + 14.0, r.center().y - 9.0), egui::Align2::LEFT_CENTER, *name, f(14.0, head()), fg);
            p.text(Pos2::new(r.left() + 14.0, r.center().y + 11.0), egui::Align2::LEFT_CENTER, det, f(11.5, mono()), if *col == MINT { Color32::from_rgb(0x1d, 0x4a, 0x3c) } else { MUTED });
            x += sw + 3.0;
        }
        // leyenda
        let mut lx = bar.left();
        let ly = bar.bottom() + 22.0;
        let mut legend = vec![(Color32::from_rgb(0x24, 0x32, 0x4a), "Windows")];
        if q > 0 { legend.push((MINT, "Quantum")); }
        if tmp > 0 { legend.push((VIOLET, "Instalador temporal (se borra al terminar)")); }
        for (c, s) in legend {
            p.rect_filled(Rect::from_center_size(Pos2::new(lx + 5.0, ly), Vec2::splat(10.0)), 3.0, c);
            let r = p.text(Pos2::new(lx + 16.0, ly), egui::Align2::LEFT_CENTER, s, body(12.5), MUTED);
            lx = r.right() + 18.0;
        }
        if !self.beside {
            let note = if from_c > 0 { "Solo achicamos C: para crear el instalador temporal. Después eliges dónde instalar." }
                else { "Puedes elegir dónde instalar Quantum después de reiniciar." };
            p.text(Pos2::new(bar.left(), ly + 34.0), egui::Align2::LEFT_CENTER, note, body(13.0), FG2);
        } else if unalloc {
            p.text(Pos2::new(bar.left(), ly + 34.0), egui::Align2::LEFT_CENTER, &format!("Quantum usará los {} sin usar del disco.", gb(q)), body(13.0), FG2);
        }
        if self.beside && !unalloc {
            let sy = ly + 46.0;
            let row = Rect::from_min_size(Pos2::new(bar.left(), sy - 14.0), Vec2::new(bar.width(), 28.0));
            p.text(Pos2::new(row.left(), row.center().y), egui::Align2::LEFT_CENTER, "Espacio para Quantum", f(13.0, semi()), MUTED);
            let val = format!("{} GB", self.qgb as u64);
            p.text(Pos2::new(row.right(), row.center().y), egui::Align2::RIGHT_CENTER, &val, f(14.0, mono()), MINT);
            let srect = Rect::from_min_max(Pos2::new(row.left() + 170.0, row.top()), Pos2::new(row.right() - 80.0, row.bottom()));
            let mut ch = ui.new_child(egui::UiBuilder::new().max_rect(srect));
            let minv = (setup::MIN_QUANTUM / GB) as f32;
            let maxv = ((max / GB) as f32).max(minv);
            let v = slider(&mut ch, srect.width(), self.qgb, minv, maxv);
            self.qgb = v.round().clamp(minv, maxv);
            if max < setup::MIN_QUANTUM {
                ui.add_space(4.0);
                let why = if pc.system_disk().is_some_and(|d| !d.gpt) {
                    "El particionado automático requiere GPT.".into()
                } else if let Some(error) = &pc.shrink_error {
                    format!("Windows no pudo calcular cuánto puede achicar C:. {}", error.chars().take(160).collect::<String>())
                } else {
                    format!("Windows deja achicar C: hasta {}. Quantum necesita {} más el espacio que quedará para Windows.", gb(pc.c_shrinkable), gb(setup::MIN_QUANTUM))
                };
                callout(ui, ic::WARNING, "No se puede preparar el espacio", &format!("{why} Puedes elegir «Lo decido en el instalador»."), Tone::Warn, t * 0.17);
            }
        }
        ui.add_space(8.0);
        callout(ui, ic::LOCK, "Respalda tus archivos", "Guarda una copia de tus archivos importantes antes de preparar la instalación.", Tone::Ok, t * 0.17);
    }

    fn work_page(&mut self, ui: &mut egui::Ui, t: f32) {
        let (step, frac, detail, error, changes) = {
            let w = self.work.lock().unwrap();
            (w.step, w.frac, w.detail.clone(), w.error.clone(), w.changes.clone())
        };
        if let Some(e) = error {
            show_error(ui, "No se pudo terminar", &e, &changes, t);
            return;
        }
        h1(ui, "Preparando tu PC");
        sub(ui, if self.how == How::Usb { "Puedes seguir usando tu PC. No desconectes el pendrive." } else { "Puedes seguir usando tu PC mientras tanto." });
        ui.add_space(10.0);
        let n = self.labels.len().max(1) as f32;
        let k = ((step as f32 + frac) / n).min(1.0);
        let w = ui.available_width();
        ui.horizontal_top(|ui| {
            let (r, _) = ui.allocate_exact_size(Vec2::new(170.0, 280.0), Sense::hover());
            let glow = 0.5 + 0.5 * (t * std::f32::consts::TAU / 1.6).sin();
            seal(ui.painter(), r.center(), 136.0, ic::DOWNLOAD, t * std::f32::consts::TAU / 2.4, MINT, glow);
            ui.vertical(|ui| {
                ui.spacing_mut().item_spacing.y = 9.0;
                let rw = w - 190.0;
                for (i, l) in self.labels.iter().enumerate() {
                    let (rr, _) = ui.allocate_exact_size(Vec2::new(rw, 46.0), Sense::hover());
                    let p = ui.painter();
                    p.rect_filled(rr, 14.0, PANEL);
                    if i == step { p.rect_stroke(rr, 14.0, Stroke::new(1.0, MINT.gamma_multiply(0.5)), egui::StrokeKind::Inside); }
                    let c = Pos2::new(rr.left() + 24.0, rr.center().y);
                    if i < step { p.circle_filled(c, 12.0, MINT); p.text(c, egui::Align2::CENTER_CENTER, ic::CHECK, f(15.0, icons()), INK); }
                    else if i == step { spinner(p, c, 10.0, t); }
                    else { p.circle_filled(c, 12.0, PANEL3); }
                    p.text(Pos2::new(rr.left() + 48.0, rr.center().y), egui::Align2::LEFT_CENTER, *l, body(14.0), if i <= step { FG } else { MUTED });
                    let right = if i < step { "listo".to_string() } else if i == step && frac > 0.0 { format!("{:.0} %", frac * 100.0) } else { String::new() };
                    p.text(Pos2::new(rr.right() - 16.0, rr.center().y), egui::Align2::RIGHT_CENTER, &right, f(12.0, mono()), if i == step { MINT } else { MUTED });
                }
            });
        });
        ui.add_space(8.0);
        let (r, _) = ui.allocate_exact_size(Vec2::new(w, 10.0), Sense::hover());
        progress(ui.painter(), r, k);
        let (r2, _) = ui.allocate_exact_size(Vec2::new(w, 20.0), Sense::hover());
        ui.painter().text(Pos2::new(r2.left(), r2.center().y), egui::Align2::LEFT_CENTER, &detail, f(12.5, mono()), MUTED);
        ui.painter().text(Pos2::new(r2.right(), r2.center().y), egui::Align2::RIGHT_CENTER, &format!("{:.0} %", k * 100.0), f(12.5, mono()), MINT);
    }

    fn done_page(&mut self, ui: &mut egui::Ui, t: f32) {
        let secure = self.pc().map(|p| p.secureboot).unwrap_or(false);
        let w = ui.available_width();
        let e = (t as f64 - self.page_t0) as f32;
        ui.horizontal_top(|ui| {
            let (r, _) = ui.allocate_exact_size(Vec2::new(190.0, 200.0), Sense::hover());
            seal(ui.painter(), r.center(), 150.0 * pop(e / 0.55), ic::POWER, t * std::f32::consts::TAU / 38.0, MINT, 0.6);
            ui.vertical(|ui| {
                ui.set_width(w - 210.0);
                ui.add_space(30.0);
                h1(ui, "Todo listo para instalar");
                sub(ui, "Al reiniciar se abre el instalador de siempre: ahí eliges idioma, cuenta y dónde instalar (el espacio que dejamos libre aparece como «espacio libre»).");
                ui.add_space(6.0);
                ui.horizontal_wrapped(|ui| {
                    ui.spacing_mut().item_spacing = Vec2::new(8.0, 8.0);
                    if self.how == How::Disk { chip(ui, ic::DELETE, "El espacio temporal se borra al terminar", Tone::Ok); }
                    else { chip(ui, ic::USB, "Deja el pendrive conectado", Tone::Ok); }
                });
            });
        });
        if secure {
            // vista de la pantalla azul de MokManager (es así de verdad, por eso va en azul)
            egui::Frame::new().fill(Color32::from_rgb(0x00, 0x00, 0xAA)).corner_radius(16).inner_margin(Margin::same(18)).show(ui, |ui| {
                ui.set_width(w - 36.0);
                label(ui, "Vas a ver una pantalla azul (solo la primera vez, es normal):", f(15.0, head()), Color32::WHITE);
                ui.add_space(2.0);
                let steps = ["Toca una tecla", "«Enroll MOK» y Enter", "«Continue» y Enter", "«Yes» y Enter", &format!("Escribe {MOK_PASSWORD} y Enter"), "«Reboot»"];
                ui.horizontal_wrapped(|ui| {
                    ui.spacing_mut().item_spacing = Vec2::new(18.0, 6.0);
                    for (i, s) in steps.iter().enumerate() { label_inline(ui, &format!("{}. {s}", i + 1)); }
                });
                ui.add_space(2.0);
                label(ui, "Así tu PC aprende a confiar en Quantum, sin desactivar nada de seguridad. Si no aparece «Enroll MOK»: «Enroll key from disk», luego QUANTUMINST, quantum-install y quantum.cer.", body(12.5), Color32::from_rgb(0xC8, 0xD0, 0xFF));
            });
        }
        ui.add_space(6.0);
        label(ui, if self.how == How::Disk { "Si el PC vuelve a abrir Windows, apágalo y al encender elige «Quantum Linux (instalación)» en el menú de arranque (F12, F11 o Esc, según la marca)." }
                  else { "Si el PC vuelve a abrir Windows, apágalo y al encender elige el pendrive en el menú de arranque (F12, F11 o Esc, según la marca)." }, body(13.0), MUTED);
    }
}

fn show_error(ui: &mut egui::Ui, title: &str, error: &str, changes: &[&str], t: f32) {
    h1(ui, title);
    egui::ScrollArea::vertical().show(ui, |ui| {
        ui.add_space(6.0);
        callout(ui, ic::ERROR, "Detalle del error", error, Tone::Bad, t * 0.17);
        for change in changes { sub(ui, change); }
        ui.add_space(8.0);
        sub(ui, &format!("Registro en {}", setup::log_path().display()));
    });
}

fn label_inline(ui: &mut egui::Ui, s: &str) {
    let g = ui.painter().layout_no_wrap(s.to_string(), f(14.0, mono()), Color32::WHITE);
    let (r, _) = ui.allocate_exact_size(g.size(), Sense::hover());
    ui.painter().galley(r.min, g, Color32::WHITE);
}

impl eframe::App for App {
    fn update(&mut self, ctx: &egui::Context, _f: &mut eframe::Frame) {
        let now = ctx.input(|i| i.time);
        let t = now as f32;
        ctx.request_repaint_after(Duration::from_millis(40));   // estrellas y sellos
        if self.step == Step::Work {
            let close_requested = ctx.input(|i| i.viewport().close_requested());
            let (done, cancel_close, timeout) = {
                let mut w = self.work.lock().unwrap();
                let timeout = !w.done && w.error.is_none() && w.expired();
                if timeout {
                    self.cancel.store(true, Ordering::Relaxed);
                    w.error = Some(format!("{}\nSe agotó el tiempo de espera. Windows puede seguir procesando la operación.", w.action));
                }
                let active = !w.done && w.error.is_none();
                let cancellable = w.cancellable(self.labels.len());
                if close_requested && active && cancellable { self.cancel.store(true, Ordering::Relaxed); }
                (w.done, close_requested && active && !cancellable, if timeout { w.error.clone() } else { None })
            };
            if let Some(timeout) = timeout { std::thread::spawn(move || setup::log(&timeout)); }
            if done { self.go(Step::Done, now); }
            if cancel_close { ctx.send_viewport_cmd(egui::ViewportCommand::CancelClose); }
        }
        nimbus::background(ctx, t);
        let failed = self.work.lock().unwrap().error.is_some();
        // pie con los botones
        egui::TopBottomPanel::bottom("pie").frame(egui::Frame::new().inner_margin(Margin { left: 22, right: 22, top: 10, bottom: 18 }))
            .show_separator_line(false).show(ctx, |ui| {
                ui.horizontal(|ui| {
                    let back = match self.step { Step::How if !self.making_room.load(Ordering::Relaxed) => Some(Step::Welcome), Step::Space => Some(Step::How), _ => None };
                    if let Some(b) = back { if button(ui, &mut self.liq, "back", "Atrás", ic::ARROW_BACK, Kind::Ghost, true) { self.go(b, now); } }
                    if self.step == Step::Welcome { label_muted(ui, "Te recomendamos respaldar antes tus archivos importantes."); }
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        match self.step {
                            Step::Welcome | Step::How => {
                                let ok = self.can_next();
                                let label = if self.step == Step::Welcome { "Empezar" } else { "Siguiente" };
                                if button(ui, &mut self.liq, "next", label, ic::ARROW_FORWARD, Kind::Primary, ok) {
                                    let n = if self.step == Step::Welcome { Step::How } else { Step::Space };
                                    self.go(n, now);
                                }
                            }
                            Step::Space => {
                                let ok = self.can_next();
                                if button(ui, &mut self.liq, "start", "Preparar todo", ic::DOWNLOAD, Kind::Primary, ok) { self.start(); self.go(Step::Work, now); }
                            }
                            Step::Work => {
                                let cancellable = self.work.lock().unwrap().cancellable(self.labels.len());
                                if failed { if button(ui, &mut self.liq, "close", "Cerrar", "", Kind::Normal, true) { ctx.send_viewport_cmd(egui::ViewportCommand::Close); } }
                                else if cancellable && button(ui, &mut self.liq, "cancel", "Cancelar", "", Kind::Normal, true) {
                                    let w = self.work.lock().unwrap();
                                    if w.cancellable(self.labels.len()) {
                                        self.cancel.store(true, Ordering::Relaxed);
                                        ctx.send_viewport_cmd(egui::ViewportCommand::Close);
                                    }
                                }
                            }
                            Step::Done => {
                                if button(ui, &mut self.liq, "reboot", "Reiniciar ahora", ic::RESTART, Kind::Primary, true) {
                                    let work = self.work.clone();
                                    let ctx = ctx.clone();
                                    self.labels = vec!["Reiniciar Windows"];
                                    {
                                        let mut w = work.lock().unwrap();
                                        w.done = false;
                                        w.step = 0;
                                        w.action = "Reiniciando Windows…".into();
                                        w.detail = w.action.clone();
                                        w.deadline = Some(Instant::now() + Duration::from_secs(30));
                                        w.idle_deadline = None;
                                    }
                                    self.go(Step::Work, now);
                                    std::thread::spawn(move || match setup::reboot() {
                                        Ok(()) => { work.lock().unwrap().done = true; ctx.send_viewport_cmd(egui::ViewportCommand::Close); }
                                        Err(e) => {
                                            setup::log(&format!("Reiniciar Windows: {e}"));
                                            work.lock().unwrap().error = Some(format!("No se pudo reiniciar Windows. {e}"));
                                        }
                                    });
                                }
                                if button(ui, &mut self.liq, "later", "Reiniciar más tarde", "", Kind::Normal, true) { ctx.send_viewport_cmd(egui::ViewportCommand::Close); }
                            }
                        }
                    });
                });
            });
        egui::CentralPanel::default().frame(egui::Frame::new().inner_margin(Margin { left: 22, right: 22, top: 18, bottom: 0 })).show(ctx, |ui| {
            self.top(ui);
            ui.add_space(18.0);
            // cambio de página: entra desde 14 px abajo, transparente (guía §6.3)
            let k = ease_out(((now - self.page_t0) / 0.42) as f32);
            if k < 1.0 { ctx.request_repaint(); }
            ui.add_space((1.0 - k) * 14.0);
            ui.scope(|ui| {
                ui.set_opacity(k);
                match self.step {
                    Step::Welcome => self.welcome(ui, t),
                    Step::How => self.how_page(ui, t),
                    Step::Space => self.space_page(ui, t),
                    Step::Work => self.work_page(ui, t),
                    Step::Done => self.done_page(ui, t),
                }
            });
        });
    }
}

fn label_muted(ui: &mut egui::Ui, s: &str) {
    let g = ui.painter().layout_no_wrap(s.to_string(), body(13.0), MUTED);
    let (r, _) = ui.allocate_exact_size(g.size(), Sense::hover());
    ui.painter().galley(r.min, g, MUTED);
}

fn main() -> eframe::Result {
    std::panic::set_hook(Box::new(|i| setup::log(&format!("ERROR: {i}"))));
    setup::log("inicio");
    // instalar-quantum --solo-llave: solo pide registrar la llave de Quantum (para probar el arranque seguro)
    if std::env::args().any(|a| a == "--solo-llave") {
        let r = setup::request_mok(&[setup::QUANTUM_CER.to_vec()], MOK_PASSWORD);
        setup::log(&format!("solo-llave: {r:?}"));
        return Ok(());
    }
    // instalar-quantum --solo-arranque E: — solo crea la entrada de arranque (diagnóstico)
    if let Some(i) = std::env::args().position(|a| a == "--solo-arranque") {
        let l = std::env::args().nth(i + 1).unwrap_or("E:".into());
        let r = setup::boot_next_usb(&l);
        setup::log(&format!("solo-arranque: {r:?}"));
        return Ok(());
    }
    let icon = image::load_from_memory(include_bytes!("../assets/logo.png")).ok().map(|i| {
        let i = i.to_rgba8();
        Arc::new(egui::IconData { width: i.width(), height: i.height(), rgba: i.into_raw() })
    });
    let mut vp = egui::ViewportBuilder::default().with_inner_size([1000.0, 700.0]).with_min_inner_size([900.0, 640.0]).with_title("Instalar Quantum Linux");
    if let Some(i) = icon { vp = vp.with_icon(i); }
    let mut wgpu_options = eframe::egui_wgpu::WgpuConfiguration::default();
    if cfg!(windows) {
        if let eframe::egui_wgpu::WgpuSetup::CreateNew(ref mut c) = wgpu_options.wgpu_setup {
            c.instance_descriptor.backends = eframe::wgpu::Backends::DX12;
            c.power_preference = eframe::wgpu::PowerPreference::LowPower;
        }
    }
    let options = eframe::NativeOptions { viewport: vp, centered: true, renderer: eframe::Renderer::Wgpu, wgpu_options, ..Default::default() };
    eframe::run_native("Instalar Quantum Linux", options, Box::new(|cc| Ok(Box::new(App::new(cc)))))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pc() -> PcInfo {
        PcInfo {
            c_free: 100 * GB, c_shrinkable: 40 * GB,
            disks: vec![Disk { system: true, gpt: true, ..Default::default() }],
            ..Default::default()
        }
    }

    #[test]
    fn only_reserves_space_on_c_when_the_temporary_partition_needs_it() {
        let mut pc = pc();
        assert_eq!(q_max(&pc, How::Usb), 39 * GB);
        assert_eq!(q_max(&pc, How::Disk), 33 * GB);
        pc.unallocated = temp_extent();
        assert_eq!(q_max(&pc, How::Disk), 39 * GB);
        assert!(!uses_unallocated(&pc, How::Disk));
        pc.unallocated += setup::MIN_QUANTUM;
        pc.c_shrinkable = 0;
        assert!(uses_unallocated(&pc, How::Disk));
        assert!(q_max(&pc, How::Disk) >= setup::MIN_QUANTUM);
    }

    #[test]
    fn distinguishes_mbr_and_the_actual_shrink_limit() {
        let mut pc = pc();
        pc.c_shrinkable = temp_shrink() - 1;
        assert!(disk_problem(&pc, ISO).is_some());
        pc.c_shrinkable += 1;
        assert!(disk_problem(&pc, ISO).is_none());
        pc.disks[0].gpt = false;
        assert_eq!(q_max(&pc, How::Usb), 0);
        assert!(disk_problem(&pc, ISO).unwrap().contains("MBR"));
    }

    #[test]
    fn expired_or_cancelled_work_cannot_move_to_another_step() {
        let work = Arc::new(Mutex::new(WorkState::default()));
        let cancel = AtomicBool::new(false);
        assert!(check_work(&work, &cancel).is_ok());
        work.lock().unwrap().deadline = Some(Instant::now());
        assert!(check_work(&work, &cancel).is_err());
        work.lock().unwrap().deadline = None;
        cancel.store(true, Ordering::Relaxed);
        assert!(check_work(&work, &cancel).is_err());
    }
}
