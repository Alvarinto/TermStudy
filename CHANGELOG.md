# Cambios

Cada versión tiene una sección **Para perfiles**: lo que conviene revisar si
tu perfil sustituye archivos de la base o usa claves nuevas. Una versión
mayor solo sube cuando cambia el esquema del perfil (y entonces se migra solo).

## 0.6.2

- **Tú decides cuándo se reinicia**: al acabar una actualización, el Estudio ya no
  se reinicia solo. Sale un aviso con «Reiniciar ahora» y «Luego», y el mismo
  botón se queda en el Gestor.

## 0.6.1

- **Vídeos en ordenadores lentos**: si el navegador tarda en arrancar, Claude le
  da más tiempo antes de rendirse al revisar un vídeo.

## 0.6.0

- **Botón 🔄 Actualizar en el Gestor** (Linux): el Estudio mira una vez al día si
  hay versión nueva, sin enviar nada tuyo, y te enseña las novedades. Se instala
  mientras sigues estudiando y se reinicia cuando Claude termina.
- **Si una actualización falla, se queda la versión que tenías**, aunque te
  quedes sin internet. Solo se instalan versiones firmadas.
- **Actualizar solo** (opcional, en «➕ Más»): las versiones nuevas se instalan
  al abrir el Estudio.
- **Tu perfil, a salvo**: el instalador guarda una copia. Antes, si borrabas la
  carpeta desde la que lo instalaste, la siguiente instalación ponía el perfil
  neutro sin avisar. Ahora usa la copia y, si no la hay, se para y lo dice.

### Para perfiles

- La copia está en `datos/perfil-instalado`. Al actualizar se usa esa, así que
  los cambios a medio hacer en la carpeta del perfil no se cuelan: para
  aplicarlos, `ts-perfil instalar` o `install.sh`, como siempre.

## 0.5.1

- **Los PDF se abren con tu visor de siempre**: antes se abría Okular aunque
  tuvieras otro por defecto. Al actualizar se corrige solo. Okular ya no se
  instala si hay otro visor, y la ayuda habla del que tengas.

- **Vídeos con índice**: los capítulos salen a un lado, con lo que dura cada
  uno, lo ya visto y si acertaste su pregunta; un clic lleva a esa parte. Con ☰
  se esconde, y en ventanas estrechas se abre encima. Los vídeos de antes lo
  tendrán cuando Claude los rehaga.

### Para perfiles

- En `config/yazi/yazi.toml`, la opción `okular` pasa a llamarse `visor`.

## 0.5.0 (beta, primera versión pública)

### Para estudiar

- **Skills de estudio repensadas** a partir de lo que mejor funciona al
  estudiar (ponerse a prueba y espaciar): `/examen` pregunta desde el primer
  día e incluye un simulacro; `/test` imita el examen real y cuida las
  opciones falsas; `/ejercicios` empieza con uno resuelto y otro a medias;
  `/explicar` es más corta y escucha si se lo cuentas tú; `/resumir` y
  `/esquema` acaban con preguntas para contestar de memoria; `/trabajo`
  acompaña sin redactarlo.
- **Norma común** (`claude/estudiar.md`): busca primero en los apuntes, cita
  archivo y página, avisa de lo ilegible y de los errores sin corregirlos
  por su cuenta, y saca el texto de Word y PowerPoint.
- En la app, las skills ya no mandan a pestañas que allí no existen
  (apartado «Dónde lo ve» de cada `CLAUDE.md`).
- `/construir-estudio` ya no sale en el menú y `/mi-estudio` la espera.
- La ayuda explica cuándo se aplica el modelo de cada botón.
- **`/video`**: vídeos explicativos animados que se abren en el navegador, sin
  conexión ni programas nuevos, con capítulos, subtítulos, preguntas y
  fuentes. La forma depende de lo que haya que entender: una ley con un caso,
  un proceso por fases, un aparato pieza a pieza, una fórmula paso a paso o
  una historia. Claude lo sugiere solo cuando ayuda. Oculta en 🔧 Botones.
- `ts-video montar|revisar`: solo guarda «✨ Vídeo - ….html» en `~/Estudio`, con
  copia al rehacer. Claude retoca sus borradores (`Vídeos/.escenas/`) sin
  preguntar; los apuntes siguen protegidos igual.
- **Claude sabe cómo vas**: `ts-progreso` le dice qué tarjetas cuestan, las
  notas de los tests y lo atrasado, y lo tiene en cuenta al preparar
  exámenes, tests y flashcards. Solo lee: no cambia nada.
- **`/corregir`**: corrige respuestas escritas (desarrollo, comentarios,
  temas de oposición) comparándolas con los apuntes, sin reescribirlas. Sale
  oculta en 🔧 Botones.

### El aspecto

- **💮 Cerezo y ginkgo**: tema nuevo, rosa y dorado. En la app de escritorio
  lleva de fondo un cerezo en flor con hojas de ginkgo y pétalos que caen, de
  día o de noche según el modo; en la terminal, sus colores.
- Los mensajes van en tarjetas opacas sobre el dibujo, para que se lean igual.
  Si la app no admite el fondo, el tema se queda en sus colores.
- **Imagen de fondo opcional** (`/fondo`, botón 🌄 en 🔧 Botones, `ts-tema
  --fondo`): dibujos muy suaves (colinas, olas, hojas o uno propio) que toman
  los colores de cada tema, en claro y en oscuro, sin perder legibilidad;
  también una imagen de la persona (PNG o JPEG, en `~/Estudio`, Descargas o
  Imágenes): se recorta al centro, se guarda una copia pequeña y suavizada y
  toma la luz del tema. Vale en Ghostty y en Rio. De serie el fondo sigue
  liso. `/mi-estudio` lo ofrece al elegir los colores.

### Instalación

- La instalación incluye **Poppler**, para que Claude abra solo las páginas
  que necesita de un PDF y gaste menos con los largos. En Linux es un paquete
  del sistema; en Windows se descarga (unos 44 MB), sin administrador. Es
  opcional: si no se puede instalar, se avisa y el Estudio funciona igual.
- Licencia MIT.

### Arreglos

- **Repaso**: los corchetes (`[OH-]`, `[sic]`) se ven y ya no cierran el
  programa; entiende la respuesta correcta como número, letra o texto, y avisa
  de las preguntas dudosas; al cambiar un plan se conservan las casillas (en la
  duda, sin marcar); repetir solo los fallos ya no sube la mejor nota.
- **Gestor**: las `✨ Soluciones` no se abren solas y elegir una skill conserva
  los archivos adjuntados.
- Nuevo **`ts-abrir`** (carpetas y archivos de `~/Estudio` o páginas https, igual
  en Linux y Windows).
- Cambiar el nombre de una asignatura no toca un registro de progreso dañado.
- En equipos lentos, la revisión de los vídeos ya no se queda sin capturas.

### Para perfiles

- Si tu perfil sustituye `claude/CLAUDE.md` o
  `claude/app/CLAUDE.md`, se le añaden solos al final «Con su material»
  (`claude/estudiar.md`) y «Dónde lo ve» (`claude/donde.md`,
  `claude/app/donde.md`), a los que remiten las skills. Para ponerlos en otro
  sitio, usa `@INCLUIR:claude/estudiar.md@`. Las skills también miran en
  `CLAUDE.md` cómo se crea o se renombra una asignatura.
- La lógica del Repaso que no es pantalla está en
  `lib/ts_repaso.py`. Un perfil que sustituya `bin/repasar` sigue funcionando,
  pero `ts-progreso` lee con las reglas de la base.
- Un tema de `temas.toml` puede llevar `escena = "<nombre>"`,
  de las de `plugins/termstudy/hooks/escenas.ts`. Es opcional.
- Nueva clave `[fondo] receta` (vacía de serie; compatible
  con el esquema 1) y recetas en `recetas/fondos/`.
- Nuevo nombre genérico de paquete `poppler`
  (`poppler-utils` en Fedora).
- Si sustituyes `bin/repasar` o los hooks del mod, incorpora
  estos cambios.

> Las versiones siguientes, de la 0.4.0 hacia atrás, no llegaron a publicarse.
> Quedan aquí como historial.

## 0.4.0 (modo app)

**TermStudy dentro de la app de escritorio de Claude** (en preparación). El
mismo mod, `termstudy`, sirve a la terminal y a la app: en la app actúa en
las sesiones de `~/Estudio` (Gestor con reloj, pomodoro compartido con la
terminal, botones de skills, franja con el dato y el pomodoro, botón del
Gestor junto al modelo y clic derecho sobre el chat; el tema del Estudio
pinta toda la app y se cambia con 🎨 junto al modelo), y un segundo
plugin, `termstudy-estudio`, lleva las skills y el estilo solo ahí. La
terminal no cambia.

- **Instalador para la app (Linux)**: `install.sh --superficie app` (o
  `ambas`; se recuerda en `datos/superficie`) instala el Estudio sin
  terminal: ni Ghostty/Rio, Zellij, yazi, mado, glow, fish, starship,
  fastfetch, fuentes ni tdf, y los dos plugins en `~/.claude` (ámbito de
  usuario, activados), leídos de `datos/plugins-app`. Registra los plugins
  con el Claude Code de la persona si es 2.1.345 o posterior, o con el que
  trae la app; si no hay ninguno, instala el oficial. Si ya había otro
  marketplace «termstudy» (una prueba), lo sustituye, y comprueba que los
  dos quedan activados y en su versión. Volver a `--superficie terminal`
  quita los plugins de `~/.claude` (si no puede, deja su carpeta para que
  no se rompan); la superficie solo se guarda si la instalación acaba bien.
- **`ts-app`** (Python, sin dependencias): el icono del menú abre la app en
  `~/Estudio` (con el perfil por estrenar, la conversación de
  `/termstudy-estudio:mi-estudio`, o una nueva que la empiece); «Preguntar a Claude» (Dolphin y
  Scripts de Nautilus; con las dos superficies, «… en la app») manda los
  archivos a la sesión de su asignatura: la retoma si está en marcha (el
  Gestor deja un puntero al empezar, lo renueva cada 15 s y recoge los
  archivos de su cola) o abre una nueva con el texto ya en el cuadro.
- Las sesiones que la app arranca de antemano (procesos «de repuesto», que
  reciben su carpeta después) también cargan el Estudio: el Gestor espera a
  saber la carpeta antes de decidir. Probado en Fedora 44 con la app oficial
  para Linux empaquetada como RPM (dewzor/claude-desktop-fedora).
- `uninstall.sh` quita los plugins y el marketplace de `~/.claude` (con
  `--todo`, también lo que guardaron en `~/.claude/plugins/store`) y admite
  `--si` (sin preguntar); `tools/comprobar-huella.sh --superficie app`
  permite lo que toca la app. La CI instala y desinstala en modo app.
- La huella admite `~/.local/share/applications/intent.cache`, que crea
  `update-desktop-database` desde desktop-file-utils 0.29.

### Para perfiles

- `claude/app/CLAUDE.md` es la variante para la app de `claude/CLAUDE.md`
  (sin pestañas ni `/model`): también incluye `claude/persona.md`. Si tu
  perfil sustituye `claude/CLAUDE.md`, mira si quieres sustituir también
  este.
- Las skills y los estilos de `claude/skills` y `claude/output-styles` (los
  del perfil incluidos) se copian al plugin `termstudy-estudio` al preparar:
  en la app se llaman `/termstudy-estudio:<skill>`.
- `share/temas.json` trae ahora las paletas completas (`paleta_oscuro`,
  `paleta_claro`) para pintar el tema en la app.
- Nuevos en `desktop/`: `app-app.desktop` (el lanzador de la app),
  `ts-preguntar-app.desktop` (Dolphin) y `nautilus-preguntar.sh`. Llevan
  `@APP_SUFIJO@`, que sustituye el instalador (« en la app» con las dos
  superficies). Si tu perfil sustituye `desktop/app.desktop`, mira si
  quieres sustituir también `app-app.desktop`.

## 0.3.0

**TermStudy en Windows, nativo (sin WSL ni administrador).** Doble clic en
`Instalar TermStudy.cmd`: Rio como ventana, Zellij, yazi, mado, starship y un
Python propio, todo en la carpeta personal, con versiones y sumas fijadas. Se
desinstala desde Configuración → Aplicaciones. La CI la instala en
Windows de verdad y lo demás (clics, teclas, Rio, Zellij, el perfil a medida)
está probado a mano en Windows 11 (`docs/windows.md`).

- **Temas nuevos** de serie, de paletas conocidas con versión clara y
  oscura: 🧊 Nord (el **predeterminado** a partir de ahora; su versión clara,
  adaptada sobre su Snow Storm), 🐈 Catppuccin, 🌹 Rosé Pine, 🍮 Gruvbox y
  🌃 Tokyo Night (adaptados a la convención de colores del Estudio y con
  contraste comprobado). Quien ya eligió tema lo conserva.
- **Más color**: los temas propios, más vivos (fondos teñidos, acentos más
  saturados), y Nord, azul en vez de gris. En Zellij, las pestañas sin
  elegir ya no son bloques del color del texto: van sobre el fondo de los
  paneles, y la elegida y el marco del panel activo, en el azul del tema
  (formato de tema nuevo de Zellij). En Claude Code, el borde de donde se
  escribe también es azul y el texto secundario, gris tenue (el 8).
- Windows: el botón 🏡 Estudio de yazi funciona (no hay `HOME`, se usa
  `USERPROFILE`); 🔎 Buscar y 🔍 En apuntes traen su `fd` y su `ripgrep`;
  zjstatus ya no pide permiso en cada pestaña (la ruta con `\` del
  permiso concedido rompía `permissions.kdl` y Zellij lo descartaba).
- Emojis **sin color** en Windows, de momento: Rio pinta los de color
  pequeños y desplazados hacia arriba (issue #1, lo arregla la PR 1564 de
  Rio). Se dibujan con Noto Emoji como letras, alineados y del color del
  texto (`symbol-map` en la config de Rio, rangos con `tools/rangos-emoji.py`).
- Capa de plataforma (`tools/perfil.py preparar --plataforma windows`):
  los programas de bash del Estudio, en Python para Windows; PowerShell en
  🐌 Terminal con su saludo y comando del día; ayuda de capturas, sistema y
  terminal para Windows; permisos de PowerShell para Claude.
- El Gestor ya no usa la shell: funciona igual en Linux y en Windows.
- Claude borra con `ts-papelera` (Papelera de reciclaje en Windows).

### Para perfiles

- `ts-perfil entorno` dice «escritorio: Windows» en Windows: allí no se
  instalan programas del sistema (`ts-sistema`), así que el Rincón tiene que
  ser de Python, curses o Textual. Las skills `/mi-estudio` y
  `/construir-estudio` ya lo tienen en cuenta.
- Los archivos del perfil van **encima** de la capa de Windows: si tu perfil
  sustituye uno que Windows también cambia (`config/zellij/config.kdl`,
  `config/yazi/yazi.toml`, `share/ayuda/08-capturas.md`, 10, 11 o
  `share/comandos-del-dia.txt`), en Windows se usará el tuyo, pensado para
  Linux. Mejor no sustituirlos.
- En tus temas, el **4** es ahora lo que más se ve (pestaña elegida, marco
  del panel activo, borde de donde se escribe a Claude) y el 0 va encima
  como texto: `tools/temas.py` avisa si el 0 sobre el 4 no llega a 3:1.

## 0.2.0

**Tu Estudio, a tu medida, hablando con Claude.** La base se instala neutra
(perfil `inicial`) y la primera vez que se abre, Claude prepara el perfil
con la persona y lo instala, sin tocar un archivo ni un comando.

- **`/mi-estudio`**: entrevista con opciones para pulsar (nombre, trato,
  asignaturas con sus emojis, nombre e icono del Estudio, colores, Rincón,
  cómo habla Claude, botones, datos curiosos, sonido, casillas…), que se
  puede dejar a medias y queda apuntada en `perfil/encargo.md`. Explica
  cómo escribir emojis según el escritorio (KDE, GNOME…). Botón
  **🪪 Mi Estudio** para cambiar cualquier cosa después.
- **Temas propios** desde el principio: muestrario en el navegador
  (`ts-perfil muestrario`) y prueba en vivo en la propia ventana
  (`ts-tema --probar`, `--deshacer`); el favorito es el de arranque.
- **`/construir-estudio`** (aparte, con Opus): solo lo creativo (cómo le
  habla Claude, sus frases y datos, su icono (de colores fijos), su Rincón con recetas de
  jardín y arcade o una idea propia, sus skills) y lo prueba todo. Lo
  mecánico lo hace código, que gasta menos: `/mi-estudio` apunta cada
  respuesta con `ts-perfil poner` (comprobada al momento) y `ts-perfil
  montar` deriva el resto (nombre del perfil e icono, guía, botón de Mi
  Estudio, comandos del día con sus asignaturas, sonido) y dice qué falta.
- **Programas sin terminal**: `ts-sistema` instala solo de los
  repositorios oficiales y pide la contraseña en una ventanita
  (`ts-contrasena`); módulos de pip con versión exacta en un entorno propio
  (`ts-python`). El instalador solo pide la contraseña si falta algo.
- **`/tour`** de bienvenida al estrenar el Estudio.
- Copia de la base en `~/.local/share/termstudy/base` para rehacer el
  Estudio sin la carpeta descargada.
- Logo de la terminal desde un archivo (`config/fastfetch/logo.txt`) y
  sonidos nuevos para el Gestor (gota, pajarito, xilófono, cuenco).
- Textos de la base sin marca de género.
- El instalador quita del entorno el inspector de Bun (`BUN_INSPECT…`) que
  puede traer una sesión de Claude Code: los `claude` que lanza fallaban
  con EADDRINUSE al añadir el Gestor. Si falla, ahora dice por qué.

### Para perfiles

- Claves nuevas: `[persona] trato` (`neutro`) y `[sistema] pip` (vacía).
  `mi-estudio` entra al final de `[panel] mas`.
- Perfiles nuevos: `perfiles/inicial` (el de serie; no lo renombres: el
  instalador lo reconoce por su nombre).
- Al preparar se comprueba más: emojis de `[estudio]` que se pintan mal,
  los seis tamaños del icono y que exista el estilo de `[claude] estilo`.
- El logo de fastfetch es `config/fastfetch/logo.txt` (16 columnas, colores
  ANSI). Si tu perfil sustituía `config/fastfetch/config.jsonc`, revísalo.
- `--estrenar`: al pasar del perfil `inicial` a otro, el tema, el modelo y
  el esfuerzo del perfil nuevo sustituyen a los que hubiera.
- La descripción del Rincón en la ayuda (❓ → 🌿 Rincón) es
  `share/rincon-ayuda.md`, que `share/ayuda/07-rincon.md` incluye. Si tu
  perfil sustituía `07-rincon.md` solo por ese párrafo, pásalo ahí.
- `[textos] informatico` ya no lo pregunta `/mi-estudio` y su valor de
  serie es «alguien de confianza que sepa de ordenadores» (antes «quien te
  lo instaló»). Si preparas un perfil para otra persona, ponlo tú.

## 0.1.0

Primera versión de TermStudy, sacada de un entorno anterior hecho a medida.

- **Entorno aislado** en `~/.local/share/termstudy`: Claude Code con su
  propia carpeta (`CLAUDE_CONFIG_DIR`), envolturas para zellij, yazi, mado,
  starship y fish; no toca `~/.config`, `~/.claude` ni la shell.
- **Perfiles** (esquema 1): la base es neutra y todo lo personal va en un
  perfil (`defectos/perfil.toml` es el contrato).
- **Fedora y Arch** (y derivadas), con adaptadores de paquetes; ventanitas,
  avisos y papelera también sin KDE (zenity); **Rio** como terminal opcional.
- **Aviso del próximo examen**: la asignatura es la de la carpeta (antes
  podía salir el examen de otra asignatura). `ts-renombrar-asignatura`
  cambia el nombre sin perder historial ni repaso.
- **Repaso**: tareas largas en varias líneas, ventanita para verlas
  enteras, marcarlas o cambiarlas, y estilo de casillas a elegir. Funciona
  con Textual 8.
- Skills nuevas: `/ejercicios` y `/referencia`. Panel con «➕ Más».
- **El panel de Claude se llama «Gestor»** (comando `/gestor`); «Rincón» queda
  solo para la pestaña 🌿 de descanso.
- **🔧 Botones** (`ts-botones`): la persona elige qué skills van a la vista,
  en «➕ Más» u ocultas y en qué orden, sin reinstalar (`datos/panel.json`;
  una actualización no lo pisa y solo añade las skills nuevas del perfil).
- **Migración propia del perfil**: un perfil puede traer `instalar/migrar.sh`
  para pasar a TermStudy una instalación anterior (copiando datos y Claude,
  retirando lo viejo a las copias, sin borrar nada).

### Para perfiles

- `[panel] skills` y `mas` son ahora los botones de partida: la primera
  instalación crea `datos/panel.json` con ellos y luego manda la persona.
  `[textos] rincon_titulo` pasa a `gestor_titulo` (defecto «Gestor»).
  `share/botones.json` (comando → etiqueta) puede sustituirse en el perfil.
- Nuevo: todo (es la primera versión). Incluye la capa opcional `instalar/`
  (`instalar/migrar.sh` define `perfil_migrar`; solo vive en el escenario, no
  se copia a la instalación).
