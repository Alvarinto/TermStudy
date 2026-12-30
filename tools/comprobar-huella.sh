#!/usr/bin/env bash
# Prueba de huella: comprueba que instalar y usar TermStudy no toca nada del
# usuario fuera de lo permitido. Pensada para la VM.
#
#   tools/comprobar-huella.sh [--superficie S] foto antes.txt      antes de instalar
#   (instalar, abrir el Estudio, usarlo un rato, cerrarlo)
#   tools/comprobar-huella.sh foto despues.txt
#   tools/comprobar-huella.sh [--superficie S] comparar antes.txt despues.txt
#
# --superficie terminal|app|ambas (por defecto, la instalada o terminal): con
# app o ambas se permite además lo que el modo app toca de ~/.claude (los dos
# plugins, en el ámbito de usuario) y sus lanzadores y menús.
#
# La foto es la lista de archivos de $HOME con su tamaño y fecha. Al
# comparar, todo cambio que no esté en PERMITIDO se marca como fallo.
set -euo pipefail

SUPERFICIE=""
if [[ "${1:-}" == --superficie ]]; then SUPERFICIE="${2:?falta la superficie}"; shift 2; fi
[[ -n "$SUPERFICIE" ]] || SUPERFICIE="$(cat "$HOME/.local/share/termstudy/datos/superficie" 2>/dev/null || echo terminal)"
case "$SUPERFICIE" in terminal | app | ambas) ;; *) echo "Superficie desconocida: $SUPERFICIE"; exit 2 ;; esac

# El lanzador (.desktop) lleva el id del perfil instalado; si aún no hay
# perfil.env (foto de «antes»), vale cualquier .desktop.
ID="$(sed -n 's/^P_ESTUDIO_ID=//p' "$HOME/.local/share/termstudy/datos/perfil.env" 2>/dev/null | head -1 | tr -d "\"'" || true)"
ID="${ID//./\\.}"
# El lanzador de la app lleva «-app» si conviven las dos superficies. Al registrar
# los plugins, Claude Code puede renovar (o vaciar, si caducó) su sesión en
# .credentials.json: es suyo, no de TermStudy.
APP=""
[[ "$SUPERFICIE" == terminal ]] || APP='|\.local/share/applications/'"${ID:-[^/]+}"'-app\.desktop$'\
'|\.local/share/kio/servicemenus/termstudy-preguntar-app\.desktop$'\
'|\.local/share/nautilus/scripts/Preguntar a Claude$'\
'|\.claude\.json$'\
'|\.claude/\.credentials\.json$'\
'|\.claude/settings\.json$'\
'|\.claude/plugins/(known_marketplaces|installed_plugins)\.json$'\
'|\.claude/plugins/cache/termstudy/'\
'|\.claude/plugins/store/termstudy'

# Lo único que TermStudy puede crear o cambiar fuera de su carpeta.
PERMITIDO='^(\.local/share/termstudy/|Estudio/'\
'|\.local/share/applications/('"${ID:-[^/]+}"'\.desktop|mimeinfo\.cache|intent\.cache)$'\
'|\.local/share/icons/hicolor/'\
'|\.local/share/fonts/termstudy/|\.cache/fontconfig/'\
'|\.local/share/kio/servicemenus/termstudy-preguntar\.desktop$'\
'|\.config/plasma-org\.kde\.plasma\.desktop-appletsrc$'\
'|\.local/bin/claude$|\.local/share/claude/'\
'|\.config/ghostty/config\.ghostty$'"$APP"')'
# (Ghostty crea ese config.ghostty VACÍO si el usuario no tiene config
# propia, aunque se lance con --config-default-files=false.)

# Ruido de la sesión gráfica y del navegador que no tiene que ver.
IGNORAR='^(\.cache/(mozilla|thumbnails|ksycoca|plasma|kioexec|spectacle|kwin|mesa_shader_cache)|\.local/share/(recently-used\.xbel|baloo|user-places)|\.config/(zen|mozilla|chromium|session|kwinoutputconfig|konsolesshconfig)'\
'|\.local/share/(klipper|kactivitymanagerd)/'\
'|\.local/state/[^/]+staterc$|\.local/state/dnf5\.log|\.local/state/claude/locks/'\
'|\.claude/(sessions|backups)/|\.local/share/claude/versions/'\
'|\.npm/_logs/)'
# (.npm/_logs: el instalador oficial de Claude Code llama a npm para quitar su
# versión antigua de npm, si la hubiera.)

# Fish del usuario: sus cambios son ruido solo si ya usaba fish (la carpeta
# existía en la foto de «antes»). Si aparece nueva, el fish del Estudio no está aislado.
FISH='^(\.local/share/fish|\.cache/fish)/'

foto() {
    (cd "$HOME" && find . -xdev \( -type f -o -type l \) -printf '%P\t%s\t%T@\n' 2>/dev/null) \
        | LC_ALL=C sort > "$1"
    echo "Foto de $HOME en $1 ($(wc -l < "$1") archivos)"
}

comparar() {
    local cambios fallos retirados=0 f 
    # Se excluye la propia foto si está en $HOME (cambia al hacerla).
    local propias; propias="$(for f in "$1" "$2"; do realpath -m "$f"; done)"
    cambios="$(diff <(cut -f1-3 "$1") <(cut -f1-3 "$2") | grep '^[<>]' | cut -c3- | cut -f1 | LC_ALL=C sort -u || true)"
    while IFS= read -r f; do
        [[ -n "$f" && "$propias" == *"$HOME/$f"* ]] && cambios="$(printf '%s\n' "$cambios" | grep -vxF -- "$f" || true)"
    done <<< "$cambios"
    # Copias hechas DESPUÉS de la foto de «antes»: una copia vieja no tapa un cambio nuevo.
    # Se busca con -e y la ruta literal (nada de patrones: el nombre puede llevar [ * ?).
    local copias="$HOME/.local/share/termstudy/copias" sin="" restaurados=0 c n hay
    local nuevas=()
    for c in "$copias"/*/; do
        [[ -d "$c" && "$c" -nt "$1" ]] && nuevas+=("${c%/}")
    done
    while IFS= read -r f; do
        [[ -n "$f" ]] || continue
        hay=0
        for c in "${nuevas[@]}"; do
            for n in "$c"/*/; do
                if [[ -e "${n}$f" || -L "${n}$f" ]]; then hay=1; break 2; fi
            done
        done
        if [[ $hay -eq 1 && ! -e "$HOME/$f" && ! -L "$HOME/$f" ]]; then
            retirados=$((retirados + 1))   # ya no está, pero sí en copias: se retiró a propósito
        elif [[ $hay -eq 1 ]]; then
            restaurados=$((restaurados + 1))   # restaurado: lo anterior está en copias
        else
            sin+="$f"$'\n'
        fi
    done <<< "$cambios"
    cambios="$sin"
    fallos="$(printf '%s\n' "$cambios" | grep -v '^$' | grep -Ev "$PERMITIDO" | grep -Ev "$IGNORAR" || true)"
    # Fish: ruido solo dentro de carpetas que ya existían antes.
    local fish_ok="" pre
    while IFS= read -r f; do
        [[ -n "$f" ]] || continue
        if [[ "$f" =~ $FISH ]]; then
            pre="${BASH_REMATCH[1]}/"
            if grep -qF -- "$pre" "$1"; then continue; fi
        fi
        fish_ok+="$f"$'\n'
    done <<< "$fallos"
    fallos="$(printf '%s' "$fish_ok" | grep -v '^$' || true)"
    echo "Cambios dentro de lo permitido: $(printf '%s\n' "$cambios" | grep -Ec "$PERMITIDO" || true)"
    echo "Retirados a copias de seguridad: $retirados"
    echo "Restaurados (lo anterior está en copias): $restaurados"
    if [[ -n "$fallos" ]]; then
        echo "✗ Cambios FUERA de lo permitido:"
        printf '%s\n' "$fallos" | sed 's/^/   /'
        return 1
    fi
    echo "✓ Nada fuera de lo permitido"
}

case "${1:-}" in
    foto) foto "${2:?falta el archivo}" ;;
    comparar) comparar "${2:?falta antes}" "${3:?falta después}" ;;
    *) sed -n '2,12p' "$0"; exit 2 ;;
esac
