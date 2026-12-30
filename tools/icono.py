"""Iconos de TermStudy en pixel art (16×16).

  python3 tools/icono.py
      el de la base (un brote): assets/icono/termstudy-<lado>.png
  python3 tools/icono.py --desde DIBUJO.toml --nombre N --salida CARPETA [--logo LOGO.txt]
      el de un perfil: CARPETA/N-<lado>.png y, con --logo, el mismo dibujo
      para la bienvenida de la terminal (fastfetch, en colores ANSI)

Lados: 512, 256, 128, 64, 48 y 32, con margen transparente. Un DIBUJO.toml
(lo escribe /construir-estudio en fuentes/icono.toml del perfil) es:

  dibujo = ["................", …]      # 16 filas de 16; «.» = transparente
  [colores]
  h = { rgb = "#6aa84f", ansi = 2 }     # color del PNG y su ANSI (0-15) del logo

En el logo, ansi 0 es el tono del fondo y 7/15 el del texto (como en los
temas): así sigue al tema elegido. Solo biblioteca estándar.
"""

import argparse
import re
import struct
import sys
import tomllib
import zlib
from pathlib import Path

LADOS = (512, 256, 128, 64, 48, 32)

# 16x16: . transparente, h hoja, H hoja clara, t tallo, m maceta, M borde.
DIBUJO = [
    "................",
    "...hhh....hhh...",
    "..hHHhh..hhHHh..",
    "..hHhhhhhhhhHh..",
    "...hhhhtthhhh...",
    ".....hhtthh.....",
    ".......tt.......",
    ".......tt.......",
    ".......tt.......",
    "...MMMMMMMMMM...",
    "...mmmmmmmmmm...",
    "....mmmmmmmm....",
    "....mmmmmmmm....",
    ".....mmmmmm.....",
    ".....mmmmmm.....",
    "................",
]
COLORES = {
    "h": (106, 168, 79), "H": (169, 210, 120), "t": (79, 122, 44),
    "m": (191, 106, 64), "M": (150, 78, 46),
}


def icono(lado: int, dibujo: list[str] | None = None,
          colores: dict[str, tuple[int, int, int]] | None = None) -> bytes:
    """PNG de lado×lado con el dibujo (por defecto, el brote de la base)."""
    DIBUJO = dibujo or globals()["DIBUJO"]
    COLORES = colores or globals()["COLORES"]
    util = int(lado * 0.875)
    margen = (lado - util) // 2
    n = len(DIBUJO)
    filas = []
    for py in range(lado):
        linea = bytearray(b"\x00")
        for px in range(lado):
            x, y = px - margen, py - margen
            rgba = (0, 0, 0, 0)
            if 0 <= x < util and 0 <= y < util:
                c = DIBUJO[y * n // util][x * n // util]
                if c in COLORES:
                    rgba = (*COLORES[c], 255)
            linea += bytes(rgba)
        filas.append(bytes(linea))

    def trozo(tipo: bytes, datos: bytes) -> bytes:
        cuerpo = tipo + datos
        return (struct.pack(">I", len(datos)) + cuerpo
                + struct.pack(">I", zlib.crc32(cuerpo) & 0xFFFFFFFF))

    cabecera = struct.pack(">IIBBBBB", lado, lado, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera)
            + trozo(b"IDAT", zlib.compress(b"".join(filas), 9)) + trozo(b"IEND", b""))


class ErrorDibujo(Exception):
    pass


def cargar_dibujo(ruta: Path) -> tuple[list[str], dict[str, tuple[int, int, int]], dict[str, int]]:
    """El dibujo, sus colores RGB y sus colores ANSI, comprobados."""
    try:
        datos = tomllib.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ErrorDibujo(f"{ruta}: {e}") from e
    dibujo = datos.get("dibujo")
    if not (isinstance(dibujo, list) and len(dibujo) == 16
            and all(isinstance(f, str) and len(f) == 16 for f in dibujo)):
        raise ErrorDibujo("«dibujo» tiene que ser una lista de 16 filas de 16 caracteres")
    rgb, ansi = {}, {}
    for letra, c in (datos.get("colores") or {}).items():
        if len(letra) != 1 or letra == "." or not isinstance(c, dict):
            raise ErrorDibujo(f"color «{letra}»: una sola letra (no «.») con rgb y ansi")
        valor = str(c.get("rgb", ""))
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", valor):
            raise ErrorDibujo(f"color «{letra}»: rgb tiene que ser #rrggbb")
        n = c.get("ansi")
        if not isinstance(n, int) or not 0 <= n <= 15:
            raise ErrorDibujo(f"color «{letra}»: ansi tiene que ser un número de 0 a 15")
        rgb[letra] = tuple(int(valor[i:i + 2], 16) for i in (1, 3, 5))
        ansi[letra] = n
    sueltas = {ch for fila in dibujo for ch in fila} - set(rgb) - {"."}
    if sueltas:
        raise ErrorDibujo(f"letras del dibujo sin color: {' '.join(sorted(sueltas))}")
    return dibujo, rgb, ansi


def logo(dibujo: list[str], ansi: dict[str, int]) -> str:
    """El dibujo en medios bloques (▀ ▄): 16 columnas × 8 filas, colores ANSI."""
    def fg(n: int) -> str:
        return str(30 + n if n < 8 else 90 + n - 8)

    def bg(n: int) -> str:
        return str(40 + n if n < 8 else 100 + n - 8)

    lineas = []
    for y in range(0, 16, 2):
        linea = ""
        for x in range(16):
            arriba, abajo = ansi.get(dibujo[y][x]), ansi.get(dibujo[y + 1][x])
            if arriba is None and abajo is None:
                linea += "\033[0m "
            elif abajo is None:
                linea += f"\033[0;{fg(arriba)}m▀"
            elif arriba is None:
                linea += f"\033[0;{fg(abajo)}m▄"
            else:
                linea += f"\033[0;{fg(arriba)};{bg(abajo)}m▀"
        lineas.append(linea + "\033[0m")
    return "\n".join(lineas) + "\n"


def main() -> int:
    raiz = Path(__file__).resolve().parent.parent
    if len(sys.argv) == 1:
        destino = raiz / "assets" / "icono"
        destino.mkdir(parents=True, exist_ok=True)
        for lado in LADOS:
            (destino / f"termstudy-{lado}.png").write_bytes(icono(lado))
        print("ok  iconos")
        return 0
    p = argparse.ArgumentParser(description="Icono de un perfil desde su dibujo.")
    p.add_argument("--desde", type=Path, required=True)
    p.add_argument("--nombre", required=True)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--logo", type=Path)
    a = p.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", a.nombre):
        print(f"✗ nombre de icono raro: «{a.nombre}» (minúsculas, números, - y _)", file=sys.stderr)
        return 1
    try:
        dibujo, rgb, ansi = cargar_dibujo(a.desde)
    except ErrorDibujo as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    a.salida.mkdir(parents=True, exist_ok=True)
    for lado in LADOS:
        (a.salida / f"{a.nombre}-{lado}.png").write_bytes(icono(lado, dibujo, rgb))
    print(f"✓ icono «{a.nombre}» en {a.salida} ({', '.join(map(str, LADOS))})")
    if a.logo:
        a.logo.parent.mkdir(parents=True, exist_ok=True)
        a.logo.write_text(logo(dibujo, ansi), encoding="utf-8", newline="\n")
        print(f"✓ logo de la terminal en {a.logo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
