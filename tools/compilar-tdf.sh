#!/usr/bin/env bash
# Compila tdf (visor de PDF, AGPL-3.0) desde un commit fijado y deja en dist/
# el binario, el código fuente exacto y las sumas sha256.
# Uso: tools/compilar-tdf.sh [--desde-vendor]
#   --desde-vendor  usa vendor/tdf-src.tar.gz en vez de clonar de GitHub
#                   (cargo vendor sigue necesitando red para bajar las dependencias).
# Esto sirve para probar en local. El binario que usa install.sh lo compila
# el workflow tdf.yml y lo publica con su fuente en la release tdf-<versión>.
set -euo pipefail

TDF_COMMIT="de0050499e96f2f9d69b3e380fa3dd8de7119b90"
TDF_VERSION="0.5.0"
TDF_REPO="https://github.com/itsjunetime/tdf"
RUST_VERSION="1.95.0"   # rust-version = "1.95" en tdf; no se toca el toolchain por defecto

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST="$RAIZ/dist"
BIN="tdf-$TDF_VERSION-x86_64-linux"
SRC="tdf-$TDF_VERSION-src.tar.gz"

desde_vendor=0
case "${1:-}" in
    --desde-vendor) desde_vendor=1 ;;
    "") ;;
    *) echo "Uso: $0 [--desde-vendor]" >&2; exit 2 ;;
esac

error() { echo "✗ $*" >&2; exit 1; }

command -v cargo >/dev/null || error "Falta cargo. Instala Rust con rustup (https://rustup.rs)."
command -v rustup >/dev/null || error "Falta rustup: hace falta para usar Rust $RUST_VERSION sin cambiar tu versión por defecto."
command -v clang >/dev/null || error "Falta clang (mupdf se compila desde fuente). Instálalo con el gestor de paquetes."
command -v make >/dev/null || error "Falta make."
command -v pkg-config >/dev/null || error "Falta pkg-config (y los paquetes de desarrollo de fontconfig y freetype)."

# Toolchain solo para esta ejecución.
rustup toolchain list | grep -q "^$RUST_VERSION" \
    || error "Falta el toolchain $RUST_VERSION. Instálalo con: rustup toolchain install $RUST_VERSION --profile minimal"
export RUSTUP_TOOLCHAIN="$RUST_VERSION"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$DIST"

if [[ $desde_vendor -eq 1 ]]; then
    [[ -f "$RAIZ/vendor/tdf-src.tar.gz" ]] || error "No existe vendor/tdf-src.tar.gz"
    echo "→ Usando el código de vendor/tdf-src.tar.gz"
    [[ "$(tr -d '[:space:]' < "$RAIZ/vendor/tdf-commit.txt" 2>/dev/null)" == "$TDF_COMMIT" ]] \
        || error "vendor/tdf-commit.txt no coincide con TDF_COMMIT ($TDF_COMMIT)"
    tar -xzf "$RAIZ/vendor/tdf-src.tar.gz" -C "$TMP"
    CODIGO="$TMP/tdf-src"
else
    echo "→ Clonando tdf en $TDF_COMMIT"
    git clone --quiet "$TDF_REPO" "$TMP/tdf-src"
    git -C "$TMP/tdf-src" checkout --quiet "$TDF_COMMIT"
    CODIGO="$TMP/tdf-src"
fi

# AGPL: la fuente correspondiente incluye las dependencias enlazadas (mupdf-rs,
# etc.). Se vendorizan para que el tarball compile sin red.
echo "→ Vendorizando dependencias (cargo vendor; necesita red, también con --desde-vendor)"
mkdir -p "$CODIGO/.cargo"
(cd "$CODIGO" && cargo vendor --locked vendor-deps > "$TMP/vendor-config.toml")
cp "$TMP/vendor-config.toml" "$CODIGO/.cargo/config.toml"
rm -rf "$CODIGO/.git"
tar -czf "$DIST/$SRC" --exclude=tdf-src/target -C "$TMP" tdf-src

echo "→ Compilando (tarda un buen rato: LTO completo y mupdf desde fuente)"
(cd "$CODIGO" && cargo build --profile production --locked --offline)

cp "$CODIGO/target/production/tdf" "$DIST/$BIN"
chmod +x "$DIST/$BIN"

(cd "$DIST" && sha256sum "$BIN" "$SRC" > SHA256SUMS)

echo
echo "✓ Listo. Archivos en $DIST:"
cat "$DIST/SHA256SUMS"
echo
echo "Esto es una compilación local, para probar: no subas estos archivos a mano."
echo "El binario y su fuente completa (con dependencias vendorizadas) los publica el"
echo "workflow «tdf» en la release tdf-$TDF_VERSION (no pisa una existente). La suma que"
echo "vale sale del SHA256SUMS de esa release: pégala en TDF_SHA256 de install.sh y"
echo "comprueba que TDF_VERSION de install.sh es $TDF_VERSION."
