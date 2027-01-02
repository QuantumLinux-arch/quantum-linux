# Ficha de Quantum: datos concretos que Shade consulta antes de responder.
# La app busca las entradas cuyas claves aparecen en el mensaje y se las pasa a Shade en el mensaje de sistema.
# Para corregir algo que Shade dice mal, se cambia aquí (no hace falta volver a entrenar).
import re, unicodedata

FICHA = [
    (["disco c", "disco local", "unidad c", "c:", "disco d", "unidad d", "letra de disco", "mi pc", "este equipo"],
     "En Quantum no hay letras de disco (no existe C: ni D:). Los archivos personales están en la carpeta personal, con Documentos, Descargas, "
     "Imágenes, Música y Videos. El sistema va aparte y protegido. Los otros discos y pendrives aparecen en Archivos (Super + E), en la barra "
     "de la izquierda, con su nombre en vez de una letra; si es el disco de Windows, se pueden abrir y copiar sus archivos."),
    (["valorant", "fortnite", "league of legends", "lol", "anti trampa", "antitrampa", "anticheat", "apex", "pubg", "rainbow six", "call of duty", "warzone"],
     "Valorant, Fortnite, League of Legends y otros juegos con anti-trampas que no aceptan Linux NO funcionan en Quantum. Solo lo puede cambiar la "
     "empresa que los hace. La gran mayoría del resto de los juegos de Windows sí funcionan en Steam gracias a Proton."),
    (["steam", "proton", "juegos de windows", "jugar", "juego"],
     "Steam viene listo en Quantum y, gracias a Proton, la mayoría de los juegos de Windows funcionan dándole a Jugar. Si un juego no abre: en Steam, "
     "clic derecho al juego → Propiedades → Compatibilidad → «Forzar el uso de una herramienta de compatibilidad» y elegir Proton-GE o otra versión. "
     "Fotón junta los juegos de Steam, Epic, GOG y los instalados aparte. El modo juego se activa con Super + G."),
    (["epic", "gog", "heroic"], "Para Epic Games y GOG está Heroic Games Launcher, en Quantum Store. Sus juegos aparecen también en Fotón."),
    (["roblox", "sober"], "Roblox no tiene versión oficial para Linux, pero Sober (app de la comunidad, en Quantum Store) lo hace funcionar muy bien."),
    (["minecraft"], "Minecraft se instala con Prism Launcher, desde Quantum Store."),
    (["nvidia", "driver", "drivers", "controlador", "controladores"],
     "Quantum ya trae los drivers de casi todo (Wi-Fi, sonido, impresoras, mandos, gráficas Intel y AMD). Para tarjetas NVIDIA está la app Drivers, "
     "que instala el driver con un clic; después hay que reiniciar."),
    (["captura", "pantallazo", "screenshot", "recorte", "imprimir pantalla", "print"],
     "Captura de una zona: Super + Shift + S (o la tecla Imprimir pantalla). Pantalla completa: Shift + Imprimir pantalla. Se copian al portapapeles y se "
     "guardan en Imágenes → Capturas."),
    (["congel", "no responde", "colgado", "administrador de tareas", "task manager", "cerrar programa", "pegado"],
     "Un programa que no responde se cierra con el administrador de tareas: Ctrl + Shift + Esc abre Mission Center; ahí se selecciona el programa y se "
     "finaliza. Si todo el PC se congela seguido, conviene enviar un reporte desde Ayuda y sugerencias."),
    (["configuracion", "panel de control", "ajustes", "settings"],
     "Lo que en Windows es Configuración o Panel de control, en Quantum es Centro Quantum → Ajustes (Super + I). Para cómo se ve el escritorio "
     "(colores, barra, fondo, efectos) está Personalizar (Super + P)."),
    (["explorador", "archivos", "carpetas", "papelera"],
     "El explorador se llama Archivos y se abre con Super + E. La papelera está en Archivos, en la barra de la izquierda."),
    (["atajo", "atajos", "teclas", "shortcut"],
     "Atajos principales: Super (menú Inicio), Super + E (Archivos), Super + I (Ajustes), Super + P (Personalizar), Super + A (centro de control), "
     "Super + L (bloquear), Super + D (escritorio), Super + Tab (vista de tareas), Alt + Tab (cambiar ventana), Super + V (portapapeles), "
     "Super + Shift + S (captura), Ctrl + Shift + Esc (administrador de tareas), Ctrl + Alt + T (terminal), Super + H (Shade), Super + G (modo juego), "
     "Super + flechas (acoplar ventanas), Super + Z (diseños de ventanas)."),
    (["store", "tienda", "descargar programas", "instalar programas", "microsoft store"],
     "Las apps y juegos se instalan desde Quantum Store: se busca la app y se toca «Instalar». No hace falta buscar instaladores en internet."),
    (["word", "excel", "powerpoint", "office"],
     "Para Word, Excel y PowerPoint: LibreOffice (gratis, en Quantum Store, abre y guarda esos formatos) u Office en el navegador (office.com)."),
    (["photoshop", "editar fotos", "paint", "dibujar"],
     "En vez de Photoshop: GIMP, Krita (para dibujar) o Photopea (en el navegador, abre .psd). En vez de Paint: Pinta. Todos en Quantum Store."),
    (["premiere", "editar video", "editor de video", "grabar pantalla", "obs"],
     "Para editar video: Kdenlive. Para grabar la pantalla o hacer streams: OBS Studio. Los dos en Quantum Store."),
    (["whatsapp"], "Para WhatsApp en el PC: WhatsApp Web (web.whatsapp.com) en el navegador, escaneando el código QR con el celular."),
    (["exe", "msi", "programa de windows", "wine"],
     "Muchos programas de Windows (.exe y .msi) funcionan con Wine: doble clic al archivo en Archivos y se abre «Abrir programa de Windows»."),
    (["antivirus", "virus"],
     "En Quantum no hace falta antivirus como en Windows: casi todos los virus son para Windows, las apps vienen de Quantum Store y para cambiar algo del "
     "sistema se pide la contraseña."),
    (["contrasena", "password", "sudo", "permiso de administrador"],
     "La contraseña que se pide para instalar o actualizar es la misma con la que se entra a Quantum."),
    (["actualizacion", "actualizar", "windows update", "update"],
     "Quantum busca actualizaciones solo y avisa en la barra de tareas; instalarlas es un clic. Si una actualización se queda pegada, Quantum Salud la "
     "repara con «Reparar». Si después de actualizar algo anda mal, Cronos vuelve el sistema a como estaba antes."),
    (["restaurar", "punto de restauracion", "cronos", "volver atras"],
     "Antes de cada actualización Quantum guarda una copia del sistema. Cronos vuelve a ese momento sin tocar los archivos personales. Si el PC no "
     "arranca, también se puede elegir una copia en el menú de inicio."),
    (["espacio", "disco lleno", "liberar"], "Si el disco está lleno, Quantum Salud tiene «Liberar espacio»: borra instaladores viejos, archivos repetidos y la papelera."),
    (["hora", "reloj", "dual boot", "junto a windows", "dos sistemas"],
     "Quantum se puede instalar junto a Windows y al prender el PC se elige cuál usar. Si la hora se desconfigura al cambiar entre los dos: "
     "Centro Quantum → Ajustes → Fecha y hora → «Uso Windows en este mismo PC»."),
    (["pasar desde windows", "pasar mis cosas", "migrar", "fotos de windows", "pendrive"],
     "Pasar desde Windows lleva las cosas de Windows a Quantum en dos pasos: en Windows, «Pasar a Quantum» copia todo a un pendrive (archivos, fondo, "
     "redes Wi-Fi, favoritos, juegos de Steam); después se conecta el pendrive en Quantum y se toca «Pasar mis cosas»."),
    (["terminal", "powershell", "cmd", "simbolo del sistema"],
     "La terminal se abre con Ctrl + Alt + T. Los comandos no son los de Windows, pero en Quantum casi nunca hace falta usarla."),
    (["luz nocturna", "luz azul", "vista", "ojos", "dormir", "noche"],
     "La Luz nocturna (ajuste display.nightLight) vuelve los colores más cálidos para cuidar la vista de noche. No es lo mismo que el modo oscuro "
     "(appearance.mode), que cambia los colores de las ventanas."),
    (["wifi", "wi-fi", "internet", "red"],
     "El Wi-Fi se maneja desde el centro de control (Super + A). Para cambiar la contraseña guardada de una red: clic derecho a la red → «Cambiar contraseña»."),
    (["bluetooth", "audifonos", "auriculares"],
     "Para emparejar audífonos Bluetooth: desconectarlos de otro equipo (como el celular), ponerlos en modo emparejar y buscarlos desde el centro de control."),
    (["shade", "quarki", "quien eres", "modelos", "oxygen", "titanium", "orion"],
     "Shade es la IA de Quantum, hecha por la comunidad sobre un modelo abierto (Qwen). Tiene dos modelos: Oxygen 2.1 (rápido, para el día a día) "
     "y Titanium 3.7 (equilibrado, ayuda con Quantum y el PC, y con «Pensar» razona a fondo). Funciona en el PC, sin internet. "
     "Reemplaza a Quarki y se abre con Super + H."),
]

def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")

def buscar(texto, maximo=3):
    """Devuelve los datos de la ficha que tienen que ver con el texto, del más al menos relacionado."""
    t = " " + re.sub(r"[^a-z0-9:+ ]", " ", _norm(texto)) + " "
    puntos = []
    for i, (claves, dato) in enumerate(FICHA):
        n = sum(len(c) for c in claves if re.search(r"(?<![a-z])" + re.escape(_norm(c)), t))
        if n: puntos.append((n, -i, dato))
    return [d for _, _, d in sorted(puntos, reverse=True)[:maximo]]

def para_sistema(texto):
    datos = buscar(texto)
    if not datos: return ""
    return "\n\nDatos de Quantum que pueden servir para esta pregunta (son correctos; úsalos si vienen al caso):\n" + "\n".join("- " + d for d in datos)

if __name__ == "__main__":
    for p in ["dónde está el disco c", "puedo jugar valorant?", "la pantalla me cansa la vista en la noche", "explícame qué es un átomo", "se me congeló una app"]:
        print(p, "→", [d[:50] for d in buscar(p)])
