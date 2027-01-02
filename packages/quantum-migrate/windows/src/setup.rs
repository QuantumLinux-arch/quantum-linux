//! Lo que hace el instalador en Windows: revisar el PC, preparar el pendrive, descargar Quantum,
//! achicar Windows, pedir la llave de arranque seguro y dejar el PC listo para arrancar del pendrive.
//! En Linux (solo para desarrollar la interfaz) todo se simula.

use serde_json::Value;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::time::Duration;

pub const GB: u64 = 1_000_000_000;
pub const MIN_QUANTUM: u64 = 30 * GB;          // menos que esto no alcanza para usar Quantum con comodidad
pub const MIN_USB: u64 = 8 * GB;
pub const ALIGN: u64 = 1 << 20;
pub const PARTITION_MARGIN: u64 = 16 * ALIGN;

pub fn partition_bytes(bytes: u64) -> u64 { bytes.div_ceil(ALIGN) * ALIGN }

#[cfg(any(windows, test))]
fn drive_root(letter: &str) -> Result<String, String> {
    let letter = letter.trim();
    if letter.len() == 1 && letter.as_bytes()[0].is_ascii_alphabetic() {
        Ok(format!("{}:\\", letter.to_ascii_uppercase()))
    } else {
        Err("Windows no asignó una letra de unidad válida. Libera una letra y vuelve a intentarlo.".into())
    }
}
pub enum TempStep { Check, Shrink, Create }

pub const LATEST: &str = "https://quantumlinux-arch.github.io/descargas/latest.json";
pub const SHIM_GUID: &str = "{605dab50-e046-4300-abb6-3dd810dd8b23}";
pub const EFI_GLOBAL: &str = "{8be4df61-93ca-11d2-aa0d-00e098032b8c}";
pub const QUANTUM_CER: &[u8] = include_bytes!("../../../quantum-secureboot/files/quantum-sb.cer");

#[derive(Clone, Debug, Default)]
pub struct Disk {
    pub number: u32,
    pub name: String,
    pub size: u64,
    pub serial: String,
    pub system: bool,     // tiene Windows (C:)
    pub usb: bool,
    pub gpt: bool,
}

#[derive(Clone, Debug, Default)]
pub struct PcInfo {
    pub uefi: bool,
    pub secureboot: bool,
    pub bitlocker: bool,
    pub disks: Vec<Disk>,
    pub c_free: u64,          // espacio libre en C:
    pub shrink_error: Option<String>,
    pub c_shrinkable: u64,    // cuánto se puede achicar C: como máximo
    pub unallocated: u64,     // espacio sin usar que ya tiene el disco de Windows
    pub ram: u64,
}

impl PcInfo {
    /// «Junto a Windows»: si el disco ya tiene espacio sin usar, ese; si no, la mitad del espacio
    /// libre de C: (sin pasar de lo que Windows deja achicar).
    pub fn beside_size(&self) -> u64 {
        if self.uses_unallocated() { return self.unallocated / GB * GB; }
        (self.c_free / 2).min(self.c_shrinkable.saturating_sub(GB)) / GB * GB
    }
    pub fn uses_unallocated(&self) -> bool { self.unallocated >= MIN_QUANTUM }
    /// Hay espacio libre de sobra, pero Windows no deja achicar el disco lo suficiente
    pub fn shrink_limited(&self) -> bool { self.c_free / 2 >= MIN_QUANTUM && self.beside_size() < MIN_QUANTUM }
    pub fn system_disk(&self) -> Option<&Disk> { self.disks.iter().find(|d| d.system) }
}

#[derive(Clone, Debug)]
pub struct Latest { pub version: String, pub url: String, pub sha256: String, pub size: u64 }

// ===================================================================== Windows
#[cfg(windows)]
mod imp {
    use super::*;
    use std::os::windows::process::CommandExt;
    const NO_WINDOW: u32 = 0x0800_0000;

    fn decode_output(bytes: &[u8], utf8: bool) -> String {
        if utf8 || bytes.is_empty() { return String::from_utf8_lossy(bytes).into_owned(); }
        use windows_sys::Win32::Globalization::{GetOEMCP, MultiByteToWideChar};
        let cp = unsafe { GetOEMCP() };
        let Ok(len) = i32::try_from(bytes.len()) else { return String::new(); };
        let count = unsafe { MultiByteToWideChar(cp, 0, bytes.as_ptr(), len, std::ptr::null_mut(), 0) };
        if count <= 0 { return String::from_utf8_lossy(bytes).into_owned(); }
        let mut wide = vec![0u16; count as usize];
        let written = unsafe { MultiByteToWideChar(cp, 0, bytes.as_ptr(), len, wide.as_mut_ptr(), count) };
        String::from_utf16_lossy(&wide[..written as usize])
    }

    use std::process::{Command, Stdio};
    use std::time::Instant;

    fn command(program: &str, args: &[&str], operation: &str, timeout: Duration) -> Result<String, String> {
        log(&format!("{operation}: iniciando {program} (límite {} s)", timeout.as_secs()));
        let deadline = Instant::now() + timeout;
        let mut directory = [0u16; 260];
        let size = unsafe { windows_sys::Win32::System::SystemInformation::GetSystemDirectoryW(directory.as_mut_ptr(), directory.len() as u32) } as usize;
        if size == 0 || size >= directory.len() { return Err("No se pudo localizar la carpeta de sistema de Windows.".into()); }
        use std::os::windows::ffi::OsStringExt;
        let directory = PathBuf::from(std::ffi::OsString::from_wide(&directory[..size]));
        let path = if program == "powershell.exe" { directory.join(r"WindowsPowerShell\v1.0").join(program) } else { directory.join(program) };
        let mut child = Command::new(path).args(args)
            .creation_flags(NO_WINDOW).stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped())
            .spawn().map_err(|e| format!("No se pudo iniciar {program}: {e}"))?;

        // Drena ambos canales a la vez. No espera indefinidamente si otro proceso hereda un canal.
        fn drain(mut pipe: impl Read + Send + 'static, operation: &str, stream: &str, utf8: bool) -> std::sync::mpsc::Receiver<String> {
            let (tx, rx) = std::sync::mpsc::channel();
            let label = format!("{operation}, {stream}");
            std::thread::spawn(move || {
                let mut summary = String::new();
                for line in std::io::BufRead::split(std::io::BufReader::new(&mut pipe), b'\n') {
                    match line {
                        Ok(line) => {
                            let line = decode_output(&line, utf8);
                            log(&format!("{label}: {}", line.trim_end()));
                            // Conserva la salida estructurada y deja el resto en el archivo.
                            if summary.len() < 1024 * 1024 {
                                summary.push_str(line.trim_end());
                                summary.push('\n');
                            }
                        }
                        Err(e) => { log(&format!("{label}: {e}")); break; }
                    }
                }
                let _ = tx.send(summary);
            });
            rx
        }
        let utf8 = program == "powershell.exe";
        let stdout = drain(child.stdout.take().unwrap(), operation, "salida", utf8);
        let stderr = drain(child.stderr.take().unwrap(), operation, "errores", utf8);
        let status = loop {
            match child.try_wait() {
                Ok(Some(status)) => break status,
                Ok(None) if Instant::now() < deadline => std::thread::sleep(Duration::from_millis(100)),
                result => {
                    let stopped = child.kill();
                    log(&format!("{operation}: espera {result:?}, terminar {program}: {stopped:?}"));
                    let stop_deadline = Instant::now() + Duration::from_secs(2);
                    loop {
                        match child.try_wait() {
                            Ok(None) if Instant::now() < stop_deadline => std::thread::sleep(Duration::from_millis(50)),
                            exit => { log(&format!("{operation}: estado final de {program}: {exit:?}")); break; }
                        }
                    }
                    return Err(match result {
                        Err(e) => format!("Error al esperar a {program}: {e}"),
                        _ => format!("{program} superó el límite de {} segundos. Windows puede seguir procesando la operación.", timeout.as_secs()),
                    });
                }
            }
        };
        log(&format!("{operation}: código de salida {status}"));
        let read = |r: std::sync::mpsc::Receiver<String>| r.recv_timeout(deadline.saturating_duration_since(Instant::now()))
            .map_err(|_| format!("{program} terminó, pero Windows no cerró su canal de salida a tiempo."));
        let out = read(stdout)?;
        let err = read(stderr)?;
        if status.success() { return Ok(out.trim().to_string()); }
        let message = err.lines().rev().find(|l| !l.trim().is_empty())
            .or_else(|| out.lines().rev().find(|l| !l.trim().is_empty()))
            .unwrap_or("Windows no devolvió un mensaje.");
        Err(format!("{program} ({}): {}", status.code().unwrap_or(-1), message.trim().chars().take(320).collect::<String>()))
    }

    fn ps_for(operation: &str, timeout: Duration, script: &str) -> Result<String, String> {
        let script = format!("[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false); \
            $ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; \
            try {{ {script} }} catch {{ [Console]::Error.WriteLine($_.Exception.Message); exit 1 }}");
        command("powershell.exe", &["-NoProfile", "-NonInteractive", "-Command", &script], operation, timeout)
    }

    fn ps(operation: &str, script: &str) -> Result<String, String> {
        ps_for(operation, Duration::from_secs(60), script)
    }

    fn ps_path(path: &Path) -> String { path.to_string_lossy().replace('\'', "''") }

    const ADMIN: &str = r#"
        $principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
        if (!$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
            throw 'Abre Instalar Quantum como administrador y acepta el permiso de Windows.'
        }
    "#;
    const BITLOCKER: &str = r#"
        function Read-Protection {
            try {
                $volume = Get-CimInstance -Namespace 'root/CIMV2/Security/MicrosoftVolumeEncryption' -ClassName Win32_EncryptableVolume -Filter "DriveLetter = 'C:'"
            } catch [Microsoft.Management.Infrastructure.CimException] {
                if ($_.Exception.NativeErrorCode -in @('InvalidNamespace', 'InvalidClass')) { return $null }
                throw
            }
            if ($null -ne $volume) {
                $state = Invoke-CimMethod -InputObject $volume -MethodName GetProtectionStatus
                if ($state.ReturnValue -ne 0 -or $state.ProtectionStatus -notin @(0, 1)) {
                    throw ('Windows no pudo confirmar el estado de BitLocker (código {0}).' -f $state.ReturnValue)
                }
                return $state.ProtectionStatus
            }
            return 0
        }
    "#;
    pub fn pc_info() -> Result<PcInfo, String> {
        let mut ft = 0i32;
        if unsafe { windows_sys::Win32::System::SystemInformation::GetFirmwareType(&mut ft as *mut i32 as _) } == 0 {
            return Err(format!("Windows no pudo indicar el modo de arranque: {}", std::io::Error::last_os_error()));
        }
        let raw = ps("Revisar tu PC", &format!(r#"{ADMIN}
            {BITLOCKER}
            if ($env:SystemDrive -ne 'C:') {{ throw 'Este instalador requiere que Windows esté en la unidad C:.' }}
            $c = Get-Partition -DriveLetter C
            $sb = $false
            if ({uefi}) {{
                try {{ $sb = Confirm-SecureBootUEFI }}
                catch {{ [Console]::Error.WriteLine("Secure Boot: $($_.Exception.Message)") }}
            }}
            $bl = Read-Protection
            $min = $null; $shrinkError = $null
            try {{ $min = (Get-PartitionSupportedSize -DriveLetter C).SizeMin }}
            catch {{ $shrinkError = $_.Exception.Message }}
            [pscustomobject]@{{
              sb = $sb; bl = $bl; sys = $c.DiskNumber; size = $c.Size; min = $min; shrinkError = $shrinkError
              free = (Get-Volume -DriveLetter C).SizeRemaining
              unalloc = (Get-Disk -Number $c.DiskNumber).LargestFreeExtent
              ram = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory
              disks = @(Get-Disk | Select-Object Number,FriendlyName,Size,SerialNumber,
                @{{n='Bus';e={{"$($_.BusType)"}}}},@{{n='Style';e={{"$($_.PartitionStyle)"}}}})
            }} | ConvertTo-Json -Depth 4 -Compress"#, uefi = if ft == 2 { "$true" } else { "$false" }))?;
        parse_pc_info(ft == 2, &raw)
    }

    /// Borra el pendrive y crea QUANTUMINST (FAT32, para arrancar) y QUANTUMDATA (exFAT, tus cosas).
    /// Devuelve las letras de las dos particiones.
    pub fn prepare_usb(d: &Disk, iso: &Path) -> Result<(String, Option<String>), String> {
        // seguro: solo discos USB que no tengan Windows
        let chk = ps("Identificar el pendrive", &format!("$d=Get-Disk -Number {}; \"$($d.BusType)|$($d.IsBoot)|$($d.IsSystem)|$($d.Size)|$($d.SerialNumber)\"", d.number))?;
        let p: Vec<&str> = chk.split('|').collect();
        if p.len() != 5 || p[0] != "USB" || p[1] == "True" || p[2] == "True" || p[3].parse::<u64>().ok() != Some(d.size)
            || (!d.serial.is_empty() && p[4].trim() != d.serial) {
            return Err("Por seguridad no toqué ese disco: no parece ser el pendrive elegido".into());
        }
        let letters = ps("Comprobar el origen del instalador", &format!(
            r#"
                $disk = Get-Disk -Number {}
                if ($disk.PartitionStyle -ne 'RAW') {{
                    @(Get-Partition -DiskNumber $disk.Number | Where-Object {{ $_.DriveLetter -match '^[A-Z]$' }} |
                        ForEach-Object {{ [string]$_.DriveLetter }}) -join ','
                }}
            "#, d.number
        ))?;
        let exe = std::env::current_exe().map_err(|e| e.to_string())?;
        if [iso, exe.as_path()].into_iter().any(|path| {
            use std::path::{Component, Prefix};
            let drive = match path.components().next() {
                Some(Component::Prefix(prefix)) => match prefix.kind() {
                    Prefix::Disk(letter) | Prefix::VerbatimDisk(letter) => Some(letter),
                    _ => None,
                },
                _ => None,
            };
            drive.is_some_and(|drive| letters.bytes().any(|b| b.eq_ignore_ascii_case(&drive)))
        }) {
            return Err("El instalador o el ISO está en el pendrive elegido. Muévelo a otro disco antes de preparar el pendrive.".into());
        }
        let boot = 7_500u64; // MB
        let data = d.size / 1_000_000 > boot + 1_200;
        // diskpart maneja mejor los pendrives que los comandos de PowerShell
        let mut dp = format!("select disk {}\nclean\nconvert gpt\ncreate partition primary size={boot}\nformat fs=fat32 quick label=QUANTUMINST\nassign\n", d.number);
        if data { dp += "create partition primary\nformat fs=exfat quick label=QUANTUMDATA\nassign\n"; }
        let f = std::env::temp_dir().join(format!("quantum-diskpart-{}.txt", std::process::id()));
        std::fs::write(&f, dp).map_err(|e| e.to_string())?;
        let result = command("diskpart.exe", &["/s", &f.to_string_lossy()], "Preparar el pendrive", Duration::from_secs(300));
        let _ = std::fs::remove_file(&f);
        result?;
        let r = ps("Verificar las unidades del pendrive", &format!(r#"
            $v = Get-Partition -DiskNumber {} | Where-Object {{ $_.DriveLetter -match '^[A-Z]$' }} | Get-Volume
            $a = ($v | Where-Object {{ $_.FileSystemLabel -eq 'QUANTUMINST' -and $_.FileSystem -eq 'FAT32' }}).DriveLetter
            $b = ($v | Where-Object {{ $_.FileSystemLabel -eq 'QUANTUMDATA' -and $_.FileSystem -eq 'exFAT' }}).DriveLetter
            "$a|$b""#, d.number))?;
        let (a, b) = r.split_once('|').ok_or("Windows no confirmó los volúmenes del pendrive.")?;
        let a = drive_root(a)?;
        let b = if data { Some(drive_root(b)?) } else { None };
        Ok((a, b))
    }

    pub fn mount_iso(iso: &Path) -> Result<(PathBuf, bool), String> {
        let r = ps("Montar el ISO", &format!(r#"
            $image = Get-DiskImage -ImagePath '{0}'
            $mounted = !$image.Attached
            if ($mounted) {{ $image = Mount-DiskImage -ImagePath '{0}' -PassThru }}
            $letter = ($image | Get-Volume).DriveLetter
            "$letter|$([int]$mounted)"
        "#, ps_path(iso)))?;
        let (letter, mounted) = r.split_once('|').ok_or("Windows no indicó la unidad del ISO.")?;
        Ok((PathBuf::from(drive_root(letter)?), mounted == "1"))
    }

    pub fn unmount_iso(iso: &Path) -> Result<(), String> {
        ps("Desmontar el ISO", &format!("Dismount-DiskImage -ImagePath '{}' | Out-Null", ps_path(iso))).map(|_| ())
    }

    /// Llave propia de este PC para el arranque seguro (se crea en Windows y Quantum la usa después).
    pub fn machine_key(dir: &Path, computer: &str) -> Result<Vec<u8>, String> {
        let pfx = dir.join("MOK.pfx"); let cer = dir.join("MOK.cer");
        ps("Crear la llave del equipo", &format!(r#"
            $c = New-SelfSignedCertificate -Subject 'CN=Quantum Linux - {computer}, O=Quantum Linux' -Type CodeSigningCert `
                 -KeyAlgorithm RSA -KeyLength 2048 -KeyExportPolicy Exportable -HashAlgorithm SHA256 `
                 -CertStoreLocation Cert:\CurrentUser\My -NotAfter (Get-Date).AddYears(20)
            $pw = ConvertTo-SecureString -String 'quantum' -Force -AsPlainText
            Export-PfxCertificate -Cert $c -FilePath '{pfx}' -Password $pw | Out-Null
            Export-Certificate -Cert $c -FilePath '{cer}' -Type CERT | Out-Null
            Remove-Item "Cert:\CurrentUser\My\$($c.Thumbprint)""#, pfx = pfx.display(), cer = cer.display()))?;
        std::fs::read(&cer).map_err(|e| e.to_string())
    }

    /// Hace que Windows deje achicar más el disco: apaga la hibernación (su archivo no se puede
    /// mover) y junta el espacio libre al principio del disco (desfragmentar «consolidando»).
    pub fn make_room() -> Result<(), String> {
        command("powercfg.exe", &["/h", "off"], "Apagar la hibernación", Duration::from_secs(30))?;
        command("defrag.exe", &["C:", "/X", "/U"], "Consolidar el espacio libre de C:", Duration::from_secs(900)).map(|_| ())
            .map_err(|e| format!("La hibernación ya se apagó. {e}"))
    }

    // Devuelve si la protección estaba activa y la pausó este instalador.
    pub fn suspend_bitlocker() -> Result<bool, String> {
        let raw = ps("Comprobar y pausar BitLocker", &format!(r#"{BITLOCKER}
            $state = Read-Protection
            if ($null -eq $state) {{
                if (Get-Command Get-BitLockerVolume -ErrorAction SilentlyContinue) {{
                    $state = [int](Get-BitLockerVolume -MountPoint C:).ProtectionStatus
                }} else {{
                    throw 'Windows no pudo comprobar BitLocker. Revisa el cifrado de la unidad C: antes de continuar.'
                }}
            }}
            if ($state -eq 0) {{ '0' }}
            elseif ($state -eq 1) {{
                if (Get-Command Suspend-BitLocker -ErrorAction SilentlyContinue) {{
                    Suspend-BitLocker -MountPoint C: -RebootCount 3 | Out-Null
                    $after = [int](Get-BitLockerVolume -MountPoint C:).ProtectionStatus
                }} else {{
                    $volume = Get-CimInstance -Namespace 'root/CIMV2/Security/MicrosoftVolumeEncryption' -ClassName Win32_EncryptableVolume -Filter "DriveLetter = 'C:'"
                    $result = Invoke-CimMethod -InputObject $volume -MethodName DisableKeyProtectors -Arguments @{{ DisableCount = [uint32]3 }}
                    if ($result.ReturnValue -ne 0) {{ throw ('Windows no pudo pausar BitLocker (código {{0}}).' -f $result.ReturnValue) }}
                    $after = Read-Protection
                }}
                if ($after -ne 0) {{ throw 'Windows no confirmó la pausa de BitLocker.' }}
                '1'
            }} else {{ throw 'Windows no pudo comprobar si BitLocker está activo.' }}
        "#))?;
        match raw.as_str() { "0" => Ok(false), "1" => Ok(true), _ => Err("Windows no confirmó el estado de BitLocker.".into()) }
    }

    /// Reduce C: en su posición actual. Una partición de recuperación posterior no se mueve.
    pub fn shrink_c(bytes: u64, keep: u64) -> Result<(), String> {
        let bytes = partition_bytes(bytes);
        ps_for("Achicar C:", Duration::from_secs(300), &format!(r#"
            $p = Get-Partition -DriveLetter C
            $d = Get-Disk -Number $p.DiskNumber
            $v = Get-Volume -DriveLetter C
            if ($d.PartitionStyle -ne 'GPT') {{ throw 'C: está en un disco MBR. Deja el particionado para el instalador de Quantum.' }}
            if ($v.FileSystem -ne 'NTFS') {{ throw 'Windows solo puede achicar la unidad C: de este instalador si usa NTFS.' }}
            $limit = Get-PartitionSupportedSize -DriveLetter C
            if (!$limit.SizeMin) {{ throw 'Windows no informó el tamaño mínimo de C:.' }}
            $max = $p.Size - $limit.SizeMin
            if ($max -lt {bytes}) {{
                throw ('Windows solo puede achicar C: {{0}} GB. El archivo de paginación, la hibernación o los puntos de restauración pueden limitar el espacio.' -f [math]::Round($max / 1000000000, 1))
            }}
            if ($v.SizeRemaining -lt ({bytes} + {keep})) {{ throw 'Ya no queda suficiente espacio libre en C: para hacer el cambio y conservar espacio para Windows.' }}
            $target = [uint64]($p.Size - {bytes})
            [Console]::Error.WriteLine("Disco $($p.DiskNumber), partición $($p.PartitionNumber), C: $($p.Size) -> $target bytes")
            Resize-Partition -DriveLetter C -Size $target -Confirm:$false
            if ((Get-Partition -DriveLetter C).Size -gt $target) {{ throw 'Windows no confirmó la reducción de C:.' }}
        "#)).map(|_| ())
    }

    fn privilege() {
        // SeSystemEnvironmentPrivilege: necesario para escribir variables del firmware
        use windows_sys::Win32::Foundation::*;
        use windows_sys::Win32::Security::*;
        use windows_sys::Win32::System::Threading::*;
        unsafe {
            let mut tok: HANDLE = std::ptr::null_mut();
            if OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &mut tok) == 0 { return; }
            let name: Vec<u16> = "SeSystemEnvironmentPrivilege\0".encode_utf16().collect();
            let mut tp: TOKEN_PRIVILEGES = std::mem::zeroed();
            tp.PrivilegeCount = 1;
            if LookupPrivilegeValueW(std::ptr::null(), name.as_ptr(), &mut tp.Privileges[0].Luid) != 0 {
                tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED;
                AdjustTokenPrivileges(tok, 0, &tp, 0, std::ptr::null_mut(), std::ptr::null_mut());
            }
            CloseHandle(tok);
        }
    }

    fn w(s: &str) -> Vec<u16> { s.encode_utf16().chain(Some(0)).collect() }

    pub fn set_var(name: &str, guid: &str, data: &[u8], attrs: u32) -> Result<(), String> {
        privilege();
        use windows_sys::Win32::System::WindowsProgramming::SetFirmwareEnvironmentVariableExW;
        let ok = unsafe { SetFirmwareEnvironmentVariableExW(w(name).as_ptr(), w(guid).as_ptr(), data.as_ptr() as _, data.len() as u32, attrs) };
        if ok == 0 { Err(format!("No pude escribir {name} en el firmware ({})", std::io::Error::last_os_error())) } else { Ok(()) }
    }

    pub fn get_var(name: &str, guid: &str) -> Option<Vec<u8>> {
        privilege();
        use windows_sys::Win32::System::WindowsProgramming::GetFirmwareEnvironmentVariableExW;
        let mut buf = vec![0u8; 32768]; let mut attrs = 0u32;
        let n = unsafe { GetFirmwareEnvironmentVariableExW(w(name).as_ptr(), w(guid).as_ptr(), buf.as_mut_ptr() as _, buf.len() as u32, &mut attrs) };
        (n > 0).then(|| { buf.truncate(n as usize); buf })
    }

    /// Partición QUANTUMINST: (número, inicio en sectores, tamaño en sectores, GUID de la partición)
    pub fn usb_partition(letter: &str) -> Result<(u32, u64, u64, String), String> {
        let root = drive_root(letter.trim_end_matches(['\\', ':']))?;
        let l = &root[..1];
        let r = ps("Leer la partición de arranque", &format!(r#"
            $p = Get-Partition -DriveLetter {l}
            $d = Get-Disk -Number $p.DiskNumber
            if ($d.PartitionStyle -ne 'GPT' -or ($p | Get-Volume).FileSystemLabel -ne 'QUANTUMINST') {{
                throw 'La unidad ya no corresponde a la partición GPT QUANTUMINST.'
            }}
            $s = $d.LogicalSectorSize
            [pscustomobject]@{{ number = $p.PartitionNumber; start = [uint64]($p.Offset/$s);
                size = [uint64]($p.Size/$s); guid = $p.Guid }} | ConvertTo-Json -Compress
        "#))?;
        parse_boot_partition(&r)
    }

    pub fn reboot() -> Result<(), String> {
        command("shutdown.exe", &["/r", "/t", "3"], "Reiniciar Windows", Duration::from_secs(20)).map(|_| ())
    }

    /// Crea el medio temporal en un hueco existente o inmediatamente después de C:.
    pub fn make_temp_partition(bytes: u64, use_unallocated: bool, step: &dyn Fn(TempStep) -> Result<(), String>) -> Result<String, String> {
        let bytes = partition_bytes(bytes);
        step(TempStep::Check)?;
        ps("Comprobar el espacio temporal", r#"
            $c = Get-Partition -DriveLetter C
            $disk = Get-Disk -Number $c.DiskNumber
            if ($disk.PartitionStyle -ne 'GPT') { throw 'La instalación sin pendrive requiere que C: esté en un disco GPT.' }
            if (@(Get-Volume -FileSystemLabel QUANTUMINST -ErrorAction SilentlyContinue |
                Get-Partition | Where-Object DiskNumber -eq $c.DiskNumber).Count -gt 0) {
                throw 'Ya existe una partición QUANTUMINST en el disco de Windows. Revisa el intento anterior en Administración de discos.'
            }
            $used = [IO.DriveInfo]::GetDrives() | ForEach-Object { $_.Name.Substring(0, 1) }
            if (!(68..90 | Where-Object { [string][char]$_ -notin $used })) {
                throw 'Todas las letras de unidad están ocupadas. Libera una letra entre D: y Z:.'
            }
        "#)?;
        if !use_unallocated {
            step(TempStep::Shrink)?;
            shrink_c(bytes + PARTITION_MARGIN, 5 * GB)?;
        }
        step(TempStep::Create)?;
        let placement = if use_unallocated {
            format!("if ((Get-Disk -Number $c.DiskNumber).LargestFreeExtent -lt ({bytes} + {ALIGN})) {{ throw 'El espacio sin asignar ya no alcanza para la partición temporal.' }}")
        } else {
            format!(r#"$off = [uint64]([math]::Ceiling(($c.Offset + $c.Size) / {ALIGN}) * {ALIGN})
                $next = Get-Partition -DiskNumber $c.DiskNumber | Where-Object Offset -gt $c.Offset | Sort-Object Offset | Select-Object -First 1
                if ($next -and ($off + {bytes}) -gt $next.Offset) {{ throw 'El espacio entre C: y la siguiente partición no alcanza.' }}
                $params.Offset = $off"#)
        };
        let letter = ps_for("Crear y formatear QUANTUMINST", Duration::from_secs(180), &format!(r#"
            $c = Get-Partition -DriveLetter C
            if ((Get-Disk -Number $c.DiskNumber).PartitionStyle -ne 'GPT') {{ throw 'La instalación sin pendrive requiere GPT.' }}
            $params = @{{ DiskNumber = $c.DiskNumber; Size = [uint64]{bytes}; AssignDriveLetter = $true }}
            {placement}
            $p = New-Partition @params
            [Console]::Error.WriteLine("QUANTUMINST: disco $($p.DiskNumber), partición $($p.PartitionNumber), GUID $($p.Guid), inicio $($p.Offset), tamaño $($p.Size) bytes")
            $letter = (Get-Partition -DiskNumber $p.DiskNumber -PartitionNumber $p.PartitionNumber).DriveLetter
            if ($letter -notmatch '^[D-Z]$') {{ throw 'Windows no asignó una letra libre a la partición temporal.' }}
            $p | Format-Volume -FileSystem FAT32 -NewFileSystemLabel QUANTUMINST -Force -Confirm:$false | Out-Null
            $letter
        "#))?;
        drive_root(&letter)
    }

    /// Quita la letra de la partición temporal para que no aparezca en el Explorador.
    pub fn hide_partition(letter: &str) -> Result<(), String> {
        let l = letter.trim_end_matches(['\\', ':']);
        ps("Ocultar la letra de QUANTUMINST", &format!("$p=Get-Partition -DriveLetter {l}; if (($p | Get-Volume).FileSystemLabel -ne 'QUANTUMINST') {{ throw 'La letra ya no corresponde a QUANTUMINST.' }}; Remove-PartitionAccessPath -DiskNumber $p.DiskNumber -PartitionNumber $p.PartitionNumber -AccessPath '{l}:\\'")).map(|_| ())
    }

    pub fn disable_fast_startup() -> Result<(), String> {
        ps("Desactivar el inicio rápido", r"Set-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power' -Name HiberbootEnabled -Value 0 -Type DWord").map(|_| ())
    }

}

// ======================================================= Linux (para desarrollar)
#[cfg(not(windows))]
mod imp {
    use super::*;
    pub fn pc_info() -> Result<PcInfo, String> {
        std::thread::sleep(std::time::Duration::from_millis(600));
        Ok(PcInfo { shrink_error: None, uefi: true, secureboot: true, bitlocker: false, c_free: 180 * GB, c_shrinkable: std::env::var("PAQ_SHRINK_GB").ok().and_then(|v| v.parse().ok()).unwrap_or(200) * GB, ram: 16 * GB, unallocated: 0,
            disks: vec![
                Disk { number: 0, name: "Samsung SSD 970 EVO".into(), size: 512 * GB, serial: "S4EVNX0N".into(), system: true, usb: false, gpt: true },
                Disk { number: 1, name: "Kingston DataTraveler".into(), size: 32 * GB, serial: "".into(), system: false, usb: true, gpt: false },
            ] })
    }
    fn fake() -> PathBuf { PathBuf::from(std::env::var("PAQ_FAKE_USB").unwrap_or("/tmp/paq-usb".into())) }
    pub fn prepare_usb(_d: &Disk, _iso: &Path) -> Result<(String, Option<String>), String> {
        std::thread::sleep(std::time::Duration::from_secs(2));
        let a = fake().join("QUANTUMINST"); let b = fake().join("QUANTUMDATA");
        let _ = std::fs::create_dir_all(&a); let _ = std::fs::create_dir_all(&b);
        Ok((a.to_string_lossy().to_string(), Some(b.to_string_lossy().to_string())))
    }
    pub fn mount_iso(_iso: &Path) -> Result<(PathBuf, bool), String> {
        Ok((PathBuf::from(std::env::var("PAQ_FAKE_ISO_DIR").unwrap_or("/tmp/paq-iso".into())), true))
    }
    pub fn unmount_iso(_iso: &Path) -> Result<(), String> { Ok(()) }
    pub fn machine_key(dir: &Path, _c: &str) -> Result<Vec<u8>, String> { let _ = std::fs::write(dir.join("MOK.cer"), b"x"); Ok(b"x".to_vec()) }
    pub fn suspend_bitlocker() -> Result<bool, String> { Ok(false) }
    pub fn make_room() -> Result<(), String> { std::thread::sleep(std::time::Duration::from_secs(4)); Ok(()) }
    pub fn shrink_c(_b: u64, _keep: u64) -> Result<(), String> { std::thread::sleep(std::time::Duration::from_secs(3)); Ok(()) }
    // variables del firmware simuladas (en memoria) para probar el flujo completo
    static VARS: std::sync::Mutex<Vec<(String, Vec<u8>)>> = std::sync::Mutex::new(Vec::new());
    pub fn set_var(n: &str, g: &str, d: &[u8], _a: u32) -> Result<(), String> {
        let k = format!("{n}{g}"); let mut v = VARS.lock().unwrap(); v.retain(|(x, _)| *x != k); v.push((k, d.to_vec())); Ok(())
    }
    pub fn get_var(n: &str, g: &str) -> Option<Vec<u8>> { let k = format!("{n}{g}"); VARS.lock().unwrap().iter().find(|(x, _)| *x == k).map(|(_, d)| d.clone()) }
    pub fn usb_partition(_l: &str) -> Result<(u32, u64, u64, String), String> { Ok((1, 2048, 15_000_000, "8f9a6a3e-0000-4000-8000-000000000001".into())) }
    pub fn reboot() -> Result<(), String> { Ok(()) }
    pub fn make_temp_partition(_b: u64, use_unallocated: bool, step: &dyn Fn(TempStep) -> Result<(), String>) -> Result<String, String> {
        step(TempStep::Check)?;
        if !use_unallocated { step(TempStep::Shrink)?; }
        step(TempStep::Create)?;
        std::thread::sleep(std::time::Duration::from_secs(2));
        let a = fake().join("QUANTUMINST"); let _ = std::fs::create_dir_all(&a);
        Ok(a.to_string_lossy().to_string())
    }
    pub fn hide_partition(_l: &str) -> Result<(), String> { Ok(()) }
    pub fn disable_fast_startup() -> Result<(), String> { Ok(()) }
}

pub use imp::*;

// ============================================================ común

#[cfg(any(windows, test))]
#[derive(serde::Deserialize)]
struct WindowsDisk {
    #[serde(rename = "Number")]
    number: u32,
    #[serde(rename = "FriendlyName")]
    name: Option<String>,
    #[serde(rename = "Size")]
    size: u64,
    #[serde(rename = "SerialNumber")]
    serial: Option<String>,
    #[serde(rename = "Bus")]
    bus: String,
    #[serde(rename = "Style")]
    style: String,
}

#[cfg(any(windows, test))]
#[derive(serde::Deserialize)]
struct WindowsPc {
    sb: bool,
    bl: Option<u8>,
    sys: u32,
    size: u64,
    min: Option<u64>,
    #[serde(rename = "shrinkError")]
    shrink_error: Option<String>,
    free: u64,
    unalloc: u64,
    ram: u64,
    disks: Vec<WindowsDisk>,
}

#[cfg(any(windows, test))]
fn parse_pc_info(uefi: bool, raw: &str) -> Result<PcInfo, String> {
    let p: WindowsPc = serde_json::from_str(raw).map_err(|e| format!("Windows devolvió datos de disco incompletos o inválidos: {e}"))?;
    if !p.disks.iter().any(|d| d.number == p.sys) || p.size == 0 {
        return Err("Windows no identificó el disco de la unidad C:.".into());
    }
    if p.min.is_some_and(|min| min == 0 || min > p.size) {
        return Err("Windows informó un límite inválido para achicar C:.".into());
    }
    let disks = p.disks.into_iter().map(|d| Disk {
        number: d.number, name: d.name.unwrap_or_default().trim().to_string(), size: d.size,
        serial: d.serial.unwrap_or_default().trim().to_string(), system: p.sys == d.number,
        usb: d.bus == "USB", gpt: d.style == "GPT",
    }).collect();
    Ok(PcInfo {
        uefi, secureboot: p.sb, bitlocker: p.bl == Some(1), disks, c_free: p.free,
        c_shrinkable: p.min.map_or(0, |min| p.size - min),
        shrink_error: p.shrink_error.or_else(|| p.min.is_none().then(|| "Windows no informó el límite para achicar C:.".into())),
        unallocated: p.unalloc, ram: p.ram,
    })
}

#[cfg(any(windows, test))]
fn parse_boot_partition(raw: &str) -> Result<(u32, u64, u64, String), String> {
    #[derive(serde::Deserialize)]
    struct Partition { number: u32, start: u64, size: u64, guid: String }
    let p: Partition = serde_json::from_str(raw).map_err(|e| format!("Windows devolvió datos de arranque inválidos: {e}"))?;
    let guid = p.guid.trim_matches(['{', '}']);
    let shape = guid.split('-').map(str::len).eq([8, 4, 4, 4, 12]);
    if p.number == 0 || p.start == 0 || p.size == 0 || !shape || !guid.bytes().all(|b| b == b'-' || b.is_ascii_hexdigit()) {
        return Err("Windows no confirmó los datos de la partición de arranque.".into());
    }
    Ok((p.number, p.start, p.size, guid.into()))
}

/// Registro para diagnosticar fallos: %TEMP%\instalar-quantum.log
pub fn log_path() -> PathBuf { std::env::temp_dir().join("instalar-quantum.log") }

pub fn log(msg: &str) {
    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(log_path()) {
        let t = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
        let _ = writeln!(f, "[{t}] {msg}");
    }
}

/// Lee latest.json (versión, enlace, SHA256 y tamaño del ISO más nuevo).
pub fn latest() -> Result<Latest, String> {
    let url = std::env::var("QUANTUM_LATEST").unwrap_or(LATEST.into());
    let v: Value = ureq::get(&url).timeout(std::time::Duration::from_secs(20)).call().map_err(|e| e.to_string())?
        .into_json().map_err(|e| e.to_string())?;
    let version = v["version"].as_str().filter(|s| !s.is_empty() && s.bytes().all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'-' | b'_')))
        .ok_or("La página de Quantum no devolvió un nombre de versión válido.")?;
    Ok(Latest { version: version.into(), url: v["url"].as_str().unwrap_or("").into(),
                sha256: v["sha256"].as_str().unwrap_or("").to_lowercase(), size: v["size"].as_u64().unwrap_or(0) })
}

/// Descarga el ISO (sigue si quedó a medias) verificando el SHA256. `prog(hecho, total)`.
pub fn download(l: &Latest, dst: &Path, check: &dyn Fn() -> Result<(), String>, prog: &dyn Fn(u64, u64), status: &dyn Fn(&str)) -> Result<(), String> {
    use sha2::{Digest, Sha256};
    if let Some(p) = dst.parent() { let _ = std::fs::create_dir_all(p); }
    let mut have = std::fs::metadata(dst).map(|m| m.len()).unwrap_or(0);
    let resumed = have > 0;
    let mut hasher = Sha256::new();
    if have > 0 {
        // lo ya descargado entra al cálculo del SHA256
        let mut f = std::fs::File::open(dst).map_err(|e| e.to_string())?;
        let mut buf = vec![0u8; 1 << 20];
        let mut done = 0u64;
        loop {
            check()?;
            let n = f.read(&mut buf).map_err(|e| e.to_string())?; if n == 0 { break; }
            hasher.update(&buf[..n]); done += n as u64;
            if done % (64 << 20) < n as u64 { status(&format!("Revisando lo que ya se descargó… {} %", (done * 100 / have.max(1)))); }
        }
    }
    if l.size == 0 || have < l.size {
        let agent = ureq::AgentBuilder::new().timeout_connect(Duration::from_secs(30)).timeout_read(Duration::from_secs(45)).timeout_write(Duration::from_secs(45)).build();
        let mut req = agent.get(&l.url);
        if have > 0 { req = req.set("Range", &format!("bytes={have}-")); }
        let resp = req.call().map_err(|e| format!("No se pudo descargar: {e}"))?;
        if have > 0 && resp.status() != 206 { have = 0; hasher = Sha256::new(); }
        let total = if l.size > 0 { l.size } else { have + resp.header("Content-Length").and_then(|s| s.parse().ok()).unwrap_or(0) };
        let mut out = std::fs::OpenOptions::new().create(true).write(true).append(have > 0).truncate(have == 0).open(dst).map_err(|e| e.to_string())?;
        let mut r = resp.into_reader();
        let mut buf = vec![0u8; 1 << 20];
        loop {
            check()?;
            let n = r.read(&mut buf).map_err(|e| format!("Se cortó la descarga: {e}"))?;
            if n == 0 { break; }
            check()?;
            out.write_all(&buf[..n]).map_err(|e| e.to_string())?;
            hasher.update(&buf[..n]);
            have += n as u64;
            prog(have, total);
        }
    }
    let got: String = hasher.finalize().iter().map(|b| format!("{b:02x}")).collect();
    if !l.sha256.is_empty() && got != l.sha256 {
        let _ = std::fs::remove_file(dst);
        // lo que había de antes era de otra versión: se descarga de cero una vez
        if resumed { return download(l, dst, check, prog, status); }
        return Err("El archivo descargado está dañado (el SHA256 no coincide). Vuelve a intentarlo.".into());
    }
    Ok(())
}

/// Copia una carpeta completa con avance.
pub fn copy_tree(src: &Path, dst: &Path, check: &dyn Fn() -> Result<(), String>, prog: &dyn Fn(u64, u64)) -> Result<(), String> {
    let mut files = Vec::new();
    let mut total = 0u64;
    for entry in walkdir::WalkDir::new(src) {
        check()?;
        let entry = entry.map_err(|e| e.to_string())?;
        if entry.file_type().is_file() {
            let size = entry.metadata().map_err(|e| e.to_string())?.len();
            if size >= 1 << 32 {
                return Err(format!("{} supera el límite de 4 GB por archivo de FAT32.", entry.path().display()));
            }
            total += size;
            files.push(entry);
        }
    }
    if !src.join("EFI").join("BOOT").join("BOOTX64.EFI").is_file() || total == 0 {
        return Err("El ISO no contiene un instalador de arranque UEFI válido.".into());
    }
    let mut done = 0u64;
    let mut buf = vec![0u8; 4 << 20];
    for e in files {
        check()?;
        let rel = e.path().strip_prefix(src).map_err(|e| e.to_string())?;
        let to = dst.join(rel);
        if let Some(p) = to.parent() { std::fs::create_dir_all(p).map_err(|e| e.to_string())?; }
        let mut i = std::fs::File::open(e.path()).map_err(|e| e.to_string())?;
        check()?;
        let mut o = std::fs::File::create(&to).map_err(|e| format!("{}: {e}", to.display()))?;
        loop {
            check()?;
            let n = i.read(&mut buf).map_err(|e| e.to_string())?;
            if n == 0 { break; }
            check()?;
            o.write_all(&buf[..n]).map_err(|e| e.to_string())?;
            done += n as u64;
            prog(done, total);
        }
        check()?;
        o.sync_all().map_err(|e| format!("{}: {e}", to.display()))?;
    }
    log(&format!("ISO copiado: {done} bytes en {}", dst.display()));
    Ok(())
}

/// Pide registrar las llaves en el próximo arranque (como `mokutil --import`): MokNew + MokAuth.
pub fn request_mok(certs: &[Vec<u8>], password: &str) -> Result<(), String> {
    use sha2::{Digest, Sha256};
    let x509 = guid_bytes("a5c059a1-94e4-4aa7-87b5-ab155c2bf072");
    let owner = guid_bytes("605dab50-e046-4300-abb6-3dd810dd8b23");
    let mut new = vec![];
    for c in certs {
        let size = (16 + c.len()) as u32;
        new.extend_from_slice(&x509);
        new.extend_from_slice(&(28 + size).to_le_bytes());
        new.extend_from_slice(&0u32.to_le_bytes());
        new.extend_from_slice(&size.to_le_bytes());
        new.extend_from_slice(&owner);
        new.extend_from_slice(c);
    }
    let mut h = Sha256::new();
    h.update(&new);
    h.update(password.encode_utf16().flat_map(|u| u.to_le_bytes()).collect::<Vec<u8>>());
    let auth = h.finalize().to_vec();
    log(&format!("MokNew: {} llaves, {} bytes", certs.len(), new.len()));
    set_var("MokNew", SHIM_GUID, &new, 7)?;
    set_var("MokAuth", SHIM_GUID, &auth, 7)?;
    // se comprueba leyendo de vuelta: si el firmware no la guardó, mejor saberlo aquí
    let back = get_var("MokNew", SHIM_GUID).map(|v| v.len()).unwrap_or(0);
    log(&format!("MokNew leída de vuelta: {back} bytes"));
    if back != new.len() { return Err("El firmware no guardó la solicitud de la llave".into()); }
    Ok(())
}

/// Crea una entrada de arranque para el pendrive y la deja como «el próximo arranque» (BootNext).
pub fn boot_next_usb(letter: &str) -> Result<(), String> {
    let (num, start, size, guid) = usb_partition(letter)?;
    let mut hd = vec![4u8, 1, 42, 0];
    hd.extend_from_slice(&num.to_le_bytes());
    hd.extend_from_slice(&start.to_le_bytes());
    hd.extend_from_slice(&size.to_le_bytes());
    hd.extend_from_slice(&guid_bytes(&guid));
    hd.extend_from_slice(&[2, 2]); // GPT, firma = GUID
    let path: Vec<u8> = "\\EFI\\BOOT\\BOOTX64.EFI".encode_utf16().chain(Some(0)).flat_map(|u| u.to_le_bytes()).collect();
    let mut file = vec![4u8, 4];
    file.extend_from_slice(&((4 + path.len()) as u16).to_le_bytes());
    file.extend_from_slice(&path);
    let dp: Vec<u8> = [hd, file, vec![0x7f, 0xff, 4, 0]].concat();
    let desc: Vec<u8> = "Quantum Linux (instalación)".encode_utf16().chain(Some(0)).flat_map(|u| u.to_le_bytes()).collect();
    let mut opt = 1u32.to_le_bytes().to_vec();
    opt.extend_from_slice(&(dp.len() as u16).to_le_bytes());
    opt.extend_from_slice(&desc);
    opt.extend_from_slice(&dp);
    // se reutiliza la entrada de una instalación anterior; si no hay, el primer número libre desde 0x0F00
    let ours = |n: &u16| get_var(&format!("Boot{n:04X}"), EFI_GLOBAL).is_some_and(|v| v.len() > 6 && v[6..].starts_with(&desc[..desc.len() - 2]));
    let old = get_var("BootOrder", EFI_GLOBAL).unwrap_or_default();
    let n = old.chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).find(ours)
        .or_else(|| (0x0F00u16..0x0FFF).find(|n| get_var(&format!("Boot{n:04X}"), EFI_GLOBAL).is_none()))
        .ok_or("El firmware no tiene una entrada libre para el arranque de Quantum.")?;
    set_var(&format!("Boot{n:04X}"), EFI_GLOBAL, &opt, 7)?;
    set_var("BootNext", EFI_GLOBAL, &n.to_le_bytes(), 7)?;
    // también primera en el orden: tras registrar la llave, MokManager reinicia y BootNext ya se usó.
    // Quantum la borra al terminar de instalarse.
    let mut order: Vec<u8> = n.to_le_bytes().to_vec();
    for c in old.chunks_exact(2) { if u16::from_le_bytes([c[0], c[1]]) != n { order.extend_from_slice(c); } }
    log(&format!("BootOrder: Boot{n:04X} primero"));
    set_var("BootOrder", EFI_GLOBAL, &order, 7)
}

pub fn guid_bytes(g: &str) -> [u8; 16] {
    let h: String = g.chars().filter(|c| c.is_ascii_hexdigit()).collect();
    let b: Vec<u8> = (0..16).map(|i| u8::from_str_radix(h.get(i * 2..i * 2 + 2).unwrap_or("00"), 16).unwrap_or(0)).collect();
    // los tres primeros campos van en little endian
    [b[3], b[2], b[1], b[0], b[5], b[4], b[7], b[6], b[8], b[9], b[10], b[11], b[12], b[13], b[14], b[15]]
}

/// Contraseña cifrada como la guarda Linux (SHA-512 crypt).
pub fn hash_password(pw: &str) -> String {
    let params = sha_crypt::Sha512Params::new(5000).unwrap();
    sha_crypt::sha512_simple(pw, &params).unwrap_or_default()
}

/// Usuario de Linux a partir del nombre: «Juan Pérez» → «juan».
pub fn login_from(name: &str) -> String {
    let first = name.split_whitespace().next().unwrap_or("").to_lowercase();
    let map = |c: char| match c { 'á' | 'à' | 'ä' | 'â' => 'a', 'é' | 'è' | 'ë' | 'ê' => 'e', 'í' | 'ì' | 'ï' | 'î' => 'i',
                                  'ó' | 'ò' | 'ö' | 'ô' => 'o', 'ú' | 'ù' | 'ü' | 'û' => 'u', 'ñ' => 'n', c => c };
    let s: String = first.chars().map(map).filter(|c| c.is_ascii_alphanumeric() || *c == '_' || *c == '-').collect();
    let s = s.trim_start_matches(|c: char| c.is_ascii_digit() || c == '-').to_string();
    if s.is_empty() || s == "root" { "usuario".into() } else { s.chars().take(30).collect() }
}

/// Zona horaria de Windows → Linux (las más comunes; si no está, se deja la de Santiago).
pub fn tz_linux(win: &str) -> &'static str {
    match win {
        "Pacific SA Standard Time" => "America/Santiago", "Argentina Standard Time" => "America/Argentina/Buenos_Aires",
        "SA Pacific Standard Time" => "America/Bogota", "SA Western Standard Time" => "America/La_Paz",
        "Central Standard Time (Mexico)" => "America/Mexico_City", "Venezuela Standard Time" => "America/Caracas",
        "E. South America Standard Time" => "America/Sao_Paulo", "Central America Standard Time" => "America/Guatemala",
        "Romance Standard Time" => "Europe/Madrid", "Paraguay Standard Time" => "America/Asuncion",
        "Montevideo Standard Time" => "America/Montevideo", "Eastern Standard Time" => "America/New_York",
        "Pacific Standard Time" => "America/Los_Angeles", "UTC" => "UTC", _ => "America/Santiago",
    }
}

/// Teclado de Windows (KLID) → distribución de Linux.
pub fn kb_linux(klid: &str) -> &'static str {
    match klid.to_lowercase().as_str() {
        "0000080a" => "latam", "0000040a" | "00000c0a" => "es", "00000416" => "br", "00000809" => "gb", _ => "us",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pc_json() -> Value {
        serde_json::json!({
            "sb": true, "bl": 1, "sys": 2, "size": 100 * GB, "min": 60 * GB,
            "shrinkError": null, "free": 55 * GB, "unalloc": 6 * GB, "ram": 16 * GB,
            "disks": [{"Number": 2, "FriendlyName": "Disque système", "SerialNumber": null,
                       "Size": 128 * GB, "Bus": "NVMe", "Style": "GPT"}]
        })
    }

    #[test]
    fn parses_windows_bytes_without_localized_text() {
        let pc = parse_pc_info(true, &pc_json().to_string()).unwrap();
        assert!(pc.bitlocker);
        assert_eq!(pc.c_shrinkable, 40 * GB);
        assert_eq!(pc.unallocated, 6 * GB);
        assert!(pc.system_disk().unwrap().gpt);
    }

    #[test]
    fn preserves_failed_shrink_query_and_rejects_invalid_sizes() {
        let mut raw = pc_json();
        raw["min"] = Value::Null;
        raw["shrinkError"] = "Accès refusé".into();
        let pc = parse_pc_info(true, &raw.to_string()).unwrap();
        assert_eq!(pc.c_shrinkable, 0);
        assert_eq!(pc.shrink_error.as_deref(), Some("Accès refusé"));
        raw["min"] = (101 * GB).into();
        assert!(parse_pc_info(true, &raw.to_string()).is_err());
        assert!(parse_pc_info(true, "{}").is_err());
    }

    #[test]
    fn validates_drive_letters_and_uefi_geometry() {
        assert_eq!(drive_root(" q ").unwrap(), "Q:\\");
        for bad in ["", "Q R", "QM", "1", "É"] { assert!(drive_root(bad).is_err()); }
        let guid = "8f9a6a3e-0000-4000-8000-000000000001";
        let mut part = serde_json::json!({"number": 4, "start": 958259200u64, "size": 9766912, "guid": format!("{{{guid}}}")});
        assert_eq!(parse_boot_partition(&part.to_string()).unwrap(), (4, 958259200, 9766912, guid.into()));
        part["guid"] = "no-guid".into();
        assert!(parse_boot_partition(&part.to_string()).is_err());
    }

    #[test]
    fn rounds_capacity_up_to_partition_alignment() {
        assert_eq!(partition_bytes(ALIGN), ALIGN);
        assert_eq!(partition_bytes(ALIGN + 1), 2 * ALIGN);
        assert_eq!(partition_bytes(5 * GB) % ALIGN, 0);
        assert!(partition_bytes(5 * GB) >= 5 * GB);
    }
}
