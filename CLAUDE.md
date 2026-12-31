# TermStudy · contexto para desarrollo

Paquete que convierte un Fedora KDE en un **entorno de estudio cozy** centrado
en Claude Code para estudiantes que no son de informática y a quienes el
terminal les impone. Todo está en español de España.

Este archivo es para quien vaya a **modificar** el Estudio (otra sesión de
Claude Code o su "informático favorito"). Lo que ve la persona está en
la guía de su perfil (`estudio/guia.md`); las instrucciones de Claude como tutora, en
`claude/CLAUDE.md`.

> Las versiones 1.x que se citan son las de su antecesor, hecho para una sola
> persona, del que aún se leen los datos. TermStudy numera desde la 0.1.0.

## Aislamiento (fase 1, hecho)

Nada de TermStudy pisa al usuario: todo vive en `~/.local/share/termstudy/`
(`bin/` scripts + envolturas, `opt/` binarios reales, `config/`, `claude/`
= `CLAUDE_CONFIG_DIR`, `datos/`, `cache/`, `estado/`, `copias/`, `lib/`).
- `lib/entorno.sh`: PATH del Estudio, `TERMSTUDY`, guarda las XDG del
  usuario en `TS_USUARIO_*`, `ts_real` (programa de verdad) y
  `ts_entorno_usuario`.
- `envolturas/` (se instalan en `bin/`): zellij (`ZELLIJ_CONFIG_DIR`,
  `ZELLIJ_SOCKET_DIR` propio, caché en `cache/`), yazi/ya
  (`YAZI_CONFIG_HOME`, estado en `estado/`), mado (`-config`), starship,
  claude (`CLAUDE_CONFIG_DIR`; usa el Claude Code que haya), glow,
  `ts-shell` (fish con config/historial/caché propios; su config.fish
  devuelve las XDG del usuario) y `ts-externo` (Okular, Dolphin, xdg-open
  con el entorno normal del usuario: úsalo para todo lo que no sea del
  Estudio).
- `bin/ts-ventana` abre Ghostty con `--config-default-files=false` y la
  config del Estudio; el tema se recarga solo en esa ventana.
- Nunca se cambia la shell del usuario (adiós `paso_shell`).
- Huella permitida fuera de la carpeta: `~/Estudio`, el `.desktop` y los
  iconos, `~/.local/share/fonts/termstudy`, el menú de Dolphin
  `termstudy-preguntar.desktop`, la barra de KDE y Claude Code si no
  estaba; con la app, además, sus plugins en `~/.claude`, el lanzador
  `<id>-app.desktop`, `termstudy-preguntar-app.desktop` y el script de
  Nautilus (ver «Modo app»). Lo comprueba `tools/comprobar-huella.sh
  [--superficie app]` (foto antes/después).
- Probar sin tocar el sistema: `HOME=<carpeta> TS_DESCARGAS=<caché> bash
  install.sh --prueba` (ni dnf ni la barra de KDE) y `uninstall.sh
  --prueba`. Ojo: D-Bus no se aísla con un HOME falso. El perfil a medida:
  con ese HOME y `$TS/bin` en el PATH, `TS_PERFIL_PRUEBA=1 ts-perfil
  instalar`.

## Plataformas (fase 3, en curso)

- **Distro**: `plataformas/distro/{fedora,arch}.sh` (Arch cubre CachyOS y
  demás derivadas por `ID_LIKE`). Traducen nombres genéricos de paquete
  (`distro_nombre_paquete`) e instalan; lo que no está en los repositorios
  (Rio en Fedora, cbonsai en Arch → AUR) se avisa. El perfil pide extras
  con `[sistema] paquetes`.
- **Escritorio**: `ts-dialogo` (kdialog en KDE, zenity en los demás),
  `ts-notificar`, `ts-papelera` (gio → kioclient → trash-put; nunca
  borra). Anclar a la barra y el menú de Dolphin siguen siendo de KDE.
  GNOME: solo lo básico y SIN PROBAR.
- **Terminal**: `install.sh --terminal ghostty|rio` (se recuerda en
  `datos/terminal`); `ts-ventana` abre el elegido. Rio usa
  `RIO_CONFIG_HOME=$TS/config/rio`, temas generados en `config/rio/temas/`
  y `ts-tema` copia el elegido en `themes/estudio-{claro,oscuro}.toml`
  (tema adaptativo). Pendiente del spike: clics del mod en Rio + Zellij,
  app-id en Wayland (Rio no documenta cómo fijarlo), emojis, rendimiento
  sin GPU. Hasta entonces, Ghostty por defecto.
- `ts-tema --reaplicar` lo llama el instalador: reescribe el tema elegido
  con las paletas nuevas sin perder la elección.
- Pruebas: `tools/prueba-contenedor.sh` (instalación completa en Fedora y
  Arch limpios; necesita Docker/Podman).

## Perfil a medida con Claude (fase 4)

La base se instala con `perfiles/inicial` (neutro: «estudiante», guía de
inicio de sesión) y la persona prepara su perfil hablando con Claude:
- `install.sh` copia la base (sin `.git`, `vendor`, `perfil/`) a
  `$TS/base` (`paso_base`): con ella se reinstala sin el repo descargado.
  Con el perfil `inicial` deja `datos/perfil-pendiente`; con otro, lo quita.
- `ts-claude` (🏡 General): con `perfil-pendiente`, `claude --continue ||
  claude "/mi-estudio"`; con `tour-pendiente` (lo deja `ts-perfil
  instalar` si venía de `inicial`), `claude "/tour"` una vez.
- `/mi-estudio` (Sonnet): entrevista de una pregunta cada vez, con
  AskUserQuestion; apunta todo en `$TS/perfil/encargo.md` (y lo que tiene
  valor fijo, con `ts-perfil poner`) (plantilla junto
  a la skill), diseña `temas.toml` con la persona (`ts-perfil muestrario`
  → HTML en el navegador, `ts-tema --probar TOML ID [claro|oscuro]` en la
  propia ventana, `--deshacer`), elige el sonido (`ts-perfil sonido`) y crea
  las carpetas de asignaturas (`.emoji`). Después llama a
  `/construir-estudio` (`context: fork`, Opus), que hace `ts-perfil
  montar` y solo lo creativo (persona, estilo, verbos, datos, iconos, Rincón
  y `share/rincon-ayuda.md`, skills), lo prueba y devuelve un resumen; elige icono, `ts-perfil
  instalar` y `ts-perfil reiniciar`. «🪪 Mi Estudio» (en «➕ Más») la
  reabre para cambios.
- `ts-perfil` (una sola orden con permiso en `settings.json`): `entorno`,
  `carpeta`, `comprobar`, `poner` (`seccion.clave=valor…` en perfil.toml,
  validado con `cargar`: si uno no vale, ninguno), `montar` (lo mecánico
  del perfil: nombre e icono, guía, `mi-estudio` en `mas`, emojis de ejemplo
  desde `~/Estudio/*/.emoji`, comandos del día con una asignatura suya,
  sonido; y lista lo creativo que falta), `emoji`, `sellar`, `icono`, `sonido`,
  `muestrario`, `probar` (programa en un pty con `script` + `timeout`: ✓ si
  sigue vivo y sin traceback), `copia`, `instalar` (`install.sh --perfil
  $TS/perfil </dev/null`, registro en `cache/instalar-perfil.log`;
  `TS_PERFIL_PRUEBA=1` añade `--prueba`), `reiniciar`. Todo va en `main`:
  el instalador lo sustituye mientras se ejecuta.
- `ts-sistema estado|instalar|pip`: paquetes con nombre genérico por el
  adaptador (`distro_estado`, `distro_faltan`), solo repositorios
  configurados; contraseña con `SUDO_ASKPASS=ts-contrasena` (kdialog/zenity
  `--password` vía `ts-dialogo contrasena`); Claude nunca usa `sudo`. pip
  con versión exacta en `opt/python` (`--system-site-packages`), que usa
  `ts-python`; el perfil lo pide en `[sistema] pip` (`paso_python`).
- `install.sh` solo pide la contraseña si falta algún paquete
  (`distro_faltan`), con ventanita si no hay terminal (`preparar_sudo`).
  `--estrenar` (automático al pasar de `inicial` a otro): retira
  `datos/tema` a la copia y `fusionar_settings` no respeta modelo/esfuerzo.
- El hook de permisos deja escribir sin preguntar en `$TS/perfil/`.
- `tools/perfil.py` valida emojis (`problema_emoji`: VS16, combinados,
  estrechos; con `--asignatura`, los de las pestañas fijas), los seis
  tamaños del icono y que exista el estilo que nombra `[claude] estilo`.
- `recetas/` (no es capa; va en la copia de la base): Rincón `jardin.py`
  y `arcade.py` (curses, solo ANSI, ratón, probados con `ts-perfil
  probar`) e `iconos/brote.toml`. Generadores: `tools/icono.py --desde`
  (PNG + logo de fastfetch en medios bloques ANSI de 16 columnas),
  `tools/campanita.py --sonido`, `tools/muestrario.py`.
- `persona.trato` (femenino/masculino/neutro) en `persona.md`; los textos
  de la base van sin marca de género.

## Windows nativo (fase 5, primera versión)

Sin WSL ni administrador (detalles en `docs/windows.md`):
- `Instalar TermStudy.cmd` → `plataformas/windows/instalar.ps1` (baja el
  Python propio, python-build-standalone fijado) → `instalar.py` (lo de
  `install.sh`: descargas con sha256, `requisitos.txt` con hashes, fuentes
  del usuario, configs, `$TS/base`, Claude Code, mod, menú Inicio, menú
  contextual y desinstalar en HKCU, manifiesto). Misma estructura en
  `~/.local/share/termstudy`. `desinstalar.py` se copia a un temporal.
- `tools/perfil.py preparar … --plataforma windows` pone
  `plataformas/windows/capa/` encima de la base (su `settings.json` suma
  listas): los `ts-*` de bash portados a Python con el mismo nombre y
  `lib/ts_windows.py`; configs de Zellij (PowerShell), yazi (openers de
  Windows, reglas por extensión) y PowerShell (`perfil.ps1`, con BOM: PS 5.1
  lee sin BOM como ANSI); ayuda 08/10/11 y comandos del día de PowerShell.
- En `bin/` de Windows solo van programas de Python + su atajo `.cmd`.
  Poppler (`paso_poppler`) va en `opt/poppler`, al final del PATH: Claude Code
  lanza `pdftoppm` sin shell (un `.cmd` no vale) y sus DLL no tapan otras.
  `ts-layout` reescribe `command="ts-…"` como el Python propio + el script, y
  🐌 Terminal como `ts-shell`. Los scripts de Python de la base se lanzan
  entre sí con el Python propio en Windows (`os.name == "nt"`), sin `pkill`,
  `systemd-run` ni `SIGWINCH`.
- El mod no usa shell: `$.env.get` (OS, HOME/USERPROFILE, TERMSTUDY),
  `$.process.run` por argv (`ejecutar`, `zellij`), fecha en JS, skills con
  `$.fs.list`, campanita con winsound. `@PY@` (Python de los hooks) se
  sustituye al instalar como `@TS@`. Los textos para Claude borran con
  `ts-papelera`.
- CI `windows`: instalación real, perfil a medida con `ts-perfil instalar`
  y desinstalación. Sin pantalla: los clics, Rio y Zellij se prueban a mano
  (lista en `docs/windows.md`).

## Modo app (app de escritorio de Claude, en curso)

La única excepción al aislamiento: en la app los plugins van en `~/.claude`
(ámbito de usuario).
- Un solo mod, `plugins/termstudy`: `register.tsx` reparte los hooks que
  tienen las dos superficies; `comun.ts` (entorno, pomodoro en
  `datos/rincon-compartido.json`, reloj, botones), `terminal.tsx` y
  `app.tsx`. Modo **terminal** si `CLAUDE_CONFIG_DIR` es `$TS/claude` (lo pone
  la envoltura); **app** si `CLAUDE_CODE_ENTRYPOINT=claude-desktop`, que solo
  actúa con la carpeta de la sesión dentro de `~/Estudio` (también por la ruta
  real si hay enlaces; sin distinguir mayúsculas en Windows), salvo el tema;
  **ajena** en cualquier otro Claude Code con `~/.claude` (el de terminal de la
  persona): no hace nada, salvo dejar fuera `termstudy-estudio`.
- `plugins/termstudy-estudio`: en el repo solo manifiesto y README; `tools/
  perfil.py` copia ahí `claude/skills` y `claude/output-styles` del escenario.
  Instalado activado; el mod lo rechaza con `plugin.register` fuera de
  `~/Estudio` y, por si se registrara antes, lo oculta (`command.describe`) y
  niega sus skills (`tool.check`).
- En `~/Estudio`, `settings.read` (solo la lectura sin `source`) pone
  `outputStyle`, `language` y `spinnerVerbs`; `prompt.compose`, la persona
  (`claude/app/CLAUDE.md` → `hooks/app-perfil.ts`, generado); `$.env.set`,
  `$TS/bin` en el `PATH`. Los permisos NO van por `settings.read` (el motor no
  los aplica, medido); la protección va por `tool.check`.
- **Instalación** (`install.sh --superficie terminal|app|ambas`, guardada en
  `datos/superficie`; `con_terminal`/`con_app`): en app no van los pasos
  `binarios`, `fuentes`, `claude`, `claude_config` ni `mod`, ni lo de terminal
  de `configs` (`configs_terminal`). `paso_mod_app` copia `plugins/` a
  `datos/plugins-app` (versión `VERSION+hash` en los dos) y los registra en
  `~/.claude` con `lib/claude-app.sh`, siempre con `env -u CLAUDE_CONFIG_DIR`:
  `claude_app_buscar` (el CLI ≥ 2.1.345 o el que trae la app,
  `~/.config/Claude/claude-code/<versión>/<hash>/claude`; si no hay, el
  oficial `CLAUDE_VERSION_APP`). Si el marketplace «termstudy» apunta a otra
  carpeta, lo sustituye, y al final comprueba que los dos quedan activados y
  leídos de `plugins-app` y en la versión que toca. Al volver a `terminal`
  (o si el marketplace de `~/.claude` es su `plugins-app`), `quitar_mod_app`
  y `uninstall.sh` usan `claude_app_quitar`, que no toca un «termstudy» de
  otra carpeta; si no puede quitarlos, `plugins-app` se queda (sin ella
  quedarían rotos en todo Claude Code). En app, el `settings.json` de la
  terminal (`$TS/claude`) se conserva para cuando vuelva. `datos/superficie`
  se guarda solo al acabar bien una instalación completa (`--solo` no la
  cambia).
- **`ts-app`** (`bin/`, Python sin dependencias, Linux y Windows): `abrir
  [carpeta]` y `preguntar rutas…`. Al empezar cada sesión del Estudio, el
  Gestor (`cola-app.ts`) deja `<id>\t<ms>` en `datos/sesiones/<cola>.txt`
  (`CLAUDE_CODE_HOST_SESSION_ID`, `local_…`; temporal + `$.fs.rename`, que es
  de un paso: `$.fs.write` no) y lo renueva cada 15 s mientras el puntero sea
  suyo. `abrir` retoma esa sesión con
  `claude://code/continue?session=…` si el registro de la app
  (`~/.config/Claude/claude-code-sessions/*/*/local_….json`) la tiene sin
  archivar; `preguntar`, solo si además el latido es de hace menos de 45 s
  (su Gestor está en marcha): cada envío es un archivo
  `datos/adjuntar-app/<cola>/<ms>-<pid>.txt` (una ruta por línea; temporal +
  `os.replace`), que solo recoge la sesión apuntada y retira cuando entró en
  el cuadro (caduca a los 10 min). Si no, `claude://code/new?folder=…` con `q=` el texto de los
  archivos; al abrir con el perfil por estrenar, la sesión de `_general` si
  sigue viva o, si no, una nueva con `/termstudy-estudio:mi-estudio`). Las
  rutas van como llegan (sin seguir enlaces), como las mira el Gestor. Sin medir aún: si `code/continue` arranca una sesión parada sin
  mandar un mensaje (por eso el latido). Lanzador `<id>.desktop` (o
  `<id>-app.desktop` con `ambas`), Dolphin `termstudy-preguntar-app.desktop`
  y Nautilus `scripts/Preguntar a Claude`, con `@APP_SUFIJO@` (lo pone
  `poner_app`).
- Probar la instalación: `HOME=$(mktemp -d) bash install.sh --prueba
  --superficie app --perfil perfiles/inicial` (registra con el `claude` real en
  el `~/.claude` de prueba), `tools/comprobar-huella.sh --superficie app`,
  `uninstall.sh --prueba --si`, `python3 -I tools/pruebas/ts-app.py` y
  `tools/pruebas/plugins-app.py instalados|quitados` (con `CLAUDE=<ruta>` si
  no es `~/.local/bin/claude`); en la CI, `instalacion-app` (instala,
  reinstala, deja la app y vuelve, y desinstala).
- Reglas del escáner de `claude plugin validate`: un evento sin matcher, una
  sola vez por plugin; `read`/`update` solo de un `atom` declarado en el mismo
  archivo (cada archivo declara los suyos con los valores de partida de
  `comun.ts`); `$` solo se pasa a funciones declaradas (`function`), no a
  flechas importadas; nunca una variable llamada `h` (tapa la de JSX).
- Dónde va cada cosa en la app (probado a mano): el tema pinta toda la
  app, así que 🎨 sale en todas sus sesiones, en el pie junto al modelo
  (`SessionMode`), con el botón del Gestor delante en las del Estudio (texto
  `size="body"`: el del pie es pequeño). El pomodoro va en la franja
  (`AbovePrompt`) a la derecha, en un hueco de ancho fijo que está siempre, y
  ↻ delante del dato: nada se mueve. En `SessionMode` la app pinta los
  botones antes que los textos y pone al final lo que aparece después;
  `PromptHint` sale en una línea bajo el pie; la parte izquierda del pie
  (carpeta, «Local») no admite mods.
- **Temas con dibujo**: `escena = "<nombre>"` en `temas.toml` pasa a
  `temas.json`, y el mod pone ese SVG de fondo (`Backdrop`) con los mensajes en
  tarjetas opacas. Los dibujos se registran en `hooks/escenas.ts`; el cerezo lo
  genera `tools/escena-cerezo.py`. Límite del motor: 131 072 caracteres, sin
  imágenes ni tipografías. Si la app rechaza el tema, se reintenta sin tarjetas
  y luego solo con los colores. Lo comprueba `tools/pruebas/escenas.py`.
- Probar: `python3 tools/perfil.py preparar <perfil> <escenario>` y, sobre
  `<escenario>/plugins/termstudy`, `claude plugin validate` (también revisa
  los tipos de todos los archivos) y `claude plugin test` (`tests/`: app
  dentro y fuera de `~/Estudio`, Windows, terminal y «ajena»).
  `settings.read` y `plugin.register` no se pueden lanzar desde un test:
  `ajustesDelEstudio` se prueba como función y lo demás, en sesiones nuevas
  (`claude -p` con el plugin instalado; el `CLAUDE_CODE_ENTRYPOINT` lo hereda
  de la app) y en la app.
- **Procesos de repuesto de la app**: para abrir rápido, la app arranca Claude
  Code de antemano en `~/.claude/spares/spare-…` y le da la carpeta de la
  sesión al reclamarlo («spare … claimed» en `~/.config/Claude/logs/main.log`).
  `session.start` y `plugin.register` llegan con esa carpeta temporal: el
  entorno queda `provisional` (se recalcula en cada `situar`; `esRepuesto` solo
  mira `spares/` bajo `~/.claude` o `CLAUDE_CONFIG_DIR`), `termstudy-estudio` se
  admite y lo juzga la segunda capa, y `arrancarApp` arranca la parte de la app
  en el primer dibujo de la franja o, como tarde, en el primer mensaje
  (`prompt.compose`): al reclamarlo NO llega `CwdChanged`;
  al salir de provisional se piden de nuevo `ui.render`, `command.describe` y
  `prompt.attachment` (`$.ui.invalidate`). Se prueba sin la app y con Claude
  Code de verdad: `tools/pruebas/repuesto-app.py` (HOME de pruebas; en la CI).
- Dentro/fuera, cola y asignatura se deciden por la **raíz** de la sesión
  (`$.session.root()`), que un `cd` del shell no mueve (un `/cd` o la app sí);
  `entorno.cwd` sigue la carpeta actual para las rutas relativas de la
  protección. `CwdChanged` → `resituar`: solo recalcula si cambió la raíz.
- Segunda capa de `termstudy-estudio` fuera del Estudio (la única en las
  sesiones de repuesto): `command.describe` lo esconde del menú, `tool.check`
  niega la herramienta Skill, `skill.prompt` cambia el texto de la skill
  escrita entera por un aviso y `prompt.attachment` (`skill_listing`) la quita
  de la lista que ve el modelo.
- Enlaces externos (medido): `code/new?folder=…` lleva `src=external` y la app
  pide confiar en la carpeta cada vez; `q=` se escribe en el cuadro (también si
  empieza por `/`) con el aviso «Ten cuidado antes de ejecutar este prompt».
  `code/continue` no pregunta.
- Avisos internos del mod con `$.ui.log(…, { to: 'debug' })`: sin eso salen en
  la conversación. En `tool.call`, siempre con matcher (ver `terminal.tsx`).

## Migración propia del perfil (capa `instalar/`)

Un perfil puede traer `instalar/migrar.sh`, que define `perfil_migrar`
(p. ej. para pasar a TermStudy una instalación anterior hecha a mano).
`paso_migrar` (en `PASOS`, tras comprobar) lo carga con `source` desde el
escenario y lo llama; sin ese archivo no hace nada. Dentro disponen de
`paso ok aviso fallo ts_real` y de `DIR SRC TS DATOS BACKUP BIN`. La capa
`instalar` solo vive en el escenario: no se copia a la instalación. Lo
retirado debe ir a `copias/<fecha>/`, nunca borrarse. Las pruebas de una
migración van con su perfil.

## Principios (no romperlos)

1. **Todo con el ratón** y sin jerga. Nada de diálogos en inglés que se puedan
   evitar.
2. **Sus apuntes son sagrados**: crear es libre; modificar o borrar siempre
   pregunta, explica el porqué, deja copia en `~/Estudio/.copias/` y borra con
   `gio trash` (Papelera). Nunca `rm`.
3. **Paleta por convención ANSI**: solo Ghostty define colores reales
   (un tema oscuro y otro claro por perfil, que cambian solos con KDE).
   Todo lo demás usa los 16 colores ANSI. En ambos temas el **color 0
   ("negro") es el tono del fondo y el 7/15 ("blanco") el del texto**, como
   Gruvbox Light. Así cualquier app que pinte "blanco sobre negro" se ve bien
   en claro y en oscuro. No metas colores hex fuera de los temas de Ghostty
   (salvo el pixel art).
4. **Versiones fijadas con sha256** en `install.sh`. Para actualizar algo, baja
   la versión nueva, comprueba su checksum y pruébala antes de cambiarla.
5. Instalador **idempotente**, **aislado** y con copias: no escribe fuera de
   `~/.local/share/termstudy` salvo la huella permitida; si alguna vez pisa
   algo, el original se guarda una vez en `termstudy/copias/originales/`
   (lo que restaura `uninstall.sh`).

## Mapa del paquete

```
install.sh / uninstall.sh   Instalador por pasos (--solo, --prueba, --perfil, --terminal, --superficie, --estrenar) y desinstalador (--todo, --si)
README.md, TERCEROS.md      Para quien lo usa o lo publica; CHANGELOG.md con «Para perfiles»
docs/, PROMPT-INSTALAR.md   Guía de Google Drive (rclone); instalación guiada por Claude Code
.github/workflows/          CI: perfiles, sintaxis, Repaso sin pantalla, instalación de prueba
defectos/perfil.toml        CONTRATO del perfil (esquema 1): todas las claves y sus valores
defectos/temas.toml         Temas de la base (si el perfil no trae los suyos)
perfiles/                   inicial/ (neutro, el de serie), ejemplo/ (de partida a mano); README
recetas/                    Rincón (jardin.py, arcade.py) e iconos para perfiles; no es capa
tools/perfil.py             Monta el escenario (base + perfil + marcadores) que se instala
tools/temas.py, icono.py    Generadores (temas desde TOML, icono y logo desde un dibujo)
tools/muestrario.py         HTML con los temas (con iconos y fondos) para elegir en el navegador
tools/fondo.py              Imagen de fondo desde una receta TOML (recetas/fondos/)
tools/foto.py               Imagen de fondo desde una foto de la persona (PNG/JPEG)
tools/comprobar-huella.sh   ¿Toca algo del usuario fuera de lo permitido?
tools/prueba-contenedor.sh  Instalación completa en contenedores Fedora/Arch
tools/publicar-version.sh   Publica una versión firmada (beta y después estable)
tools/publicar.sh           Copia limpia SIN historial para GitHub (comprueba palabras prohibidas, ELF, >5 MB)
plataformas/distro/         Adaptadores de paquetes (fedora.sh, arch.sh)
plataformas/windows/        Instalador de Windows (cmd → ps1 → instalar.py), desinstalar.py,
                            requisitos.txt y capa/ (lo que cambia en Windows)
Instalar TermStudy.cmd      Doble clic en Windows
lib/entorno.sh              Entorno aislado (ver arriba)
lib/ts_repaso.py            Datos del Repaso sin pantalla (claves, cajas, casillas): repasar y ts-progreso
lib/claude-app.sh           Qué claude registra los plugins de la app y cómo se miran y se quitan
envolturas/                 zellij, yazi, ya, mado, starship, claude, glow, ts-shell, ts-externo, ts-python
bin/                        ts-ventana (abre el terminal), ts-estudio (sesión), ts-layout,
                            ts-claude, ts-apuntes, ts-leer, ts-archivos, ts-pdf, ts-repaso,
                            repasar, ts-pestana, ts-preguntar, ts-nueva-asignatura,
                            ts-quitar-asignatura, ts-reiniciar, ts-ayuda, ts-tema, ts-botones,
                            ts-proximo, ts-reloj (Rincón por defecto), ts-perfil,
                            ts-sistema, ts-contrasena, ts-actualizar,
                            ts-app (lanzador de la app), ts-abrir (abre lo de
                            ~/Estudio o una web), ts-progreso (cómo va, para Claude; solo lee),
                            ts-video (monta y revisa los vídeos de /video)
claude/                     CLAUDE.md (plantilla: incluye claude/persona.md), app/CLAUDE.md
                            (variante para la app), persona.md, estudiar.md (cómo usa el material y
                            enseña) y donde.md (dónde se ve cada cosa; otro en app/): incluidos en los
                            dos CLAUDE.md, y las skills remiten a ellos (perfil.py los añade si faltan),
                            settings.json (se FUSIONA), output-styles/estudio.md,
                            themes/termstudy.json, skills/<18 skills: mi-estudio,
                            construir-estudio y tour incluidas>, termstudy/ (hooks)
config/                     ghostty, zellij (layout = PLANTILLA; rincon.kdl se incluye),
                            fish (bienvenida.fish = saludo), starship, fastfetch, yazi,
                            glow (estilo.json), mado
plugins/                    Marketplace local «termstudy»: mod «termstudy» (Gestor, terminal y app)
                            y «termstudy-estudio» (skills y estilo para la app)
share/                      datos.txt, ayuda/NN-clave.md, comandos-del-dia.txt, campanita.wav
assets/icono/               Icono por defecto (tools/icono.py)
desktop/                    app.desktop (→ <estudio.id>.desktop) y ts-preguntar.desktop; en la app,
                            app-app.desktop, ts-preguntar-app.desktop y nautilus-preguntar.sh
estudio/guia.md             Guía de bienvenida (→ ~/Estudio/<estudio.guia>)
vendor/                     tdf (no va en git: binario y fuente, AGPL)
```

## Perfiles (fase 2, hecho)

**Seguridad:** un perfil con capa `instalar/` ejecuta código al instalar; solo de quien te fíes, y revisado.

- `install.sh` elige el perfil (`--perfil`, el de la última vez guardado en
  `datos/perfil-origen`, `./perfil` de un fork, la copia del instalado en
  `datos/perfil-instalado` o `perfiles/inicial`; si había uno a medida y no
  queda ni la copia, se para) y
  `tools/perfil.py preparar` monta un **escenario** en un temporal: copia
  las capas de la base, pone encima los archivos del perfil (misma ruta =
  sustituye; `claude/settings.json` se fusiona), aplica `quitar.txt`,
  genera temas y `datos.ts`, inserta `@INCLUIR:ruta@` y sustituye los
  marcadores `@SECCION_CLAVE@` en TODO texto (scripts incluidos). Todos
  los pasos instalan desde `$SRC` (el escenario), nunca desde `$DIR`.
- Marcador de perfil desconocido = error al preparar (atrapa erratas).
  Los valores no pueden llevar comillas, `\`, `$` ni `` ` ``.
- Los nombres de las pestañas fijas NO son del perfil en el esquema 1
  (salen en demasiados textos); sí lo es el contenido del Rincón.
- Escribe en la instalación `datos/perfil.env` (P_*: lo usa
  uninstall.sh), `perfil.json` y `sobrescritos.txt` (qué archivos de la
  base sustituye el perfil, con el sha256 de la versión sustituida).
- Compatibilidad: claves nuevas siempre con valor en `defectos/perfil.toml`;
  un cambio incompatible sube `esquema` y se migra en `migrar()`.

## Cómo encaja todo

- **Lanzador** `.desktop` → `ts-ventana` (Ghostty `--class=<estudio.id>` con su config) → `ts-estudio` →
  se engancha a la sesión de Zellij `estudio` si está viva o crea una nueva con
  el layout `estudio` en `~/Estudio`. Cerrar la ventana solo "desengancha".
- **Zellij** arranca en modo `locked` (todas las teclas a Claude; Ctrl+g
  desbloquea). `ts-layout` genera `~/.cache/termstudy/estudio.kdl` desde la
  plantilla: 🏡 General, **una pestaña por carpeta de `~/Estudio`** (emoji
  por nombre o `.emoji` en la carpeta), 📚 Apuntes (yazi `ts-archivos` +
  mado `ts-apuntes` sin árbol: se le manda la tecla `b` con
  `zellij action write-chars --pane-id`), 🃏 Repaso (`ts-repaso`),
  🌿 Rincón, 🐌 Terminal. Barra de arriba: `tab-bar` nativa (clicable).
  Abajo: **zjstatus** con consejos y el aviso rojo de modo desbloqueado.
- Cada pestaña de Claude es un **proyecto** de Claude Code distinto (su
  carpeta): historial, `CLAUDE.md` y memoria propios; comparten
  `~/.claude` (skills, estilo, permisos). `ts-claude` hace
  `claude --continue || claude`; con `--nueva` arranca `/nueva-asignatura`.
- yazi: sin vista previa; `.md` → `ts-leer`, PDF → `ts-pdf`, resto →
  `xdg-open`. El panel derecho (`ts-apuntes`) es un **visor que cambia**:
  mado para `.md` o `tdf --max-wide 1` para PDF. `ts-leer`/`ts-pdf` dejan
  la ruta en `$XDG_RUNTIME_DIR/termstudy-visor.{md,pdf}` y matan el programa que
  muestra (`termstudy-visor.pid`); el bucle abre el siguiente. El doble clic en
  un PDF abre el **visor por defecto de la persona** (`xdg-open`; Okular
  solo si no hay ninguno, y solo entonces lo instala `install.sh`); "Ver aquí" = `ts-pdf --aqui` (panel con tdf, que
  en Zellij a veces sale pixelado o mal dimensionado). Modo por defecto de
  `ts-pdf` en `~/.local/share/termstudy/visor-pdf`: `sistema`, `panel`,
  `flotante`. Clic derecho = menú de openers (incluye «Preguntar a
  Claude»).
- **Asignaturas al día**: `ts-estudio` compara las pestañas de la sesión
  viva (`query-tab-names`) con `ts-layout --nombres`; si no coinciden
  (carpeta borrada o creada por fuera, asignatura ocultada) mata la sesión y
  la monta de nuevo. Con el Estudio abierto, el mod comprueba cada 5 s que
  su carpeta existe y, si no, la franja ofrece 🔄 Reiniciar el Estudio.
  «🚮 Quitar asignatura» (`ts-quitar-asignatura`): kdialog → Papelera
  (`gio trash`) o `~/.local/share/termstudy/asignaturas-ocultas.txt` →
  `ts-reiniciar`. `ts-nueva-asignatura` desoculta, y si la pestaña es de
  una carpeta borrada, reinicia.
- **«Preguntar a Claude»** (Dolphin, yazi, 📎): `ts-preguntar` escribe las
  rutas en `~/.local/share/termstudy/adjuntar/<asignatura|_general>.txt`, salta
  a esa pestaña y notifica; el mod de esa pestaña lee su cola cada segundo y
  rellena el cuadro con `$.prompt.fill`.
- **Claude Code**: `tui: fullscreen` (necesario para los clics del mod),
  tema `custom:termstudy` (base `dark-ansi`), `model: sonnet`,
  `effortLevel: medium`, idioma español, output style "Tutora de Biología",
  spinner verbs de biología, status line propia y hook `PreToolUse`
  (`permisos-estudio.py`) para la protección de apuntes.
- **Skills** (`/resumir`, `/esquema`, `/explicar`, `/test`, `/flashcards`,
  `/glosario`, `/notebooklm`) fijan `model`/`effort` en su frontmatter:
  Sonnet para lo sistemático y Opus para explicar y examinar.
- **Mod `termstudy`, el «Gestor»** (`plugins/termstudy/hooks/register.tsx`;
  «Rincón» es solo la pestaña 🌿), una instancia por pestaña de Claude: reloj; pomodoro **compartido** entre
  pestañas vía `~/.local/share/termstudy/rincon-compartido.json` (cada latido
  lo sincroniza; la transición la hace quien la detecta primero); botones de
  skills (`$.prompt.fill('/skill ')`; qué botones, dónde y en qué orden sale de
  `datos/panel.json`, que el mod relee cada pocos segundos y escribe
  `ts-botones` desde «➕ Más → 🔧 Botones»; el instalador lo crea una vez con
  `[panel]` del perfil y las etiquetas están en `share/botones.json`), 📎 Adjuntar (kdialog), 📜 Anteriores
  (`/resume`), 🧹 Nueva (`/clear` con doble clic), ➕ Asignatura
  (`ts-nueva-asignatura`), modelo y esfuerzo (`/model`, `/effort`); marca
  ⏳/✅ la pestaña (`ts-pestana`); al terminar cada turno abre en el lector
  los `.md` que Claude escribió; franja con datos de biología + botón
  **Gestor** (con el emoji del perfil); sugerencia "¿Qué estudiamos hoy?"; campanita (`pw-play`).
- **Repaso** (`bin/repasar`, Python + Textual, pestaña 🃏): 📅 Exámenes y
  📋 Trabajos (JSON `"tipo": "examen"|"trabajo"` que escriben `/examen` y
  `/trabajo` en `<asignatura>/Organizador/`; pantalla `Plan` con casillas),
  Flashcards, Tests (JSON con `preguntas`: `opciones`/`vf`/`corta`) y
  Progreso; arriba «🌱 Hoy has repasado: …». Leitner con fechas
  (`INTERVALOS` = 0,1,3,7,14,30 días). Lo de la persona va en
  `~/.local/share/termstudy/repasador/` y **no depende de rutas**:
  `tarjetas.json` (caja por pregunta), `tests.json` (por contenido del
  test), `organizador.json` (casillas por asignatura+título y texto de la
  tarea; si Claude reescribe el plan, las tareas iguales conservan la
  marca) e `historial.json`. Los archivos por mazo de la 1.0/1.1 se
  funden una vez en `tarjetas.json` (`recuperar_progreso_antiguo`) y no se
  borran.
- **Ayuda** (`ts-ayuda`, botón ❓ de la franja, `ayuda [clave]`): índice a
  la izquierda y Markdown a la derecha, de `share/ayuda/NN-clave.md`. Con
  `--abrir`, va a 🐌 Terminal y se abre flotando (`zellij action new-pane
  --floating --close-on-exit`).
- **Temas** (`ts-tema`, botón 🎨 junto al reloj, `tema [id]`): 11 parejas
  oscuro/claro. Escribe `~/.config/ghostty/tema`, que la config de Ghostty
  incluye con `config-file = ?tema` (así actualizar no pisa la elección) y
  manda `SIGUSR2` a Ghostty, que recarga al momento.
- **Imagen de fondo** (opcional, apagada de serie; `/fondo`, `ts-tema
  --fondo`): `tools/fondo.py` pinta PNG 960×540 desde una receta TOML con
  papeles de la paleta (`recetas/fondos/`), y corrige cada color para que
  texto y ANSI que hoy se leen sigan a ≥ 4,5:1 (los que no llegaban, igual).
  Por eso en los temas oscuros con algún gris justo solo puede oscurecer
  (`sombra`). La imagen de la persona va igual (`tools/foto.py`): `importar`
  la recorta, reduce y suaviza (nunca se copia el original) y `pintar_foto`
  da un PNG por modo dentro de los mismos límites; solo se leen rutas de
  `~/Estudio`, `$TS`, las recetas de la base, Descargas e Imágenes. Lo
  elegido va en `datos/fondo.json` + `datos/fondo/` (el nombre lleva un
  resumen del contenido; dañado, como si no existiera); los PNG, en
  `cache/fondo/`, igual (los terminales cachean por ruta). Ghostty: la imagen
  va en copias de los temas (`themes/fondo-{claro,oscuro}`). Rio: línea en
  `[window]` (se valida con `tomllib`; al quitarla la config queda como
  estaba) y los dos temas adaptativos fijos al modo de apertura (no cambia la
  imagen en caliente). Elegir tema descarta la prueba. `[fondo] receta` del
  perfil = el de partida; al estrenar perfil se retira lo elegido.
  `tools/pruebas/fondo.py`.
- **Buscador** en 📚 Apuntes: botones 🔎 Buscar (fd) · 🔍 En apuntes (rg) ·
  🏡 Estudio en la cabecera de yazi (`Header:children_add` + `Header:click`
  en `init.lua`) y Ctrl+F / Ctrl+T en `keymap.toml`.
- **Próximo examen en el panel**: opcional, lo pregunta el instalador
  (`~/.local/share/termstudy/panel-examen` = `si`/`no`); `ts-proximo`.

## Regenerar lo generado

```bash
# los generadores propios de un perfil viven en su carpeta tools/
python3 tools/icono.py                # icono por defecto → assets/icono/termstudy-*.png
python3 tools/campanita.py            # share/campanita.wav
python3 tools/escena-cerezo.py        # fondo del tema 💮 → plugins/termstudy/hooks/escena-cerezo.ts
```
Los temas de Ghostty, `temas.json` y `hooks/datos.ts` ya no se guardan:
los genera `tools/perfil.py` en cada instalación desde el perfil.

## Actualizaciones

`install.sh` sirve para instalar y para actualizar: apunta en el manifiesto
todo lo que pone (`apuntar`) y, al final de una instalación completa,
`limpiar_obsoletos` retira lo que estaba en el manifiesto y esta versión ya
no instala (restaurando el original del usuario si existía). Sube
`VERSION` en cada entrega. Si añades un archivo nuevo, instálalo con
`poner`/`poner_dir`/`apuntar` para que entre en el manifiesto.

**Una actualización nunca borra ni pisa nada de lo de la persona**:
- lo retirado va a `~/.termstudy-backup/<fecha>/retirado/`, no se borra;
- `fusionar_settings` respeta el `model` y el `effortLevel` que ya tenga;
- `paso_ordenar` migra la estructura de la 1.0 (`<asig>/Claude/…`) moviendo
  sin pisar, con los duplicados idénticos a la copia, preguntando antes;
- el desinstalador guarda el progreso del Repaso en las copias.
Si cambia la estructura de carpetas o el formato de datos, la versión
nueva debe migrarlo sola (y probarse desde la 1.0 y desde la anterior).

### Actualizarse solo (`ts-actualizar`, Linux)

- `mirar` (como mucho una vez al día) deja en `datos/novedad.json` la versión
  más alta de GitHub que traiga `termstudy-X.Y.Z.zip` y su `.zip.sig`; las
  pre-release, solo con `datos/canal` = `beta`. `estado` lo da en JSON, con la
  fase de `datos/actualizacion.json` (`a-medias` si se cortó).
- `instalar` se relanza con `systemd-run --user`, fuera de Zellij; comprueba la
  firma (`ssh-keygen -Y verify` con `lib/firmantes`) y que la versión del zip
  sea la anunciada, guarda la actual en `$TS/anterior` (`base/` y, en
  `instalado/`, lo que no sale de ella: `opt/`, fuentes, zjstatus y
  `claude/settings.json`) y ejecuta `install.sh --actualizar`. Si falla, repone
  lo guardado e instala `anterior/base`, sin necesitar internet. `volver` hace
  lo mismo a mano. Registro: `cache/actualizar.log`.
- `datos/actualizacion-a-medias` existe desde que empieza un instalador hasta
  que uno acaba bien (lleva su PID y la versión; `install.sh` a mano la pone al cambiar de
  versión). Eso, o que la base y `datos/version` no coincidan, es lo que dice si
  hay que repetir o volver (`mezclada`), y entonces `anterior/` no se toca. La
  fase de `actualizacion.json` es solo para enseñarla.
- `--actualizar` instala el perfil de `datos/perfil-instalado`, no el de su
  carpeta, y no descarga lo que ya está entero (`datos/descargado/`). No quites
  esa opción: la usa la versión que ya está instalada.
- `install.sh` a mano toma el mismo candado (`datos/actualizar.lock`). El origen
  y la copia del perfil se apuntan juntos y solo si la instalación acaba bien.
- `ventanita` (la abre el Gestor) enseña las novedades con `ts-dialogo opciones`
  y lanza lo que se elija; `al-abrir` lo llama `ts-estudio` antes de Zellij:
  espera a la que esté en marcha y, con `datos/actualizar` = `solo`, instala la
  pendiente si `install.sh --faltan` no sale con 10 (haría falta la contraseña).
  Una que ya falló no se repite sola, y sin internet no insiste en una hora. Los
  avisos, con `ts-notificar`. `ts-estudio` apunta en `estado/sesion-version` con
  qué versión se abrió la sesión: si ya es otra, no hay ⏳ ni otra ventana (`zellij
  action list-clients`), la monta de nuevo.
- **Nunca se reinicia el Estudio sin que la persona lo pulse** (decidido al probar
  la 0.6.1). Con `--ofrecer-reinicio`, ya sin el candado, `ts-notificar --botones`
  pregunta cuando no hay ⏳: un aviso y no una ventanita, que quitaría el teclado a
  quien escribe. El botón del Gestor está todo el tiempo; sin ventana abierta no se
  pregunta, porque la versión se estrena al abrir.
- Las notas de GitHub no van firmadas: `estado` (que lee Claude) no las da y la
  ventanita les quita formato y enlaces.
- En el Gestor (`hooks/actualizar.tsx`, terminal y app): llama a `mirar` al
  empezar y cada hora, y a `estado` cada minuto (cada 5 s si está en marcha). Solo
  sale si hay algo que decir; si la versión instalada no es la del principio de la
  sesión, falta reiniciar. En Windows, nada.
- **Publicar una versión**: quitar «(en preparación)» del CHANGELOG y, con `main`
  en verde, `tools/publicar-version.sh preparar` (firma: pide la contraseña, en
  una terminal), `… beta` y, cuando esté probada, `… estable X.Y.Z`. Las notas son
  su apartado del CHANGELOG: la ventanita enseña lo que va en negrita al principio
  de cada punto, hasta «Para perfiles».
- La clave privada nunca va en el repositorio ni en GitHub. Para cambiarla, la
  pública nueva se añade a `lib/firmantes` en una versión firmada con la vieja.
- Pruebas: `python3 -I tools/pruebas/actualizar.py` y, sobre un HOME ya
  instalado con `--prueba`, `… --instalado <HOME>`.

## Probar cambios

- Rápido, en el propio equipo: `bash install.sh --solo configs` (o `mod`,
  `claude_config`…) y reiniciar la sesión:
  `zellij kill-session estudio; zellij delete-session estudio` y abrir el icono.
- Mod: `claude plugin validate plugins/termstudy` y, si hay Node,
  comprobar tipos con `tsc` usando el `tsconfig` de la cabecera de
  `.claude-plugin/types/claude-code/index.d.ts` (TypeScript ≥ 5.4).
- En una VM Hyper-V con Fedora 44 KDE se puede probar sincronizando por SSH
  (`tar | ssh`) y capturando pantalla con `spectacle -b -n -f -o`. Hyper-V no
  emula audio: la campanita solo se oye en hardware real.

## Trampas ya resueltas (no las reintroduzcas)

- **El lector (mado) y glow petan con cualquier bloque de código** si el
  estilo (`config/glow/estilo.json`) lleva `code_block.chroma` con colores
  ANSI («3», «bg:1»): glamour v1.0.0 se los pasa tal cual a chroma, que solo
  acepta `#rrggbb`, y hace panic (además deja un mutex cogido). Por eso el
  estilo no tiene `chroma` (sin resaltado de sintaxis, pero respeta la
  paleta ANSI). Lo vigila la CI.

- **Caché del mod**: Claude Code no recachea un plugin con la misma versión.
  `paso_mod` escribe en la copia instalada la versión `VERSION+<hash del
  contenido>` y hace `claude plugin update`; la caché vieja queda marcada como
  huérfana y Claude la limpia solo. No fijes la versión a mano en `plugin.json`
  esperando que refresque.

- **CRLF**: generar archivos desde Windows con `newline="\n"`; un `\r` en las
  setas descolocaba fastfetch.
- **Zellij 0.45**: con `--session`, `--layout` AÑADE pestañas a una sesión
  existente; para crear, `--new-session-with-layout`.
- **cbonsai** con locale español rechaza `0.04`: se lanza con `LC_NUMERIC=C`.
- **yazi** a veces arranca sin tamaño de panel → `ts-archivos` espera.
- yazi por defecto abre carpetas con `$EDITOR` y el clic izquierdo solo
  selecciona: lo cambian `init.lua` y el plugin `ts-entrar`.
- **Mod**: los `atom` necesitan literales en `plugin`/`key`; `$.audio.play`
  no suena en Linux (por eso `pw-play` con `$.process.run`); los clics solo
  llegan con `tui: fullscreen`; el fondo del panel se controla con el token
  `composerSidebarBackground` del tema.
- **zjstatus** pide permisos en cada pestaña: se preconceden en
  `~/.cache/zellij/permissions.kdl`.
  La clave es la ruta del `.wasm` tal cual; en KDL `\` es escape, así que en
  Windows va con `/` (con `\` Zellij descarta el archivo y vuelve a pedirlo).
- **Tema de Zellij**: con el formato antiguo (`fg`, `bg`…) las pestañas sin
  elegir se pintan con el color del texto de fondo (bloques grises). Va en el
  formato nuevo (`ribbon_selected`…) con índices ANSI; la elegida en el 4.
- **Anclar a la barra de KDE**: sin `launchers` guardados, KDE usa los de por
  defecto; hay que partir de ellos o se borran.
- **Emojis**: algunos se pintan estrechos y se montan sobre el texto (🕷, ⚠,
  🗂, 🖱, cualquiera con VS16). Usar los de presentación emoji por defecto
  (🦂, 🚨, 📂…).
- **mado** no puede arrancar sin su árbol: `ts-apuntes` le manda la tecla
  `b` a su propio panel (`$ZELLIJ_PANE_ID`) tras arrancar.
- Emojis de pestañas: no repetir los fijos (🏡 📚 🃏 🌿 🐌) en asignaturas
  (por eso Micología 🍄 ≠ General 🏡 y Botánica 🌻 ≠ Rincón 🌿).
- El instalador solo copia **archivos** de `bin/` (una `__pycache__` lo rompía).
- `$.process.run` admite como mucho **10 minutos** de `timeoutMs`; con más,
  rechaza al instante (los diálogos de kdialog usan `ESPERA_MAX_MS`).
- **No cerrar pestañas de Zellij desde dentro** (p. ej. un botón del mod que
  hace `zellij action close-tab-by-id` de su propia pestaña): en una prueba
  coincidió con la muerte de varios paneles y un segfault del servidor de
  Zellij 0.45.1. «Quitar asignatura» por eso **reinicia la sesión entera**
  (`ts-reiniciar`) en vez de cerrar la pestaña.
- Un proceso lanzado desde un panel de Zellij con `setsid … &` **muere al
  cerrarse el panel** antes de ejecutarse. Para trabajo que debe sobrevivir
  (reiniciar el Estudio, abrirlo desde Dolphin) usar `systemd-run --user`.
  `gtk-launch` no abre el Estudio desde esos contextos: lanzar Ghostty
  directamente (`ts-ventana`).
- El «BASE» verde arriba a la derecha en 📚 Apuntes, 🌿 Rincón o 🐌 Terminal
  es el indicador de *swap layout* de la `tab-bar` de Zellij (pestañas con
  varios paneles). Es normal; no es un modo desbloqueado.
- **mado se cae (panic de Go)**: `ts-apuntes` ya no relanza mado en bucle.
  Es caída un código de salida distinto de 0, 129, 130 y 143 (esos tres
  son el cierre a propósito por `ts-leer`/`ts-pdf`), o el texto «program
  experienced a panic» en su stderr aunque saliera con 0. Salir con `q`
  da 0 (probado): no hay heurística de tiempo. Entonces restaura el
  terminal (ratón, pegado, pantalla alternativa, cursor), manda el stderr a
  `$TS/cache/visor-errores.log` y enseña un aviso con tres opciones
  (ver el texto con `less` seguro, volver a la guía, reintentar). Las
  opciones están en las filas fijas 3, 5 y 7 (el clic vale en cualquier
  columna; la rueda y soltar se ignoran y la secuencia SGR se consume
  entera con una variable propia: `_` la pisa bash). El archivo culpable es
  `$VISOR.actual` (lo escribe `ts-leer` siempre, de forma atómica, también
  por el socket) si es más nuevo que `$VISOR.arranque`; si no, el que
  arrancó; si arrancó con la guía y llevaba >2 s, el aviso no nombra
  ninguno. Reintentar reabre ese archivo; lo demás (guía, PDF pedido) no lo
  reabre. 3 caídas en 30 s (los reintentos cuentan) cambian el texto del
  aviso. `less` va con `LESSSECURE=1` y su PID en `$VISOR.pid`, así que un
  pedido de `ts-leer`/`ts-pdf` también lo cierra. Durante el aviso
  `$VISOR.pid` es el del propio bucle, que tiene `trap 'pedido=1' TERM`
  permanente; lo que decide es si hay `$VISOR.md`/`.pdf` pendiente, no la
  señal. `$VISOR.modo` vale `error`; `$VISOR.bucle` dice que el visor está
  vivo y `ts-leer` cae a `$VISOR.md` si `mado --remote open` falla (con
  `timeout 3`). La tecla `b` solo se manda si mado sigue vivo y solo hay un
  subshell de «b» a la vez. mado no guarda estado en disco (probado con HOME
  temporal), así que no hay restauración de pestañas que limpiar.
- **Ghostty** usa Ctrl+Shift+F para su propia búsqueda: no se puede usar
  para nada del Estudio (por eso «buscar texto» en yazi es Ctrl+T).
- **Spectacle** (Plasma 6.7) no copia sola la captura: Meta+Shift+Impr
  captura una zona y abre su ventana con el botón Copiar; Meta+Shift+S solo
  abre Spectacle.
- **Google Drive con `kio-gdrive`** (Cuentas en línea de KDE) no es fiable:
  Google no autoriza la app de KDE y caduca. Se usa rclone
  (`docs/google-drive.md`), montado fuera de `~/Estudio`.
- Para probar en la VM sin ratón, `zellij action write` desde SSH no llega
  bien a las apps Textual: los clics los prueba una persona; lo
  automático, con `run_test` de Textual (`tools/pruebas/repaso.py`).
- Claude Code no permite saltarse oficialmente los diálogos de primera vez
  (login, confiar en la carpeta, auto mode): por eso están explicados en la
  guía del perfil.
- **Textual y temas claros**: sus estilos por defecto (hover/selección de
  `OptionList`, fondo de tablas y código del `Markdown`, botones de color) dan
  RGB reales (negro puro, gris) y con tema claro el texto se pierde. Las apps
  fijan en su CSS solo colores ANSI (`ansi_default`, `ansi_black`/`ansi_yellow`)
  y comprueban con `tools/pruebas/contraste.py` (Textual 4 de Fedora y 8 de Arch).
  En Textual 4 el código del Markdown no admite fondos ANSI: `ts-ayuda`
  parchea `MarkdownFence._block`.

## Versión

Claude Code se instala fijado (`CLAUDE_VERSION` en `install.sh`) y luego se
autoactualiza. Si una actualización rompe el mod (API "early access"),
valida con `claude plugin validate`, compara con los tipos nuevos en
`.claude-plugin/types/` y ajusta `register.tsx`.

1.2 · fd-find, ripgrep, wl-clipboard · Claude Code 2.1.306 (probado también con 2.1.308) · tdf 0.5.0 (de00504) · Zellij 0.45.1 · Ghostty 1.3.1 (COPR
scottames/ghostty) · Starship 1.27.0 · yazi 26.9.1 · mado 1.8.1 ·
zjstatus 0.25.0 · Nerd Fonts 3.5.1 · Fedora 44 KDE.
