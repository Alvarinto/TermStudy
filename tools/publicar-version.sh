#!/usr/bin/env bash
# Publica en GitHub la versión de main, para que ts-actualizar la ofrezca.
#
#   tools/publicar-version.sh preparar     comprueba que se puede publicar y deja
#                                          en dist/ el zip, su firma y las notas
#   tools/publicar-version.sh beta         sube lo preparado como beta: solo la
#                                          ven los equipos con el canal «beta»
#   tools/publicar-version.sh estable X.Y.Z   esa beta pasa a ser para todos
#
# La firma pide la contraseña de la clave: «preparar» va en una terminal. La
# clave es ~/.ssh/termstudy-firma, o la de TS_FIRMA; su parte pública tiene que
# estar en lib/firmantes, y ni la clave ni la contraseña van nunca a GitHub.
# Las palabras que no pueden publicarse, en ~/.config/termstudy-publicar/
# prohibido.txt o donde diga TS_PROHIBIDO (como tools/publicar.sh).
set -euo pipefail

fallo() { echo "✗ $*" >&2; exit 1; }
ok() { echo "✓ $*"; }

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"
CLAVE="${TS_FIRMA:-$HOME/.ssh/termstudy-firma}"
PROHIBIDO="${TS_PROHIBIDO:-$HOME/.config/termstudy-publicar/prohibido.txt}"
VERSION="$(sed -n 's/^VERSION="\(.*\)"/\1/p' install.sh | head -1)"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fallo "VERSION no vale en install.sh: «$VERSION»"
ZIP="dist/termstudy-$VERSION.zip"
NOTAS="dist/notas-$VERSION.md"
COMMIT="dist/commit-$VERSION"

comprobar_firma() {   # zip
    ssh-keygen -Y verify -f lib/firmantes -I termstudy -n termstudy -s "$1.sig" < "$1" >/dev/null 2>&1
}

# main, limpio, igual que en GitHub, con la CI en verde y sin publicar aún.
comprobar_main() {
    [[ "$(git branch --show-current)" == main ]] || fallo "No estás en main."
    [[ -z "$(git status --porcelain)" ]] || fallo "Hay cambios sin commit."
    git fetch -q origin main
    [[ "$(git rev-parse HEAD)" == "$(git rev-parse origin/main)" ]] || fallo "main no está igual que en GitHub."
    local ci
    ci="$(gh run list --branch main --workflow comprobar.yml --commit "$(git rev-parse HEAD)" \
        --json conclusion -q '.[0].conclusion')"
    [[ "$ci" == success ]] || fallo "La CI de este commit no está en verde (${ci:-sin terminar})."
    if gh release view "v$VERSION" >/dev/null 2>&1; then
        fallo "La $VERSION ya está publicada: sube VERSION en install.sh."
    fi
    # Con la etiqueta ya puesta en otro commit, GitHub usaría esa.
    if [[ -n "$(git ls-remote --tags origin "v$VERSION")" ]]; then fallo "Ya existe la etiqueta v$VERSION."; fi
}

preparar() {
    comprobar_main
    [[ -f "$CLAVE" ]] || fallo "No encuentro la clave de firma: $CLAVE"
    mkdir -p dist

    # Las notas: su apartado del CHANGELOG, que la ventanita resume.
    awk -v v="$VERSION" '/^## /{ si = ($2 == v); if (si) titulo = $0; next } si; END { if (titulo ~ /en preparación/) exit 3 }' \
        CHANGELOG.md > "$NOTAS" || fallo "El CHANGELOG aún pone «en preparación» en la $VERSION."
    grep -q '^- ' "$NOTAS" || fallo "El CHANGELOG no cuenta las novedades de la $VERSION."

    git archive --format=zip --prefix=termstudy/ -o "$ZIP" HEAD
    local copia palabras
    copia="$(mktemp -d)"
    palabras="$(mktemp)"
    # shellcheck disable=SC2064
    trap "rm -rf '$copia' '$palabras'" EXIT
    [[ -f "$PROHIBIDO" ]] || fallo "No existe la lista de palabras prohibidas: $PROHIBIDO"
    tr -d '\r' < "$PROHIBIDO" | grep -Ev '^[[:space:]]*(#.*)?$' > "$palabras" || fallo "La lista de palabras prohibidas está vacía."
    git archive --prefix=termstudy/ HEAD | tar -x -C "$copia"
    cp "$NOTAS" "$copia/"
    if (cd "$copia" && { grep -railF -f "$palabras" . || find . | grep -iF -f "$palabras"; }); then
        fallo "Lo anterior tiene palabras que no pueden publicarse."
    fi
    [[ ! -e "$copia/termstudy/perfil" ]] || fallo "Hay una carpeta perfil/: es personal."
    bash -n "$copia/termstudy/install.sh"

    rm -f "$ZIP.sig"
    ssh-keygen -Y sign -f "$CLAVE" -n termstudy "$ZIP" || fallo "No se ha podido firmar."
    comprobar_firma "$ZIP" || { rm -f "$ZIP.sig"; fallo "La firma no vale con lib/firmantes: ¿es otra clave?"; }
    git rev-parse HEAD > "$COMMIT"
    ok "$ZIP firmado. Notas: $NOTAS"
    echo "  Para publicarla como beta: tools/publicar-version.sh beta"
}

beta() {
    comprobar_main
    [[ -f "$ZIP" && -f "$ZIP.sig" && -f "$NOTAS" ]] || fallo "Falta prepararla: tools/publicar-version.sh preparar"
    [[ "$(cat "$COMMIT" 2>/dev/null)" == "$(git rev-parse HEAD)" ]] || fallo "main ha cambiado desde que se preparó: repite «preparar»."
    comprobar_firma "$ZIP" || fallo "La firma no vale: repite «preparar»."
    gh release create "v$VERSION" "$ZIP" "$ZIP.sig" --target "$(git rev-parse HEAD)" --prerelease \
        --title "TermStudy $VERSION" --notes-file "$NOTAS"
    ok "Publicada como beta. Cuando esté probada: tools/publicar-version.sh estable $VERSION"
}

estable() {
    local v="${1:?falta la versión}" bajado
    [[ "$(gh release view "v$v" --json isDraft -q .isDraft)" == false ]] || fallo "La $v no está publicada."
    # Lo que se comprueba es lo que hay en GitHub, no lo de este equipo.
    bajado="$(mktemp -d)"
    # shellcheck disable=SC2064
    trap "rm -rf '$bajado'" EXIT
    gh release download "v$v" --dir "$bajado" --pattern "termstudy-$v.zip*" || fallo "No he podido bajar la $v."
    [[ -f "$bajado/termstudy-$v.zip" && -f "$bajado/termstudy-$v.zip.sig" ]] \
        || fallo "A la $v le falta el zip o su firma: ts-actualizar no la ofrecería."
    comprobar_firma "$bajado/termstudy-$v.zip" || fallo "La firma de lo publicado en la $v no vale."
    gh release edit "v$v" --prerelease=false --latest
    ok "La $v ya es para todos."
}

case "${1:-}" in
    preparar) preparar ;;
    beta) beta ;;
    estable) estable "${2:-}" ;;
    *) sed -n '2,16p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2; exit 2 ;;
esac
