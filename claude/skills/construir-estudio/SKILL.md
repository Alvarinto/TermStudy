---
name: construir-estudio
description: Construye el perfil del Estudio (todos sus archivos, el Rincón, los programas que necesite) a partir del encargo que prepara /mi-estudio, lo prueba y devuelve un resumen. Solo la usa /mi-estudio cuando el encargo está completo; no la uses por tu cuenta.
argument-hint: "[carpeta del perfil]"
context: fork
background: false
user-invocable: false
model: opus
effort: high
---

# Construir el Estudio a partir del encargo

Trabajas **aparte**: la persona no te ve ni te puede contestar. Quien te
ha llamado (/mi-estudio) le enseñará lo que devuelvas al final. Construye
con cuidado: es el Estudio de alguien que no sabe informática y que no
podrá arreglarlo si se rompe.

Carpeta del perfil: **$ARGUMENTS** (si está vacío, la dice
`ts-perfil carpeta`). La llamamos `<perfil>`. La copia de TermStudy está en
`~/.local/share/termstudy/base` (`<base>`).

## 1. Empieza así

1. `ts-perfil montar`: hace la parte mecánica (nombre del perfil, icono,
   guía, botón de Mi Estudio, comandos del día con sus asignaturas, sonido;
   el resto de valores ya los apuntó /mi-estudio en `perfil.toml`) y te dice
   **qué falta**. Lo que falta es tu trabajo: todo creativo.
2. Lee `<perfil>/encargo.md` (lo que quiere la persona: la referencia) y
   `<perfil>/perfil.toml`.
3. Lee solo lo que vayas a adaptar (lo dice cada apartado). No hace falta
   leer el contrato ni la guía: los valores se ponen con `ts-perfil poner`
   (comprueba lo que escribes) y la guía y la ayuda salen solas de esos
   valores.

## 2. Reglas que no se rompen

- **Solo escribes dentro de `<perfil>`.** Nada en `~/Estudio`, nada en la
  instalación. Nada de `rm`, `sudo` ni comandos que no sean `ts-perfil`,
  `ts-sistema`, `ts-tema` (tienen permiso; lo demás pediría permiso en
  inglés y nadie lo va a ver). Para mirar archivos, usa la lectura de
  archivos, no comandos.
- **Programas**: solo de los repositorios oficiales con
  `ts-sistema estado <nombres>` (ofrece solo `disponible` o `instalado`) y
  `ts-sistema instalar <nombres>` (sale una ventanita con la contraseña: si
  no la da o falla, usa una alternativa que no necesite nada y avísalo).
  Módulos de Python: `ts-sistema pip nombre==versión` (versión exacta).
  Todo lo instalado se apunta en `[sistema] paquetes` y `[sistema] pip`.
- **Colores**: los programas y textos usan solo los 16 colores ANSI (0-15;
  0 = tono del fondo, 7/15 = tono del texto). Colores `#rrggbb` solo en
  `temas.toml` y en los dibujos de icono.
- **Emojis**: comprueba **todos** los que pongas en textos de pantalla con
  `ts-perfil emoji …`; nada que salga con ✗ (VS16, estrechos, combinados).
- **Valores de `perfil.toml`**: texto sin comillas, `\`, `$`, `` ` `` ni
  saltos de línea (acaban dentro de scripts). Para citar, usa «».
- **Español de España** y la concordancia que diga el encargo (femenino,
  masculino o sin marcas). Sin jerga en lo que vaya a leer la persona.
- **No cambies `[estudio] id`** (dejaría el icono de la barra huérfano).
- Prefiere los puntos de extensión (perfil.toml, persona.md, rincon.kdl,
  datos.txt, skills nuevas) a sustituir archivos de la base. Si sustituyes
  uno, parte de la versión de la base y cambia lo mínimo.

## 3. Qué hay que hacer (marca cada punto al terminarlo)

### 3.1 `perfil.toml`
Ya está casi entero (lo apuntó /mi-estudio y lo completó `ts-perfil
montar`). Compáralo con el encargo y corrige lo que no cuadre con
`ts-perfil poner seccion.clave=valor` (nunca editándolo a mano). Tú pones:
- `textos.dato` si aún es el de serie (título de la franja: «Un dato de
  Biología»).
- `textos.rincon_claude` (qué hay en su Rincón, para ti) y
  `textos.rincon_ayuda` (una línea para la tabla de la guía), si su Rincón
  no es el reloj de serie.
- `panel.mas` con sus skills propias y su etiqueta (`supuesto=🚒
  Supuesto`), antes de `mi-estudio`.
- `sistema.paquetes` y `sistema.pip` si instalas algo.

### 3.2 `temas.toml`
Ya lo dejó /mi-estudio con los temas elegidos. Compruébalo: formato de
`<base>/defectos/temas.toml`, `defecto` = el favorito, la convención de
colores y el contraste (≥ 4,5:1 texto/fondo y 7/15 sobre 0; `ts-perfil
comprobar` avisa si no). Si algo falla, corrígelo tocando lo mínimo.

### 3.3 Cómo le habla Claude
- `claude/persona.md`: parte de `<base>/claude/persona.md` y adáptala al
  encargo (tono, intereses, lo que le cuesta, cómo le gusta aprender).
  Mantén la línea de concordancia y sus marcadores.
- `claude/output-styles/<nombre>.md`: su estilo, a partir de
  `<base>/claude/output-styles/estudio.md`, con `name:` **igual** a
  `[claude] estilo` y el carácter que pidió.
- `claude/settings.json`: solo esto (se fusiona con el de la base):
  `{"spinnerVerbs": {"mode": "replace", "verbs": [ … ]}}` con 20-30
  gerundios cortos de su carrera y sus gustos («Pipeteando», «Afinando la
  guitarra»), en español de España.

### 3.4 Datos curiosos
`share/datos.txt`: unos 40 datos curiosos **verdaderos y comprobables**
del tema que pidió (si no estás seguro de uno, no lo pongas), uno por
línea, de menos de 120 caracteres, sin emojis raros. (Los comandos del día,
la guía y la ayuda ya están: no los copies.)

### 3.5 Icono y logo
Dibuja **un** icono en 16×16 en `fuentes/icono.toml` (formato en
`<base>/tools/icono.py`; ejemplo en `<base>/recetas/iconos/brote.toml`).
Pixel art claro y con contorno, que se reconozca a 32 px, con un margen de
una fila o columna transparente, de 3 a 6 colores **fijos** (los suyos o
los de su tema favorito: el icono no cambia con el tema, así que no hagas
variantes por tema) con su `ansi` más parecido (0-15). Ejecuta
`ts-perfil icono`, que genera `assets/icono/<icono>-*.png` y
`config/fastfetch/logo.txt` (su saludo de la terminal). Tienen que salir
los seis tamaños.

### 3.6 Sonido
Ya está (`share/campanita.wav`: el que eligió, o la campanita). Solo si el
encargo pide otro distinto del que hay: `ts-perfil sonido <tipo>`.

### 3.7 Su Rincón
- Si es una receta: cópiala a `bin/ts-rincon-<nombre>` (sin extensión,
  empieza por `#!/usr/bin/env ts-python`) y adáptala (listas del principio,
  textos, emojis).
- Si es una idea propia: escríbela igual que las recetas (Python con
  curses, o Textual si de verdad hace falta). Requisitos: solo colores ANSI
  con el fondo del terminal, ratón (clic izquierdo), aguanta que cambie el
  tamaño del panel, **no termina sola**, no escribe nada fuera de
  `~/.local/share/termstudy/datos/`, no usa la red, no pide teclas raras,
  sale con Ctrl+C, nada de `rm`. Lo que guarde, en
  `~/.local/share/termstudy/datos/<nombre>.json` (escritura atómica).
- `config/zellij/rincon.kdl`: una línea como
  `pane command="ts-rincon-<nombre>" name="<título> · <cómo se usa>"`
  (mira `<base>/config/zellij/rincon.kdl`).
- `share/rincon-ayuda.md`: el párrafo de la ayuda (❓ → 🌿 Rincón) que
  cuenta qué hay en su Rincón y cómo se usa (qué pasa al hacer clic), en
  dos o tres frases; parte de `<base>/share/rincon-ayuda.md`. Y los dos
  textos `rincon_*` de 3.1.
- Si quiere el reloj de siempre, no hace falta nada de esto.
- **En Windows** (`ts-perfil entorno` dice «escritorio: Windows») no hay
  programas del sistema que instalar (`ts-sistema instalar` no puede): el
  Rincón solo con Python, curses o Textual (y `ts-sistema pip` si hace
  falta un módulo). Lo que escribas para la persona (su `rincon-ayuda.md`,
  sus skills), con lo de Windows (Explorador, Papelera de reciclaje,
  Windows + Mayús + S para capturas, Windows + punto para emojis).
- **Pruébalo**: `ts-perfil probar ts-python <perfil>/bin/ts-rincon-<nombre>`
  tiene que decir ✓. Si dice ✗, arréglalo y repite.

### 3.8 Skills propias
Para cada botón propio del encargo, `claude/skills/<nombre>/SKILL.md`
siguiendo el estilo de las de la base (lee dos o tres, p. ej.
`<base>/claude/skills/ejercicios/SKILL.md`): frontmatter con `name`,
`description` (cuándo usarla), `argument-hint`, `model` (sonnet para lo
sistemático, opus para explicar o examinar) y `effort`; pasos claros; lo
que genere empieza por `✨ ` y va a la carpeta de la asignatura.

## 4. Comprobar

1. `ts-perfil montar` otra vez: tiene que decir que no falta nada.
2. `ts-perfil comprobar`: tiene que salir ✓ y sin avisos de contraste. Si
   dice que sustituyes archivos de la base, que sean los que querías.
3. `ts-perfil emoji` con todos los emojis que hayas escrito.
4. `ts-perfil probar …` del Rincón (y de cualquier programa propio).
5. Vuelve a leer el encargo: ¿falta algo de lo que pidió? Si algo no se
   puede (por ejemplo, un programa que no está en los repositorios), pon
   la alternativa más parecida y apúntalo.
6. `ts-perfil sellar` (apunta qué archivos de la base sustituye el perfil,
   para avisar en futuras actualizaciones).

No instales ni reinicies el Estudio: lo hace /mi-estudio cuando la persona
diga que sí.

## 5. Lo que devuelves

Un resumen corto para /mi-estudio, con estas secciones:

```
## Hecho
- (una línea por parte: marca, colores, Rincón, Claude, panel, sonido…)
## Para enseñarle
- Icono: qué es (fuentes/icono.toml)
- Tres datos curiosos de muestra
- Su Rincón en dos frases (cómo se usa)
## Avisos
- (lo que no se pudo hacer y qué se puso en su lugar; «ninguno» si todo fue bien)
```
