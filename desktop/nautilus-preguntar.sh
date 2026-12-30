#!/bin/sh
# Clic derecho en Nautilus (Scripts → Preguntar a Claude): manda a Claude, en
# la app de escritorio, los archivos o carpetas seleccionados. Nautilus los
# pasa por la variable, una ruta por línea.
[ -n "$NAUTILUS_SCRIPT_SELECTED_FILE_PATHS" ] || exit 0
printf '%s\n' "$NAUTILUS_SCRIPT_SELECTED_FILE_PATHS" | grep -v '^$' \
    | xargs -d '\n' -r "@TS@/bin/ts-app" preguntar
