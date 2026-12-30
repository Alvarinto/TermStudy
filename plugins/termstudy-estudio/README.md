# termstudy-estudio

Las skills de estudio (`/resumir`, `/esquema`, `/test`…) y el estilo de
salida del Estudio, empaquetados como plugin para la **app de escritorio de
Claude** (modo app). En el repo solo están el manifiesto y este README: las
carpetas `skills/` y `output-styles/` las copia `tools/perfil.py preparar`
desde `claude/` del escenario, ya con los valores del perfil.

Se instala activado en el ámbito de usuario (`~/.claude`), pero el mod
`termstudy` lo rechaza (`plugin.register`) en cualquier sesión cuya carpeta
no esté dentro de `~/Estudio`: así no aparece en las demás sesiones de la
persona. La terminal no lo usa: allí las skills van en su `CLAUDE_CONFIG_DIR`.
