"""Imagen de fondo del terminal: un dibujo suave a partir de una receta TOML.

  python3 tools/fondo.py RECETA.toml temas.json TEMA claro|oscuro SALIDA.png
      (temas.json: el que genera tools/temas.py; en la instalación, datos/temas.json)

Una receta nombra papeles de la paleta («ansi2», «ansi4», «texto»…), así que
vale para todos los temas. La legibilidad va por construcción: cada color de
la imagen se corrige hasta que el texto y los colores ANSI que hoy se leen
siguen a 4,5:1 o más sobre él, y los que ya no llegaban no empeoran.

Formato (todo opcional salvo `forma` y `color`; medidas en fracciones: x del
ancho; y, radios, tamaños y grosores del alto):

  [degradado]        color, fuerza, hacia = "abajo" | "arriba"
  [[capa]]           forma, color, fuerza (0 a 0.8), sombra (0 a 1: en los temas
                     oscuros, oscurece esa capa como una silueta) y según la forma:
    colinas          altura, amplitud, ondas, fase
    olas             altura, amplitud, ondas, fase, grosor, repetir, separacion
    circulo          x, y, radio, halo
    estrellas        cantidad, semilla, tamano, zona = "arriba" | "bordes" | "todo"
    hojas            cantidad, semilla, tamano, zona
    trazos           puntos = [[x, y], …], grosor
    pauta            separacion, margen, grosor

La imagen que traiga la persona la lee y la pinta tools/foto.py con estos
mismos límites. Solo biblioteca estándar.
"""

from __future__ import annotations

import json
import math
import random
import re
import struct
import sys
import tomllib
import zlib
from pathlib import Path

ANCHO, ALTO = 960, 540
NIVELES = 8                  # cobertura de un píxel: de 1 a 8
RECETA_MAX = 20_000

# clave: (valor de partida, mínimo, máximo)
NUMEROS = {
    "fuerza": (0.2, 0.0, 0.8), "sombra": (0.0, 0.0, 1.0), "altura": (0.75, 0.0, 1.0), "amplitud": (0.05, 0.0, 0.4),
    "ondas": (1.5, 0.0, 12.0), "fase": (0.0, -10.0, 10.0), "grosor": (0.004, 0.001, 0.05),
    "repetir": (1, 1, 30), "separacion": (0.08, 0.02, 0.5), "x": (0.8, -0.5, 1.5),
    "y": (0.2, -0.5, 1.5), "radio": (0.12, 0.005, 1.0), "halo": (0.0, 0.0, 0.6),
    "cantidad": (30, 1, 200), "semilla": (1, 0, 10**9), "tamano": (0.01, 0.002, 0.15),
    "margen": (0.0, 0.0, 0.9),
}
FORMAS = {
    "colinas": ("altura", "amplitud", "ondas", "fase"),
    "olas": ("altura", "amplitud", "ondas", "fase", "grosor", "repetir", "separacion"),
    "circulo": ("x", "y", "radio", "halo"),
    "estrellas": ("cantidad", "semilla", "tamano", "zona"),
    "hojas": ("cantidad", "semilla", "tamano", "zona"),
    "trazos": ("puntos", "grosor"),
    "pauta": ("separacion", "margen", "grosor"),
}
ZONAS = ("arriba", "bordes", "todo")
COLOR = re.compile(r"fondo|texto|ansi(1[0-5]|[0-9])")


class ErrorFondo(Exception):
    pass


# ── Receta ──────────────────────────────────────────────────────────────

def numero(tabla: dict, clave: str, donde: str) -> float:
    partida, minimo, maximo = NUMEROS[clave]
    v = tabla.get(clave, partida)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not minimo <= v <= maximo:
        raise ErrorFondo(f"{donde}: «{clave}» tiene que ser un número de {minimo} a {maximo}")
    return int(v) if clave in ("cantidad", "semilla", "repetir") else float(v)


def capa(tabla: object, donde: str, claves: tuple) -> dict:
    if not isinstance(tabla, dict):
        raise ErrorFondo(f"{donde}: tiene que ser una tabla")
    sobran = set(tabla) - set(claves) - {"forma", "color", "fuerza", "sombra"}
    if sobran:
        raise ErrorFondo(f"{donde}: no entiendo «{', '.join(sorted(sobran))}»")
    color = tabla.get("color")
    if not isinstance(color, str) or not COLOR.fullmatch(color):
        raise ErrorFondo(f"{donde}: «color» tiene que ser fondo, texto o ansi0…ansi15")
    res = {"color": color, "fuerza": numero(tabla, "fuerza", donde),
           "sombra": numero(tabla, "sombra", donde)}
    for clave in claves:
        if clave in NUMEROS:
            res[clave] = numero(tabla, clave, donde)
    if "zona" in claves:
        res["zona"] = tabla.get("zona", "todo")
        if res["zona"] not in ZONAS:
            raise ErrorFondo(f"{donde}: «zona» es {', '.join(ZONAS)}")
    if "puntos" in claves:
        p = tabla.get("puntos")
        if not (isinstance(p, list) and 2 <= len(p) <= 60 and all(
                isinstance(q, list) and len(q) == 2 and all(
                    type(n) in (int, float) and -0.5 <= n <= 1.5 for n in q) for q in p)):
            raise ErrorFondo(f"{donde}: «puntos» es una lista de 2 a 60 parejas [x, y]")
        res["puntos"] = p
    return res


def cargar(ruta: Path) -> dict:
    """La receta comprobada: {"degradado": … | None, "capa": […]}."""
    try:
        if ruta.stat().st_size > RECETA_MAX:
            raise ErrorFondo(f"{ruta.name}: es demasiado grande para ser una receta")
        datos = tomllib.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise ErrorFondo(f"{ruta.name}: no puedo leer la receta ({e})") from e
    sobran = set(datos) - {"degradado", "capa"}
    if sobran:
        raise ErrorFondo(f"{ruta.name}: no entiendo «{', '.join(sorted(sobran))}»")
    res = {"degradado": None, "capa": []}
    if "degradado" in datos:
        d = datos["degradado"]
        res["degradado"] = capa(d, "[degradado]", ("hacia",))
        res["degradado"]["hacia"] = d.get("hacia", "abajo")
        if res["degradado"]["hacia"] not in ("abajo", "arriba"):
            raise ErrorFondo("[degradado]: «hacia» es abajo o arriba")
    capas = datos.get("capa", [])
    if not isinstance(capas, list) or len(capas) > 12:
        raise ErrorFondo("como mucho 12 [[capa]]")
    for i, c in enumerate(capas, 1):
        forma = c.get("forma") if isinstance(c, dict) else None
        if forma not in FORMAS:
            raise ErrorFondo(f"capa {i}: «forma» es una de {', '.join(FORMAS)}")
        res["capa"].append(capa(c, f"capa {i} ({forma})", FORMAS[forma]) | {"forma": forma})
    if not res["capa"] and res["degradado"] is None:
        raise ErrorFondo(f"{ruta.name}: la receta no dibuja nada")
    return res


# ── Color y legibilidad ─────────────────────────────────────────────────

def rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def lineal(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def gamma(v: float) -> float:
    return 255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


def luminancia(c: tuple) -> float:
    return 0.2126 * lineal(c[0]) + 0.7152 * lineal(c[1]) + 0.0722 * lineal(c[2])


def razon(a: float, b: float) -> float:
    """Contraste WCAG entre dos luminancias."""
    a, b = max(a, b), min(a, b)
    return (a + 0.05) / (b + 0.05)


def limites(paleta: dict, exigir) -> tuple[float, float]:
    """Luminancia mínima y máxima que puede tener el fondo. `exigir(nombre,
    contraste_de_ahora)` es el contraste que tiene que conservar cada color."""
    lf = luminancia(rgb(paleta["fondo"]))
    minima, maxima = 0.0, 1.0
    colores = [("texto", paleta["texto"])] + [(f"ansi{i}", c) for i, c in enumerate(paleta["ansi"])]
    for nombre, color in colores:
        lc = luminancia(rgb(color))
        ahora = razon(lc, lf)
        # El 0 es el tono del fondo (paneles): no es texto.
        if nombre == "ansi0" or ahora < 1.5:
            continue
        pide = exigir(nombre, ahora)
        if lc > lf:
            maxima = min(maxima, max(lf, (lc + 0.05) / pide - 0.05))
        else:
            minima = max(minima, min(lf, pide * (lc + 0.05) - 0.05))
    return minima, maxima


def estricto(_nombre: str, ahora: float) -> float:
    return min(4.5, ahora)


def corregir(c: tuple, minima: float, maxima: float) -> tuple[int, int, int]:
    """El mismo tono, con la luminancia dentro de los límites."""
    lum = luminancia(c)
    if lum > maxima:
        k = maxima / lum
        return tuple(int(gamma(lineal(v) * k)) for v in c)
    if lum < minima:
        # Sumando luz por igual se conserva el color (mezclar con blanco lo apaga).
        lin = [lineal(v) for v in c]
        while lum < minima - 1e-9:
            lin = [min(1.0, v + minima - lum) for v in lin]
            lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
        return tuple(min(255, math.ceil(gamma(v) - 1e-6)) for v in lin)
    return c


def asegurar(c: tuple, minima: float, maxima: float, fondo: tuple) -> tuple:
    """El redondeo no puede sacar un color de los límites: si pasa, el fondo."""
    return c if minima <= luminancia(c) <= maxima else fondo


# ── Lienzo ──────────────────────────────────────────────────────────────

class Lienzo:
    """Imagen de paleta (un byte por píxel): pintar un tramo es un translate()."""

    def __init__(self, ancho: int, alto: int, paleta: dict):
        self.ancho, self.alto = ancho, alto
        self.minima, self.maxima = limites(paleta, estricto)
        # Sobre un fondo claro el mismo dibujo se ve mucho menos: se carga más
        # la tinta (la legibilidad la ponen los límites, no la fuerza).
        self.realce = 1.8 if luminancia(rgb(paleta["fondo"])) > 0.4 else 1.0
        self.papeles = {"fondo": rgb(paleta["fondo"]), "texto": rgb(paleta["texto"])}
        self.papeles.update({f"ansi{i}": rgb(c) for i, c in enumerate(paleta["ansi"])})
        self.colores = [self.papeles["fondo"]]
        self.indice = {self.colores[0]: 0}
        self.filas = [bytearray(ancho) for _ in range(alto)]
        self.tablas: dict = {}

    def color(self, c: tuple) -> int:
        i = self.indice.get(c)
        if i is None:
            if len(self.colores) < 256:
                i = len(self.colores)
                self.colores.append(c)
            else:
                i = min(range(256), key=lambda j: sum((a - b) ** 2 for a, b in zip(self.colores[j], c)))
            self.indice[c] = i
        return i

    def tabla(self, papel: str, alfa: float, sombra: float = 0.0) -> bytes:
        if self.realce > 1:
            sombra = 0.0                      # las siluetas, solo en lo oscuro
        clave = (papel, round(min(0.85, alfa * self.realce) * 512), sombra, len(self.colores))
        t = self.tablas.get(clave)
        if t is None:
            tinta, a = tuple(v * (1 - sombra) for v in self.papeles[papel]), clave[1] / 512
            t = bytearray(range(256))
            for i, base in enumerate(self.colores[:clave[3]]):
                mezcla = tuple(round(b + (n - b) * a) for b, n in zip(base, tinta))
                t[i] = self.color(asegurar(corregir(mezcla, self.minima, self.maxima),
                                           self.minima, self.maxima, self.colores[0]))
            t = self.tablas[clave] = bytes(t)
        return t

    def volcar(self, mascara: list, papel: str, fuerza: float, sombra: float) -> None:
        """Pinta lo marcado en la máscara (1…NIVELES por píxel)."""
        for y, linea in enumerate(mascara):
            if linea is None:
                continue
            fila = self.filas[y]
            for m in re.finditer(rb"([\x01-\x08])\1*", linea):
                a, b = m.span()
                fila[a:b] = fila[a:b].translate(self.tabla(papel, fuerza * linea[a] / NIVELES, sombra))

    def png(self) -> bytes:
        def trozo(tipo: bytes, datos: bytes) -> bytes:
            cuerpo = tipo + datos
            return struct.pack(">I", len(datos)) + cuerpo + struct.pack(">I", zlib.crc32(cuerpo))

        cabecera = struct.pack(">IIBBBBB", self.ancho, self.alto, 8, 3, 0, 0, 0)
        crudo = b"".join(b"\x00" + bytes(f) for f in self.filas)
        return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera)
                + trozo(b"PLTE", bytes(v for c in self.colores for v in c))
                + trozo(b"IDAT", zlib.compress(crudo, 6)) + trozo(b"IEND", b""))


class Mascara(list):
    def __init__(self, ancho: int, alto: int):
        super().__init__([None] * alto)
        self.ancho, self.alto = ancho, alto

    def tramo(self, y: int, x0: float, x1: float, nivel: int = NIVELES) -> None:
        a, b = max(0, int(round(x0))), min(self.ancho, int(round(x1)))
        if 0 <= y < self.alto and a < b:
            if self[y] is None:
                self[y] = bytearray(self.ancho)
            self[y][a:b] = bytes([nivel]) * (b - a)

    def disco(self, cx: float, cy: float, r: float, nivel: int = NIVELES) -> None:
        for y in range(max(0, int(cy - r)), min(self.alto, int(cy + r) + 1)):
            d = r * r - (y + 0.5 - cy) ** 2
            if d > 0:
                self.tramo(y, cx - math.sqrt(d), cx + math.sqrt(d), nivel)


def linea_suave(m: Mascara, puntos: list, grosor: float) -> None:
    """Una línea por esos puntos (en píxeles), con el borde suavizado."""
    r = max(0.6, grosor / 2)
    sellos = []
    for (x0, y0), (x1, y1) in zip(puntos, puntos[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / max(1.0, r / 2)))
        sellos += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    for x, y in sellos:
        m.disco(x, y, r + 0.8, NIVELES // 2)
    for x, y in sellos:
        m.disco(x, y, r)


def curva(puntos: list, pasos: int = 12) -> list:
    """Suaviza una línea quebrada (Catmull-Rom)."""
    if len(puntos) < 3:
        return puntos
    p = [puntos[0]] + puntos + [puntos[-1]]
    res = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(pasos):
            t = i / pasos
            res.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t
                                    + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                    + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return res + [puntos[-1]]


def perfil_onda(c: dict, ancho: int, alto: int, x: int, extra: float = 0.0) -> float:
    u = x / ancho
    onda = (0.75 * math.sin(math.tau * (c["ondas"] * u + c["fase"]))
            + 0.25 * math.sin(math.tau * (c["ondas"] * 2.3 * u + c["fase"] * 1.7)))
    return (c["altura"] + extra - c["amplitud"] * onda) * alto


def sitios(c: dict, rng: random.Random):
    """Posiciones repartidas (en fracciones) sin amontonarse."""
    hechos = []
    for _ in range(c["cantidad"] * 30):
        if len(hechos) == c["cantidad"]:
            break
        u, v = rng.random(), rng.random()
        if c["zona"] == "arriba":
            v *= 0.45
        elif c["zona"] == "bordes" and abs(u - 0.5) < 0.36 and abs(v - 0.5) < 0.36:
            continue
        if all(math.hypot((u - a) * 1.78, v - b) > 0.6 / math.sqrt(c["cantidad"]) for a, b in hechos):
            hechos.append((u, v))
    return hechos


def dibujar(m: Mascara, c: dict) -> None:
    ancho, alto, forma = m.ancho, m.alto, c["forma"]
    if forma == "colinas":
        cimas = [perfil_onda(c, ancho, alto, x + 0.5) for x in range(ancho)]
        for y in range(max(0, int(min(cimas))), alto):
            if y >= max(cimas) + 1:
                m.tramo(y, 0, ancho)
                continue
            m[y] = bytearray(max(0, min(NIVELES, int((y + 1 - h) * NIVELES))) for h in cimas)
    elif forma == "olas":
        for i in range(c["repetir"]):
            d = dict(c, fase=c["fase"] + 0.09 * i)
            linea_suave(m, [(x, perfil_onda(d, ancho, alto, x, c["separacion"] * i))
                            for x in range(-4, ancho + 9, 8)], c["grosor"] * alto)
    elif forma == "circulo":
        cx, cy, r = c["x"] * ancho, c["y"] * alto, c["radio"] * alto
        pasos = 10 if c["halo"] else 0
        for i in range(pasos):
            m.disco(cx, cy, r + c["halo"] * alto * (pasos - i) / pasos, 1 + i * 4 // pasos)
        m.disco(cx, cy, r + 0.8, NIVELES // 2 + 1)
        m.disco(cx, cy, r)
    elif forma == "estrellas":
        rng = random.Random(c["semilla"])
        for u, v in sitios(c, rng):
            x, y = u * ancho, v * alto
            r = c["tamano"] * alto * rng.uniform(0.4, 1.0)
            if r < c["tamano"] * alto * 0.7:
                m.disco(x, y, max(0.9, r * 0.45))
                continue
            for dy in range(-int(r * 2), int(r * 2) + 1):   # destello de cuatro puntas
                medio = r * 2 * max(0.0, 1 - math.sqrt(abs(dy) / (r * 2))) ** 2
                m.tramo(int(y) + dy, x - max(0.6, medio), x + max(0.6, medio))
    elif forma == "hojas":
        rng = random.Random(c["semilla"])
        for u, v in sitios(c, rng):
            largo = c["tamano"] * alto * rng.uniform(1.6, 3.0)
            giro = rng.uniform(0, math.tau)
            cos, sen = math.cos(giro), math.sin(giro)
            nivel = rng.choice((5, 6, NIVELES))
            x, y = u * ancho, v * alto
            for py in range(max(0, int(y - largo)), min(alto, int(y + largo) + 1)):
                xs = []
                for px in range(int(x - largo), int(x + largo) + 1):
                    a = ((px - x) * cos + (py - y) * sen) / largo
                    b = (-(px - x) * sen + (py - y) * cos) / largo
                    if abs(a) <= 1 and abs(b) <= 0.42 * (1 - a * a):
                        xs.append(px)
                if xs:
                    m.tramo(py, xs[0], xs[-1] + 1, nivel)
            linea_suave(m, [(x - cos * largo * 1.35, y - sen * largo * 1.35),
                            (x - cos * largo * 0.9, y - sen * largo * 0.9)], 1.5)
    elif forma == "trazos":
        linea_suave(m, curva([(x * ancho, y * alto) for x, y in c["puntos"]]), c["grosor"] * alto)
    elif forma == "pauta":
        paso, g = c["separacion"] * alto, max(1, round(c["grosor"] * alto / 2))
        y = paso
        while y < alto:
            for k in range(g):
                m.tramo(int(y) + k, 0, ancho)
            y += paso
        if c["margen"]:
            for fila in range(alto):
                m.tramo(fila, c["margen"] * ancho, c["margen"] * ancho + g + 1)


def pintar(receta: dict, paleta: dict, ancho: int = ANCHO, alto: int = ALTO) -> bytes:
    """El PNG del fondo para esa paleta ({"fondo", "texto", "ansi": [16]})."""
    lienzo = Lienzo(ancho, alto, paleta)
    d = receta["degradado"]
    if d:
        for y, fila in enumerate(lienzo.filas):
            t = y / (alto - 1)
            a = d["fuerza"] * (t if d["hacia"] == "abajo" else 1 - t) ** 1.6
            # En escalones finos: cada uno es un color de la paleta.
            a = round(a * 96) / 96
            if a:
                fila[:] = fila.translate(lienzo.tabla(d["color"], a, d["sombra"]))
    for c in receta["capa"]:
        m = Mascara(ancho, alto)
        dibujar(m, c)
        lienzo.volcar(m, c["color"], c["fuerza"], c["sombra"])
    return lienzo.png()


def main() -> int:
    if len(sys.argv) != 6 or sys.argv[4] not in ("claro", "oscuro"):
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    receta, temas, ident, modo, salida = sys.argv[1:]
    try:
        tema = next((t for t in json.loads(Path(temas).read_text(encoding="utf-8")) if t["id"] == ident), None)
        if tema is None:
            raise ErrorFondo(f"no hay ningún tema «{ident}»")
        Path(salida).write_bytes(pintar(cargar(Path(receta)), tema[f"paleta_{modo}"]))
    except (OSError, ValueError, KeyError, ErrorFondo) as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    print(f"✓ {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
