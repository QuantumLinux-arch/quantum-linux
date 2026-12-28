# Benchmark duro de Wine / `.exe` (Quantum Linux)

Prueba real de `quantum-exe` y de la capa Wine de `quantum-store` usando **Wine de
verdad**, Xvfb y un `HOME`/XDG aislado por caso. No hay mocks ni sustitutos en la capa
end-to-end: los `.exe`, `.msi` y `.msix` son binarios reales construidos con MinGW,
`wixl` y ZIP; lo instalado se ejecuta con Wine y se comprueba su salida exacta.

## Ejecutar

```bash
python3 tests/wine-bench/bench.py --json /tmp/informe-wine.json
```

El runner se reejecuta solo dentro de `xvfb-run` (Xvfb) si hace falta.

Opciones:

- `--tier T0,T1,T2,T3,T4` — ejecuta solo esos niveles (por defecto, todos).
- `--json ARCHIVO` — guarda el informe JSON completo.
- `--baseline ARCHIVO` — compara métricas con un baseline (solo avisos).
- `--save-baseline ARCHIVO` — guarda las métricas actuales como baseline.
- `--fixtures DIR` — dónde construir/leer los binarios de prueba.
- `--work-dir DIR` y `--keep` — directorio de trabajo y conservarlo al terminar.
- `--list` — lista los casos sin ejecutar nada.

## Dependencias

En Arch Linux:

```bash
sudo pacman -S --needed wine wine-mono wine-gecko xorg-server-xvfb xorg-xauth \
  python python-pyqt6 qt6-declarative qt6-svg mingw-w64-gcc msitools bash
```

Locales necesarios para T2 (el instalador de Quantum genera el del sistema con
`locale-gen`; en un contenedor o WSL pueden faltar):

```bash
sudo localedef -i es_CL -f UTF-8 es_CL.UTF-8
sudo localedef -i es_MX -f UTF-8 es_MX.UTF-8
sudo localedef -i en_US -f UTF-8 en_US.UTF-8
```

T0 comprueba herramientas, imports de PyQt6, fixtures y que los tres locales existan.
Si faltan, el gate falla como precondición (no se omite ningún caso).

## Compuerta dura

- **Todos los casos son obligatorios**: si uno falla o se omite, el código de salida es
  `1` y `summary.gate` vale `FAIL`.
- Cada caso tiene timeout estricto; los timeouts de producto se prueban con
  `QUANTUM_EXE_TIMEOUT=3`.
- Las aserciones comparan estado, mensajes, códigos de salida, contenido exacto de
  archivos/marcas, `meta.json`, lanzadores `.desktop` y ausencia de procesos Wine vivos.
- Los fixtures se reconstruyen en cada ejecución; no se usa red.
- El rendimiento (T4) tiene presupuestos absolutos generosos y el baseline es
  **informativo**: un ratio > 2.5× solo genera un aviso y nunca cambia el gate.

## Casos

| Nivel | Caso | Qué comprueba |
|---|---|---|
| T0 | `T0.tools` | Wine, `wineboot`, `wineserver`, Xvfb, PyQt6, fixtures y locales. |
| T1 | `T1.portable` | Portable real: estado `done`, marca exacta, `meta.json`, `.desktop`, prefijo, reabrir sin duplicar, `--run-app` y `--list`. |
| T1 | `T1.installer_exe` | Instalador `.exe`: copia `app.exe` en `Program Files`, detecta y registra, `.desktop`, ejecuta con `--run-app`. |
| T1 | `T1.msi` | `.msi` real con `wine msiexec /i`: instalación, detección, bytes del ejecutable y `--run-app`. |
| T1 | `T1.msix` | `.msix` real: extracción segura, manifiesto (`DisplayName`, `Executable`), contenido exacto, ejecución y `--run-app`. |
| T1 | `T1.isolation_duplicates` | Dos copias con el mismo nombre: slugs `quantumapp` y `quantumapp-2`, prefijos distintos, reejecución sin duplicados, ambos lanzables. |
| T1 | `T1.cli_errors` | Códigos y mensajes de `--run-app` inexistente (1), archivo inexistente (1), sin argumentos (2). |
| T2 | `T2.paths_unicode_uri` | Ruta con espacios, acentos, apóstrofo y CJK; `Name` UTF-8; URI `file://` codificada con `%20`/`%C3%91` y preferencia «abrir siempre». |
| T2 | `T2.locale_fallback` | Sin `LANG`/`LC_*`: `LC_ALL=LANG=es_CL.UTF-8`, LCID/UI 13322, nombre `es-CL`. |
| T2 | `T2.locale_es_mx` | `LANG=es_MX.UTF-8`: LCID/UI 2058, nombre `es-MX`. |
| T2 | `T2.locale_en_us` | `LANG=en_US.UTF-8`: LCID/UI 1033, nombre `en-US`. |
| T2 | `T2.corrupt_exe` | Un `.exe` que no es PE se rechaza sin ejecutar Wine ni registrar app. |
| T2 | `T2.corrupt_msix` | Un `.msix` basura da error y no deja extracción parcial. |
| T2 | `T2.zip_slip` | `.msix` con `../`, `..\`, ruta absoluta y symlink: `ValueError`, sin escribir fuera y sin restos. |
| T2 | `T2.failed_installer` | Instalador que devuelve 7: estado `error`, corre de verdad (marca), no registra app ni deja ejecutable. |
| T3 | `T3.timeout_cleanup` | Instalador colgado: a los 3 s se mata, estado `error`, prefijo sin procesos Wine vivos. |
| T3 | `T3.kill_prefix` | `wineserver -k` por prefijo elimina todos los procesos (incluido un `Sleep` infinito). |
| T4 | `T4.performance` | Mediana de 3 prefijos fríos, 3 arranques en caliente, 3 lanzamientos de portable con RSS pico y 3 instaladores; presupuestos duros. |

## Fixtures

`fixtures/build_fixtures.sh` compila con `x86_64-w64-mingw32-gcc`:

- `portable.exe` / `payload.exe`: escriben `QUANTUM_BENCH_PORTABLE=ok` en
  `QUANTUM_TEST_OUT`.
- `QuantumBenchSetup.exe`: copia `payload.exe` a `%ProgramFiles%\QuantumBenchSetup\app.exe`
  y escribe `QUANTUM_BENCH_INSTALLER_OUT`.
- `QuantumBenchBadSetup.exe`: devuelve 7 y escribe `QUANTUM_BENCH_BAD_INSTALLER=ran`.
- `QuantumBenchHangSetup.exe`: escribe `QUANTUM_BENCH_HANG=started` y duerme.
- `locale.exe`: escribe LCID, UI, nombre de locale, `LANG` y `LC_ALL` de Windows/Wine.
- `bench.msi`: MSI real hecho con `wixl` que instala `msitest.exe` (payload).
- `bench.msix`: ZIP/MSIX con `AppxManifest.xml` y `bin/app.exe` (payload).

## Baseline

`tests/wine-bench/baseline.json` es el baseline medido en WSL2 (Arch, Wine 11.23,
kernel 6.18) el 2026-12-26. Es solo una referencia: úsalo con `--baseline` o genera el
tuyo con `--save-baseline`. El gate nunca depende de la velocidad de otra máquina.

## Fuera del gate por defecto

T5 (corpus real de instaladores libres verificados por SHA256, pruebas GPU/DirectX y
antitrampas) queda como ejecución nocturna/manual en hardware real: necesita red,
instaladores externos y una GPU que WSL/Xvfb no pueden validar. El runner actual cubre
T0–T4 completos y no presenta T5 como aprobado.
