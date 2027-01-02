# Definición de Shade: herramientas (formato de funciones que entiende Qwen) y el catálogo de ajustes que puede
# cambiar, con cómo los nombra la gente. El generador de datos y la app usan este mismo archivo.

# ------------------------------------------------------------------ catálogo de ajustes
# clave: (nombre para la persona, {valor: (frases para pedirlo, cómo se confirma)})
# En las frases, «{}» no se usa: son pedidos completos. Se mezclan con saludos, «porfa», faltas de tilde, etc.
CATALOGO = {
    "appearance.mode": ("el modo oscuro", {
        "dark": (["pon el modo oscuro", "activa el tema oscuro", "quiero todo oscuro", "cámbialo a oscuro", "la pantalla está muy blanca, ponla oscura", "me encandila tanto blanco"], "el modo oscuro quedó activado"),
        "light": (["pon el modo claro", "activa el tema claro", "quiero todo claro", "vuelve al modo claro", "no veo bien con el modo oscuro, cámbialo"], "el modo claro quedó activado")}),
    "display.nightLight": ("la Luz nocturna", {
        True: (["activa la luz nocturna", "enciende el filtro de luz azul", "la pantalla está muy azul de noche", "me cuesta dormir después de usar el pc", "pon colores más cálidos en la pantalla", "me duelen los ojos de noche"], "la Luz nocturna quedó encendida"),
        False: (["apaga la luz nocturna", "quita el filtro amarillo", "la pantalla se ve naranja, quítalo", "desactiva la luz nocturna", "los colores se ven raros, apaga la luz nocturna"], "la Luz nocturna quedó apagada")}),
    "display.nightMode": ("cuándo se enciende la Luz nocturna", {
        "sunset": (["que la luz nocturna se prenda sola al atardecer", "luz nocturna automática cuando oscurezca", "quiero que la luz nocturna sea automática"], "la Luz nocturna se encenderá sola al atardecer"),
        "schedule": (["quiero la luz nocturna con horario", "que la luz nocturna funcione por horario fijo"], "la Luz nocturna usará el horario que elijas en Ajustes"),
        "manual": (["quiero prender la luz nocturna yo mismo", "que la luz nocturna no se active sola"], "la Luz nocturna quedó en manual")}),
    "display.temperature": ("el tono de la Luz nocturna", {
        3200: (["pon la luz nocturna más cálida", "más amarilla la luz nocturna", "la luz nocturna casi no se nota, súbela"], "la Luz nocturna quedó más cálida (3200 K)"),
        4800: (["la luz nocturna está muy naranja, bájala un poco", "menos fuerte la luz nocturna", "luz nocturna más suave"], "la Luz nocturna quedó más suave (4800 K)")}),
    "notifications.dnd": ("No molestar", {
        True: (["activa no molestar", "silencia las notificaciones", "no quiero notificaciones por un rato", "que no me lleguen avisos mientras estudio", "pon no molestar"], "No molestar quedó activado: no verás avisos hasta que lo apagues"),
        False: (["desactiva no molestar", "quiero volver a ver las notificaciones", "quita no molestar", "no me llegan notificaciones, actívalas"], "No molestar quedó apagado")}),
    "appearance.blur": ("el desenfoque de las barras y paneles", {
        False: (["quita el desenfoque", "desactiva el efecto borroso de los paneles", "el pc va lento, quita los efectos de vidrio", "sin blur porfa"], "el desenfoque quedó apagado; el escritorio usará menos gráfica"),
        True: (["activa el desenfoque", "vuelve a poner el efecto vidrio", "quiero el blur de vuelta"], "el desenfoque quedó encendido")}),
    "appearance.textScale": ("el tamaño del texto", {
        1.15: (["pon la letra más grande", "no alcanzo a leer, agranda el texto", "agranda las letras", "el texto es muy chico"], "el texto quedó un 15 % más grande"),
        1.3: (["pon la letra mucho más grande", "necesito letras bien grandes, veo poco"], "el texto quedó un 30 % más grande"),
        0.9: (["achica un poco la letra", "el texto es muy grande", "pon la letra más chica"], "el texto quedó un poco más chico"),
        1.0: (["deja el texto del tamaño normal", "vuelve la letra a su tamaño original"], "el texto volvió a su tamaño normal")}),
    "appearance.desktopIcons": ("los íconos del escritorio", {
        False: (["quita los íconos del escritorio", "quiero el escritorio limpio sin íconos", "esconde los íconos del escritorio"], "el escritorio quedó sin íconos"),
        True: (["muestra los íconos del escritorio", "no veo mis archivos en el escritorio", "pon los íconos en el escritorio como en windows"], "los íconos del escritorio quedaron visibles")}),
    "appearance.desktopIconSize": ("el tamaño de los íconos del escritorio", {
        "large": (["agranda los íconos del escritorio", "íconos del escritorio más grandes"], "los íconos del escritorio quedaron grandes"),
        "small": (["achica los íconos del escritorio", "íconos del escritorio más chicos"], "los íconos del escritorio quedaron chicos")}),
    "appearance.iconTheme": ("el estilo de los íconos", {
        "papirus": (["pon los íconos papirus", "vuelve a los íconos de siempre"], "los íconos quedaron con el estilo Papirus"),
        "whitesur": (["quiero íconos estilo mac", "pon íconos como los de macbook"], "los íconos quedaron con el estilo WhiteSur, parecido a macOS"),
        "fluent": (["quiero íconos estilo windows 11", "pon íconos como los de windows"], "los íconos quedaron con el estilo Fluent, parecido a Windows 11"),
        "candy": (["pon íconos de colores brillantes", "quiero íconos con degradados llamativos"], "los íconos quedaron con el estilo Candy")}),
    "appearance.cursorTrail": ("la estela del mouse", {
        True: (["activa la estela del mouse", "quiero que el mouse deje una estela de luz", "pon el efecto de estela en el cursor"], "el mouse ahora deja una estela de luz"),
        False: (["quita la estela del mouse", "el cursor deja un rastro raro, quítalo"], "la estela del mouse quedó apagada")}),
    "appearance.dynamicColors": ("los colores según el fondo", {
        True: (["que los colores combinen con mi fondo", "activa colores dinámicos", "quiero que el tema tome los colores del fondo de pantalla"], "los colores del escritorio ahora salen de tu fondo de pantalla"),
        False: (["deja los colores fijos", "desactiva los colores dinámicos"], "los colores volvieron a ser fijos")}),
    "windows.tiling": ("el mosaico automático de ventanas", {
        True: (["activa el mosaico de ventanas", "que las ventanas se acomoden solas una al lado de otra", "quiero tiling"], "las ventanas ahora se acomodan solas en mosaico"),
        False: (["desactiva el mosaico", "las ventanas se acomodan solas y me molesta", "quiero mover las ventanas libremente"], "las ventanas volvieron a moverse libremente")}),
    "windows.corners": ("las esquinas de las ventanas", {
        "round": (["pon las ventanas más redondeadas", "esquinas bien redondas"], "las ventanas quedaron con esquinas redondeadas"),
        "sharp": (["quiero esquinas cuadradas en las ventanas", "quita lo redondeado de las ventanas"], "las ventanas quedaron con esquinas rectas")}),
    "windows.animations": ("la velocidad de las animaciones", {
        "none": (["quita las animaciones", "desactiva todas las animaciones", "el pc es lento, sin animaciones"], "las animaciones quedaron apagadas"),
        "fast": (["animaciones más rápidas", "las animaciones son muy lentas"], "las animaciones quedaron más rápidas"),
        "smooth": (["animaciones más suaves", "quiero animaciones lentas y bonitas"], "las animaciones quedaron más suaves")}),
    "windows.openAnimation": ("la animación al abrir ventanas", {
        "fire": (["que las ventanas aparezcan con fuego", "pon la animación de fuego al abrir"], "las ventanas ahora aparecen con el efecto de fuego"),
        "fade": (["que las ventanas aparezcan con un fundido", "animación de abrir más simple"], "las ventanas ahora aparecen con un fundido"),
        "spin": (["que las ventanas giren al abrirse"], "las ventanas ahora aparecen girando")}),
    "windows.buttonsLeft": ("la posición de los botones de las ventanas", {
        True: (["pon los botones de cerrar a la izquierda", "quiero los botones como en mac"], "los botones de las ventanas quedaron a la izquierda"),
        False: (["pon los botones de cerrar a la derecha", "quiero los botones como en windows"], "los botones de las ventanas quedaron a la derecha")}),
    "windows.wobbly": ("las ventanas gelatina", {
        True: (["activa las ventanas gelatina", "que las ventanas se muevan como gelatina"], "las ventanas ahora se mueven como gelatina"),
        False: (["quita el efecto gelatina", "las ventanas tiemblan al moverlas, quítalo"], "el efecto gelatina quedó apagado")}),
    "mouse.speed": ("la velocidad del mouse", {
        0.4: (["el mouse va muy lento", "sube la velocidad del mouse", "más rápido el puntero"], "el mouse quedó más rápido"),
        -0.4: (["el mouse va muy rápido", "baja la velocidad del mouse", "más lento el cursor"], "el mouse quedó más lento")}),
    "mouse.natural": ("el desplazamiento natural del mouse", {
        False: (["la rueda del mouse va al revés", "invierte la rueda del mouse"], "la rueda del mouse quedó como en Windows"),
        True: (["quiero desplazamiento natural en el mouse"], "el desplazamiento natural del mouse quedó activado")}),
    "mouse.leftHanded": ("el mouse para zurdos", {
        True: (["soy zurdo, cambia los botones del mouse", "pon el mouse para zurdos"], "los botones del mouse quedaron cambiados para zurdos"),
        False: (["vuelve el mouse a diestro", "los clics del mouse están al revés"], "el mouse volvió a diestro")}),
    "mouse.cursorSize": ("el tamaño del cursor", {
        48: (["agranda el cursor", "no encuentro el mouse en la pantalla, hazlo más grande"], "el cursor quedó más grande"),
        24: (["achica el cursor", "deja el cursor del tamaño normal"], "el cursor volvió al tamaño normal")}),
    "touchpad.tapToClick": ("tocar para hacer clic", {
        True: (["quiero hacer clic tocando el touchpad", "activa tocar para clic"], "ahora puedes hacer clic con un toque en el touchpad"),
        False: (["el touchpad hace clic solo cuando lo rozo", "desactiva el toque para clic"], "el touchpad ya no hace clic con un toque")}),
    "touchpad.natural": ("el desplazamiento natural del touchpad", {
        False: (["el touchpad baja al revés", "invierte el scroll del touchpad"], "el desplazamiento del touchpad quedó invertido"),
        True: (["quiero scroll natural en el touchpad"], "el desplazamiento natural del touchpad quedó activado")}),
    "touchpad.disableWhileTyping": ("desactivar el touchpad al escribir", {
        True: (["el touchpad se activa cuando escribo", "toco el touchpad sin querer mientras escribo"], "el touchpad se desactiva mientras escribes"),
        False: (["el touchpad no responde mientras juego con el teclado"], "el touchpad ya no se desactiva al escribir")}),
    "dock.size": ("el tamaño de la barra de tareas", {
        "large": (["agranda la barra de tareas", "íconos de la barra más grandes"], "la barra de tareas quedó grande"),
        "small": (["achica la barra de tareas", "la barra de abajo es muy grande"], "la barra de tareas quedó chica"),
        "medium": (["deja la barra de tareas de tamaño normal"], "la barra de tareas quedó de tamaño mediano")}),
    "dock.autohide": ("ocultar la barra de tareas", {
        True: (["oculta la barra de tareas", "que la barra de abajo se esconda sola", "quiero más espacio en pantalla, esconde la barra"], "la barra de tareas se esconde sola y aparece al llevar el mouse abajo"),
        False: (["que la barra de tareas se vea siempre", "la barra de abajo desaparece, déjala fija"], "la barra de tareas quedó siempre visible")}),
    "dock.align": ("la posición de los íconos de la barra", {
        "left": (["pon los íconos de la barra a la izquierda", "quiero la barra como windows 10"], "los íconos de la barra quedaron a la izquierda"),
        "center": (["centra los íconos de la barra", "quiero la barra como windows 11"], "los íconos de la barra quedaron al centro")}),
    "dock.position": ("dónde está la barra de tareas", {
        "top": (["pon la barra de tareas arriba"], "la barra de tareas quedó arriba"),
        "bottom": (["pon la barra de tareas abajo", "la barra se fue arriba, bájala"], "la barra de tareas quedó abajo")}),
    "dock.showWeather": ("el clima en la barra", {
        True: (["muestra el clima en la barra", "quiero ver la temperatura en la barra de tareas"], "el clima quedó visible en la barra"),
        False: (["quita el clima de la barra"], "el clima ya no aparece en la barra")}),
    "dock.showSysmon": ("el uso del PC en la barra", {
        True: (["muestra el uso de cpu y ram en la barra", "quiero ver cuánta memoria uso en la barra"], "el uso del procesador y la memoria quedó visible en la barra"),
        False: (["quita el monitor de recursos de la barra"], "el monitor de recursos ya no aparece en la barra")}),
    "dock.showDesktop": ("el botón Mostrar escritorio", {
        True: (["pon el botón de mostrar escritorio", "quiero el botón de la esquina para ver el escritorio como en windows"], "el botón «Mostrar escritorio» quedó en la barra"),
        False: (["quita el botón de mostrar escritorio"], "el botón «Mostrar escritorio» ya no está en la barra")}),
    "layout.style": ("la forma del escritorio", {
        "single": (["quiero una sola barra abajo como windows", "quita la barra de arriba y deja todo abajo"], "el escritorio quedó con una sola barra abajo"),
        "split": (["quiero la barra de arriba y el dock abajo", "vuelve a la barra de arriba"], "el escritorio quedó con barra arriba y dock abajo")}),
    "layout.launcher": ("cómo se ve el menú Inicio", {
        "windows": (["quiero el menú inicio como windows 10", "pon el menú de inicio clásico"], "el menú Inicio quedó como el de Windows 10"),
        "full": (["quiero el menú de apps en pantalla completa", "menú inicio grande como en un celular"], "el menú Inicio quedó en pantalla completa"),
        "spotlight": (["quiero un menú inicio que sea solo un buscador", "pon el buscador tipo spotlight"], "el menú Inicio quedó como una barra de búsqueda"),
        "quantum": (["vuelve al menú inicio de quantum", "deja el menú inicio normal"], "el menú Inicio volvió al de Quantum")}),
    "layout.topBar.autohide": ("ocultar la barra de arriba", {
        True: (["esconde la barra de arriba", "que la barra superior se oculte sola"], "la barra de arriba se esconde y aparece al llevar el mouse arriba"),
        False: (["deja fija la barra de arriba"], "la barra de arriba quedó siempre visible")}),
    "layout.topBar.island": ("la isla dinámica", {
        False: (["quita la isla de arriba", "desactiva la isla dinámica"], "la isla dinámica quedó apagada"),
        True: (["activa la isla dinámica", "pon la isla de arriba como iphone"], "la isla dinámica quedó encendida")}),
    "clock.format24h": ("el formato del reloj", {
        False: (["pon el reloj en formato de 12 horas", "quiero la hora con am y pm"], "el reloj quedó en formato de 12 horas"),
        True: (["pon el reloj en 24 horas"], "el reloj quedó en formato de 24 horas")}),
    "clock.showSeconds": ("los segundos del reloj", {
        True: (["muestra los segundos en el reloj"], "el reloj ahora muestra los segundos"),
        False: (["quita los segundos del reloj"], "el reloj ya no muestra los segundos")}),
    "lock.idleMinutes": ("el bloqueo automático", {
        0: (["que el pc no se bloquee solo", "se bloquea a cada rato, desactívalo", "no quiero que se bloquee la pantalla"], "el PC ya no se bloqueará solo"),
        5: (["que el pc se bloquee a los 5 minutos", "bloquea la pantalla más rápido cuando no estoy"], "el PC se bloqueará tras 5 minutos sin usarlo"),
        30: (["que tarde más en bloquearse", "bloqueo a la media hora"], "el PC se bloqueará tras 30 minutos sin usarlo")}),
    "lock.screenOffMinutes": ("el apagado de pantalla", {
        0: (["que la pantalla no se apague nunca", "la pantalla se apaga mientras veo películas"], "la pantalla ya no se apagará sola"),
        5: (["que la pantalla se apague a los 5 minutos", "ahorra energía apagando la pantalla antes"], "la pantalla se apagará tras 5 minutos sin usar el PC")}),
    "lock.showNotifContent": ("el contenido de las notificaciones en la pantalla de bloqueo", {
        False: (["que no se vean mis mensajes en la pantalla de bloqueo", "esconde el contenido de las notificaciones al bloquear"], "la pantalla de bloqueo ya no muestra el contenido de tus notificaciones"),
        True: (["muestra el texto de las notificaciones en la pantalla de bloqueo"], "la pantalla de bloqueo ahora muestra el contenido de las notificaciones")}),
    "sounds.enabled": ("los sonidos del sistema", {
        False: (["quita los sonidos del sistema", "desactiva los sonidos de quantum", "no quiero que suene al hacer clic"], "los sonidos del sistema quedaron apagados"),
        True: (["activa los sonidos del sistema"], "los sonidos del sistema quedaron encendidos")}),
    "sounds.pack": ("el paquete de sonidos", {
        "piano": (["pon los sonidos de piano"], "el sistema ahora usa los sonidos de piano"),
        "synthwave": (["quiero sonidos retro", "pon los sonidos synthwave"], "el sistema ahora usa los sonidos Synthwave"),
        "burbujas": (["pon los sonidos de burbujas"], "el sistema ahora usa los sonidos de burbujas"),
        "zen": (["quiero sonidos más relajantes", "pon los sonidos zen"], "el sistema ahora usa los sonidos Zen")}),
    "sounds.startup": ("el sonido de inicio", {
        False: (["quita el sonido al prender el pc", "no quiero sonido de inicio"], "el sonido de inicio quedó apagado"),
        True: (["activa el sonido de inicio"], "el sonido de inicio quedó encendido")}),
    "ui.shell": ("el estilo del escritorio", {
        "caelestial": (["vuelve al escritorio caelestial", "pon el estilo normal de quantum"], "el escritorio quedó con el estilo Caelestial"),
        "serpantium": (["pon el estilo serpantium", "prueba el escritorio serpantium"], "el escritorio quedó con el estilo Serpantium"),
        "nimbus": (["pon el estilo nimbus", "quiero el escritorio nimbus con píldoras"], "el escritorio quedó con el estilo Nimbus")}),
}

# cómo se dice cada valor al leerlo (leer_ajuste)
def valor_humano(clave, v):
    if isinstance(v, bool):
        return "activado" if v else "desactivado"
    return str(v)

# ------------------------------------------------------------------ herramientas
HERRAMIENTAS = [
    {"name": "cambiar_ajuste", "description": "Cambia un ajuste de Quantum. La persona confirma con «Hacerlo» antes de que se aplique y después puede deshacerlo.",
     "parameters": {"type": "object", "properties": {
         "clave": {"type": "string", "description": "Clave del ajuste, por ejemplo display.nightLight o appearance.mode"},
         "valor": {"description": "Valor nuevo"}}, "required": ["clave", "valor"]}},
    {"name": "leer_ajuste", "description": "Lee el valor actual de un ajuste de Quantum.",
     "parameters": {"type": "object", "properties": {"clave": {"type": "string"}}, "required": ["clave"]}},
    {"name": "abrir", "description": "Abre una app, una carpeta o una página de ajustes. Ejemplos: «Quantum Store», «Fotón», «Descargas», «Personalizar», «ajustes:pantalla», «ajustes:wifi».",
     "parameters": {"type": "object", "properties": {"que": {"type": "string"}}, "required": ["que"]}},
    {"name": "instalar", "description": "Instala una app o un juego desde Quantum Store (la persona confirma antes).",
     "parameters": {"type": "object", "properties": {"app": {"type": "string", "description": "Nombre de la app"}}, "required": ["app"]}},
    {"name": "desinstalar", "description": "Desinstala una app (la persona confirma antes).",
     "parameters": {"type": "object", "properties": {"app": {"type": "string"}}, "required": ["app"]}},
    {"name": "volumen", "description": "Cambia el volumen. Usa «nivel» (0 a 100) o «cambio» (por ejemplo +10 o -10) o «silencio».",
     "parameters": {"type": "object", "properties": {"nivel": {"type": "integer"}, "cambio": {"type": "integer"}, "silencio": {"type": "boolean"}}}},
    {"name": "brillo", "description": "Cambia el brillo de la pantalla. Usa «nivel» (0 a 100) o «cambio».",
     "parameters": {"type": "object", "properties": {"nivel": {"type": "integer"}, "cambio": {"type": "integer"}}}},
    {"name": "modo", "description": "Enciende o apaga un modo: juego (más rendimiento, sin distracciones), relajacion, concentracion o noche.",
     "parameters": {"type": "object", "properties": {"nombre": {"type": "string", "enum": ["juego", "relajacion", "concentracion", "noche"]}, "activar": {"type": "boolean"}}, "required": ["nombre", "activar"]}},
    {"name": "sistema", "description": "Acciones del sistema. Apagar, reiniciar y cerrar sesión piden confirmación.",
     "parameters": {"type": "object", "properties": {"accion": {"type": "string", "enum": ["apagar", "reiniciar", "suspender", "bloquear", "cerrar_sesion", "actualizar", "captura", "captura_region"]}}, "required": ["accion"]}},
    {"name": "buscar_web", "description": "Abre una búsqueda en el navegador.",
     "parameters": {"type": "object", "properties": {"consulta": {"type": "string"}, "sitio": {"type": "string", "enum": ["google", "youtube"]}}, "required": ["consulta"]}},
    {"name": "info_pc", "description": "Devuelve los datos del PC: procesador, gráfica, memoria, disco, versión de Quantum, red y batería.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "diagnosticar", "description": "Revisa un área del sistema sin cambiar nada y devuelve lo que encontró.",
     "parameters": {"type": "object", "properties": {"area": {"type": "string", "enum": ["wifi", "sonido", "bluetooth", "pantalla", "juegos", "disco", "actualizaciones", "rendimiento"]}}, "required": ["area"]}},
    {"name": "ejecutar", "description": "Ejecuta un comando en la terminal. La persona ve el comando y lo confirma antes. Solo comandos seguros.",
     "parameters": {"type": "object", "properties": {"comando": {"type": "string"}, "motivo": {"type": "string", "description": "Para qué sirve, en una frase"}}, "required": ["comando", "motivo"]}},
    {"name": "reportar", "description": "Abre Ayuda y sugerencias con un resumen listo para enviar al equipo de Quantum.",
     "parameters": {"type": "object", "properties": {"tipo": {"type": "string", "enum": ["problema", "sugerencia"]}, "resumen": {"type": "string"}}, "required": ["tipo", "resumen"]}},
]
NOMBRES = {h["name"] for h in HERRAMIENTAS}
TOOLS = [{"type": "function", "function": h} for h in HERRAMIENTAS]
