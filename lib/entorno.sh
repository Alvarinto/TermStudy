# ── TermStudy · entorno aislado ────────────────────────────────────────
# Lo cargan (source) las envolturas de bin/ (zellij, yazi, claude…) y los
# lanzadores. Todo lo de TermStudy vive en ~/.local/share/termstudy, así
# que nada pisa la configuración del usuario (~/.config, ~/.claude, su
# shell, sus versiones de zellij o yazi…).
#
# Las carpetas XDG del usuario se guardan la primera vez en TS_USUARIO_*
# («-» = no estaba definida) para devolvérselas a los programas que no son
# de TermStudy (ts-externo, y fish en su config).

TS="$HOME/.local/share/termstudy"
export TERMSTUDY="$TS"
case ":$PATH:" in
    *":$TS/bin:"*) ;;
    *) export PATH="$TS/bin:$PATH" ;;
esac

TS_XDG=(XDG_CACHE_HOME XDG_STATE_HOME XDG_CONFIG_HOME XDG_DATA_HOME)

for _ts_v in "${TS_XDG[@]}"; do
    _ts_g="TS_USUARIO_$_ts_v"
    if [[ -z "${!_ts_g+x}" ]]; then
        if [[ -n "${!_ts_v+x}" ]]; then export "$_ts_g=${!_ts_v}"; else export "$_ts_g=-"; fi
    fi
done
unset _ts_v _ts_g

# Devuelve el entorno normal del usuario: sus carpetas XDG, su PATH sin
# las envolturas y nada de las variables propias del Estudio.
ts_entorno_usuario() {
    local v g limpio="" d
    for v in "${TS_XDG[@]}"; do
        g="TS_USUARIO_$v"
        if [[ "${!g:-}" == "-" ]]; then unset "$v"; elif [[ -n "${!g:-}" ]]; then export "$v=${!g}"; fi
    done
    IFS=: read -ra _ts_dirs <<< "$PATH"
    for d in "${_ts_dirs[@]}"; do
        [[ "$d" == "$TS/bin" ]] || limpio="${limpio:+$limpio:}$d"
    done
    export PATH="$limpio"
    for v in $(compgen -e); do
        case "$v" in
            TERMSTUDY | TS_USUARIO_* | ZELLIJ | ZELLIJ_* | YAZI_* | STARSHIP_* | CLAUDE_CONFIG_DIR | MADO_SOCKET | RIO_CONFIG_HOME)
                unset "$v" ;;
        esac
    done
}

# Ruta del programa de verdad, fuera de las envolturas (claude, fish, glow…).
ts_real() {
    local d
    IFS=: read -ra _ts_dirs <<< "$PATH:$HOME/.local/bin:/usr/local/bin:/usr/bin"
    for d in "${_ts_dirs[@]}"; do
        [[ -n "$d" && "$d" != "$TS/bin" && -x "$d/$1" ]] || continue
        printf '%s\n' "$d/$1"
        return 0
    done
    return 1
}
