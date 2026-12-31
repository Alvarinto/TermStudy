#!/usr/bin/env bash
# Prueba paso_paquetes (Poppler opcional y cuántas veces se pide la contraseña)
# SIN tocar el sistema: sudo, los gestores de paquetes y los diálogos son
# programas falsos y el PATH no incluye /usr/bin. Uso: bash tools/pruebas/poppler-linux.sh
set -euo pipefail
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if [[ -z "${TS_FALSOS:-}" ]]; then
    T="$(mktemp -d)"
    mkdir -p "$T/falsos" "$T/utiles" "$T/home/src/bin"
    cat >"$T/doble" <<'EOF'
#!/bin/bash
yo="${0##*/}"
echo "$yo $*" >>"$REGISTRO"
case "$yo" in
    sudo) case "$*" in
        *"-n true"*) [[ -e "$MARCA.$PPID" ]] ;;
        "-v" | "-A -v") echo VENTANA >>"$REGISTRO"; [[ "$SIN_CLAVE" == 0 ]] && : >"$MARCA.$PPID" ;;
        *poppler*) [[ "$FALLA" == 0 ]] ;;
        *) true ;;
    esac ;;
    rpm) [[ " $FALTAN poppler-utils " != *" $2 "* ]] ;;
    pacman) if [[ "$1" == -Q ]]; then [[ " $FALTAN poppler " != *" $2 "* ]]; fi ;;
    dnf) true ;;
    *) exit 99 ;;
esac
EOF
    chmod +x "$T/doble"
    for b in sudo pkexec pacman dnf rpm kdialog zenity ts-dialogo; do ln -s "$T/doble" "$T/falsos/$b"; done
    for b in bash cat mkdir rm chmod grep sed awk date mktemp dirname basename id uname head tail tr cut sort env ls ln touch readlink; do
        ln -s "$(command -v "$b")" "$T/utiles/$b"
    done
    cp "$R/bin/ts-contrasena" "$R/bin/ts-dialogo" "$T/home/src/bin/"
    exec env -i HOME="$T/home" TS_FALSOS="$T/falsos" PATH="$T/falsos:$T/utiles" LC_ALL=C.UTF-8 "$BASH" "$0"
fi

eval "$(sed -e 's|^main "\$@"$||' -e "s|^DIR=.*|DIR=$R|" "$R/install.sh")"
export PATH="$TS_FALSOS:${TS_FALSOS%/falsos}/utiles"
hash -r
for p in sudo pkexec pacman dnf rpm kdialog zenity ts-dialogo; do
    [[ "$(command -v "$p")" == "$TS_FALSOS/$p" ]] || { echo "ABORTO: $p no es el falso"; exit 1; }
done
if command -v pdftoppm >/dev/null; then echo "ABORTO: hay pdftoppm en el PATH"; exit 1; fi

n=0 mal=0
# caso NOMBRE distro faltan falla_poppler sin_clave marca → sale ventanas marca_final texto
caso() {
    local nombre=$1 distro=$2 rc=0 salida ventanas marca=no
    n=$((n + 1))
    export FALTAN=$3 FALLA=$4 SIN_CLAVE=$5 MARCA="$HOME/marca-$n" REGISTRO="$HOME/registro-$n"
    : >"$REGISTRO"
    mkdir -p "$DATOS"
    if [[ $6 == si ]]; then : >"$DATOS/sin-poppler"; else rm -f "$DATOS/sin-poppler"; fi
    set +e
    salida="$( (set -e; PRUEBA=0 DISTRO=$distro TERMINAL=ghostty SUPERFICIE=terminal P_SISTEMA_PAQUETES="" SRC="$HOME/src"
                paso_paquetes) </dev/null 2>&1)"
    rc=$?
    set -e
    ventanas="$(grep -c '^VENTANA$' "$REGISTRO" || true)"
    if [[ -e "$DATOS/sin-poppler" ]]; then marca=si; fi
    if [[ "$rc/$ventanas/$marca" == "$7/$8/$9" && "$salida" == *"${10}"* ]]; then
        echo "✓ $nombre"
    else
        mal=1
        printf '✗ %s: sale/ventanas/marca %s, se esperaba %s; falta «%s» en:\n%s\n' \
            "$nombre" "$rc/$ventanas/$marca" "$7/$8/$9" "${10}" "$salida"
    fi
}
#    nombre                                     distro faltan      falla clave marca  sale vent. marca texto
caso "Fedora: faltan otros y falla Poppler"     fedora "fish glow" 1     0     no     0    1     no    "✓"
caso "Arch: faltan otros y va todo bien"        arch   "fish"      0     0     no     0    1     no    "poppler"
caso "Fedora: solo Poppler y falla"             fedora ""          1     0     no     0    1     no    "No he podido instalar Poppler"
caso "Arch: solo Poppler y se cancela"          arch   ""          0     1     no     0    1     si    "hacía falta la contraseña"
caso "Arch: ya se canceló, no vuelve a pedirla" arch   ""          0     0     si     0    0     si    "ya estaba todo"
caso "Arch: se canceló, pero faltan otros"      arch   "fish"      0     0     si     0    1     no    "poppler"
caso "Arch: faltan otros y se cancela (corta)"  arch   "fish"      0     1     no     1    1     no    "Hace falta la contraseña"
# --faltan (ts-actualizar, antes de instalar sola): 10 si haría falta la contraseña, y sin tocar nada.
SOLO_FALTAN=1
caso "--faltan: falta un programa"              arch   "fish"      0     0     no     10   0     no    ""
caso "--faltan: solo faltaría Poppler"          fedora ""          0     0     no     0    0     no    ""
SOLO_FALTAN=0
export TS_SIN_CONTRASENA=1
caso "Instalándose sola, Poppler no la pide"    arch   ""          0     0     no     0    0     no    "ya estaba todo"
caso "… ni ningún otro programa"                arch   "fish"      0     0     no     1    0     no    "Hace falta la contraseña"
unset TS_SIN_CONTRASENA
ln -s "$(readlink "$TS_FALSOS/sudo")" "$TS_FALSOS/pdftoppm"; hash -r
caso "Arch: ya hay pdftoppm"                    arch   ""          0     0     no     0    0     no    "ya estaba todo"
exit "$mal"
