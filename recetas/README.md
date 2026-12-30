# Recetas para perfiles

Piezas de ejemplo, probadas, para que `/construir-estudio` (o quien haga un
perfil a mano) parta de algo que ya funciona en vez de empezar de cero. No
son una capa: el instalador no las copia a la instalación, pero sí van en la
copia de la base (`~/.local/share/termstudy/base/recetas/`). Para usar una,
**cópiala en el perfil** y adáptala.

## 🌿 Rincón (`rincon/`)

| Receta | Qué es | Necesita |
|---|---|---|
| `jardin.py` | Un jardincito: una flor por pomodoro de hoy, setas donde haces clic, animalitos que pasan y saludan, día y noche, un dato curioso abajo | nada (Python y curses) |
| `arcade.py` | Un menú de juegos de terminal: clic para jugar y al salir vuelves al menú | los juegos, de los repositorios oficiales |
| *(base)* `ts-reloj` | Reloj grande con un consejo que cambia cada minuto | nada |

Cómo se usa una receta en un perfil:

1. Copiarla a `<perfil>/bin/ts-rincon-<nombre>` (sin `.py`; empieza por
   `#!/usr/bin/env ts-python`, así usa los módulos de `[sistema] pip`).
2. Adaptar las listas del principio (animales, flores, juegos, textos).
3. `config/zellij/rincon.kdl` del perfil:
   `pane command="ts-rincon-<nombre>" name="<título del panel>"`.
4. Textos del perfil: `[textos] rincon_claude` y `rincon_ayuda` (con
   `ts-perfil poner`) y `share/rincon-ayuda.md`, el párrafo de la ayuda
   (❓ → 🌿 Rincón) que cuenta qué hay y cómo se usa.
5. Probarla: `ts-perfil probar ts-python <perfil>/bin/ts-rincon-<nombre>`.

Otras ideas que se pueden construir igual (curses o Textual, solo colores
ANSI, con ratón, que aguante cambios de tamaño y no termine sola):

- 🐠 **Pecera**: `asciiquarium` (repositorios) o una propia con peces que
  se acercan al hacer clic.
- 🌳 **Bonsái**: `cbonsai -l -i` (con `LC_NUMERIC=C`; en Arch solo está en
  AUR, así que allí no se ofrece).
- 🌌 **Cielo**: estrellas y constelaciones de verdad según la hora; clic en
  una estrella para su nombre.
- 🎵 **Rincón musical**: botones para sonidos de lluvia, mar o café
  (sintetizados como `tools/campanita.py`, con `pw-play`).
- ✍️ **Frase del día**: una cita grande de su campo, que cambia al hacer clic.
- 🧩 **Juego propio**: algo sencillo de su carrera (emparejar conceptos,
  ahorcado con su glosario…).

Juegos de terminal para el arcade (comprueba siempre con
`ts-sistema estado <paquetes…>`: solo se ofrece lo que esté `disponible` o
`instalado`; varía según la distribución): `nudoku`, `bastet`,
`moon-buggy`, `ninvaders`, `nethack`, `asciiquarium`, `cmatrix`,
`pacman4console`, `greed`, `robotfindskitten`, `freesweep`, `sl`.

## 🖼️ Iconos (`iconos/`)

`brote.toml` es el icono de la base como dibujo de 16×16 (formato en
`tools/icono.py`). Con `ts-perfil icono <dibujo.toml>` salen los seis PNG
del icono (`assets/icono/<estudio.icono>-<lado>.png`) y el logo de la
bienvenida de la terminal (`config/fastfetch/logo.txt`).

## Fondos (`fondos/*.toml`)

Dibujos muy suaves para detrás del texto (`colinas`, `olas`, `hojas`); el
formato está en `tools/fondo.py`. `ts-tema --fondo-probar colinas`.
