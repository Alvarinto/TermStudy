#!/usr/bin/env bash
# Instalación COMPLETA (paquetes de verdad incluidos) en contenedores limpios
# de Fedora y Arch, para comprobar que los nombres de paquete y los pasos
# funcionan en cada distribución. Sin escritorio: no se ancla nada y se usa
# zenity en vez de kdialog.
#
#   sudo tools/prueba-contenedor.sh [fedora|arch|todas] [perfil]
#
# Necesita Docker (o Podman con el alias docker) y red. No toca nada fuera
# de los contenedores, que se borran al terminar. Si el cortafuegos del equipo
# los deja sin internet, con TS_RED=host usan la red del propio equipo.
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CUALES="${1:-todas}"
PERFIL="${2:-perfiles/ejemplo}"
MOTOR="$(command -v docker || command -v podman || true)"
[[ -n "$MOTOR" ]] || { echo "Hace falta docker o podman." >&2; exit 1; }

# Dentro del contenedor: un usuario normal con sudo, la instalación y una
# comprobación de que quedó lo importante.
read -r -d '' DENTRO <<'SH' || true
set -euo pipefail
useradd -m prueba
echo 'prueba ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/prueba
cp -a /src /home/prueba/TermStudy
chown -R prueba: /home/prueba/TermStudy
su - prueba -c "cd ~/TermStudy && bash install.sh --perfil $PERFIL </dev/null"
su - prueba -c '
    T=~/.local/share/termstudy
    for b in zellij yazi mado starship claude ts-estudio ts-tema repasar; do
        [[ -x $T/bin/$b ]] || { echo "✗ falta $b"; exit 1; }
    done
    for p in fish fastfetch glow rg fd pdftoppm pdfinfo; do
        command -v $p >/dev/null || { echo "✗ falta el programa $p"; exit 1; }
    done
    $T/bin/zellij setup --check >/dev/null
    $T/bin/claude plugin list | grep -q termstudy@termstudy
    echo "✓ instalación completa y comprobada"
'
SH

probar() {
    local nombre="$1" imagen="$2" preparar="$3"
    echo "── $nombre ($imagen)"
    "$MOTOR" run --rm ${TS_RED:+--network "$TS_RED"} -e PERFIL="$PERFIL" \
        -v "$RAIZ:/src:ro" "$imagen" bash -c "set -euo pipefail
$preparar
$DENTRO"
}

if [[ "$CUALES" == fedora || "$CUALES" == todas ]]; then
    probar Fedora registry.fedoraproject.org/fedora:44 \
        "dnf install -y sudo util-linux tar python3 curl findutils procps-ng >/dev/null"
fi
if [[ "$CUALES" == arch || "$CUALES" == todas ]]; then
    probar Arch docker.io/library/archlinux:latest \
        "pacman -Syu --noconfirm sudo python curl >/dev/null"
fi
