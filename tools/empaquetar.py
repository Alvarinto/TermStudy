"""Crea dist/termstudy-v<versión>.zip junto a la carpeta del paquete.

Uso: python3 tools/empaquetar.py
Los ejecutables (install.sh, uninstall.sh, bin/*, scripts .py) quedan con
permisos 755 dentro del zip aunque se empaquete desde Windows.
"""

import re
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOMBRE = "termstudy"
IGNORAR = {".git", "__pycache__", ".claude-plugin/types", "node_modules",
           "vendor/tdf", "dist"}  # el binario se descarga; dist/ es la salida de compilar-tdf.sh; el instalador comprueba su suma


def version():
    m = re.search(r'^VERSION="([^"]+)"', (RAIZ / "install.sh").read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else "dev"


def ejecutable(rel: str) -> bool:
    return (rel in ("install.sh", "uninstall.sh")
            or rel.startswith("bin/")
            or rel.endswith(".py"))


def main():
    destino = RAIZ.parent / "dist" / f"{NOMBRE}-v{version()}.zip"
    destino.parent.mkdir(parents=True, exist_ok=True)
    archivos = 0
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for ruta in sorted(RAIZ.rglob("*")):
            if not ruta.is_file():
                continue
            rel = ruta.relative_to(RAIZ).as_posix()
            if any(rel == i or rel.startswith(i + "/") or f"/{i}/" in f"/{rel}"
                   for i in IGNORAR):
                continue
            info = zipfile.ZipInfo.from_file(ruta, f"{NOMBRE}/{rel}")
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # Unix: para que se respeten los permisos
            info.external_attr = ((0o100755 if ejecutable(rel) else 0o100644) << 16)
            z.writestr(info, ruta.read_bytes())
            archivos += 1
    print(f"ok  {destino} ({archivos} archivos, {destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
