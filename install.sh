#!/usr/bin/env bash
# ── TermStudy · instalador ─────────────────────────────────────────────
# Uso:  bash install.sh              instala todo
#       bash install.sh --solo X     solo un paso: comprobar, paquetes,
#                                    python, binarios, fuentes, configs,
#                                    base, claude, claude_config, mod,
#                                    mod_app, lanzador
#       bash install.sh --prueba     sin tocar el sistema (ni dnf ni la
#                                    barra de KDE): para probar en un HOME
#                                    de pruebas o en un contenedor
#       bash install.sh --perfil R   con el perfil de la carpeta R
#       bash install.sh --terminal T con el terminal T: ghostty (por
#                                    defecto) o rio; se recuerda
#       bash install.sh --superficie S  dónde se usa el Estudio: terminal (por
#                                    defecto), app (la app de escritorio de
#                                    Claude, sin terminal) o ambas; se recuerda
#       bash install.sh --estrenar   los valores de partida del perfil (tema,
#                                    modelo, esfuerzo) sustituyen a los que
#                                    hubiera; es automático al pasar del
#                                    perfil «inicial» a uno propio
#       bash install.sh --actualizar lo usa ts-actualizar: el perfil es el que
#                                    está instalado (su copia), aunque el
#                                    original tenga cambios a medio hacer
#       bash install.sh --faltan     no instala nada: termina con 10 si haría
#                                    falta la contraseña para algún programa
#
# Perfil: --perfil, si no el de la última instalación, si no ./perfil (un
# fork), si no la copia del que está instalado (datos/perfil-instalado) y si
# no perfiles/inicial (el neutro: el Estudio arranca con /mi-estudio para que
# Claude prepare el perfil de la persona).
# tools/perfil.py monta con él un «escenario» (la base con el perfil encima
# y los marcadores @…@ ya sustituidos) y todo se instala desde ahí.
#
# Entorno aislado: todo va en ~/.local/share/termstudy (programas, configs,
# Claude Code con su propia carpeta, datos). No toca ~/.config, ~/.claude,
# ~/.local/bin ni la shell del usuario. Fuera de esa carpeta solo pone:
# ~/Estudio (con la guía), el icono y su .desktop, las fuentes en
# ~/.local/share/fonts/termstudy, el menú «Preguntar a Claude» de Dolphin y
# el icono en la barra de KDE. Todo queda en el manifiesto. Si no hay Claude
# Code, se instala el oficial (~/.local/bin/claude) y se comparte.
# Con --superficie app o ambas, la única excepción: los dos plugins de la app
# (termstudy y termstudy-estudio) se registran en ~/.claude, en el ámbito de
# usuario, porque la app no admite otra carpeta de configuración; además del
# menú «Preguntar a Claude» de la app (Dolphin y Nautilus).
#
# Es idempotente: se puede ejecutar varias veces sin romper nada.
# - Si alguna vez pisa un archivo que no era suyo, guarda el ORIGINAL en
#   ~/.local/share/termstudy/copias/originales/ (lo restaura uninstall.sh).
# - Cada ejecución guarda la versión anterior de lo que cambia en
#   ~/.local/share/termstudy/copias/<fecha>/.
# - Lo que una versión anterior instaló y esta ya no usa se guarda en la
#   copia de seguridad de esta ejecución en vez de borrarse.

set -euo pipefail
# Lanzado desde Claude Code (ts-perfil instalar), el entorno puede traer el
# inspector de Bun de esa sesión: cada «claude» de aquí intentaría abrirlo en
# el mismo puerto y saldría con EADDRINUSE antes de hacer nada.
unset BUN_INSPECT BUN_INSPECT_CONNECT_TO BUN_INSPECT_NOTIFY

VERSION="0.6.1"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FECHA="$(date +%Y%m%d-%H%M%S)"
# shellcheck source=lib/entorno.sh
source "$DIR/lib/entorno.sh"            # TS, ts_real
# shellcheck source=lib/claude-app.sh
source "$DIR/lib/claude-app.sh"         # claude_app_buscar
BIN="$TS/bin"                           # scripts y envolturas
OPT="$TS/opt"                           # binarios de verdad (zellij, yazi…)
CONFIG="$TS/config"
DATOS="$TS/datos"
CLAUDE_DIR="$TS/claude"                 # CLAUDE_CONFIG_DIR del Estudio
COPIAS="$TS/copias"
BACKUP="$COPIAS/$FECHA"
ORIGINALES="$COPIAS/originales"
MANIFIESTO="$DATOS/manifiesto.txt"
PRUEBA=0
ESTRENAR=0
ACTUALIZAR=0                            # lo lanza ts-actualizar (--actualizar)
SOLO_FALTAN=0                           # --faltan
PERFIL=""
PERFIL_COPIA="$DATOS/perfil-instalado"  # copia del perfil de la última instalación
TERMINAL=""                             # ghostty | rio (datos/terminal)
SUPERFICIE=""                           # terminal | app | ambas (datos/superficie)
SUPERFICIE_ANTERIOR=""                  # la de la instalación anterior, si la hay
DISTRO=""                               # fedora | arch (plataformas/distro)
SRC=""                                  # el escenario (lo prepara preparar_perfil)
AVISOS_FINALES=()                       # avisos que se repiten al terminar (p. ej. los del perfil)

# ── Mensajes bonitos ───────────────────────────────────────────────────
c_ok=$'\e[32m'; c_paso=$'\e[1;33m'; c_aviso=$'\e[35m'; c_err=$'\e[1;31m'; c_0=$'\e[0m'
paso()  { printf '\n%s🌱 %s%s\n' "$c_paso" "$*" "$c_0"; }
ok()    { printf '   %s✓%s %s\n' "$c_ok" "$c_0" "$*"; }
aviso() { printf '   %s•%s %s\n' "$c_aviso" "$c_0" "$*"; }
fallo() { printf '\n%s✗ %s%s\n' "$c_err" "$*" "$c_0" >&2; exit 1; }

# ── Utilidades ─────────────────────────────────────────────────────────

# Qué superficies se instalan (--superficie).
con_terminal() { [[ "$SUPERFICIE" != app ]]; }
con_app() { [[ "$SUPERFICIE" != terminal ]]; }

en_manifiesto() { grep -qxF "$1" "$MANIFIESTO" 2>/dev/null; }
# TOCADOS: lo que instala esta ejecución (para limpiar lo obsoleto al actualizar).
TOCADOS="$(mktemp)"
trap 'rm -f "$TOCADOS"' EXIT
apuntar() {
    mkdir -p "$DATOS"
    en_manifiesto "$1" || echo "$1" >> "$MANIFIESTO"
    echo "$1" >> "$TOCADOS"
}

# Guarda una copia de un archivo que vamos a cambiar: el original solo la
# primera vez (si aún no es nuestro) y, siempre, la versión anterior.
guardar_copia() {
    local destino="$1" rel
    [[ -e "$destino" ]] || return 0
    rel="${destino#"$HOME"/}"
    if ! en_manifiesto "$destino" && [[ ! -e "$ORIGINALES/$rel" ]]; then
        mkdir -p "$ORIGINALES/$(dirname "$rel")"
        cp -a "$destino" "$ORIGINALES/$rel"
    fi
    mkdir -p "$BACKUP/$(dirname "$rel")"
    cp -a "$destino" "$BACKUP/$rel"
}

# Sustituye @HOME@ y @TS@ por las carpetas reales y @PY@ por el Python con
# el que se lanzan los hooks de Claude (en Windows, el propio del Estudio).
plantilla() {
    sed -e "s|@HOME@|$HOME|g" -e "s|@TS@|$TS|g" -e "s|@PY@|python3|g" "$1"
}

# Copia un archivo (pasado por plantilla) y lo apunta en el manifiesto.
poner() {
    local origen="$1" destino="$2" tmp
    mkdir -p "$(dirname "$destino")"
    tmp="$(mktemp)"
    plantilla "$origen" > "$tmp"
    if [[ -e "$destino" ]] && ! cmp -s "$tmp" "$destino"; then
        guardar_copia "$destino"
    fi
    install -m 644 "$tmp" "$destino"
    rm -f "$tmp"
    apuntar "$destino"
}

# Copia una carpeta entera con poner().
poner_dir() {
    local origen="$1" destino="$2" f
    while IFS= read -r -d '' f; do
        poner "$f" "$destino/${f#"$origen"/}"
    done < <(find "$origen" -type f -print0)
}

# Descarga un archivo y comprueba su sha256; devuelve error si no puede. Con
# TS_DESCARGAS=<carpeta> reutiliza lo ya bajado (ts-actualizar y las pruebas).
descargar_opcional() {
    local url="$1" destino="$2" sha="$3" guardado="${TS_DESCARGAS:+$TS_DESCARGAS/$3}"
    if [[ -n "$guardado" ]] && echo "$sha  $guardado" | sha256sum -c --status - 2>/dev/null; then
        cp "$guardado" "$destino"
        return
    fi
    curl -fsSL --retry 3 "$url" -o "$destino" || return 1
    echo "$sha  $destino" | sha256sum -c --quiet - || return 2
    # Es solo una caché: si no cabe, da igual.
    if [[ -n "$guardado" ]]; then mkdir -p "$TS_DESCARGAS" && cp "$destino" "$guardado" || rm -f "$guardado"; fi
}

# Lo mismo, pero sin el archivo no se sigue.
descargar() {
    local r=0
    descargar_opcional "$@" || r=$?
    [[ $r -ne 2 ]] || fallo "El archivo descargado no es el esperado: $1"
    [[ $r -eq 0 ]] || fallo "No se pudo descargar $1"
}

# Al actualizar no se baja otra vez lo que ya está instalado y entero: es más
# rápido y se puede volver a la versión anterior sin internet.
# datos/descargado/<nombre>: el sha de lo que se bajó y los de lo que instaló.
ya_descargado() {
    local apunte="$DATOS/descargado/$1"
    [[ $ACTUALIZAR == 1 && -f "$apunte" && "$(head -n 1 "$apunte")" == "$2" ]] || return 1
    tail -n +2 "$apunte" | sha256sum -c --status - 2>/dev/null || return 1
    apuntar "$apunte"
}
apuntar_descarga() {
    local apunte="$DATOS/descargado/$1" sha="$2"
    shift 2
    mkdir -p "$DATOS/descargado"
    { echo "$sha"; sha256sum "$@"; } > "$apunte"
    apuntar "$apunte"
}

# ── Pasos ──────────────────────────────────────────────────────────────

# Qué distribución es (por /etc/os-release, también las derivadas).
detectar_distro() {
    local id="" id_like=""
    # shellcheck source=/dev/null
    [[ -r /etc/os-release ]] && { id="$(. /etc/os-release; echo "${ID:-}")"; id_like="$(. /etc/os-release; echo "${ID_LIKE:-}")"; }
    case " $id $id_like " in
        *" fedora "*) DISTRO=fedora ;;
        *" arch "*) DISTRO=arch ;;
        *) DISTRO="" ;;
    esac
}

paso_comprobar() {
    paso "Comprobando el sistema"
    detectar_distro
    if [[ $PRUEBA == 1 ]]; then
        aviso "Modo prueba: no se instalan paquetes ni se toca la barra de KDE"
    else
        [[ -n "$DISTRO" ]] || fallo "Este instalador es para Fedora o Arch (y derivadas como CachyOS)."
        ok "$(. /etc/os-release; echo "${PRETTY_NAME:-$DISTRO}")"
    fi
    [[ $EUID -ne 0 ]] || fallo "Ejecútalo con tu usuario normal, sin sudo."
    [[ "$(uname -m)" == "x86_64" ]] || fallo "Hace falta un equipo x86_64."
    command -v curl >/dev/null || fallo "Falta curl."
    command -v python3 >/dev/null || fallo "Falta python3."
    if [[ "${XDG_CURRENT_DESKTOP:-}" != *KDE* ]]; then
        aviso "No parece una sesión de KDE: el icono no se anclará a la barra"
    fi
    mkdir -p "$DATOS"
    local anterior
    anterior="$(cat "$DATOS/version" 2>/dev/null || true)"
    if [[ -n "$anterior" && "$anterior" != "$VERSION" ]]; then
        ok "Actualizando TermStudy de $anterior a $VERSION"
    else
        ok "TermStudy $VERSION"
    fi
    ok "superficie: $SUPERFICIE"
    if con_terminal; then ok "terminal: $TERMINAL"; fi
}

# ── Migración propia del perfil ─────────────────────────────────────────
# Un perfil puede traer su propio paso de migración (p. ej. desde una
# instalación anterior hecha a mano): instalar/migrar.sh define
# `perfil_migrar`. La capa «instalar» solo vive en el escenario; no se copia.
paso_migrar() {
    [[ -f "$SRC/instalar/migrar.sh" ]] || return 0
    aviso "El perfil trae su propio paso de instalación (instalar/migrar.sh)"
    # shellcheck source=/dev/null
    source "$SRC/instalar/migrar.sh"
    if ! declare -F perfil_migrar >/dev/null; then
        aviso "el perfil trae instalar/migrar.sh pero no define perfil_migrar; se omite"
        return 0
    fi
    perfil_migrar
}

# Programas del sistema, con nombres genéricos que traduce el adaptador de
# la distribución (plataformas/distro/<distro>.sh).
paso_paquetes() {
    [[ $PRUEBA == 0 ]] || return 0
    [[ -n "$DISTRO" ]] || detectar_distro
    [[ -n "$DISTRO" ]] || fallo "No sé instalar programas en esta distribución."
    # shellcheck source=/dev/null
    source "$DIR/plataformas/distro/$DISTRO.sh"
    local paquetes
    if con_terminal; then
        # openssh: ts-actualizar comprueba con ssh-keygen la firma de cada versión.
        paquetes=("$TERMINAL" fish fastfetch glow python-textual git unzip xz pw-play
                  desktop-file-utils libnotify fd ripgrep wl-clipboard openssh)
    else
        # Solo la app de escritorio: sin terminal ni sus programas (python3 ya
        # lo pide paso_comprobar).
        paquetes=(desktop-file-utils libnotify openssh)
    fi
    if [[ "${XDG_CURRENT_DESKTOP:-}" == *KDE* ]]; then
        paquetes+=(kdialog)
        # Okular, solo si no hay ya un visor de PDF por defecto.
        if con_terminal && [[ -z "$(xdg-mime query default application/pdf 2>/dev/null)" ]]; then
            paquetes+=(okular)
        fi
    else
        paquetes+=(zenity)
    fi
    # shellcheck disable=SC2206
    paquetes+=($P_SISTEMA_PAQUETES)
    # Solo se pide la contraseña si de verdad falta algo (así ts-perfil
    # puede rehacer el Estudio sin pedirla).
    local faltan=() opcional=()
    mapfile -t faltan < <(distro_faltan "${paquetes[@]}")
    if [[ $SOLO_FALTAN == 1 ]]; then
        [[ ${#faltan[@]} -eq 0 ]] || exit 10
        return 0
    fi
    # Poppler (pdftoppm) ayuda pero no es imprescindible: va aparte, para que
    # su fallo no arrastre a los demás. Si lo pide el perfil, ya va en la lista.
    if ! command -v pdftoppm >/dev/null 2>&1 && [[ " ${faltan[*]} " != *" poppler "* ]]; then
        mapfile -t opcional < <(distro_faltan poppler)
        # Si ya se canceló la contraseña, la ventanita no vuelve a salir solo
        # por esto en cada cambio del Estudio. Se intenta otra vez desde un
        # terminal o cuando la contraseña hace falta de todos modos.
        if [[ -e "$DATOS/sin-poppler" && ${#faltan[@]} -eq 0 && ! -t 0 ]] && ! sudo -n true 2>/dev/null; then
            opcional=()
        fi
    fi
    # Una actualización que se instala sola no abre ventanitas.
    if [[ -n "${TS_SIN_CONTRASENA:-}" ]]; then opcional=(); fi
    if [[ ${#faltan[@]} -eq 0 && ${#opcional[@]} -eq 0 ]]; then
        ok "programas de $DISTRO_NOMBRE: ya estaba todo"
        return 0
    fi
    paso "Instalando programas de $DISTRO_NOMBRE (te pedirá tu contraseña)"
    if [[ ${#opcional[@]} -gt 0 ]]; then
        aviso "$POPPLER_PARA"
        # La ventanita de la contraseña (sin terminal) también lo dice.
        if [[ ${#faltan[@]} -gt 0 ]]; then
            export TS_CONTRASENA_MOTIVO="Hay que instalar algunos programas en el ordenador. $POPPLER_PARA"
        else
            export TS_CONTRASENA_MOTIVO="$POPPLER_PARA. Es opcional: si cancelas, el Estudio funciona igual"
        fi
    fi
    if [[ ${#faltan[@]} -gt 0 ]]; then preparar_sudo; fi
    # Poppler, el primero: es pequeño, y al final de una instalación larga la
    # contraseña ya habría caducado y saldría otra ventanita.
    if [[ ${#opcional[@]} -gt 0 ]]; then instalar_poppler; fi
    unset TS_CONTRASENA_MOTIVO
    if [[ ${#faltan[@]} -gt 0 ]]; then
        distro_instalar "${faltan[@]}"
        ok "${faltan[*]}"
    fi
}

POPPLER_PARA="Poppler: abre los PDF por páginas, para que Claude lea solo las que hacen falta y gastes menos"

# Sin «fallo» (por Poppler solo se avisa) y sin subshell: sin terminal, sudo
# recuerda la contraseña por proceso padre y volvería a abrir la ventanita.
instalar_poppler() {
    local sin="No he podido instalar Poppler. No pasa nada: el Estudio funciona igual, solo que con los PDF largos Claude gasta más."
    if ! pedir_sudo; then
        { mkdir -p "$DATOS" && : >"$DATOS/sin-poppler"; } 2>/dev/null || true
        sin="Poppler no se ha instalado porque hacía falta la contraseña. No pasa nada: el Estudio funciona igual, solo que con los PDF largos Claude gasta más."
    elif distro_instalar_opcional poppler; then
        ok "poppler"
        rm -f "$DATOS/sin-poppler" 2>/dev/null || true
        return 0
    fi
    aviso "$sin"
    AVISOS_FINALES+=("$sin Si lo quieres más adelante: pídele a Claude, o a quien te ayude con el ordenador, que instale «$(distro_nombre_paquete poppler)».")
}

# Sudo con la contraseña en una ventanita si no hay terminal (cuando el
# instalador lo lanza Claude con ts-perfil): ts-contrasena hace de askpass.
preparar_sudo() {
    pedir_sudo || fallo "Hace falta la contraseña para instalar programas."
}

# Como preparar_sudo, pero solo devuelve error (para lo opcional).
pedir_sudo() {
    # Instalándose sola, no hay nadie para escribir la contraseña.
    if [[ -n "${TS_SIN_CONTRASENA:-}" ]]; then command sudo -n true 2>/dev/null; return; fi
    # Lo primero: si la contraseña caduca a mitad, sudo vuelve a pedirla así.
    if [[ ! -t 0 ]]; then
        export SUDO_ASKPASS="$SRC/bin/ts-contrasena"
        chmod 755 "$SRC/bin/ts-contrasena" "$SRC/bin/ts-dialogo"
        sudo() { command sudo -A "$@"; }
    fi
    command sudo -n true 2>/dev/null && return 0
    sudo -v
}

# Módulos de Python del perfil ([sistema] pip, con versión exacta) en un
# entorno propio: nunca en el Python del sistema. Los usa ts-python.
paso_python() {
    [[ -n "${P_SISTEMA_PIP// /}" ]] || return 0
    paso "Preparando los módulos de Python del perfil"
    local venv="$OPT/python" m
    for m in $P_SISTEMA_PIP; do
        [[ "$m" =~ ^[A-Za-z0-9._-]+(\[[A-Za-z0-9._,-]+\])?==[A-Za-z0-9.+!_-]+$ ]] \
            || fallo "[sistema] pip: «$m» necesita su versión exacta (nombre==versión)"
    done
    mkdir -p "$OPT"
    [[ -x "$venv/bin/python" ]] || python3 -m venv --system-site-packages "$venv" \
        || fallo "No se pudo crear el entorno de Python del Estudio"
    # shellcheck disable=SC2086
    "$venv/bin/python" -m pip install --quiet --disable-pip-version-check $P_SISTEMA_PIP \
        || fallo "No se pudieron instalar los módulos de Python: $P_SISTEMA_PIP"
    apuntar "$venv"
    ok "$P_SISTEMA_PIP"
}

# Versiones fijas y probadas, con su sha256.
BINARIOS=(
    "zellij|https://github.com/zellij-org/zellij/releases/download/v0.45.1/zellij-x86_64-unknown-linux-musl.tar.gz|40bcc2e03f5d5ae8e054e39f676081fe12ab70871506996ba595834c3718eefc|zellij"
    "starship|https://github.com/starship/starship/releases/download/v1.27.0/starship-x86_64-unknown-linux-musl.tar.gz|10c8eb4cb3b761d9bf59ea828444c2dab36c900b7d69a69e08814b286969df89|starship"
    "yazi|https://github.com/sxyazi/yazi/releases/download/v26.9.1/yazi-x86_64-unknown-linux-musl.zip|9b9c39decccf8cb0ff53a7d637d38f8a79d93bbd0099f4ea9c619ef6bb392f5d|yazi-x86_64-unknown-linux-musl/yazi yazi-x86_64-unknown-linux-musl/ya"
    "mado|https://github.com/hidekingerz/mado/releases/download/v1.8.1/mado_1.8.1_linux_amd64.tar.gz|df358b476af0bde91042c7e67c60994287c0d60cdbb94c30a9149b1e26e7477e|mado"
)

ZJSTATUS_URL="https://github.com/dj95/zjstatus/releases/download/v0.25.0/zjstatus.wasm"
ZJSTATUS_SHA="282ceab219e56e1908c9fac33907241fe6c3e1ef7d85faab3e5f438cef87b8fe"

# tdf (visor de PDF en el terminal) lo compila tools/compilar-tdf.sh y se
# publica en su propia release (tdf-<versión>), que nunca se pisa: cambiar el
# binario rompería la suma fijada aquí. Hay que fijar TDF_SHA256 al
# publicar; con el sha vacío no se descarga y los PDF se abren con el visor del sistema.
TS_REPO="https://github.com/Alvarinto/TermStudy"
TDF_VERSION="0.5.0"
TDF_URL="$TS_REPO/releases/download/tdf-$TDF_VERSION/tdf-$TDF_VERSION-x86_64-linux"
TDF_SHA256=""

paso_binarios() {
    con_terminal || return 0
    paso "Instalando zellij, starship, yazi y mado"
    mkdir -p "$OPT" "$DATOS"
    local tmp entrada nombre url sha rutas archivo r puestos
    tmp="$(mktemp -d)"
    for entrada in "${BINARIOS[@]}"; do
        IFS='|' read -r nombre url sha rutas <<< "$entrada"
        puestos=()
        for r in $rutas; do puestos+=("$OPT/${r##*/}"); done
        if ya_descargado "$nombre" "$sha"; then
            for r in "${puestos[@]}"; do apuntar "$r"; done
            ok "$nombre (ya estaba)"
            continue
        fi
        archivo="$tmp/${url##*/}"
        descargar "$url" "$archivo" "$sha"
        mkdir -p "$tmp/$nombre"
        case "$archivo" in
            *.zip) unzip -qo "$archivo" -d "$tmp/$nombre" ;;
            *)     tar -xzf "$archivo" -C "$tmp/$nombre" ;;
        esac
        for r in $rutas; do
            guardar_copia "$OPT/${r##*/}"
            install -m 755 "$tmp/$nombre/$r" "$OPT/"
            apuntar "$OPT/${r##*/}"
        done
        apuntar_descarga "$nombre" "$sha" "${puestos[@]}"
        ok "$nombre"
    done
    rm -rf "$tmp"

    # Barra inferior de Zellij en español.
    if ! ya_descargado zjstatus "$ZJSTATUS_SHA"; then
        descargar "$ZJSTATUS_URL" "$DATOS/zjstatus.wasm" "$ZJSTATUS_SHA"
        apuntar_descarga zjstatus "$ZJSTATUS_SHA" "$DATOS/zjstatus.wasm"
    fi
    apuntar "$DATOS/zjstatus.wasm"
    ok "zjstatus (barra en español)"
}

paso_fuentes() {
    con_terminal || return 0
    paso "Instalando las fuentes"
    local destino="$HOME/.local/share/fonts/termstudy" tmp
    local nf="https://github.com/ryanoasis/nerd-fonts/releases/download/v3.5.1"
    local blex=3d226683be9fc35f98683837568497f300307bc9b7aefc1617a368f190ef963a
    local sym=01172f37db8543edb102e5cb5c64101c9f4686630804d49b419aa07b23a69996
    if ya_descargado fuentes "$blex $sym"; then
        apuntar "$destino"
        ok "BlexMono y Symbols Nerd Font (ya estaban)"
        return 0
    fi
    tmp="$(mktemp -d)"
    mkdir -p "$destino"

    descargar "$nf/IBMPlexMono.tar.xz" "$tmp/blex.tar.xz" "$blex"
    descargar "$nf/NerdFontsSymbolsOnly.tar.xz" "$tmp/sym.tar.xz" "$sym"

    mkdir -p "$tmp/blex" "$tmp/sym"
    tar -xJf "$tmp/blex.tar.xz" -C "$tmp/blex"
    tar -xJf "$tmp/sym.tar.xz" -C "$tmp/sym"
    cp "$tmp"/blex/BlexMonoNerdFont-{Regular,Bold,Italic,BoldItalic,Medium,MediumItalic,SemiBold,SemiBoldItalic,Light,LightItalic}.ttf "$destino/"
    cp "$tmp/sym/SymbolsNerdFontMono-Regular.ttf" "$destino/"
    fc-cache -f "$destino" >/dev/null
    apuntar "$destino"
    apuntar_descarga fuentes "$blex $sym" "$destino"/*.ttf
    rm -rf "$tmp"
    ok "BlexMono y Symbols Nerd Font"
}

# Lo de paso_configs que solo es de la terminal (tdf, el terminal elegido y
# su tema, el menú de Dolphin de siempre, el permiso de zjstatus).
configs_terminal() {
    # Visor de PDF dentro del terminal (tdf): el de vendor/ si existe y
    # arranca; si no, el de la release (con sha fijado). Es opcional: si algo
    # falla se avisa y los PDF se abren con el visor del sistema. El temporal va dentro de
    # "$TS" porque /tmp puede estar montado noexec (falso «faltan bibliotecas»).
    local tdf_tmp="" tdf_ok=0
    mkdir -p "$TS"
    tdf_tmp="$(mktemp -p "$TS" .tdf.XXXXXX)"
    if [[ -f "$DIR/vendor/tdf" ]]; then
        cp "$DIR/vendor/tdf" "$tdf_tmp"; chmod 755 "$tdf_tmp"   # por si no conserva el permiso
        "$tdf_tmp" --version >/dev/null 2>&1 && tdf_ok=1
    fi
    if [[ $tdf_ok == 0 && -n "$TDF_SHA256" ]]; then
        if descargar_opcional "$TDF_URL" "$tdf_tmp" "$TDF_SHA256"; then
            chmod 755 "$tdf_tmp"
            "$tdf_tmp" --version >/dev/null 2>&1 && tdf_ok=1
        else
            aviso "No se pudo descargar el visor de PDF del terminal (sin red o suma distinta)"
        fi
    fi
    # Hasta la 0.5.0 aquí se escribía siempre «okular», sin que nadie lo eligiera.
    if [[ ! -e "$DATOS/visor-pdf" || "$(cat "$DATOS/visor-pdf")" == okular ]]; then
        echo "sistema" > "$DATOS/visor-pdf"
    fi
    if [[ $tdf_ok == 1 ]]; then
        # Si es idéntico al instalado no se copia otra vez (son ~13 MB).
        if ! cmp -s "$tdf_tmp" "$BIN/tdf"; then
            guardar_copia "$BIN/tdf"
            install -m 755 "$tdf_tmp" "$BIN/tdf"
        fi
        apuntar "$BIN/tdf"
        ok "visor de PDF (tdf)"
    elif [[ -x "$BIN/tdf" ]] && "$BIN/tdf" --version </dev/null >/dev/null 2>&1; then
        # Sin uno nuevo, se conserva el que ya funcionaba (y no se retira).
        apuntar "$BIN/tdf"
        ok "visor de PDF (tdf, el que ya tenías)"
    else
        aviso "No hay visor de PDF que funcione en el terminal: los PDF se abrirán con el visor del sistema"
    fi
    rm -f "$tdf_tmp"

    # El terminal elegido y el tema de 🎨 (se reescribe con las paletas
    # nuevas sin perder la elección).
    echo "$TERMINAL" > "$DATOS/terminal"
    TS_BASE="$DIR" "$BIN/ts-tema" --reaplicar || aviso "No he podido aplicar el tema elegido"
    ok "terminal $TERMINAL con el tema de siempre"

    # «Preguntar a Claude» en el clic derecho de Dolphin.
    local menu="$HOME/.local/share/kio/servicemenus/termstudy-preguntar.desktop"
    poner "$SRC/desktop/ts-preguntar.desktop" "$menu"
    chmod 755 "$menu"
    ok "«$P_ESTUDIO_EMOJI Preguntar a Claude» en el clic derecho de Dolphin"

    # Permiso de la barra en español concedido de antemano: así Zellij no
    # pregunta "Allow? (y/n)" en inglés en cada pestaña la primera vez.
    # (Es la caché del Zellij del Estudio, no la del usuario.)
    local permisos="$TS/cache/zellij/permissions.kdl" wasm="$DATOS/zjstatus.wasm"
    mkdir -p "$(dirname "$permisos")"
    if ! grep -qF "\"$wasm\"" "$permisos" 2>/dev/null; then
        printf '"%s" {\n    ChangeApplicationState\n    RunCommands\n    ReadApplicationState\n}\n' \
            "$wasm" >> "$permisos"
    fi
}

# «Preguntar a Claude» en el clic derecho de la app: Dolphin (distinto del
# «Enviar a Claude» de la propia app) y, si hay Nautilus, un script suyo.
configs_app() {
    # Punteros de sesión (los deja el Gestor) y archivos que esperan (ts-app).
    mkdir -p "$DATOS/sesiones" "$DATOS/adjuntar-app"
    local menu="$HOME/.local/share/kio/servicemenus/termstudy-preguntar-app.desktop"
    poner_app "$SRC/desktop/ts-preguntar-app.desktop" "$menu"
    chmod 755 "$menu"
    ok "«$P_ESTUDIO_EMOJI Preguntar a Claude$(sufijo_app)» en el clic derecho de Dolphin"
    if command -v nautilus >/dev/null 2>&1; then
        local script="$HOME/.local/share/nautilus/scripts/Preguntar a Claude"
        poner "$SRC/desktop/nautilus-preguntar.sh" "$script"
        chmod 755 "$script"
        ok "«Preguntar a Claude» en Nautilus (clic derecho → Scripts)"
    fi
}

paso_configs() {
    paso "Colocando la configuración del Estudio (en $TS)"
    local c="$SRC/config"
    if con_terminal; then
        poner_dir "$c/ghostty"   "$CONFIG/ghostty"
        poner_dir "$c/rio"       "$CONFIG/rio"
        poner_dir "$c/fish"      "$CONFIG/fish"
        poner_dir "$c/fastfetch" "$CONFIG/fastfetch"
        poner     "$c/starship.toml" "$CONFIG/starship.toml"
        poner_dir "$c/zellij"    "$CONFIG/zellij"
        poner_dir "$c/yazi"      "$CONFIG/yazi"
        poner_dir "$c/glow"      "$CONFIG/glow"
        poner_dir "$c/mado"      "$CONFIG/mado"
    fi
    poner_dir "$SRC/share"   "$DATOS"
    poner_dir "$SRC/lib"     "$TS/lib"
    poner     "$SRC/perfil.env" "$DATOS/perfil.env"
    if con_terminal; then ok "ghostty, fish, starship, fastfetch, zellij, yazi, glow y mado"; fi

    # Programas del Estudio y envolturas (zellij, yazi, claude… con la
    # configuración de TermStudy; los de verdad están en opt/).
    local s
    for s in "$SRC"/bin/* "$SRC"/envolturas/*; do
        [[ -f "$s" ]] || continue
        poner "$s" "$BIN/${s##*/}"
        chmod 755 "$BIN/${s##*/}"
    done
    ok "programas del Estudio (ts-estudio, repasar…)"

    # Botones de skills del panel: los del perfil solo la primera vez. Si ya
    # existe panel.json (la persona lo cambió con 🔧 Botones), no se toca.
    TERMSTUDY="$TS" python3 "$SRC/bin/ts-botones" --crear "$P_PANEL_SKILLS" "$P_PANEL_MAS" \
        || aviso "No he podido preparar los botones del panel"

    if con_terminal; then configs_terminal; fi
    if con_app; then configs_app; fi

    # Su carpeta de estudio, con la guía de bienvenida al día (la guía es
    # del Estudio; si se cambia, la anterior queda en la copia de seguridad).
    mkdir -p "$HOME/Estudio"
    local guia="$HOME/Estudio/$P_ESTUDIO_GUIA"
    poner "$SRC/estudio/guia.md" "$guia"
    ok "carpeta ~/Estudio con la guía «${P_ESTUDIO_GUIA%.md}»"

    # Con el perfil neutro, 🏡 General arranca /mi-estudio (ts-claude) hasta
    # que la persona tenga el suyo.
    if [[ "$P_PERFIL_NOMBRE" == inicial ]]; then
        [[ -e "$DATOS/perfil-pendiente" ]] || date +%F > "$DATOS/perfil-pendiente"
    else
        rm -f "$DATOS/perfil-pendiente"
    fi
}

# Copia de la base (sin historial ni binarios) en $TS/base: con ella
# ts-perfil vuelve a instalar el Estudio con el perfil de la persona aunque
# la carpeta descargada ya no exista. Es código nuestro: se sustituye entera.
paso_base() {
    local destino="$TS/base"
    if [[ "$DIR" -ef "$destino" ]]; then
        apuntar "$destino"
        return 0
    fi
    paso "Guardando una copia de TermStudy para poder rehacer tu Estudio"
    local nueva="$TS/.base.nueva" vieja="$TS/.base.vieja"
    rm -rf "$nueva" "$vieja"
    mkdir -p "$nueva"
    tar -C "$DIR" --exclude=./.git --exclude=./vendor --exclude=./perfil \
        --exclude=__pycache__ --exclude=./node_modules --exclude=./dist -cf - . \
        | tar -C "$nueva" -xf - || fallo "No se pudo copiar TermStudy en $destino"
    [[ -e "$destino" ]] && mv "$destino" "$vieja"
    mv "$nueva" "$destino"
    rm -rf "$vieja"
    apuntar "$destino"
    ok "en $destino"
}

# Versión con la que se ha probado todo (el mod usa una API "early access").
# Se instala esta y después Claude Code se actualiza solo, como siempre.
CLAUDE_VERSION="2.1.306"

# Si ya hay Claude Code se usa ese (el Estudio solo le da otra carpeta de
# configuración con CLAUDE_CONFIG_DIR); si no, se instala el oficial. La
# instalación escribe su configuración en la carpeta del Estudio, no en
# ~/.claude.
paso_claude() {
    con_terminal || return 0
    paso "Instalando Claude Code"
    local real
    if real="$(ts_real claude)"; then
        ok "Claude Code ya estaba instalado ($("$real" --version 2>/dev/null | head -1)): se usa ese"
    else
        mkdir -p "$CLAUDE_DIR"
        curl -fsSL https://claude.ai/install.sh \
            | CLAUDE_CONFIG_DIR="$CLAUDE_DIR" bash -s "$CLAUDE_VERSION" >/dev/null \
            || fallo "No se pudo instalar Claude Code"
        real="$(ts_real claude)" || fallo "No encuentro Claude Code tras instalarlo"
        ok "Claude Code $("$real" --version 2>/dev/null | head -1)"
    fi
}

# Fusiona nuestro settings.json con el que ya hubiera: nuestras claves
# mandan, las listas se unen sin duplicados y los hooks no se repiten.
fusionar_settings() {
    local nuestro="$1" destino="$2" tmp
    tmp="$(mktemp)"
    plantilla "$nuestro" > "$tmp"
    guardar_copia "$destino"
    python3 - "$tmp" "$destino" "$ESTRENAR" <<'PY'
import json, sys
from pathlib import Path

nuevo = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
ruta = Path(sys.argv[2])
try:
    actual = json.loads(ruta.read_text(encoding="utf-8"))
except (FileNotFoundError, json.JSONDecodeError):
    actual = {}

def unir(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        r = dict(a)
        for k, v in b.items():
            r[k] = unir(a[k], v) if k in a else v
        return r
    if isinstance(a, list) and isinstance(b, list):
        r = list(a)
        for x in b:
            if x not in r:
                r.append(x)
        return r
    return b

# Lo que la persona elige desde el Gestor (modelo y esfuerzo) se respeta,
# salvo al estrenar perfil (entonces mandan los de partida del perfil).
if sys.argv[3] != "1":
    for k in ("model", "effortLevel"):
        if k in actual:
            nuevo.pop(k, None)

ruta.parent.mkdir(parents=True, exist_ok=True)
ruta.write_text(json.dumps(unir(actual, nuevo), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
PY
    rm -f "$tmp"
    apuntar "$destino"
}

paso_claude_config() {
    if ! con_terminal; then
        # Sin terminal, su settings.json se guarda tal cual (es de la persona:
        # modelo, esfuerzo y lo que Claude Code apuntó) para cuando vuelva.
        [[ -e "$CLAUDE_DIR/settings.json" ]] && apuntar "$CLAUDE_DIR/settings.json"
        return 0
    fi
    paso "Preparando a Claude como compañero de estudio (en $CLAUDE_DIR)"
    local c="$SRC/claude"
    poner     "$c/CLAUDE.md"     "$CLAUDE_DIR/CLAUDE.md"
    poner_dir "$c/output-styles" "$CLAUDE_DIR/output-styles"
    poner_dir "$c/themes"        "$CLAUDE_DIR/themes"
    poner_dir "$c/skills"        "$CLAUDE_DIR/skills"
    poner_dir "$c/termstudy"          "$CLAUDE_DIR/termstudy"
    chmod 755 "$CLAUDE_DIR"/termstudy/*.py
    fusionar_settings "$c/settings.json" "$CLAUDE_DIR/settings.json"
    ok "modo tutora, skills de estudio, barra de estado y protección de apuntes"
}

paso_mod() {
    con_terminal || return 0
    paso "Instalando el Gestor (mod de Claude Code)"
    local destino="$DATOS/plugins" claude="$BIN/claude"
    ts_real claude >/dev/null || fallo "Falta Claude Code (paso claude)"
    [[ -x "$claude" ]] || fallo "Faltan los programas del Estudio (paso configs)"
    # El marketplace es una carpeta local: Claude lo lee en su sitio.
    rm -rf "$destino"
    mkdir -p "$destino"
    cp -a "$SRC/plugins/." "$destino/"
    # Claude no recachea un plugin con la misma versión: la versión instalada
    # lleva el hash del contenido, así que cualquier cambio del mod la cambia.
    local hash version
    hash="$(cd "$destino/termstudy" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum | cut -c1-8)"
    version="$VERSION+$hash"
    sed -i "s/\"version\": *\"[^\"]*\"/\"version\": \"$version\"/" "$destino/termstudy/.claude-plugin/plugin.json"
    apuntar "$destino"

    local salida
    if ! "$claude" plugin marketplace list 2>/dev/null | grep -q "termstudy"; then
        salida="$("$claude" plugin marketplace add "$destino" 2>&1)" \
            || fallo "No se pudo añadir el marketplace del Gestor. Claude Code dice: ${salida:-(nada)}"
    else
        "$claude" plugin marketplace update termstudy >/dev/null 2>&1 || true
    fi
    if ! "$claude" plugin list 2>/dev/null | grep -q "termstudy"; then
        salida="$("$claude" plugin install termstudy@termstudy 2>&1)" \
            || fallo "No se pudo instalar el Gestor. Claude Code dice: ${salida:-(nada)}"
    else
        # Si cambió el contenido, la versión cambia y Claude recachea.
        if ! "$claude" plugin update termstudy@termstudy >/dev/null 2>&1; then
            aviso "No se ha podido actualizar el Gestor; cierra el Estudio y vuelve a ejecutar el instalador"
        fi
    fi
    ok "panel con reloj, pomodoro, modelo y esfuerzo + datos curiosos"

    # Lo decide la persona (una vez; se puede cambiar volviendo a borrar el archivo).
    local opcion="$DATOS/panel-examen" r
    if [[ ! -e "$opcion" && -t 0 ]]; then
        read -rp "   ¿Ver el próximo examen en el panel del Gestor? (p. ej. «📅 Parcial · en 12 días») [S/n] " r || r=""
        if [[ "$r" =~ ^[nN] ]]; then echo no > "$opcion"; else echo si > "$opcion"; fi
    fi
    if [[ "$(cat "$opcion" 2>/dev/null)" == "si" ]]; then
        ok "el panel enseñará el próximo examen"
    fi
}

# Claude Code con el que se registran los plugins de la app (queda en
# $CLAUDE_APP). Primero el que ya hay (lib/claude-app.sh); si no, el oficial
# fijado, instalado como en paso_claude: su configuración va a la carpeta del
# Estudio, no a ~/.claude.
CLAUDE_VERSION_APP="2.1.345"

claude_app() {
    if CLAUDE_APP="$(claude_app_buscar)"; then return 0; fi
    aviso "No hay Claude Code $CLAUDE_APP_MINIMA o posterior: instalo el oficial $CLAUDE_VERSION_APP"
    mkdir -p "$CLAUDE_DIR"
    curl -fsSL https://claude.ai/install.sh \
        | CLAUDE_CONFIG_DIR="$CLAUDE_DIR" bash -s "$CLAUDE_VERSION_APP" >/dev/null \
        || fallo "No se pudo instalar Claude Code"
    CLAUDE_APP="$(claude_app_buscar)" || fallo "No encuentro Claude Code $CLAUDE_APP_MINIMA o posterior tras instalarlo"
}

# El Gestor y las skills para la app de escritorio: dos plugins de un
# marketplace local, en el ámbito de usuario (~/.claude), los dos activados.
# El mod decide dónde actúan (solo en las sesiones de ~/Estudio). Sin la app
# (--superficie terminal tras haberla tenido), se quitan.
paso_mod_app() {
    if ! con_app; then quitar_mod_app; return 0; fi
    paso "Instalando el Gestor en la app de escritorio de Claude"
    claude_app
    ok "Claude Code $("$CLAUDE_APP" --version 2>/dev/null | head -1) ($CLAUDE_APP)"
    local destino="$DATOS/plugins-app" hash p
    local -A version
    # Carpeta propia, aparte de la del mod de la terminal ($DATOS/plugins).
    rm -rf "$destino"
    mkdir -p "$destino"
    cp -a "$SRC/plugins/." "$destino/"
    # Claude no recachea un plugin con la misma versión: la versión instalada
    # lleva el hash del contenido, así que cualquier cambio la cambia.
    for p in termstudy termstudy-estudio; do
        hash="$(cd "$destino/$p" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum | cut -c1-8)"
        version[$p]="$VERSION+$hash"
        sed -i "s/\"version\": *\"[^\"]*\"/\"version\": \"${version[$p]}\"/" "$destino/$p/.claude-plugin/plugin.json"
    done
    apuntar "$destino"

    local salida actual
    actual="$(claude_app_marketplace "$CLAUDE_APP")"
    [[ "$actual" != "?" ]] || fallo "Claude Code ($CLAUDE_APP) no responde a «plugin marketplace list --json»"
    if [[ -n "$actual" && "$(realpath -m "$actual")" != "$(realpath -m "$destino")" ]]; then
        # Otro «termstudy» (una instalación de prueba, otra carpeta): manda este.
        salida="$(env -u CLAUDE_CONFIG_DIR "$CLAUDE_APP" plugin marketplace remove termstudy 2>&1)" \
            || fallo "Ya hay otro marketplace «termstudy» en Claude Code ($actual) y no he podido quitarlo. Claude Code dice: ${salida:-(nada)}"
        aviso "El marketplace «termstudy» apuntaba a $actual: ahora es el de esta instalación"
        actual=""
    fi
    if [[ -z "$actual" ]]; then
        salida="$(env -u CLAUDE_CONFIG_DIR "$CLAUDE_APP" plugin marketplace add "$destino" 2>&1)" \
            || fallo "No se pudo añadir el marketplace de TermStudy a Claude Code. Claude Code dice: ${salida:-(nada)}"
    else
        env -u CLAUDE_CONFIG_DIR "$CLAUDE_APP" plugin marketplace update termstudy >/dev/null 2>&1 || true
    fi
    local instalados estado
    instalados="$(claude_app_plugins "$CLAUDE_APP")"
    for p in termstudy termstudy-estudio; do
        estado="$(awk -v id="$p@termstudy" '$1 == id { print $2 }' <<< "$instalados")"
        if [[ -z "$estado" ]]; then
            salida="$(env -u CLAUDE_CONFIG_DIR "$CLAUDE_APP" plugin install "$p@termstudy" --scope user 2>&1)" \
                || fallo "No se pudo instalar $p en Claude Code. Claude Code dice: ${salida:-(nada)}"
            continue
        fi
        # Si falla, lo dice la comprobación de abajo (con la versión que quedó).
        salida="$(env -u CLAUDE_CONFIG_DIR "$CLAUDE_APP" plugin update "$p@termstudy" --scope user 2>&1)" \
            || aviso "Claude Code no ha actualizado $p: ${salida:-(sin mensaje)}"
        if [[ "$estado" == no ]]; then
            salida="$(env -u CLAUDE_CONFIG_DIR "$CLAUDE_APP" plugin enable "$p@termstudy" --scope user 2>&1)" \
                || fallo "No se pudo activar $p en Claude Code. Claude Code dice: ${salida:-(nada)}"
        fi
    done
    # Los dos, activados, en esta versión y leídos de esta instalación.
    instalados="$(claude_app_plugins "$CLAUDE_APP")"
    local id activo ver carpeta bien
    for p in termstudy termstudy-estudio; do
        bien=0
        while read -r id activo ver carpeta; do
            [[ "$id" == "$p@termstudy" && "$activo" == si && "$ver" == "${version[$p]}" \
               && "$(realpath -m "$carpeta")" == "$(realpath -m "$destino/$p")" ]] && bien=1
        done <<< "$instalados"
        [[ $bien == 1 ]] || fallo "$p no ha quedado instalado, activado y en la versión ${version[$p]} en Claude Code (${instalados:-ningún plugin de TermStudy}). Cierra la app de Claude y vuelve a ejecutar el instalador."
    done
    ok "termstudy (Gestor) y termstudy-estudio (skills y estilo), en ~/.claude"
    # Los enlaces claude:// que abre el icono son de la app: sin ella, no abriría nada.
    if ! xdg-mime query default x-scheme-handler/claude 2>/dev/null | grep -q .; then
        aviso "No encuentro la app de escritorio de Claude: instálala para abrir el Estudio desde su icono"
    fi
}

# Al dejar de usar la app (--superficie terminal tras app o ambas, o si un
# intento anterior la dejó registrada a medias): sus plugins salen de
# ~/.claude. Lo que guardaron (el tema elegido…) se queda.
quitar_mod_app() {
    if [[ "$SUPERFICIE_ANTERIOR" != app && "$SUPERFICIE_ANTERIOR" != ambas ]]; then
        grep -qF "\"$DATOS/plugins-app\"" "$HOME/.claude/plugins/known_marketplaces.json" 2>/dev/null || return 0
    fi
    paso "Quitando el Gestor de la app de escritorio de Claude"
    # Si no se han podido quitar, su carpeta se queda (limpiar_obsoletos no la
    # retira): sin ella, los plugins seguirían en ~/.claude, rotos.
    claude_app_quitar_y_contar "$DATOS/plugins-app" || apuntar "$DATOS/plugins-app"
}

# Script de Plasma que añade (o quita, con QUITAR=1) el lanzador de la barra.
script_barra() {
    local quitar="$1"
    cat <<JS
const QUITAR = $quitar;
const MIO = "applications:$P_ESTUDIO_ID.desktop";
for (const panel of panels()) {
  for (const w of panel.widgets()) {
    if (w.type !== "org.kde.plasma.icontasks" && w.type !== "org.kde.plasma.taskmanager") continue;
    w.currentConfigGroup = ["General"];
    let l = w.readConfig("launchers", []);
    if (typeof l === "string") l = l ? l.split(",") : [];
    // Sin lista guardada, KDE usa la suya por defecto: se conserva.
    if (l.length === 0) l = ["applications:systemsettings.desktop", "applications:org.kde.discover.desktop", "preferred://filemanager", "preferred://browser"];
    const tiene = l.some(x => x.indexOf("$P_ESTUDIO_ID.desktop") >= 0);
    if (!QUITAR && !tiene) l.push(MIO);
    else if (QUITAR && tiene) l = l.filter(x => x.indexOf("$P_ESTUDIO_ID.desktop") < 0);
    else continue;
    w.writeConfig("launchers", l);
    w.reloadConfig();
  }
}
JS
}

# Texto que distingue los lanzadores y menús de la app cuando conviven con
# los de la terminal.
sufijo_app() { if con_terminal; then printf ' en la app'; fi; }

# Como poner(), con @APP_SUFIJO@ ya sustituido.
poner_app() {
    local tmp
    tmp="$(mktemp)"
    sed "s|@APP_SUFIJO@|$(sufijo_app)|g" "$1" > "$tmp"
    poner "$tmp" "$2"
    rm -f "$tmp"
}

paso_lanzador() {
    paso "Creando el icono del Estudio en el menú y en la barra de tareas"
    local iconos="$HOME/.local/share/icons/hicolor" lado
    for lado in 512 256 128 64 48 32; do
        poner "$SRC/assets/icono/$P_ESTUDIO_ICONO-$lado.png" \
              "$iconos/${lado}x${lado}/apps/$P_ESTUDIO_ICONO.png"
    done
    local aplicaciones="$HOME/.local/share/applications"
    if con_terminal; then
        poner "$SRC/desktop/app.desktop" "$aplicaciones/$P_ESTUDIO_ID.desktop"
        ok "«$P_ESTUDIO_PRODUCTO» en el menú de aplicaciones"
    fi
    if con_app; then
        # Con las dos superficies el de la terminal conserva el nombre de
        # siempre y este lleva «en la app».
        local nombre="$P_ESTUDIO_ID.desktop"
        if con_terminal; then nombre="$P_ESTUDIO_ID-app.desktop"; fi
        poner_app "$SRC/desktop/app-app.desktop" "$aplicaciones/$nombre"
        ok "«$P_ESTUDIO_PRODUCTO$(sufijo_app)» en el menú de aplicaciones"
    fi
    update-desktop-database "$aplicaciones" >/dev/null 2>&1 || true
    gtk-update-icon-cache -f -t "$iconos" >/dev/null 2>&1 || true

    if [[ $PRUEBA == 1 ]]; then
        aviso "Modo prueba: no se ancla a la barra"
    elif dbus-send --session --print-reply --dest=org.kde.plasmashell /PlasmaShell \
        org.kde.PlasmaShell.evaluateScript "string:$(script_barra false)" >/dev/null 2>&1; then
        ok "anclado a la barra de tareas"
    else
        aviso "No he podido anclarlo a la barra: búscalo en el menú, clic derecho → Fijar"
    fi
}

# Al actualizar: lo que instaló una versión anterior y esta ya no instala
# se quita (o se restaura el original del usuario, si lo había).
limpiar_obsoletos() {
    [[ -s "$TOCADOS" && -f "$MANIFIESTO" ]] || return 0
    local ruta rel quitados=0 nuevo
    nuevo="$(mktemp)"
    while IFS= read -r ruta; do
        [[ -n "$ruta" ]] || continue
        if grep -qxF "$ruta" "$TOCADOS"; then
            echo "$ruta" >> "$nuevo"
            continue
        fi
        rel="${ruta#"$HOME"/}"
        # Nunca se borra: lo retirado queda en la copia de esta ejecución.
        if [[ -e "$ruta" ]]; then
            mkdir -p "$BACKUP/retirado/$(dirname "$rel")"
            mv "$ruta" "$BACKUP/retirado/$rel"
        fi
        if [[ -e "$ORIGINALES/$rel" ]]; then cp -a "$ORIGINALES/$rel" "$ruta"; fi
        quitados=$((quitados + 1))
    done < "$MANIFIESTO"
    mv "$nuevo" "$MANIFIESTO"
    if [[ $quitados -gt 0 ]]; then
        paso "Limpiando lo que la versión anterior usaba y esta ya no"
        ok "$quitados archivos retirados (guardados en $BACKUP/retirado)"
        # Por si se ha retirado un lanzador (p. ej. el «… en la app»).
        update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
    fi
    echo "$VERSION" > "$DATOS/version"
}

# ── Perfil ─────────────────────────────────────────────────────────────

# Sin --perfil: qué perfil toca (deja PERFIL). Si había uno a medida y no queda
# ni su carpeta ni la copia, se para: instalar el neutro sería perderlo.
elegir_perfil() {
    local origen
    # Un corte justo al cambiar la copia (guardar_perfil): si ya se apartó la
    # vieja, la nueva está entera.
    if [[ ! -e "$PERFIL_COPIA" && -e "$DATOS/.perfil-instalado.vieja" ]]; then
        if [[ -e "$DATOS/.perfil-instalado.nueva" ]]; then
            mv "$DATOS/.perfil-instalado.nueva" "$PERFIL_COPIA"
        else
            mv "$DATOS/.perfil-instalado.vieja" "$PERFIL_COPIA"
        fi
    fi
    origen="$(cat "$DATOS/perfil-origen" 2>/dev/null || true)"
    if [[ $ACTUALIZAR == 1 && -f "$PERFIL_COPIA/perfil.toml" ]]; then
        PERFIL="$PERFIL_COPIA"
    elif [[ -n "$origen" && -f "$origen/perfil.toml" ]]; then
        PERFIL="$origen"
    elif [[ -f "$DIR/perfil/perfil.toml" ]]; then
        PERFIL="$DIR/perfil"
    elif [[ -f "$PERFIL_COPIA/perfil.toml" ]]; then
        PERFIL="$PERFIL_COPIA"
    elif [[ -n "$origen" && "$origen" != */perfiles/inicial ]]; then
        fallo "No encuentro tu perfil: estaba en $origen y ya no está. No he cambiado nada.
   Si lo tienes en otra carpeta: bash install.sh --perfil <carpeta>
   Para empezar con el neutro:   bash install.sh --perfil \"$DIR/perfiles/inicial\""
    else
        PERFIL="$DIR/perfiles/inicial"
    fi
    # El neutro es de la base: siempre el de esta versión, no el de la anterior.
    if [[ "$origen" == */perfiles/inicial && ( "$PERFIL" == "$origen" || "$PERFIL" == "$PERFIL_COPIA" ) ]]; then
        PERFIL="$DIR/perfiles/inicial"
    elif [[ $ACTUALIZAR == 0 && "$PERFIL" == "$PERFIL_COPIA" ]]; then
        aviso "La carpeta de tu perfil ya no está ($origen): uso la copia que guardé al instalarlo"
    fi
}

# Solo al acabar bien: apunta de dónde salió el perfil y guarda una copia, por
# si su carpeta desaparece (un paquete descargado que se borra). Si no puede
# copiarlo, aparta la copia que había: es de otro perfil y engañaría.
guardar_perfil() {
    # La copia no es el origen: si la carpeta de verdad vuelve, se usa esa.
    [[ "$PERFIL" -ef "$PERFIL_COPIA" ]] && return 0
    local nueva="$DATOS/.perfil-instalado.nueva" vieja="$DATOS/.perfil-instalado.vieja" bien=0
    rm -rf "$nueva" "$vieja" || true
    if mkdir -p "$nueva" \
        && tar -C "$PERFIL" --exclude=./.git --exclude=__pycache__ -cf - . | tar -C "$nueva" -xf - \
        && chmod -R u+rwX "$nueva"; then bien=1; fi
    if [[ -e "$PERFIL_COPIA" ]]; then
        if [[ $bien == 1 ]]; then
            mv "$PERFIL_COPIA" "$vieja"
        else
            mkdir -p "$BACKUP" && mv "$PERFIL_COPIA" "$BACKUP/perfil-instalado"
        fi
    fi
    printf '%s\n' "$PERFIL" > "$DATOS/perfil-origen"
    if [[ $bien == 1 ]]; then
        mv "$nueva" "$PERFIL_COPIA"
    else
        aviso "No he podido guardar una copia de tu perfil: no borres $PERFIL"
    fi
    rm -rf "$nueva" "$vieja" || true
}

# Elige el perfil y monta el escenario: la base con el perfil encima y los
# marcadores sustituidos (tools/perfil.py). Deja las variables P_* del perfil.
preparar_perfil() {
    [[ -n "$PERFIL" ]] || elegir_perfil
    [[ -f "$PERFIL/perfil.toml" ]] || fallo "No encuentro el perfil: falta $PERFIL/perfil.toml"
    PERFIL="$(cd "$PERFIL" && pwd)"
    paso "Preparando el perfil"

    SRC="$(mktemp -d)"
    python3 "$DIR/tools/perfil.py" preparar "$PERFIL" "$SRC/escenario" \
        || fallo "El perfil tiene errores (mira los mensajes de arriba)"
    SRC="$SRC/escenario"
    local anterior=""
    [[ -f "$DATOS/perfil.env" ]] \
        && anterior="$(sed -n "s/^P_PERFIL_NOMBRE=//p" "$DATOS/perfil.env" | tr -d "'")"
    # shellcheck source=/dev/null
    source "$SRC/perfil.env"
    mkdir -p "$DATOS"
    ok "perfil «$P_PERFIL_NOMBRE» ($PERFIL)"
    if [[ "$anterior" == inicial && "$P_PERFIL_NOMBRE" != inicial ]]; then ESTRENAR=1; fi
    [[ $ESTRENAR == 1 ]] && estrenar
    return 0
}

# Al estrenar perfil, el tema y el fondo elegidos con el perfil anterior se
# retiran (a la copia) para que arranquen los del perfil nuevo.
estrenar() {
    ok "perfil nuevo: tema, fondo, modelo y esfuerzo de partida del perfil"
    local f
    for f in tema fondo.json fondo; do
        [[ -e "$DATOS/$f" ]] || continue
        mkdir -p "$BACKUP/estrenar"
        mv "$DATOS/$f" "$BACKUP/estrenar/$f"
    done
}

# ── Principal ──────────────────────────────────────────────────────────

# migrar va después de lo que necesita red o dnf: si eso falla, la instalación
# antigua sigue intacta y la persona no se queda sin ningún Estudio.
PASOS=(comprobar paquetes python binarios fuentes migrar configs base claude claude_config mod mod_app lanzador)

main() {
    # Una instalación a la vez (ts-actualizar ya tiene el candado cuando lanza
    # esto). Con -o, los programas que se abran no se lo quedan.
    if [[ " $* " != *" --actualizar "* && -z "${TS_CANDADO:-}" ]] && command -v flock >/dev/null; then
        local r=0
        mkdir -p "$DATOS"
        TS_CANDADO=1 flock -w 3 -o -E 75 "$DATOS/actualizar.lock" bash "$DIR/install.sh" "$@" || r=$?
        [[ $r -ne 75 ]] || fallo "TermStudy ya se está instalando o actualizando: espera a que acabe y repite."
        exit "$r"
    fi
    unset TS_CANDADO
    local solo=""
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --prueba) PRUEBA=1 ;;
            --estrenar) ESTRENAR=1 ;;
            --actualizar) ACTUALIZAR=1 ;;
            --faltan) SOLO_FALTAN=1 ;;
            --perfil) PERFIL="${2:?falta la carpeta del perfil}"; shift ;;
            --terminal) TERMINAL="${2:?falta el terminal}"; shift ;;
            --superficie) SUPERFICIE="${2:?falta la superficie}"; shift ;;
            --solo) solo="${2:?falta el paso}"; shift ;;
            *) fallo "Opción desconocida: $1" ;;
        esac
        shift
    done
    [[ -n "$TERMINAL" ]] || TERMINAL="$(cat "$DATOS/terminal" 2>/dev/null || echo ghostty)"
    case "$TERMINAL" in ghostty | rio) ;; *) fallo "Terminal desconocido: $TERMINAL (ghostty o rio)" ;; esac
    SUPERFICIE_ANTERIOR="$(cat "$DATOS/superficie" 2>/dev/null || true)"
    [[ -n "$SUPERFICIE" ]] || SUPERFICIE="${SUPERFICIE_ANTERIOR:-terminal}"
    case "$SUPERFICIE" in terminal | app | ambas) ;; *) fallo "Superficie desconocida: $SUPERFICIE (terminal, app o ambas)" ;; esac
    if [[ -n "$solo" ]] && ! declare -F "paso_$solo" >/dev/null; then
        fallo "Paso desconocido: $solo (${PASOS[*]})"
    fi
    preparar_perfil
    trap 'rm -rf "$TOCADOS" "$(dirname "$SRC")"' EXIT
    if [[ $SOLO_FALTAN == 1 ]]; then
        paso_paquetes
        return 0
    fi
    if [[ -n "$solo" ]]; then
        # Repetir un paso no cambia la superficie guardada.
        "paso_$solo"
    else
        printf '%s🌱 Instalando TermStudy %s%s\n' "$c_paso" "$VERSION" "$c_0"
        local p
        for p in "${PASOS[@]}"; do
            # Desde binarios se cambian cosas: si otra versión se corta aquí,
            # ts-actualizar tiene que saber que esto es una mezcla.
            if [[ "$p" == binarios && $ACTUALIZAR == 0 && -s "$DATOS/version" && "$(cat "$DATOS/version")" != "$VERSION" ]]; then
                echo "a-mano $VERSION" > "$DATOS/actualizacion-a-medias"
            fi
            "paso_$p"
        done
        guardar_perfil
        limpiar_obsoletos
        # Solo cuando todo ha ido bien: si algo falla a medias, la siguiente
        # vez se parte de la superficie anterior (y se quita lo que sobre).
        echo "$SUPERFICIE" > "$DATOS/superficie"
        rm -f "$DATOS/actualizacion-a-medias"   # si ts-actualizar se quedó a mitad, ya está arreglado
        printf '\n%s%s ¡Listo! Abre «%s» desde el icono de la barra de tareas.%s\n' "$c_paso" "$P_ESTUDIO_EMOJI" "$P_ESTUDIO_PRODUCTO" "$c_0"
        if con_terminal; then
            printf '   La primera vez, Claude te pedirá iniciar sesión: lee «%s» en ~/Estudio.\n' "${P_ESTUDIO_GUIA%.md}"
        else
            printf '   Se abre en la app de escritorio de Claude (inicia sesión en ella si aún no lo has hecho).\n'
        fi
        if con_app; then
            printf '   Todo lo del Estudio está en %s; lo único fuera son sus dos plugins en ~/.claude.\n' "$TS"
        else
            printf '   Todo lo del Estudio está en %s (tu configuración no se ha tocado).\n' "$TS"
        fi
        [[ -d "$BACKUP" ]] && aviso "Copias de seguridad en $COPIAS"
        local a
        for a in "${AVISOS_FINALES[@]}"; do aviso "$a"; done
        return 0
    fi
    printf '\n%s🌱 ¡Listo!%s\n' "$c_paso" "$c_0"
}

main "$@"
