#!/usr/bin/env bash
# Crea una copia limpia para publicar en GitHub SIN el historial (el historial
# local puede contener datos personales).
#
#   tools/publicar.sh [--sin-lista] <carpeta-destino-nueva>
#
# Palabras prohibidas (una por línea, sin distinguir mayúsculas; vacías y
# líneas con # se ignoran) en ~/.config/termstudy-publicar/prohibido.txt, o la
# ruta de TS_PROHIBIDO. Sin esa lista falla, salvo con --sin-lista a propósito.
# Se buscan en el contenido y en los nombres de archivos y carpetas.
#
# El commit público lleva la identidad de TS_AUTOR_NOMBRE y TS_AUTOR_EMAIL
# (obligatorias: así no se cuela por accidente la identidad local de git).
# No hace push: al final explica cómo subirlo.
set -euo pipefail

fallo() { echo "✗ $*" >&2; exit 1; }

SIN_LISTA=0
if [[ "${1:-}" == --sin-lista ]]; then SIN_LISTA=1; shift; fi
DEST="${1:?uso: tools/publicar.sh [--sin-lista] <carpeta-destino-nueva>}"
# Ruta absoluta respecto a la carpeta actual, antes de cualquier cd.
DEST="$(realpath -m -- "$DEST")"
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROHIBIDO="${TS_PROHIBIDO:-$HOME/.config/termstudy-publicar/prohibido.txt}"
cd "$RAIZ"

case "$DEST/" in
    "$RAIZ"/*) fallo "El destino está dentro del propio repositorio: $DEST" ;;
esac

[[ -z "$(git status --porcelain)" ]] || fallo "El árbol de trabajo no está limpio: haz commit o descarta los cambios."
[[ ! -e "$DEST" ]] || fallo "El destino ya existe: $DEST"

# Lista de palabras: sin \r (CRLF), sin líneas vacías ni comentarios.
PALABRAS="$(mktemp)"
trap 'rm -f "$PALABRAS"' EXIT
if [[ -f "$PROHIBIDO" ]]; then
    tr -d '\r' < "$PROHIBIDO" | grep -Ev '^[[:space:]]*(#.*)?$' > "$PALABRAS" || true
elif [[ $SIN_LISTA -eq 0 ]]; then
    fallo "No existe la lista de palabras prohibidas ($PROHIBIDO).
   Créala con una palabra por línea (tu nombre, usuario, correo, equipo…), por ejemplo:
     mkdir -p ~/.config/termstudy-publicar && \$EDITOR ~/.config/termstudy-publicar/prohibido.txt
   o apunta TS_PROHIBIDO a otra. Si de verdad no quieres comprobar nada, usa --sin-lista."
else
    echo "Aviso: --sin-lista; no se ha comprobado nada personal." >&2
fi

# Identidad con la que se publica (elegida a propósito, no la local de git).
AUTOR_NOMBRE="${TS_AUTOR_NOMBRE:-}"
AUTOR_EMAIL="${TS_AUTOR_EMAIL:-}"
[[ -n "$AUTOR_NOMBRE" && -n "$AUTOR_EMAIL" ]] \
    || fallo "Define con qué identidad se publica: export TS_AUTOR_NOMBRE='...' TS_AUTOR_EMAIL='...'"
if [[ -s "$PALABRAS" ]] && printf '%s\n%s\n' "$AUTOR_NOMBRE" "$AUTOR_EMAIL" | grep -qiF -f "$PALABRAS"; then
    echo "Aviso: la identidad del commit ($AUTOR_NOMBRE <$AUTOR_EMAIL>) coincide con una palabra prohibida." >&2
fi

VERSION="$(sed -n 's/^VERSION="\(.*\)"/\1/p' install.sh | head -1)"
[[ -n "$VERSION" ]] || fallo "No encuentro VERSION en install.sh"

mkdir -p "$DEST"
git archive HEAD | tar -x -C "$DEST"

# Comprobaciones antes del commit; si falla algo, se quita lo exportado.
problemas=0
malo() { echo "✗ $*" >&2; problemas=1; }

[[ ! -e "$DEST/perfil" ]] || malo "Existe perfil/ (es personal)."
# vendor/ solo puede llevar texto (el commit fijado de tdf); los binarios los cazan las comprobaciones de ELF y tamaño.

if [[ -s "$PALABRAS" ]]; then
    # -a: también dentro de binarios (metadatos de PNG, WAV, PDF…).
    if hallazgos="$(grep -railF -f "$PALABRAS" "$DEST" 2>/dev/null)"; then
        malo "Hay palabras prohibidas en el contenido de:"
        printf '%s\n' "$hallazgos" | sed "s|^$DEST/|   |" >&2
    fi
    if nombres="$(cd "$DEST" && find . -mindepth 1 -printf '%P\n' | grep -iF -f "$PALABRAS")"; then
        malo "Hay palabras prohibidas en los nombres de:"
        printf '%s\n' "$nombres" | sed 's/^/   /' >&2
    fi
fi

while IFS= read -r -d '' f; do
    if [[ "$(head -c4 "$f" 2>/dev/null)" == $'\x7f'ELF ]]; then malo "Binario ELF: ${f#"$DEST"/}"; fi
done < <(find "$DEST" -type f -print0)
while IFS= read -r f; do malo "Archivo de más de 5 MB: ${f#"$DEST"/}"; done \
    < <(find "$DEST" -type f -size +5M)

if [[ $problemas -ne 0 ]]; then
    rm -rf "$DEST"
    fallo "Publicación cancelada: arregla lo anterior y repite."
fi

cd "$DEST"
git init -q -b main
git add -A
GIT_AUTHOR_NAME="$AUTOR_NOMBRE" GIT_AUTHOR_EMAIL="$AUTOR_EMAIL" \
GIT_COMMITTER_NAME="$AUTOR_NOMBRE" GIT_COMMITTER_EMAIL="$AUTOR_EMAIL" \
    git -c user.name="$AUTOR_NOMBRE" -c user.email="$AUTOR_EMAIL" commit -q -m "TermStudy $VERSION"

cat <<FIN
✓ Copia limpia lista en $DEST (un solo commit, sin historial).
Para subirla (crea antes el repositorio vacío en GitHub):
  cd $DEST
  git remote add origin git@github.com:<usuario>/<repo>.git
  git push -u origin main
FIN
