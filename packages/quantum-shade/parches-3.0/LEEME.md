# Shade en la 3.0 (guardado el 24-dic-2026)

Shade y el reemplazo de Quarki salen con la 3.0 «Quásar», no antes. Para no mezclarlo con la 2.8, los
archivos de la 3.0 se guardaron aquí y el árbol volvió a la versión con Quarki.

- `archivos/` = la versión 3.0 de cada archivo tocado, con su ruta desde la raíz del repo. Al preparar la 3.0:
  copiarlos encima (OJO: si la 2.8 cambió alguno de esos archivos, mezclar a mano, no pisar), borrar del shell
  `modules/assistant`, `services/Quarki.qml`, `services/Ai.qml`, `components/Mascot.qml`, `assets/quarki/` y
  `assets/quantum-assistant.{desktop,svg}`, y subir los pkgrel (shell, desktop, store, center, calamares-config).
- `quantum-shade-1.0.0-1-any.pkg.tar.zst` = el paquete ya compilado (recompilar si cambia algo).
- El paquete `quantum-shade` (fuente en `../src`) queda en el árbol pero no entra al repo ni al ISO hasta la 3.0.
