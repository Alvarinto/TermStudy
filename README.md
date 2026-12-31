# TermStudy

Un entorno de estudio tranquilo y bonito alrededor de **Claude Code**, pensado
para estudiantes: no hacen falta conocimientos técnicos ni saber usar la
terminal, basta con el ratón y el explorador de archivos.

Surgió de que mi mujer por fin decidió probar a estudiar con ayuda de la IA y,
después de probar Claude, quedó encantada. Pero no se atrevía a usar Claude
Code: la terminal… no es muy *aesthetic*, que digamos. Así que me propuse
adaptar el entorno para ella. Como le funcionó genial, decidí compartirlo con
más estudiantes que quieran usar la IA para estudiar mejor, y aquí estamos.

> **Es una beta** y un proyecto personal, **no oficial**: no lo hace ni lo
> respalda Anthropic. «Claude» y «Claude Code» son suyos, y para usarlos hace
> falta una cuenta de pago (ver [Requisitos](#requisitos)). Claude puede
> equivocarse: contrasta lo importante con tus apuntes.

![Una pestaña por asignatura: Claude explica la fotosíntesis con los apuntes y, a la derecha, el Gestor con el pomodoro y los botones](docs/capturas/claude.png)

## Qué puedes hacer

- **Una pestaña por asignatura**, cada una con su Claude, sus conversaciones y
  su memoria. Se marca con ⏳ mientras trabaja y con ✅ al terminar.
- **Pedirle cosas de estudio** con un botón o escribiéndolas:

| Para… | |
|---|---|
| Entender | `/explicar`, `/video` (vídeos animados que se abren en el navegador), `/esquema`, `/resumir`, `/glosario` |
| Practicar | `/test`, `/ejercicios`, `/flashcards`, `/corregir` (tus respuestas escritas, también en foto) |
| Organizarte | `/examen` (plan de repaso día a día), `/trabajo` (por pasos), `/nueva-asignatura` |
| Tus materiales | `/digitalizar` (apuntes a mano o escaneados), `/referencia` (fuentes de confianza), `/notebooklm` |

- **Apuntes protegidos**: crear es libre; para cambiar o borrar, Claude
  pregunta antes, deja una copia y usa la Papelera.
- **🃏 Repaso** sin gastar uso de Claude: flashcards con repetición espaciada,
  tests, exámenes con su plan y trabajos con casillas. Claude puede consultar
  cómo vas para ayudarte con lo que más te cuesta.
- **📚 Apuntes**: explorador de archivos y lector al lado. También puedes usar
  **«Preguntar a Claude»** con el clic derecho en tu gestor de archivos.
- **Gestor**, el panel junto a la conversación: reloj, pomodoro compartido
  entre pestañas, botones, modelo y esfuerzo con el ratón, y datos curiosos.
- **🎨 Temas** claros y oscuros que siguen al escritorio, **🌄 fondo** opcional
  (`/fondo`: un dibujo suave o una imagen tuya) y **❓ Ayuda** de cada parte.
- **🪪 A tu medida** (`/mi-estudio`): Claude te entrevista con calma (tu
  nombre, tus asignaturas, tus colores, tu Rincón, tu icono, cómo te habla…),
  construye tu Estudio y lo reinicia ya personalizado.

| 🃏 Repaso: el plan de un examen | 📚 Apuntes: tus archivos y el lector |
|---|---|
| ![Plan de repaso de un parcial, día a día y con casillas](docs/capturas/repaso.png) | ![Explorador de archivos y un apunte sobre la fotosíntesis](docs/capturas/apuntes.png) |
| **Un vídeo de `/video`** | **🎨 Cuatro de los temas** |
| ![Fotograma de un vídeo sobre la sinapsis química](docs/capturas/video.png) | ![La misma pestaña con cuatro temas, claros y oscuros](docs/capturas/temas.png) |

## Requisitos

- Una cuenta de **Claude Pro** o superior. (Otros asistentes, [en estudio](https://github.com/Alvarinto/TermStudy/issues/2).)
- Conexión a internet.
- Uno de estos sistemas, de 64 bits (x86_64):

| Sistema | Cómo está |
|---|---|
| **Fedora** (probado en la 44) con KDE Plasma | Donde más se ha probado |
| **Arch** y derivadas (CachyOS…) con KDE Plasma | Funciona |
| **Windows 11**, o 10 desde la versión 1809 | Probado a mano en Windows 11. Sin WSL ni administrador. De momento los emojis salen sin color ([detalles](docs/windows.md)) |
| Linux con GNOME | Solo lo básico, sin probar a fondo |
| Debian, Ubuntu y derivadas; macOS | Todavía no |

## Instalar

### En Windows

1. En GitHub, **Code → Download ZIP**. Descomprímelo (clic derecho → **Extraer
   todo**).
2. Doble clic en **`Instalar TermStudy.cmd`**. Descarga unos 250 MB.
3. Abre **TermStudy** desde el menú Inicio.

El instalador no está firmado, así que Windows puede avisar: en
[`docs/windows.md`](docs/windows.md) está qué pulsar y qué se instala.

### En Linux

```bash
git clone https://github.com/Alvarinto/TermStudy.git && cd TermStudy
bash install.sh
```

Pide la contraseña de tu usuario si falta algún paquete. Después, abre el
Estudio desde su icono. Si prefieres que te guíe Claude Code, usa
[`PROMPT-INSTALAR.md`](PROMPT-INSTALAR.md).

### La primera vez

Claude Code pide iniciar sesión, en inglés: la guía de bienvenida de
`~/Estudio` explica cada pantalla. Después, en 🏡 General, arranca solo
**`/mi-estudio`** para preparar tu Estudio contigo. Se puede dejar a medias y
volver con **🪪 Mi Estudio** (en «➕ Más»), que también sirve para cambiar
cualquier cosa más adelante.

### Otras formas

**En la app de escritorio de Claude** (Linux; en preparación): con
`bash install.sh --superficie app` el Estudio va sin terminal. Su icono
abre la app en `~/Estudio` (la primera vez, con `/mi-estudio` escrito para
empezar), cada asignatura sigue en su sesión y «Preguntar a Claude» manda
los archivos a la de su asignatura. Con `--superficie ambas` tienes las
dos: el icono de siempre y otro «… en la app». Hace falta la app de
escritorio de Claude y Claude Code 2.1.345 o posterior (vale el que trae la
app; si no hay ninguno, se instala el oficial).

![El Estudio en la app de escritorio, con el tema «Cerezo y ginkgo» y el Gestor a la derecha](docs/capturas/app.png)

Opciones: `--perfil <carpeta>` (otro perfil), `--terminal rio` (Rio en vez
de Ghostty; experimental), `--superficie terminal|app|ambas` (dónde lo
usas; por defecto, la terminal), `--solo <paso>` (repetir un paso) y
`--prueba` (sin tocar el sistema, para probar en un HOME de pruebas).

## No toca nada tuyo

Todo vive en `~/.local/share/termstudy`: sus programas (Zellij, yazi…), su
configuración, **la de su Claude Code** (con `CLAUDE_CONFIG_DIR`: tu `~/.claude`
no se toca) y sus datos. Tu terminal, tu shell, tus dotfiles y tus versiones
de cada programa siguen como estaban. Fuera de esa carpeta solo pone:

| Dónde | Qué |
|---|---|
| `~/Estudio` | Tus apuntes (solo añade la guía de bienvenida) |
| `~/.local/share/applications`, `icons` | El icono del Estudio |
| `~/.local/share/fonts/termstudy` | BlexMono Nerd Font y Symbols Nerd Font |
| `~/.local/share/kio/servicemenus` | «Preguntar a Claude» en Dolphin |
| Barra de KDE | El icono anclado |
| Paquetes del sistema | Ghostty o Rio, fish, fastfetch, glow, Textual… (instalar fish **no** cambia tu shell) y Poppler, que abre los PDF por páginas para que Claude gaste menos (si no se puede instalar, el Estudio funciona igual). En **Fedora**, Ghostty viene de un repositorio externo, [scottames/ghostty](https://copr.fedorainfracloud.org/coprs/scottames/ghostty/) (COPR), que el instalador activa |
| `~/.local/bin/claude` | Solo si no tenías Claude Code |

**En la app de escritorio de Claude** hay una excepción: la app solo usa
`~/.claude`, así que sus dos plugins (`termstudy` y `termstudy-estudio`) se
registran ahí, para tu usuario. Solo actúan en las sesiones de `~/Estudio`
(salvo el tema, que la app pinta en todas: se cambia con 🎨 junto al
modelo), y además pone «Preguntar a Claude» en el clic derecho de Dolphin
(o en Scripts de Nautilus). `uninstall.sh` los quita.

`tools/comprobar-huella.sh` lo comprueba (foto de `$HOME` antes y después;
con `--superficie app`, también lo de la app).

## Hazlo tuyo: perfiles

Un perfil cambia el nombre, el tono de Claude, lo que estudias, los
colores, el icono, lo que hay en el Rincón, los botones del panel… sin
tocar el código. Lo normal es que lo prepare Claude con `/mi-estudio`; a
mano también se puede: `tools/nuevo-perfil`, edita `perfil/perfil.toml` y
`bash install.sh`, que usa `./perfil`. Está todo en
[`perfiles/README.md`](perfiles/README.md) y las claves, explicadas, en
[`defectos/perfil.toml`](defectos/perfil.toml). El que prepara Claude queda en
`~/.local/share/termstudy/perfil`.

- **En un fork**: edita solo `perfil/`. La base nunca crea esa carpeta, así
  que `git pull` de este repositorio no te dará conflictos.
- **Varios perfiles** (para tu familia o amigos): guárdalos en otra carpeta o
  repositorio e instala con `--perfil <carpeta>`.

## Actualizar

**En Linux, desde el propio Estudio**: cuando hay una versión nueva, sale
**🔄 Actualizar** en el Gestor. Enseña las novedades, la instala mientras
sigues estudiando y, si algo falla, deja la que tenías. En **➕ Más → 🔄
Actualizar solo** se puede hacer que se instale al abrir.

- Mira en GitHub una vez al día, sin enviar nada tuyo. Para que no mire:
  `ts-actualizar modo no`.
- Solo instala versiones firmadas con la clave de
  [`lib/firmantes`](lib/firmantes).
- `ts-actualizar volver` reinstala la anterior, y `ts-actualizar canal beta`
  ofrece también las de prueba.

**A mano** (la primera vez, si tienes la 0.5 o anterior):

```bash
git pull && bash install.sh
```

**En Windows**: cierra el Estudio, descarga el ZIP nuevo y repite la instalación.

Recuerda el perfil, el terminal, dónde lo usas (terminal, app o las dos) y el
tema elegido; no borra ni pisa nada tuyo (lo que ya no se usa va a
`~/.local/share/termstudy/copias/`). Si tu perfil sustituye archivos de la base, `python3 tools/perfil.py comprobar
<perfil>` te dice cuáles ha cambiado la actualización.

## Desinstalar

```bash
bash uninstall.sh          # quita el Estudio; tus apuntes y tus datos se quedan
bash uninstall.sh --todo   # también tus conversaciones y progreso (a la Papelera)
```

Si lo usabas en la app de escritorio de Claude, también quita sus dos
plugins de `~/.claude` (con `--todo`, además, lo que guardaron, como el
tema elegido).

En Windows: doble clic en **`Desinstalar TermStudy.cmd`** o Configuración →
Aplicaciones → (el nombre de tu Estudio) → Desinstalar.

## Para desarrollar

Las notas de desarrollo (cómo encaja todo, trampas resueltas, pruebas) están
en [`CLAUDE.md`](CLAUDE.md). Software de terceros: [`TERCEROS.md`](TERCEROS.md).
Cambios: [`CHANGELOG.md`](CHANGELOG.md).

## Licencia

[MIT](LICENSE): puedes usarlo, cambiarlo y compartirlo si conservas el aviso.
La excepción son `make-colors.js` y `make-colors.d.ts` (en
`plugins/termstudy/hooks/`), que son de Anthropic.
Los programas que instala tienen cada uno la suya: [`TERCEROS.md`](TERCEROS.md).
