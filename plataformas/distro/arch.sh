# ── TermStudy · Arch (y derivadas: CachyOS, EndeavourOS, Manjaro…) ──────
# Adaptador de distribución: lo carga install.sh. Define distro_instalar,
# que recibe nombres GENÉRICOS de paquete y los instala con pacman. Lo que
# solo está en AUR no se instala solo: se avisa.

DISTRO_NOMBRE="Arch"

# Nombre genérico → nombre en Arch («-» = solo en AUR).
distro_nombre_paquete() {
    case "$1" in
        pw-play) echo pipewire ;;
        cbonsai) echo - ;;
        *) echo "$1" ;;
    esac
}

# Los de la lista (genéricos) que aún no están instalados (sin los de AUR).
distro_faltan() {
    local p n
    for p in "$@"; do
        n="$(distro_nombre_paquete "$p")"
        [[ "$n" == - ]] && continue
        pacman -Q "$n" >/dev/null 2>&1 || printf '%s\n' "$p"
    done
}

# «genérico<TAB>instalado|disponible|no» (lo de AUR cuenta como «no»: solo
# se ofrecen los repositorios oficiales).
distro_estado() {
    local p n
    for p in "$@"; do
        n="$(distro_nombre_paquete "$p")"
        if [[ "$n" == - ]]; then printf '%s\tno\n' "$p"
        elif pacman -Q "$n" >/dev/null 2>&1; then printf '%s\tinstalado\n' "$p"
        elif pacman -Si "$n" >/dev/null 2>&1; then printf '%s\tdisponible\n' "$p"
        else printf '%s\tno\n' "$p"
        fi
    done
}

# Un paquete que no es imprescindible: no corta la instalación, devuelve error.
distro_instalar_opcional() {
    sudo pacman -S --needed --noconfirm "$(distro_nombre_paquete "$1")" >/dev/null 2>&1
}

distro_instalar() {
    local p nombre lista=() faltan=()
    for p in "$@"; do
        nombre="$(distro_nombre_paquete "$p")"
        if [[ "$nombre" == - ]]; then faltan+=("$p"); else lista+=("$nombre"); fi
    done
    # Si falla casi siempre es la base de datos desactualizada (404 al bajar).
    # No se hace «-Sy» suelto: en Arch las actualizaciones parciales rompen el sistema.
    if ! sudo pacman -S --needed --noconfirm "${lista[@]}" >/dev/null; then
        # Antes de culpar a la actualización: ¿hay paquetes que no existen en Arch?
        local no=() hay=0
        for p in "${lista[@]}"; do
            if pacman -Qi "$p" >/dev/null 2>&1 || pacman -Si "$p" >/dev/null 2>&1; then hay=1; else no+=("$p"); fi
        done
        if [[ $hay -eq 1 && ${#no[@]} -gt 0 ]]; then
            aviso "Estos paquetes no existen en esta distribución: ${no[*]}"
            fallo "Posible error del perfil (sección [sistema] paquetes): corrígelo y repite."
        fi
        aviso "No se pudieron descargar algunos paquetes. Suele pasar cuando el sistema lleva tiempo sin actualizarse."
        aviso "Actualiza primero: escribe «sudo pacman -Syu» en una terminal (o usa la app de actualizaciones de tu distribución), reinicia si te lo pide y vuelve a lanzar el instalador."
        fallo "Instalación de paquetes interrumpida: actualiza el sistema y repite."
    fi
    [[ ${#faltan[@]} -eq 0 ]] || aviso "Solo están en AUR (instálalos con tu ayudante de AUR si los quieres): ${faltan[*]}"
}
