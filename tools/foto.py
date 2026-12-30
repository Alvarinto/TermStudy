"""La imagen de la persona como fondo: se lee (sin tocar el original), se
recorta al centro en 16:9, se reduce y se suaviza (`importar`), y para cada
tema se pinta con los colores dentro de los límites de tools/fondo.py, así que
el texto se lee igual que con un dibujo (`pintar_foto`).

Los PNG se leen aquí, fila a fila. Los JPEG (y los PNG raros o muy grandes) se
pasan antes a PNG con lo que haya en el equipo. Solo biblioteca estándar.
"""

from __future__ import annotations

import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from itertools import accumulate
from pathlib import Path

import fondo as F

ANCHO, ALTO = 480, 270          # se guarda así; el fondo sale al doble
MAX_IMAGEN = 15 * 1024 * 1024
MAX_LADO = 8000
MAX_PROPIO = 4_500_000          # píxeles que se leen aquí (2048×2048 caben)
CABECERA = b"\x89PNG\r\n\x1a\n"

# En Windows, sin más programas: System.Drawing. Las rutas van por variables de
# entorno, nunca dentro del código.
POWERSHELL = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$i = [System.Drawing.Image]::FromFile($env:TS_ENTRADA)
if ($i.PropertyIdList -contains 274) {
  $g = @{3 = 'Rotate180FlipNone'; 6 = 'Rotate90FlipNone'; 8 = 'Rotate270FlipNone'}
  $o = [int]$i.GetPropertyItem(274).Value[0]
  if ($g.ContainsKey($o)) { $i.RotateFlip($g[$o]) }
}
$k = [Math]::Min(1.0, 1600.0 / [Math]::Max($i.Width, $i.Height))
$b = New-Object System.Drawing.Bitmap ([int][Math]::Max(1, $i.Width * $k)), ([int][Math]::Max(1, $i.Height * $k))
$d = [System.Drawing.Graphics]::FromImage($b)
$d.DrawImage($i, 0, 0, $b.Width, $b.Height)
$b.Save($env:TS_SALIDA, [System.Drawing.Imaging.ImageFormat]::Png)
$d.Dispose(); $b.Dispose(); $i.Dispose()
"""


class NoPropio(Exception):
    """Un PNG que aquí no se lee (entrelazado, de 1 a 4 bits o muy grande)."""


def medida_jpeg(datos: bytes) -> tuple[int, int]:
    pos = 2
    while pos + 9 < len(datos) and datos[pos] == 0xFF:
        marca = datos[pos + 1]
        if marca == 0xFF:                                 # relleno
            pos += 1
        elif marca == 0x01 or 0xD0 <= marca <= 0xD8:      # sin longitud
            pos += 2
        elif marca in (0xC0, 0xC1, 0xC2, 0xC3):
            alto, ancho = struct.unpack(">HH", datos[pos + 5:pos + 9])
            return ancho, alto
        else:
            pos += 2 + struct.unpack(">H", datos[pos + 2:pos + 4])[0]
    raise ValueError("no encuentro su tamaño")


# ── PNG, fila a fila ────────────────────────────────────────────────────

def quitar_filtro(filtro: int, crudo: bytes, arriba: bytes) -> bytes:
    """Una fila de un solo canal (cada canal de un PNG se filtra por su cuenta)."""
    if filtro == 0:
        return crudo
    if filtro == 1:
        return bytes([v & 255 for v in accumulate(crudo)])
    if filtro == 2:
        return bytes([(x + b) & 255 for x, b in zip(crudo, arriba)])
    res = bytearray()
    poner, a, c = res.append, 0, 0
    if filtro == 3:
        for x, b in zip(crudo, arriba):
            a = (x + ((a + b) >> 1)) & 255
            poner(a)
    elif filtro == 4:
        for x, b in zip(crudo, arriba):
            if b == c:
                a = (x + a) & 255
            elif a == c:
                a = (x + b) & 255
            else:
                pa, pb = b - c, a - c
                pc = pa + pb
                if pa < 0:
                    pa = -pa
                if pb < 0:
                    pb = -pb
                if pc < 0:
                    pc = -pc
                a = (x + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            poner(a)
            c = b
    else:
        raise ValueError("filtro desconocido")
    return bytes(res)


def leer_png(datos: bytes):
    """(ancho, alto, filas): cada fila es [R, G, B] o [R, G, B, A]."""
    pos, idat, plte, trns, cabecera = 8, [], b"", b"", None
    while pos + 8 <= len(datos):
        n, tipo = struct.unpack(">I4s", datos[pos:pos + 8])
        cuerpo = datos[pos + 8:pos + 8 + n]
        if tipo == b"IHDR" and cabecera is None:
            cabecera = struct.unpack(">IIBBBBB", cuerpo)
        elif tipo == b"PLTE":
            plte = cuerpo
        elif tipo == b"tRNS":
            trns = cuerpo
        elif tipo == b"IDAT":
            idat.append(cuerpo)
        pos += 12 + n
    if cabecera is None or not idat:
        raise ValueError("PNG incompleto")
    ancho, alto, bits, clase, _, _, entrelazado = cabecera
    if not (ancho and alto):
        raise ValueError("PNG sin tamaño")
    if (bits not in (8, 16) or entrelazado or clase not in (0, 2, 3, 4, 6)
            or ancho * alto > MAX_PROPIO):
        raise NoPropio
    canales = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[clase]
    muestra = bits // 8
    bpp = canales * muestra
    paso = ancho * bpp + 1
    tablas = None
    if clase == 3:
        colores = plte.ljust(768, b"\0")
        tablas = [colores[k::3][:256] for k in range(3)]
        if trns:
            tablas.append(trns.ljust(256, b"\xff")[:256])

    def lineas():
        d, resto = zlib.decompressobj(), bytearray()
        for trozo in idat:
            while trozo:
                resto += d.decompress(trozo, 1 << 18)
                trozo = d.unconsumed_tail
                inicio = 0
                while len(resto) - inicio >= paso:
                    yield bytes(resto[inicio:inicio + paso])
                    inicio += paso
                del resto[:inicio]

    def filas():
        arriba = [bytes(ancho)] * canales
        hechas = 0
        for linea in lineas():
            # De 16 bits basta el byte alto.
            arriba = [quitar_filtro(linea[0], linea[1 + i * muestra::bpp], arriba[i])
                      for i in range(canales)]
            if clase == 3:
                yield [arriba[0].translate(t) for t in tablas]
            elif clase in (0, 4):
                yield [arriba[0]] * 3 + arriba[1:]
            else:
                yield arriba
            hechas += 1
            if hechas == alto:
                return
        raise ValueError("imagen incompleta")

    return ancho, alto, filas()


def reducir(ancho: int, alto: int, filas) -> list[list[bytearray]]:
    """El centro en 16:9, a ANCHO×ALTO: tres canales de filas."""
    if ancho * 9 > alto * 16:
        cw, ch = max(1, alto * 16 // 9), alto
    else:
        cw, ch = ancho, max(1, ancho * 9 // 16)
    izq, sup = (ancho - cw) // 2, (alto - ch) // 2
    tramos = [(i * cw // ANCHO, max(i * cw // ANCHO + 1, (i + 1) * cw // ANCHO)) for i in range(ANCHO)]
    res = [[], [], []]
    leida, fila = -1, None

    def ancha(canal: bytes) -> int:
        a = bytearray(2 * cw)
        a[0::2] = canal[izq:izq + cw]
        return int.from_bytes(a, "little")

    for j in range(ALTO):
        y0 = sup + j * ch // ALTO
        y1 = max(y0 + 1, sup + (j + 1) * ch // ALTO)
        sumas = None
        for y in range(y0, y1):
            while leida < y:
                fila = next(filas)
                leida += 1
            # Suma de filas de golpe: cada píxel en 16 bits de un entero grande.
            anchas = [ancha(c) for c in fila]
            sumas = anchas if sumas is None else [a + b for a, b in zip(sumas, anchas)]
        planos = []
        for s in sumas:
            crudo = s.to_bytes(2 * cw, "little")
            valores = [lo | hi << 8 for lo, hi in zip(crudo[0::2], crudo[1::2])]
            p = list(accumulate(valores, initial=0))
            planos.append([(p[b] - p[a]) // ((b - a) * (y1 - y0)) for a, b in tramos])
        if len(planos) == 4:          # transparencia: sobre un gris medio
            alfa = planos.pop()
            planos = [[128 + (v - 128) * t // 255 for v, t in zip(c, alfa)] for c in planos]
        for k in range(3):
            res[k].append(bytearray(planos[k]))
    return res


def suavizar(plano: list[bytearray]) -> list[bytearray]:
    horizontal = [bytearray([(a + 2 * b + c) >> 2 for a, b, c in
                             zip(f[:1] + f[:-1], f, f[1:] + f[-1:])]) for f in plano]
    return [bytearray([(a + 2 * b + c) >> 2 for a, b, c in
                       zip(horizontal[max(0, y - 1)], f, horizontal[min(len(plano) - 1, y + 1)])])
            for y, f in enumerate(horizontal)]


# ── Importar ────────────────────────────────────────────────────────────

def conversores(entrada: Path, salida: Path, formato: str) -> list[tuple[list, dict]]:
    res = []
    if os.name == "nt":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        if ps:
            res.append(([ps, "-NoProfile", "-NonInteractive", "-Command", POWERSHELL],
                        {"TS_ENTRADA": str(entrada), "TS_SALIDA": str(salida)}))
    if p := shutil.which("gdk-pixbuf-thumbnailer"):
        res.append(([p, "-s", "1600", str(entrada), str(salida)], {}))
    for nombre in ("magick",) if os.name == "nt" else ("magick", "convert"):
        if p := shutil.which(nombre):
            res.append(([p, f"{formato}:{entrada}", "-auto-orient", "-resize", "1600x1600>",
                         "-depth", "8", "-strip", f"PNG24:{salida}"], {}))
    if p := shutil.which("ffmpeg"):
        res.append(([p, "-nostdin", "-y", "-loglevel", "error", "-i", str(entrada), "-frames:v", "1",
                     "-vf", "scale=1600:1600:force_original_aspect_ratio=decrease", str(salida)], {}))
    return res


def convertir(datos: bytes, formato: str) -> bytes:
    """La imagen en PNG, con un programa del equipo (sobre una copia, sin shell)."""
    with tempfile.TemporaryDirectory(prefix="ts-foto-") as tmp:
        entrada, salida = Path(tmp) / f"entrada.{formato}", Path(tmp) / "salida.png"
        entrada.write_bytes(datos)
        ordenes = conversores(entrada, salida, formato)
        for orden, entorno in ordenes:
            try:
                r = subprocess.run(orden, env={**os.environ, **entorno}, capture_output=True,
                                   timeout=40, check=False)
            except (OSError, subprocess.SubprocessError):
                continue
            if r.returncode == 0 and salida.is_file() and salida.stat().st_size:
                return salida.read_bytes()
            salida.unlink(missing_ok=True)
    if ordenes:
        raise F.ErrorFondo("no he podido abrir esa imagen: ábrela y guárdala como PNG, "
                           "de 2048×2048 como mucho")
    raise F.ErrorFondo("aquí no puedo abrir esa imagen: ábrela y guárdala como PNG, "
                       "de 2048×2048 como mucho")


def importar(ruta: Path) -> bytes:
    """Lo que se guarda de la imagen (para pintar_foto); ErrorFondo si no sirve."""
    try:
        if not ruta.is_file():
            raise F.ErrorFondo(f"no encuentro la imagen «{ruta.name}»")
        if ruta.stat().st_size > MAX_IMAGEN:
            raise F.ErrorFondo("esa imagen pesa demasiado (más de 15 MB): usa una más pequeña")
        datos = ruta.read_bytes()
        if datos.startswith(CABECERA):
            formato, (ancho, alto) = "png", struct.unpack(">II", datos[16:24])
        elif datos.startswith(b"\xff\xd8\xff"):
            formato, (ancho, alto) = "jpg", medida_jpeg(datos)
        else:
            raise F.ErrorFondo("solo valen imágenes PNG o JPEG")
        if not (0 < ancho <= MAX_LADO and 0 < alto <= MAX_LADO):
            raise F.ErrorFondo(f"esa imagen es enorme ({ancho}×{alto}): usa una más pequeña")
        leida = None
        if formato == "png":
            try:
                leida = leer_png(datos)
            except NoPropio:
                pass
        if leida is None:
            leida = leer_png(convertir(datos, formato))
        planos = reducir(*leida)
        # Con mucho detalle distrae detrás del texto: se suaviza más.
        detalle = sum(abs(a - b) for f in planos[1] for a, b in zip(f, f[1:])) / (ANCHO * ALTO)
        for _ in range(3 if detalle > 6 else 1):
            planos = [suavizar(p) for p in planos]
    except NoPropio:
        raise F.ErrorFondo("esa imagen es demasiado grande: guárdala de 2048×2048 como mucho") from None
    except (OSError, ValueError, IndexError, StopIteration, struct.error, zlib.error) as e:
        raise F.ErrorFondo(f"no puedo leer esa imagen ({e})") from e
    return zlib.compress(b"".join(bytes(f) for p in planos for f in p), 6)


# ── Pintar ──────────────────────────────────────────────────────────────

def doble(plano: list) -> list:
    """Al doble de ancho y alto, mezclando los vecinos."""
    anchas = []
    for f in plano:
        g = bytearray(2 * len(f))
        g[0::2] = f
        g[1::2] = bytes([(a + b) >> 1 for a, b in zip(f, f[1:] + f[-1:])])
        anchas.append(g)
    res = []
    for y, f in enumerate(anchas):
        res += [f, bytearray([(a + b) >> 1 for a, b in zip(f, anchas[min(y + 1, len(anchas) - 1)])])]
    return res


def pintar_foto(guardada: bytes, paleta: dict) -> bytes:
    """El PNG del fondo con esa imagen y esa paleta. En un tema oscuro queda
    oscura y en uno claro, clara, con sus tonos."""
    n = ANCHO * ALTO
    try:
        d = zlib.decompressobj()
        crudo = d.decompress(guardada, 3 * n + 1)
    except zlib.error as e:
        raise F.ErrorFondo(f"la imagen guardada está dañada ({e})") from e
    if len(crudo) != 3 * n:
        raise F.ErrorFondo("la imagen guardada está dañada")
    r, g, b = [doble([bytearray(crudo[k * n + y * ANCHO:k * n + (y + 1) * ANCHO])
                      for y in range(ALTO)]) for k in range(3)]

    fondo = F.rgb(paleta["fondo"])
    lf = F.luminancia(fondo)
    minima, maxima = F.limites(paleta, F.estricto)
    if lf > 0.4:
        bajo, alto_ = max(minima, (lf + 0.05) / 1.45 - 0.05), maxima
    else:
        alto_ = min(maxima, (lf + 0.05) * 1.6 - 0.05)
        bajo = max(minima, alto_ * 0.1)

    # Niveles: se aprovecha todo el margen, sea la imagen clara u oscura.
    luces = sorted((54 * x + 183 * y + 19 * z) >> 8
                   for fr, fg, fb in zip(r[::8], g[::8], b[::8])
                   for x, y, z in zip(fr[::8], fg[::8], fb[::8]))
    p2, p98 = luces[len(luces) // 50], luces[-1 - len(luces) // 50]
    if p98 - p2 < 40:
        p2, p98 = 0, 255

    viveza = 0.12 if lf > 0.4 else 0.16
    hechos: dict = {}

    def color(clave: int) -> bytes:
        c = ((clave >> 12) * 4 + 2, (clave >> 6 & 63) * 4 + 2, (clave & 63) * 4 + 2)
        t = ((54 * c[0] + 183 * c[1] + 19 * c[2]) / 256 - p2) / (p98 - p2)
        objetivo = bajo + (alto_ - bajo) * min(1.0, max(0.0, t))
        # Sobre el tono del tema, el color de la foto apagado: a plena viveza,
        # con la luz de un fondo claro sale chillón.
        media = (54 * c[0] + 183 * c[1] + 19 * c[2]) / 256
        base = F.corregir(fondo, objetivo, objetivo)
        mezcla = tuple(min(255, max(0, round(f + (v - media) * viveza))) for f, v in zip(base, c))
        res = F.asegurar(F.corregir(mezcla, objetivo, objetivo), minima, maxima, fondo)
        hechos[clave] = res = bytes(res)
        return res

    lineas = []
    for fr, fg, fb in zip(r, g, b):
        lineas.append(b"\0" + b"".join(
            [hechos.get(k) or color(k) for k in
             [(x >> 2) << 12 | (y >> 2) << 6 | z >> 2 for x, y, z in zip(fr, fg, fb)]]))

    def trozo(tipo: bytes, datos: bytes) -> bytes:
        cuerpo = tipo + datos
        return struct.pack(">I", len(datos)) + cuerpo + struct.pack(">I", zlib.crc32(cuerpo))

    return (CABECERA + trozo(b"IHDR", struct.pack(">IIBBBBB", 2 * ANCHO, 2 * ALTO, 8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(b"".join(lineas), 6)) + trozo(b"IEND", b""))
