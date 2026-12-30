# Gestor (mod de TermStudy)

Mod de Claude Code para **TermStudy**, un entorno de estudio con Claude
pensado para manejarse con el ratón.

- **Panel Gestor** (se abre solo o con `/gestor`): reloj, pomodoro de
  25/5 minutos con botones, contador de pomodoros del día y botones para
  cambiar de **modelo** (Haiku, Sonnet, Opus) y de **esfuerzo** con el ratón.
- **Botones de skills** a la vista o en «➕ Más», con el orden que quiera la
  persona (🔧 Botones → `ts-botones`, que guarda `datos/panel.json`).
- **Franja de datos curiosos** encima del cuadro de escribir (los del perfil,
  `share/datos.txt`), con un botón para ver otro (también `/dato`).
- **Campanita** al terminar un pomodoro o una respuesta larga de Claude
  (en la terminal necesita `pw-play` o `paplay`; en la app la toca la app).

En la **app de escritorio de Claude** (modo app) el mismo mod hace otro
Gestor, y solo en las sesiones cuya carpeta está dentro de `~/Estudio` (en
las demás, solo 🎨 y el tema):

- Gestor con reloj, pomodoro (compartido con el de la terminal), botones de
  skills y el modelo a la vista (se cambia con el selector de la app); su
  botón, junto al modelo; franja encima del cuadro con ↻, el dato curioso y
  el pomodoro a la derecha mientras corre; clic derecho sobre lo
  seleccionado en el chat (flashcards, explicar, glosario).
- El tema del Estudio pinta toda la app (solo hay uno): 🎨 junto al modelo,
  en todas las sesiones, abre el panel para cambiarlo o quitarlo.
- Admite el plugin `termstudy-estudio` (skills y estilo) solo ahí; pone el
  estilo, el idioma y los verbos del Estudio (`settings.read`), su persona
  (`prompt.compose`, variante app de `claude/CLAUDE.md`) y los programas del
  Estudio en el `PATH`.

Cómo sabe dónde está: con `CLAUDE_CONFIG_DIR` (lo pone el Estudio de
terminal; la app nunca) es la terminal; si no, la app. Código: `register.tsx`
reparte, `comun.ts`, `terminal.tsx` y `app.tsx`. Tests: `claude plugin test`
sobre el escenario montado (ver `CLAUDE.md` del repo).

Se instala con el instalador de TermStudy (`install.sh`), que antes cambia
los marcadores `@…@` por los valores del perfil y genera `hooks/datos.ts` y
`hooks/app-perfil.ts`.
