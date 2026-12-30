# ── TermStudy · los plugins de la app de escritorio de Claude ────────────
# Lo cargan (source) install.sh y uninstall.sh, después de lib/entorno.sh
# (usa $TS; y python3 para leer lo que responde claude). Qué «claude» los
# registra y cómo se miran y se quitan. Van en ~/.claude, así que el comando
# siempre se ejecuta con `env -u CLAUDE_CONFIG_DIR`. Hace falta Claude Code
# ≥ 2.1.345 (la versión con la que se probó el modo app).

# Dentro de una sesión de Claude Code, cada claude que se lanzara intentaría
# abrir el mismo puerto de depuración y saldría con EADDRINUSE.
unset BUN_INSPECT BUN_INSPECT_CONNECT_TO BUN_INSPECT_NOTIFY

CLAUDE_APP_MINIMA="2.1.345"

# Versión (x.y.z) de un binario de Claude Code; vacío si no responde.
claude_app_version() {
    "$1" --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1 || true
}

# ¿$1 ≥ $2?
claude_app_al_menos() {
    [[ -n "$1" && "$(printf '%s\n%s\n' "$1" "$2" | sort -V | head -1)" == "$2" ]]
}

# Todos los claude de la persona, en orden: los del PATH, ~/.local/bin (donde
# va el oficial) y los de siempre; sin los del Estudio ni repetidos.
claude_app_candidatos() {
    local d visto=":" dirs
    IFS=: read -ra dirs <<< "$PATH:$HOME/.local/bin:/usr/local/bin:/usr/bin"
    for d in "${dirs[@]}"; do
        [[ -n "$d" && "$d" != "$TS/bin" && "$visto" != *":$d:"* && -x "$d/claude" ]] || continue
        visto+="$d:"
        printf '%s\n' "$d/claude"
    done
}

# Ruta del claude que sirve: el primero de la persona que sea lo bastante
# nuevo o, si no, el que descarga la app de escritorio (el de versión más
# alta). Sin ninguno, error.
claude_app_buscar() {
    local v base c
    while IFS= read -r c; do
        v="$(claude_app_version "$c")"
        if claude_app_al_menos "$v" "$CLAUDE_APP_MINIMA"; then printf '%s\n' "$c"; return 0; fi
    done < <(claude_app_candidatos)
    base="${TS_USUARIO_XDG_CONFIG_HOME:--}"
    [[ "$base" != - && -n "$base" ]] || base="${XDG_CONFIG_HOME:-$HOME/.config}"
    # <versión>/<hash>/claude: de la más alta a la más baja.
    while IFS= read -r c; do
        [[ -x "$c" ]] || continue
        v="$(claude_app_version "$c")"
        if claude_app_al_menos "$v" "$CLAUDE_APP_MINIMA"; then printf '%s\n' "$c"; return 0; fi
    done < <(find "$base/Claude/claude-code" -mindepth 3 -maxdepth 3 -name claude \( -type f -o -type l \) 2>/dev/null \
                 | awk -F/ '{ print $(NF-2) "\t" $0 }' | LC_ALL=C sort -t$'\t' -k1,1Vr | cut -f2-)
    return 1
}

# Carpeta del marketplace «termstudy» registrado en ~/.claude; nada si no hay
# y «?» si claude no responde algo que se entienda.
claude_app_marketplace() {
    env -u CLAUDE_CONFIG_DIR "$1" plugin marketplace list --json 2>/dev/null | python3 -I -c '
import json, sys
try:
    lista = json.load(sys.stdin)
except ValueError:
    lista = None
if not isinstance(lista, list):
    print("?")
    sys.exit()
for m in lista:
    if isinstance(m, dict) and m.get("name") == "termstudy":
        print(m.get("path") or m.get("installLocation") or "?")
        break
'
}

# Los plugins de TermStudy instalados en ~/.claude (ámbito de usuario), uno por
# línea: «id si|no versión carpeta» (activado o no, su versión y de dónde lo
# lee Claude); «?» si claude no responde algo que se entienda.
claude_app_plugins() {
    env -u CLAUDE_CONFIG_DIR "$1" plugin list --json 2>/dev/null | python3 -I -c '
import json, sys
try:
    lista = json.load(sys.stdin)
except ValueError:
    lista = None
if not isinstance(lista, list):
    print("?")
    sys.exit()
for p in lista:
    if (isinstance(p, dict) and p.get("scope") == "user"
            and p.get("id") in ("termstudy@termstudy", "termstudy-estudio@termstudy")):
        print(p["id"], "si" if p.get("enabled") else "no", p.get("version") or "?",
              p.get("readFromFolder") or "?")
'
}

# Quita de ~/.claude los dos plugins y el marketplace «termstudy» si son de
# esta instalación (el marketplace apunta a $2, o ya no está). Lo que los
# plugins guardaron en ~/.claude/plugins/store se queda. Devuelve 0 si no
# queda nada, 2 si el marketplace es de otra carpeta (y no toca nada) y 1 si
# algo no se ha podido quitar.
claude_app_quitar() {
    local c="$1" propio="$2" actual p
    actual="$(claude_app_marketplace "$c")"
    [[ "$actual" != "?" ]] || return 1
    if [[ -n "$actual" && "$(realpath -m "$actual")" != "$(realpath -m "$propio")" ]]; then
        return 2
    fi
    for p in termstudy@termstudy termstudy-estudio@termstudy; do
        env -u CLAUDE_CONFIG_DIR "$c" plugin uninstall "$p" --scope user >/dev/null 2>&1 || true
    done
    env -u CLAUDE_CONFIG_DIR "$c" plugin marketplace remove termstudy >/dev/null 2>&1 || true
    [[ -z "$(claude_app_plugins "$c")" && -z "$(claude_app_marketplace "$c")" ]] || return 1
}

# Lo mismo con un mensaje para la persona (lo usan el instalador y el
# desinstalador; ok y aviso son suyos). Para quitar vale el claude que haya,
# aunque sea viejo. Falla (1) solo si los plugins de esta instalación siguen
# en ~/.claude: entonces no hay que borrar $1, o quedarían rotos.
claude_app_quitar_y_contar() {
    local c r=1
    c="$(claude_app_buscar || claude_app_candidatos | head -1)"
    if [[ -n "$c" ]]; then claude_app_quitar "$c" "$1"; r=$?; fi
    case $r in
        0) ok "plugins termstudy y termstudy-estudio quitados de ~/.claude" ;;
        2) aviso "El marketplace «termstudy» de ~/.claude es de otra carpeta: no es de esta instalación y no lo toco"; r=0 ;;
        *) aviso "No he podido quitar los plugins de la app de Claude (dejo su carpeta $1 para que no se rompan): en una terminal, «claude plugin uninstall termstudy@termstudy», «claude plugin uninstall termstudy-estudio@termstudy» y «claude plugin marketplace remove termstudy»" ;;
    esac
    return $r
}
