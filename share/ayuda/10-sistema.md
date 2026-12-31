# 💻 Sistema

Esta pestaña es un poco más técnica, para que vayas conociendo tu ordenador
sin prisa. No hace falta saberse nada: léela cuando te pique la curiosidad.

## {{SISTEMA}} y {{ESCRITORIO}}

- **{{SISTEMA}}** es el **sistema operativo**: lo que hace funcionar el
  ordenador, como Windows o macOS. Es una forma de **Linux**.
- **{{ESCRITORIO}}** es el **escritorio**: el menú, la barra de abajo, las
  ventanas, los colores. Es lo que ves y tocas.

## Cómo se organizan las carpetas

En Linux todas las carpetas cuelgan de una principal, que se llama `/` (la
**raíz**), como las ramas de un árbol de un solo tronco.

| Carpeta | Qué es |
|---|---|
| `/` | La raíz: de aquí sale todo |
| `/home/<tu usuario>` | **Tu carpeta personal**. Se escribe corto: `~` |
| `~/Estudio` | Tu Estudio, con una carpeta por asignatura |
| `~/Descargas` | Lo que bajas de internet o te llega del móvil |
| `~/.config` | Donde viven los **ajustes** de tus programas |
| `~/.local/share/termstudy` | Los datos del Estudio (tu progreso del repaso, por ejemplo). Mejor no tocar |

- Los archivos y carpetas que **empiezan por punto** (`.config`,
  `.copias`) son **ocultos**: no salen a la vista para no estorbar.
- En {{ARCHIVOS}}, **Ctrl + H** suele mostrarlos u ocultarlos.

## Instalar programas

- Lo más fácil: **{{TIENDA}}**. La buscas en el menú, eliges el programa e
  **Instalar**. Todo con el ratón.
- Muchos programas vienen como **Flatpak**: un paquete que trae todo lo que
  necesita y funciona aparte del resto. La tienda los instala igual.
- En la terminal este ordenador usa `{{PAQUETES}}`. Para instalar, pide
  permiso de administradora (ver abajo).

## Qué es sudo

`sudo` delante de un comando significa **«hazlo como administradora»**: con
permiso para cambiar cosas del sistema. Por eso te pide la **contraseña**.

> 🚨 Si Claude, una web o cualquier cosa rara te pide escribir algo con
> `sudo` o tu contraseña, **para y pregunta antes** a
> @TEXTOS_INFORMATICO@ 💛

## Mantener el ordenador a punto

- **Actualizaciones**: {{TIENDA}} te avisa cuando hay. Acéptalas y, si te
  pide **reiniciar**, reinicia cuando te venga bien.
<!-- si:kde -->
- **Un programa se ha colgado**: **Meta + Esc** abre el **Monitor del
  sistema**. Ves qué programas usan memoria y puedes cerrar el que no
  responde (clic derecho en él y elige la opción de finalizarlo).
- **Espacio en el disco**: abre **Filelight** desde el menú. Te enseña en
  un círculo de colores qué ocupa más.
<!-- fin -->
<!-- si:otro -->
- **Un programa se ha colgado**: busca el **monitor del sistema** en el menú
  de programas. Ves qué programas usan memoria y puedes cerrar el que no
  responde.
<!-- fin -->
- **Papelera**: en {{ARCHIVOS}}, **Papelera** (panel de la izquierda) → clic
  derecho en el archivo → **Restaurar**. Vuelve a su sitio.
- **USB**: al conectarlo aparece un aviso. Antes de quitarlo, expúlsalo
  (botón **Expulsar** o clic derecho → **Expulsar**) y espera a que te diga
  que ya puedes.
<!-- si:kde -->
- **KDE Connect**: conecta el móvil con el portátil (pasar archivos, ver
  notificaciones) si lo tienes instalado.
<!-- fin -->

## Actualizar el Estudio

El Estudio mira una vez al día si hay una versión nueva (no envía nada tuyo).
Si la hay, en el Gestor sale el botón **🔄 Actualizar**:

- Al pulsarlo ves las novedades y eliges **Actualizar ahora**, **Saltar esta**
  o **Luego**.
- Tarda un par de minutos y puedes seguir estudiando. Al acabar sale un aviso
  con **Reiniciar ahora** y **Luego**, y el mismo botón en el Gestor. No se
  reinicia nunca solo, y cada conversación sigue donde estaba.
- Tus apuntes, tu progreso, tu tema y tu perfil **no cambian**. Si algo falla,
  se queda la versión que tenías.
- Si alguna vez sale **🔧 Arreglar la actualización** (por ejemplo, se apagó el
  ordenador a mitad), púlsalo: se repite o se vuelve a la anterior.
- ¿Prefieres no estar pendiente? **➕ Más → 🔄 Actualizar solo**: las versiones
  nuevas se instalan al abrir el Estudio en el terminal. Si alguna necesita tu
  contraseña, espera a que pulses el botón.

## Aspecto

- **Modo claro u oscuro**: en los ajustes de tu escritorio ({{ESCRITORIO}}).
  El Estudio cambia solo para ir a juego. Con el botón 🎨 o escribiendo
  `tema` en 🐌 Terminal eliges la paleta de colores.
- **Tamaño de la letra del Estudio**:

| Teclas | Qué hacen |
|---|---|
| **Ctrl + +** (o **Ctrl + =**) | Letra más grande |
| **Ctrl + -** | Letra más pequeña |
| **Ctrl + 0** | Tamaño normal |

<!-- si:kde -->
## Atajos de teclado del escritorio

**Meta** es la tecla con el logo, entre Ctrl y Alt.

| Teclas | Qué hacen |
|---|---|
| **Meta** | Abrir el menú |
| **Alt + Espacio** | Buscar y abrir cualquier cosa (escribe «okular» y Enter) |
| **Alt + Tab** | Cambiar de ventana |
| **Meta + W** | Ver todas las ventanas a la vez |
| **Meta + D** | Ver el escritorio |
| **Meta + E** | Abrir Dolphin, tus archivos |
| **Meta + L** | Bloquear la pantalla |
| **Meta + ←** / **Meta + →** | Poner la ventana en media pantalla |
| **Meta + RePág** / **Meta + AvPág** | Maximizar / minimizar la ventana |
| **Alt + F4** | Cerrar la ventana |
| **Meta + V** | Lo que has copiado antes (portapapeles) |
| **Meta + Esc** | Monitor del sistema |
| **Ctrl + Alt + Supr** | Apagar, reiniciar o cerrar sesión |
<!-- fin -->

## Si algo va raro

- **Un programa no responde** → espera un poco; si sigue, ciérralo desde el
  monitor del sistema.
- **Todo va lento** → mira en el monitor del sistema qué gasta tanto.
  Reiniciar el ordenador arregla muchas cosas.
- **No sabes dónde se ha guardado algo** → mira primero en **Descargas**.
  Si es de tus apuntes, usa 🔎 **Buscar** en 📚 Apuntes o pregúntale a
  Claude.
- **Algo te pide la contraseña y no sabes por qué** → no la pongas y
  pregunta a @TEXTOS_INFORMATICO@ 💛
