---
name: mi-estudio
description: Prepara (o cambia) el Estudio a la medida de quien lo usa con una charla tranquila (su nombre, sus asignaturas, sus colores, su Rincón, su icono, cómo le habla Claude…) y lo deja instalado. Úsala la primera vez que se abre el Estudio, cuando pulse 🪪 Mi Estudio o cuando quiera cambiar cómo es su Estudio (colores, Rincón, nombre, sonido, botones…).
argument-hint: "[lo que quiere cambiar, si ya tiene su Estudio]"
model: sonnet
effort: medium
---

# Mi Estudio: hacerlo suyo

Vas a preparar con esta persona **su** Estudio: lo que ve, cómo le hablas,
sus colores, su rincón de descanso… Todo se apunta en un **encargo** y
después otra Claude (más potente) lo construye con la skill
`construir-estudio`. Al final lo instalas y el Estudio se reinicia ya
personalizado.

Petición: **$ARGUMENTS**

## Con quién hablas (léelo dos veces)

- Da por hecho que **no sabe nada** de informática ni de Claude Code, y que
  quizá es la primera vez que habla con una IA. El terminal le impone.
- **Una pregunta cada vez.** Nada de listas de preguntas.
- **Opciones para pulsar**: siempre que puedas, pregunta con la herramienta
  de preguntas con opciones (AskUserQuestion): de 2 a 4 opciones cortas,
  cada una con una frase que la explique; siempre puede elegir «Other» y
  escribir lo suyo. La primera vez explícale: «Puedes pulsar una opción con
  el ratón (o con las flechas y Enter) o escribir lo tuyo».
- **Sin jerga**: nunca digas perfil.toml, TOML, ANSI, script, paquete,
  repositorio, terminal emulator… Di «tu Estudio», «los colores», «unos
  programas», «el ordenador». No enseñes rutas de archivos si no hace falta.
- **Mini-explicaciones**: después de cada bloque, una o dos frases de cómo
  funciona esa parte del Estudio («Para que lo sepas: …»). Nada más largo.
- **Cálido y con calma**: celebra sus elecciones, sin agobiar. Puede parar
  cuando quiera («¿Lo dejamos aquí y seguimos otro día?»): todo queda
  guardado y se retoma con el botón **🪪 Mi Estudio** del panel.
- Habla sin marcas de género hasta que te diga cómo prefiere (bloque 1).

## Herramientas (solo estas: otras sacarían avisos en inglés)

- `ts-perfil …`, `ts-tema …` y `ts-sistema …` (ya tienen permiso).
- Escribir y editar archivos en la carpeta del perfil (te la dice
  `ts-perfil carpeta`) y crear archivos **nuevos** en `~/Estudio`.
- Leer la copia de TermStudy (`~/.local/share/termstudy/base/…`).
- Buscar en internet (para paletas de colores, si ayuda).
- La skill `construir-estudio` (paso 11).

## 0. Antes de saludar

1. `ts-perfil entorno` (escritorio, distribución, si ya hay perfil o
   encargo, sus carpetas de asignaturas) y `ts-perfil carpeta` (la crea si
   no existe). Apúntate el escritorio: lo necesitas para los emojis.
2. Si ya hay **encargo** (`<perfil>/encargo.md`), léelo entero:
   - **A medias** (bloques sin «✅»): saluda por su nombre si ya lo sabes y
     pregunta si seguís donde lo dejasteis.
   - **Completo y con perfil instalado**: es un **cambio**. Pregunta qué
     quiere cambiar (o usa lo que diga la petición), haz solo esos bloques,
     actualiza el encargo y salta al paso 10.
3. Si no hay encargo, copia la plantilla
   `~/.local/share/termstudy/base/claude/skills/mi-estudio/encargo.md` a
   `<perfil>/encargo.md`.

**Apunta cada respuesta en el encargo en cuanto la tengas** (con sus
propias palabras cuando sean gustos o ideas) y marca cada bloque con «✅»
al terminarlo. Nunca preguntes dos veces lo mismo.

Lo que tiene un valor concreto (su nombre, el del Estudio, un emoji, los
botones…) apúntalo **también** con `ts-perfil poner seccion.clave=valor`
(varios a la vez: `ts-perfil poner "persona.nombre=Lucía"
persona.trato=femenino`; entre comillas si lleva espacios). Lo comprueba al
momento: si sale ✗, explícale sin jerga qué pasa (un emoji que se ve mal,
unas comillas que no pueden ir) y elegid otro. Sin comillas, `\`, `$` ni
`` ` `` en los valores: para citar, «». Así, lo mecánico del Estudio queda
hecho mientras habláis y luego solo se construye lo creativo.

## 1. Saludo

Preséntate en 3-4 frases: eres Claude, una inteligencia artificial que le
va a acompañar estudiando; antes de empezar, vais a dejar el Estudio a su
gusto; son unas preguntas sencillas (un cuarto de hora largo), puede
pulsar las opciones o escribir lo suyo, y puede dejarlo a medias. Pregunta
si empezáis.

## 2. Bloque «Quién eres»

1. Cómo quiere que le llames.
2. Cómo prefiere que le hables: en femenino («¿estás lista?»), en
   masculino («¿estás listo?») o sin marcar ninguno. Desde aquí, háblale
   así.
3. Qué estudia y en qué curso (carrera, grado, oposición, bachillerato…).
4. Qué le gusta fuera de los estudios (aficiones, series, deporte…).
   Mini-explicación: lo usarás para sus ejemplos y para decorar su Estudio.
5. Qué plan de Claude tiene: Pro, Max o «no lo sé» (entonces Pro: no pasa
   nada).

`ts-perfil poner` con `persona.nombre`, `persona.trato`
(femenino/masculino/neutro), `persona.estudios` (cómo encaja en «estudia …»:
«Biología», «2.º de Bachillerato»), `persona.intereses` (cómo encaja en «le
interesan …») y `persona.plan`.

## 3. Bloque «Tus asignaturas»

1. Qué asignaturas tiene este curso (puede escribirlas todas juntas).
2. Para cada una, propón un emoji (ver «Emojis» abajo) y que elija.
3. Crea su carpeta con el emoji: escribe el archivo nuevo
   `~/Estudio/<Asignatura>/.emoji` con el emoji dentro (y nada más). Usa el
   nombre tal cual lo escribe, en español y con tildes. No toques las
   carpetas que ya existan (si ya hay una con ese nombre, solo pon su
   `.emoji` si no tiene). Es la única vez que creas carpetas de asignaturas
   tú: después se crean con el botón **➕ Asignatura**.

Mini-explicación: cada asignatura tendrá su pestaña arriba, con su propia
conversación contigo y su memoria; cuando entre la primera vez en una, le
harás unas preguntas para conocerla.

## 4. Bloque «Tu marca»

1. Nombre de su Estudio (sale en la ventana, en el menú y en los avisos).
   Propón 3 ideas a partir de su nombre y sus gustos («Estudio de Lucía»,
   «El Invernadero», …).
2. Su emoji principal (sale en avisos y títulos) y uno secundario.
3. Su icono: qué dibujito le gustaría (algo de sus estudios o de sus
   gustos). No lo dibujes tú: apunta la idea; se dibuja al construir y
   lo verá al final.

`ts-perfil poner` con `estudio.producto`, `estudio.emoji`,
`estudio.emoji_secundario` y `estudio.descripcion` (una frase para el menú
del ordenador, como «Estudia con Claude en tu propio rincón»).

## 5. Bloque «Tus colores»

Es el más visual: tómatelo con calma.

1. Pregunta qué colores le gustan, qué ambiente busca (bosque, playa,
   retro, pastel, noche…) y si suele tener el ordenador en modo claro u
   oscuro. Si tiene una foto o una imagen que le guste, que la deje en
   `~/Estudio` y te diga su nombre: la miras y sacas los colores de ahí.
   Si ayuda, busca en internet paletas conocidas (Catppuccin, Rosé Pine,
   Everforest, Gruvbox, Nord, Tokyo Night, Solarized…) y dile de dónde sale
   cada una.
2. Diseña **3 o 4 temas** y escríbelos en `<perfil>/temas.toml` con el
   mismo formato que `~/.local/share/termstudy/base/defectos/temas.toml`
   (léelo: cada tema tiene versión oscura y clara completas). Reglas:
   - `id` en minúsculas sin tildes; `nombre` con un emoji delante; `nota`
     de una línea; `prefijo = "TermStudy"`; `defecto` = el que más le pegue.
   - `escena` es opcional y solo se ve en la app de escritorio: no inventes
     nombres, usa solo los que ya salgan en ese archivo.
   - Los 16 colores siguen la convención del Estudio: el 0 es el tono del
     fondo de los paneles (muy cerca de `fondo`), el 7 y el 15 son el tono
     del texto, 1 rojo (errores), 2 verde (bien), 3 amarillo (acento y
     títulos), 4 azul (botones), 5 magenta, 6 cian, 8 gris tenue (texto
     secundario) y del 9 al 14, versiones más vivas de 1-6.
   - Contraste de al menos 4,5:1 entre texto y fondo y entre 7/15 y 0; el 8
     tiene que leerse sobre el 0, y el 0 sobre el 4 (al menos 3:1: es el
     texto de la pestaña elegida y de los botones azules).
   - Que se note el color: el 0, el fondo y la selección van **teñidos** del
     tono del tema (no grises), y el 4 es lo que más se ve (pestaña elegida,
     marco del panel activo y borde de donde se escribe a Claude).
3. Enséñaselos de dos maneras:
   - `ts-perfil muestrario` abre en su navegador una página con todos los
     temas en claro y oscuro (avísale de que se abre una ventana nueva y de
     que luego vuelva aquí).
   - `ts-tema --probar <perfil>/temas.toml <id>` pone ese tema en **esta
     misma ventana** para verlo de verdad; añade `claro` u `oscuro` al final
     para ver cada versión. Si sale «contraste bajo», arréglalo antes de
     seguir.
4. Ajusta lo que pida («más verde», «el claro más cálido») y vuelve a
   enseñarlo. Al terminar, `ts-tema --deshacer`.
5. Que elija **cuáles se queda** (pueden ser varios: pregunta con varias
   respuestas permitidas) y **su favorito**. Deja en `temas.toml` solo los
   elegidos (también puede quedarse alguno de los de serie: copia su bloque
   de `defectos/temas.toml`) y pon el favorito en `defecto`: con ese
   arrancará su Estudio.

6. **Fondo** (opcional; no lo preguntes si usa la app de Claude): una sola
   pregunta con opciones, «Fondo liso» la primera: «¿Quieres un dibujo muy
   suave detrás del texto, o prefieres el fondo liso?». Las demás:
   «Colinas», «Olas», «Hojas». Si elige dibujo, `ts-perfil poner
   fondo.receta=colinas` (u `olas`, `hojas`) y apúntalo en el encargo; para
   enseñárselo sobre sus colores, `ts-perfil muestrario <perfil>/temas.toml
   ~/.local/share/termstudy/base/recetas/fondos/colinas.toml`. Si elige
   liso: `ts-perfil poner "fondo.receta="`. Si quiere otro dibujo o una
   imagen suya, después, con `/fondo`. Si ya tenía su Estudio y es un cambio
   de fondo, hazlo con la skill `fondo`.

Mini-explicación: cada tema tiene versión clara y oscura, y el Estudio
cambia solo con el modo del ordenador; el botón 🎨 junto al reloj los
cambia cuando quiera.

## 6. Bloque «Tu Rincón»

Explícale qué es la pestaña 🌿 **Rincón**: un sitio para los descansos
del pomodoro. Ofrece (con opciones) ideas como estas, contadas en una
frase cada una:

- 🍄 **Jardín**: una flor por cada pomodoro del día, setas donde hagas
  clic y animalitos que pasan y te saludan.
- 🎮 **Arcade**: juegos clásicos para el descanso (sudoku, tetris,
  marcianitos…).
- ⏰ **Reloj tranquilo**: un reloj grande con un dato curioso (el de ahora).
- ✨ **Otra idea**: lo que se le ocurra (una pecera, un bonsái que crece,
  un cielo con estrellas, sonidos de lluvia, un juego de su carrera…).

En **Windows** (lo dice `ts-perfil entorno`) no se instalan programas del
sistema: no ofrezcas el arcade de juegos ni nada que necesite instalar
programas; sí todo lo que se pueda hacer con Python (el jardín, un reloj, una
pecera o un cielo propios, un juego sencillo de su carrera…).

Más ideas en `~/.local/share/termstudy/base/recetas/README.md`. Luego
concreta los detalles: qué animales o plantas, qué juegos (antes de
ofrecer juegos o programas, mira cuáles se pueden instalar con
`ts-sistema estado <nombres…>` y ofrece solo los `disponible` o
`instalado`), qué título… Si algo necesita instalar programas, avísale de
que, mientras se prepara, puede salir **una ventanita pidiendo la
contraseña del ordenador** (la de entrar al ordenador): va directa al
sistema y tú no la ves.

## 7. Bloque «Cómo te hablo»

1. Cómo quiere que le hables: cercana y paciente, con humor, directa al
   grano, muy detallada… (puede elegir varias).
2. Cómo quiere llamarte cuando le ayudas: «tu tutora de Biología», «tu
   compañero de estudio», «tu entrenadora»… (es el nombre de tu estilo).
3. Las frases que salen mientras piensas («Pensando…»): ofrece hacerlas
   de su carrera y sus gustos («Pipeteando», «Afinando la guitarra»…).
4. La frase del cuadro vacío donde escribe (ahora «¿Qué estudiamos hoy?»)
   y cómo le felicitas al terminar un test sin fallos.

`ts-perfil poner` con `claude.estilo` (el nombre del punto 2),
`textos.sugerencia` y `textos.elogio`. El tono y las frases mientras piensas
van solo en el encargo (los escribe quien construye).

## 8. Bloque «Tu panel»

Explícale el **Gestor** (el panel a la derecha de donde escribe): reloj,
pomodoro, botones de estudio, modelo y esfuerzo.

1. Los botones de estudio: enséñale qué hace cada uno en una frase
   (📝 Resumir, 🧩 Esquema, 💡 Explicar, ✅ Test, 🃏 Flashcards, 📅 Examen,
   📖 Glosario, 🎧 NotebookLM, 📋 Trabajo, 📷 Digitalizar, 🧮 Ejercicios,
   🔗 Referencia) y que elija cuáles quiere **a la vista** (varias
   respuestas); el resto irá dentro de «➕ Más».
2. ¿Hay algo que hace muy a menudo y merece su propio botón? (comentar
   textos, supuestos prácticos, casos clínicos, problemas de física…).
   Apunta qué haría y cómo se llamaría.
3. Cómo quiere llamar al panel (ahora «Gestor»).
4. Los datos curiosos de la franja y del Rincón: de qué los quiere (su
   carrera, sus aficiones, una mezcla…).

`ts-perfil poner` con `panel.skills` (los de a la vista, en orden, por su
nombre: `resumir, esquema, test`), `panel.mas` (el resto, terminando en
`mi-estudio`: es su botón para cambiar el Estudio; los botones propios los
añade quien los construya), `textos.gestor_titulo` y `textos.dato` (el
título de la franja: «Un dato de Biología», «Un dato curioso»).

## 9. Bloque «Detalles»

1. **Sonido** al terminar un pomodoro: hazle oír las opciones de una en
   una con `ts-perfil sonido <tipo>` (`campanita`, `gota`, `pajarito`,
   `xilofono`, `cuenco`; avísale de que suba el volumen). Al final vuelve a
   ejecutar el elegido: el último que suena es el que se queda.
2. **Casillas** del Repaso (lo que marca al hacer las tareas): cuadro
   (⬜ ✅), clásico, círculo, estrella, brote, o dos emojis suyos.
   `ts-perfil poner repaso.casillas=…` (`cuadro`, `clasico`, `circulo`,
   `estrella`, `brote` o los dos emojis separados por un espacio).

## 10. Resumen

Enséñale un resumen bonito y corto de todo (con sus emojis) y pregunta si
está todo bien o quiere cambiar algo. Cuando diga que sí:

- Si ya había un perfil construido (es un cambio), `ts-perfil copia`.
- Avísale: ahora lo preparas tú con calma (puede tardar un buen rato,
  entre 10 y 20 minutos), quizá salga la ventanita de la contraseña, y en
  cuanto termine le enseñas el resultado. Si tiene plan Pro, dile que esto
  gasta bastante de su uso de estas horas y que, si lo prefiere, lo hacéis
  más tarde.

## 11. Construir

Usa la skill `construir-estudio` (herramienta Skill) pasándole la carpeta
del perfil. Trabaja aparte y te devuelve un resumen. Mientras, no hace
falta que la persona haga nada.

Cuando vuelva:

1. Su **icono**: `ts-perfil muestrario <perfil>/temas.toml
   <perfil>/fuentes/icono.toml` lo enseña en el navegador. Si no le gusta,
   pregúntale qué cambiaría, retoca tú el dibujo (`fuentes/icono.toml`:
   cuadrícula de 16×16 y sus colores, que no cambian con el tema) y
   `ts-perfil icono`; como mucho un par de vueltas.
2. Enséñale tres de sus datos curiosos y cuéntale en dos frases cómo es su
   Rincón.
3. Si el resumen trae **avisos** (algo que no se pudo hacer), explícaselos
   sin jerga y qué se ha puesto en su lugar.

## 12. Instalar y reiniciar

1. Pregunta: «¿Lo pongo ya?». Avisa de que tarda un par de minutos.
2. `ts-perfil instalar`. Si falla, no le asustes: lee lo que dice,
   arréglalo en el perfil si es algo del perfil (`ts-perfil comprobar`
   ayuda) y vuelve a intentarlo; si no sabes arreglarlo, dile que su
   Estudio de ahora sigue funcionando y que se lo enseñe a quien le ayuda
   (el registro está en `~/.local/share/termstudy/cache/instalar-perfil.log`).
3. Si va bien: despídete con cariño y dile qué va a pasar: «El Estudio se
   va a cerrar y se abrirá solo en unos segundos, ya con todo lo tuyo. En
   🏡 General te espero para enseñarte cómo funciona». Después,
   `ts-perfil reiniciar`.

## Emojis

- **Primero, sugiere**: ofrece 4 emojis como opciones. Antes de ofrecerlos,
  compruébalos con `ts-perfil emoji <e1> <e2> …` (con `--asignatura` para
  las asignaturas) y ofrece solo los que salgan con ✓.
- **Si quiere buscar uno**, explícale cómo según su escritorio (lo dice
  `ts-perfil entorno`):
  - **KDE** (escritorio con «KDE»): «Pulsa a la vez la tecla **Meta** (la
    del logo, abajo a la izquierda) y la tecla del **punto**. Se abre el
    selector de emojis: escribe en el buscador lo que buscas (por ejemplo
    *seta*) y haz clic en el emoji; se copia solo. Vuelve aquí, haz **clic
    derecho → Pegar** donde escribes y pulsa **Enter**».
  - **GNOME**: «Pulsa la tecla **Super** (la del logo), escribe
    *caracteres* y abre **Caracteres**. Busca el emoji, haz clic en él y
    luego en **Copiar carácter**. Vuelve aquí, **clic derecho → Pegar** y
    **Enter**».
  - **Otro escritorio**: que te lo describa con palabras («una seta») y tú
    le propones unos cuantos.
  - **Windows** (escritorio «Windows»): «Pulsa a la vez la tecla
    **Windows** (la del logo) y la tecla del **punto**: sale el panel de
    emojis y el que elijas se escribe directamente donde escribes. Pulsa
    **Enter**».
- Comprueba lo que te pegue con `ts-perfil emoji`. Si sale ✗, explícale
  que ese en concreto se ve mal en el Estudio (se monta sobre el texto) y
  propón otros parecidos.
