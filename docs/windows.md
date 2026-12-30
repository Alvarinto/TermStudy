# TermStudy en Windows (nativo, sin WSL)

Objetivo: que alguien sin conocimientos de informática instale TermStudy en
Windows 10/11 con un doble clic y lo use igual que en Linux. **Sin WSL**: WSL
obliga a activar la virtualización, pedir permisos de administrador y
reiniciar, y deja los apuntes lejos del Explorador y de la Papelera. El análisis
completo está en la issue «TermStudy en Windows nativo (sin WSL)».

## Instalar (para la persona)

1. Descarga TermStudy (en GitHub: **Code → Download ZIP**) y descomprímelo
   (clic derecho → **Extraer todo**).
2. Doble clic en **`Instalar TermStudy.cmd`**.
   - Si Windows dice **«Windows protegió su PC»**: pulsa **Más información** y
     **Ejecutar de todas formas**. Sale porque el instalador no está firmado
     (ver «Firmar» abajo); no hace falta ser administrador.
   - Si sale **«Advertencia de seguridad: ¿desea abrir este archivo?»**, pulsa
     **Ejecutar**. Para que no salga: clic derecho en el ZIP descargado →
     **Propiedades** → marca **Desbloquear** → **Aceptar**, y luego extrae.
3. Espera (descarga unos 250 MB). Al acabar, abre **TermStudy** desde el menú
   Inicio. Para tenerlo en la barra: clic derecho en él → **Anclar a la barra
   de tareas**.
4. La primera vez, Claude pide iniciar sesión (lo explica la guía de
   bienvenida de la carpeta **Estudio**) y después arranca `/mi-estudio`.

Desinstalar: doble clic en **`Desinstalar TermStudy.cmd`** (junto al de
instalar), o **Configuración → Aplicaciones**, buscando el nombre de tu
Estudio (el que eligió en `/mi-estudio`; «TermStudy» si aún no) →
**Desinstalar**. Nunca toca tu carpeta **Estudio**.

## Qué se instala y dónde

Todo por usuario, en `C:\Users\<persona>\.local\share\termstudy` (la misma
estructura que en Linux, así el resto del Estudio no cambia):

| Pieza | Versión (fijada con sha256) | Para qué |
|---|---|---|
| Python (python-build-standalone) | 3.12.12 (20251014) | Los programas del Estudio, con Textual, send2trash y windows-curses (`requisitos.txt`, `--require-hashes`) |
| Rio (portable) | 0.5.2 | La ventana (en Linux es Ghostty) |
| Zellij | 0.45.1 | Pestañas y paneles |
| yazi | 26.9.1 | 📚 Apuntes (explorador) |
| mado | 1.8.1 | 📚 Apuntes (lector) |
| starship | 1.27.0 | Prompt de 🐌 Terminal (PowerShell) |
| fd | 10.5.0 | 🔎 Buscar (archivos) en 📚 Apuntes |
| ripgrep | 15.2.0 | 🔍 En apuntes (texto) en 📚 Apuntes |
| Poppler (`pdftoppm`, `pdfinfo`) | 26.09.0 (poppler-windows `v26.09.0-0`) | Abre los PDF por páginas, para que Claude lea solo las que hacen falta y gaste menos. Los `.exe` y sus DLL van en `bin\`; sus datos, en `share\poppler`. Si no se puede instalar, se avisa y lo demás sigue |
| zjstatus | 0.25.0 | Barra de abajo |
| Nerd Fonts | 3.5.1 | BlexMono y Symbols, en las fuentes del usuario |
| Noto Emoji | google/fonts `e7db6ca` | Emojis sin color mientras Rio pinte mal los de color (issue #5) |
| Claude Code | `CLAUDE_VERSION` de `install.sh` | Su instalador oficial, si no estaba (`~\.local\bin\claude.exe`) |

Fuera de esa carpeta (todo apuntado en el manifiesto): `~\Estudio`, las
fuentes (`%LOCALAPPDATA%\Microsoft\Windows\Fonts` y su registro en HKCU), el
acceso del menú Inicio, «Preguntar a Claude» en el menú contextual del
Explorador (HKCU; en Windows 11, dentro de «Mostrar más opciones»), la
entrada de desinstalar (HKCU) y el permiso de zjstatus en la caché de Zellij.

## Cómo está hecho

- **`Instalar TermStudy.cmd`** → `plataformas/windows/instalar.ps1` (solo baja
  y comprueba Python) → `plataformas/windows/instalar.py` (el resto, como
  `install.sh`). `--prueba` no toca el registro ni el menú Inicio.
- **Capa de plataforma**: `tools/perfil.py preparar … --plataforma windows`
  pone `plataformas/windows/capa/` encima de la base y debajo del perfil. Ahí
  están los `ts-*` que en Linux son bash, portados a Python con el mismo
  nombre (y `lib/ts_windows.py`, lo común), la config de Zellij (PowerShell),
  la de yazi (openers de Windows, reglas por extensión), el perfil de
  PowerShell de 🐌 Terminal, la ayuda de capturas, sistema y terminal, y los
  permisos de PowerShell para Claude (se suman a los de la base).
- En `bin/` solo se instalan programas de Python, cada uno con su atajo
  `.cmd` (para llamarlos por su nombre desde Claude, yazi o la terminal).
  `ts-layout` escribe en el layout el Python propio con el script como
  argumento.
- **Sin señales ni systemd**: el visor de apuntes recibe los pedidos por
  archivo (`cache/visor/pedido.md`); lo que en Linux va con `systemd-run` es
  un proceso desligado. Los PDF se abren en el visor de Windows.
- **El mod** (Gestor) no usa shell: lee las rutas con `$.env.get`, lanza los
  programas por argv (en Windows, con el Python propio) y suena con winsound.
- **Ventanitas** con tkinter (el selector de archivos es el nativo),
  **avisos** con las notificaciones de Windows (PowerShell) y **Papelera** de
  reciclaje con send2trash. En Windows `ts-sistema` no instala programas: los
  Rincones a medida usan solo Python, Textual y curses (y pip, fijado).
- **Claude Code** usa su herramienta PowerShell si no hay Git Bash: los
  permisos van duplicados como `PowerShell(…)` (instalar `ts-perfil`,
  `ts-tema`, `ts-sistema`; prohibido `Remove-Item`, `rm`, `del`…).

## Probado a mano en Windows 11

La CI (`windows-latest`) instala de verdad y comprueba archivos, módulos,
layout, Repaso (sin pantalla), el perfil a medida y el desinstalador, pero no
tiene pantalla. A mano, todo ✅:

1. **Clics y scroll** de punta a punta (Rio → Zellij → Claude Code, el Gestor).
2. **Teclas**: Esc interrumpe a Claude (Zellij sin el protocolo de kitty: con
   él llegaba «[27u») y Shift+Enter hace nueva línea (Rio manda ESC + CR).
3. **Rio**: el tema elegido (Rio no sabe el modo de Windows: `theme =
   "estudio-actual"`, que escriben `ts-tema` y `ts-ventana`) y los emojis,
   de momento sin color (Noto Emoji con `symbol-map`; los de color salían
   pequeños y subidos, issue #5).
4. **Zellij**: zjstatus con `file:C:/…` y su permiso preconcedido (la clave
   con `/`: con `\` Zellij descartaba `permissions.kdl` y preguntaba en
   cada pestaña).
5. **Claude Code**: hooks, barra de estado, reglas `PowerShell(…)`, y
   instalar el perfil desde Claude y reiniciar (issue #6).
6. **mado** sin árbol (tecla «b» por `write-chars`) y la recarga al escribir
   Claude.
7. **yazi** sin `file`: abre `.md` y `.pdf` por extensión; 🏡 Estudio,
   🔎 Buscar y 🔍 En apuntes.
8. **Instalador descargado**: solo sale el aviso de «archivo ejecutable»
   (ver «Instalar», arriba); el antivirus no se queja.

Si algún día los clics o Zellij fallan, plan B: las pestañas y divisiones
propias de Rio (se pierden las sesiones que sobreviven al cerrar la ventana).

## Firmar el instalador (para más adelante)

Firmar (Authenticode) quita o suaviza el aviso de SmartScreen. Lo que implica:

- Un **certificado de firma de código** de una autoridad reconocida. Desde 2023
  la clave tiene que estar en hardware (token USB o HSM) o en un servicio de
  firma en la nube, así que no vale un archivo suelto.
  - **OV** (organización o particular verificado): unos 200–500 € al año.
    SmartScreen sigue avisando hasta que el programa gana «reputación»
    (descargas sin quejas).
  - **EV**: más caro y con más papeleo; ya no da reputación inmediata.
  - **Azure Trusted Signing** (servicio de Microsoft): unos 10 $ al mes, con
    verificación de identidad; disponible solo en algunos países.
  - **SignPath Foundation**: firma gratis para proyectos de código abierto
    que cumplan sus condiciones (repositorio público, compilación en CI).
- Qué se firma: los `.ps1` (Authenticode) y, mejor, un **lanzador `.exe`**
  pequeño en lugar del `.cmd` (un `.cmd` no se puede firmar).
- Alternativa sin firma: publicar TermStudy en **winget**, que la gente puede
  instalar sin avisos de SmartScreen.
