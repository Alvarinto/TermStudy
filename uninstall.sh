#!/usr/bin/env bash
# ── TermStudy · desinstalador ──────────────────────────────────────────
# Uso:  bash uninstall.sh          quita el Estudio y conserva tus datos
#       bash uninstall.sh --todo   además manda tus datos a la Papelera
#       --prueba                   no toca la barra de KDE (HOME de pruebas)
#       --si                       no pregunta (para scripts y pruebas)
#
# Todo lo de TermStudy vive en ~/.local/share/termstudy: tu configuración
# (~/.config, tu shell) nunca se tocó, y ~/.claude solo si lo instalaste para
# la app de escritorio de Claude (sus dos plugins, que también se quitan).
# Esto quita lo que apunta el manifiesto (restaurando un original si alguna
# vez se pisó), el icono, el anclaje a la barra y los menús de clic derecho.
#
# NO toca ~/Estudio (tus apuntes) ni los programas del sistema (dnf, pacman). Tus
# datos del Estudio (conversaciones con Claude, progreso del Repaso…) se
# quedan en ~/.local/share/termstudy salvo con --todo.

set -uo pipefail
# Dentro de una sesión de Claude Code, cada claude que se lanzara intentaría
# abrir el mismo puerto de depuración y saldría con EADDRINUSE.
unset BUN_INSPECT BUN_INSPECT_CONNECT_TO BUN_INSPECT_NOTIFY

TS="$HOME/.local/share/termstudy"
COPIAS="$TS/copias"
ORIGINALES="$COPIAS/originales"
DATOS="$TS/datos"
MANIFIESTO="$DATOS/manifiesto.txt"
# Identificador de la app y demás valores del perfil instalado (P_*).
# shellcheck source=/dev/null
[[ -f "$DATOS/perfil.env" ]] && source "$DATOS/perfil.env"
APP="${P_ESTUDIO_ID:-es.termstudy.estudio}"

c_ok=$'\e[32m'; c_paso=$'\e[1;33m'; c_aviso=$'\e[35m'; c_0=$'\e[0m'
paso()  { printf '\n%s🍂 %s%s\n' "$c_paso" "$*" "$c_0"; }
ok()    { printf '   %s✓%s %s\n' "$c_ok" "$c_0" "$*"; }
aviso() { printf '   %s•%s %s\n' "$c_aviso" "$c_0" "$*"; }

todo=0; prueba=0; si=0; conservar=""
for a in "$@"; do
    case "$a" in
        --todo) todo=1 ;;
        --prueba) prueba=1 ;;
        --si) si=1 ;;
    esac
done

if [[ ! -f "$MANIFIESTO" ]]; then
    echo "No encuentro una instalación de TermStudy (falta $MANIFIESTO)."
    exit 1
fi

if [[ $todo == 1 ]]; then
    pregunta="¿Desinstalar TermStudy y mandar a la Papelera tus conversaciones con Claude y tu progreso del Repaso? Tus apuntes no se tocan. [s/N] "
else
    pregunta="¿Seguro que quieres desinstalar TermStudy? Tus apuntes y tus datos del Estudio no se tocan. [s/N] "
fi
if [[ $si == 1 ]]; then r=s; else read -rp "$pregunta" r || r=""; fi
[[ "$r" =~ ^[sS] ]] || { echo "No se ha tocado nada."; exit 0; }

paso "Cerrando el Estudio"
if [[ -x "$TS/bin/zellij" ]]; then
    "$TS/bin/zellij" kill-session estudio >/dev/null 2>&1 || true
    "$TS/bin/zellij" delete-session estudio >/dev/null 2>&1 || true
fi
ok "sesión cerrada"

# El mod del Estudio de terminal (en su propia configuración, $TS/claude).
if [[ "$(cat "$DATOS/superficie" 2>/dev/null)" != app ]]; then
    paso "Quitando el Gestor de Claude"
    if [[ -x "$TS/bin/claude" ]]; then
        "$TS/bin/claude" plugin uninstall termstudy@termstudy >/dev/null 2>&1 || true
        "$TS/bin/claude" plugin marketplace remove termstudy >/dev/null 2>&1 || true
    fi
    ok "mod desinstalado"
fi

# La app de escritorio de Claude: sus plugins viven en ~/.claude (ámbito de
# usuario), no en la carpeta de TermStudy. Un marketplace «termstudy» de otra
# carpeta (una prueba de quien lo desarrolla) no es de esta instalación.
app_instalada() {
    case "$(cat "$DATOS/superficie" 2>/dev/null)" in app | ambas) return 0 ;; esac
    grep -qF "\"$DATOS/plugins-app\"" "$HOME/.claude/plugins/known_marketplaces.json" 2>/dev/null
}
if app_instalada; then
    paso "Quitando el Gestor de la app de escritorio de Claude"
    for lib in "$TS/lib" "$(dirname "${BASH_SOURCE[0]}")/lib"; do
        if [[ -f "$lib/entorno.sh" && -f "$lib/claude-app.sh" ]]; then
            # shellcheck source=/dev/null
            source "$lib/entorno.sh"; source "$lib/claude-app.sh"
            break
        fi
    done
    # Con el claude que ya haya (sin instalar nada si no hay), y solo si el
    # marketplace es el de esta instalación.
    if declare -F claude_app_quitar_y_contar >/dev/null; then
        claude_app_quitar_y_contar "$DATOS/plugins-app" || conservar="$DATOS/plugins-app"
    else
        conservar="$DATOS/plugins-app"
        aviso "No encuentro lib/claude-app.sh: quita los plugins en una terminal con «claude plugin uninstall termstudy@termstudy», «claude plugin uninstall termstudy-estudio@termstudy» y «claude plugin marketplace remove termstudy»"
    fi
    if [[ $todo == 1 ]]; then
        # Lo que los plugins guardaron en ~/.claude/plugins/store (el tema elegido…).
        for f in "$HOME"/.claude/plugins/store/termstudy_*.json "$HOME"/.claude/plugins/store/termstudy-estudio_*.json; do
            [[ -e "$f" ]] || continue
            if gio trash "$f" 2>/dev/null; then ok "a la Papelera: ${f##*/}"; else aviso "no he podido mandar a la Papelera $f"; fi
        done
    fi
fi

paso "Quitando el icono de la barra de tareas"
# El de la terminal (o el de la app, si es la única) y el «… en la app».
SCRIPT='
const MIOS = ["'"$APP"'.desktop", "'"$APP"'-app.desktop"];
const mio = x => MIOS.some(m => x.indexOf(m) >= 0);
for (const panel of panels()) {
  for (const w of panel.widgets()) {
    if (w.type !== "org.kde.plasma.icontasks" && w.type !== "org.kde.plasma.taskmanager") continue;
    w.currentConfigGroup = ["General"];
    let l = w.readConfig("launchers", []);
    if (typeof l === "string") l = l ? l.split(",") : [];
    if (!l.some(mio)) continue;
    w.writeConfig("launchers", l.filter(x => !mio(x)));
    w.reloadConfig();
  }
}'
if [[ $prueba == 1 ]]; then
    aviso "Modo prueba: la barra no se toca"
elif dbus-send --session --print-reply --dest=org.kde.plasmashell /PlasmaShell \
    org.kde.PlasmaShell.evaluateScript "string:$SCRIPT" >/dev/null 2>&1; then
    ok "desanclado"
else
    aviso "no había sesión de KDE: quítalo a mano si sigue ahí"
fi

paso "Quitando lo que instaló TermStudy"
restaurados=0; borrados=0
# Al revés: lo último instalado primero.
while IFS= read -r ruta; do
    [[ -n "$ruta" && "$ruta" == "$HOME"/* ]] || continue
    [[ "$ruta" == "$conservar" ]] && continue   # los plugins de la app que siguen en ~/.claude
    rel="${ruta#"$HOME"/}"
    if [[ -e "$ORIGINALES/$rel" ]]; then
        rm -rf "$ruta"
        mkdir -p "$(dirname "$ruta")"
        cp -a "$ORIGINALES/$rel" "$ruta"
        restaurados=$((restaurados + 1))
    elif [[ -e "$ruta" ]]; then
        rm -rf "$ruta"
        borrados=$((borrados + 1))
    fi
done < <(tac "$MANIFIESTO")
ok "$borrados archivos quitados"
[[ $restaurados -eq 0 ]] || ok "$restaurados originales restaurados"

# Lo que se genera solo (layouts, cachés, estado, el tema elegido con 🎨)
# no es de nadie.
# Tampoco la base de la versión anterior ni las marcas de ts-actualizar.
rm -rf "$TS/cache" "$TS/estado" "$TS/config" "$TS/opt" "$TS/bin" "$TS/lib" "$TS/anterior"
rm -f "$MANIFIESTO" "$DATOS/version" "$DATOS"/{novedad,actualizacion}.json "$DATOS"/{actualizar.lock,ventanita.lock,actualizacion-a-medias}
rm -f "${XDG_RUNTIME_DIR:-/tmp}"/termstudy-visor.* "${XDG_RUNTIME_DIR:-/tmp}/termstudy-apuntes.sock"
for d in "$HOME/.local/share/fonts/termstudy" "$HOME/.local/share/kio/servicemenus" "$HOME/.local/share/nautilus/scripts"; do
    rmdir "$d" 2>/dev/null || true
done
# Carpetas de TermStudy que se han quedado vacías.
find "$TS" -mindepth 1 -depth -type d -empty -delete 2>/dev/null || true
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
fc-cache -f >/dev/null 2>&1 || true

paso "Tus datos del Estudio"
if [[ $todo == 1 && -n "$conservar" ]]; then
    # Con ellos iría la carpeta de los plugins que siguen en ~/.claude.
    aviso "No los mando a la Papelera mientras los plugins de la app sigan en ~/.claude: quítalos y vuelve a ejecutar «bash uninstall.sh --todo»"
elif [[ $todo == 1 ]]; then
    if gio trash "$TS" 2>/dev/null; then
        ok "enviados a la Papelera (se pueden recuperar desde el gestor de archivos)"
    else
        aviso "no he podido mandarlos a la Papelera: siguen en $TS"
    fi
elif [[ -d "$TS" ]]; then
    ok "se quedan en $TS (conversaciones con Claude, progreso del Repaso, tu perfil…)"
    echo "     Si vuelves a instalar TermStudy, los recupera. Para quitarlos: bash uninstall.sh --todo"
fi

paso "Hecho"
echo "   Tus apuntes siguen en ~/Estudio."
echo "   Los programas del sistema (ghostty o rio, fish, fastfetch, glow…) se"
echo "   quedan: quítalos con el gestor de paquetes si ya no los quieres."
