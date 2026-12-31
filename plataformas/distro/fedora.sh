# ── TermStudy · Fedora ─────────────────────────────────────────────────
# Adaptador de distribución: lo carga install.sh. Define distro_instalar,
# que recibe nombres GENÉRICOS de paquete y los instala con dnf.

DISTRO_NOMBRE="Fedora"

# Nombre genérico → nombre en Fedora («-» = no está en los repositorios).
distro_nombre_paquete() {
    case "$1" in
        python-textual) echo python3-textual ;;
        pw-play) echo pipewire-utils ;;
        fd) echo fd-find ;;
        poppler) echo poppler-utils ;;
        openssh) echo openssh-clients ;;
        rio) echo - ;;
        *) echo "$1" ;;
    esac
}

# Los de la lista (genéricos) que aún no están instalados. Los que no hay en
# los repositorios («-») no cuentan: distro_instalar solo avisaría.
distro_faltan() {
    local p n
    for p in "$@"; do
        n="$(distro_nombre_paquete "$p")"
        [[ "$n" == - ]] && continue
        rpm -q "$n" >/dev/null 2>&1 || printf '%s\n' "$p"
    done
}

# «genérico<TAB>instalado|disponible|no»: lo usa ts-sistema para saber qué
# se puede ofrecer (solo repositorios oficiales y los ya configurados).
distro_estado() {
    local p n
    for p in "$@"; do
        n="$(distro_nombre_paquete "$p")"
        if [[ "$n" == - ]]; then printf '%s\tno\n' "$p"
        elif rpm -q "$n" >/dev/null 2>&1; then printf '%s\tinstalado\n' "$p"
        elif dnf info -q "$n" >/dev/null 2>&1; then printf '%s\tdisponible\n' "$p"
        else printf '%s\tno\n' "$p"
        fi
    done
}

DNF_LISTA=()

# Paquetes de la lista que no existen en Fedora (ni instalados ni disponibles).
# Si ninguno se encuentra, lo más probable es que no haya conexión: no se culpa a la lista.
dnf_inexistentes() {
    local p no=() hay=0
    for p in "$@"; do
        if rpm -q "$p" >/dev/null 2>&1 || dnf info -q "$p" >/dev/null 2>&1; then hay=1; else no+=("$p"); fi
    done
    [[ $hay -eq 1 ]] && printf '%s\n' "${no[@]}"
    return 0
}

# Ejecuta un comando de dnf; si falla, explica qué hacer sin jerga y corta.
# DNF_LISTA (opcional) = paquetes pedidos, para distinguir «no existe» de «hay que actualizar».
dnf_o_aviso() {
    if ! "$@" >/dev/null; then
        local no; no="$(dnf_inexistentes "${DNF_LISTA[@]}" 2>/dev/null | tr '\n' ' ')"
        if [[ -n "${no// /}" ]]; then
            aviso "Estos paquetes no existen en esta distribución: $no"
            fallo "Posible error del perfil (sección [sistema] paquetes): corrígelo y repite."
        fi
        aviso "No se pudieron instalar algunos paquetes. Suele pasar cuando el sistema lleva tiempo sin actualizarse o si falla la conexión."
        aviso "Actualiza primero: escribe «sudo dnf upgrade --refresh» en una terminal (o usa la app de actualizaciones), comprueba que tienes internet, reinicia si te lo pide y vuelve a lanzar el instalador."
        fallo "Instalación de paquetes interrumpida: actualiza el sistema y repite."
    fi
}

# Un paquete que no es imprescindible: no corta la instalación, devuelve error.
distro_instalar_opcional() {
    sudo dnf install -y "$(distro_nombre_paquete "$1")" >/dev/null 2>&1
}

distro_instalar() {
    local p nombre lista=() faltan=()
    for p in "$@"; do
        nombre="$(distro_nombre_paquete "$p")"
        if [[ "$nombre" == - ]]; then faltan+=("$p"); else lista+=("$nombre"); fi
    done
    DNF_LISTA=("${lista[@]}")
    dnf_o_aviso sudo dnf install -y dnf-plugins-core
    if printf '%s\n' "${lista[@]}" | grep -qx ghostty \
        && ! dnf copr list 2>/dev/null | grep -q 'scottames/ghostty'; then
        dnf_o_aviso sudo dnf copr enable -y scottames/ghostty
    fi
    dnf_o_aviso sudo dnf install -y "${lista[@]}"
    [[ ${#faltan[@]} -eq 0 ]] || aviso "No están en los repositorios de Fedora: ${faltan[*]}"
}
