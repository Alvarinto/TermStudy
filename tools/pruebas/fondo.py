"""Prueba de la imagen de fondo: tools/fondo.py y «ts-tema --fondo».

  python3 tools/perfil.py preparar perfiles/inicial /tmp/esc
  python3 -I tools/pruebas/fondo.py /tmp/esc            (en Windows, con --plataforma windows)

Usa un HOME temporal y programas falsos (pkill, rio, gdbus): no toca nada del
usuario ni recarga ningún terminal.
"""
import json, os, shutil, struct, subprocess, sys, tempfile, time, tomllib, zlib
from pathlib import Path

sys.dont_write_bytecode = True
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "tools"))
import fondo as F  # noqa: E402
import foto  # noqa: E402
import temas as T  # noqa: E402

fallos = 0


def bien(condicion, que, detalle=""):
    global fallos
    if not condicion:
        fallos += 1
    print(("✓ " if condicion else "✗ ") + que + ("" if condicion else f"  {detalle}"))


def plte(png: bytes) -> list:
    i = png.index(b"PLTE")
    n = struct.unpack(">I", png[i - 4:i])[0]
    return [tuple(png[i + 4 + j:i + 7 + j]) for j in range(0, n, 3)]


def hacer_png(ruta: Path, colores: list, ancho=16, alto=16, tam=None, clase=2, bits=8, grano=1,
              paleta=None):
    """PNG de cuadros de `grano` píxeles; cada color trae una muestra por canal."""
    def trozo(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))

    def pixel(x, y):
        c = colores[(x // grano + y // grano) % len(colores)]
        return bytes(c) if bits == 8 else b"".join(struct.pack(">H", v * 257) for v in c)

    crudo = b"".join(b"\0" + b"".join(pixel(x, y) for x in range(ancho)) for y in range(alto))
    cabecera = struct.pack(">IIBBBBB", *(tam or (ancho, alto)), bits, clase, 0, 0, 0)
    plte = trozo(b"PLTE", b"".join(bytes(c) for c in paleta)) if paleta else b""
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera) + plte
                     + trozo(b"IDAT", zlib.compress(crudo)) + trozo(b"IEND", b""))


def colores_de(png: bytes) -> set:
    """Todos los colores distintos que tiene el PNG."""
    _, _, filas = foto.leer_png(png)
    res = set()
    for r, g, b in filas:
        res.update(zip(r, g, b))
    return res


# ── Generador ───────────────────────────────────────────────────────────
temas = T.cargar(RAIZ / "defectos/temas.toml")["tema"]
recetas = sorted((RAIZ / "recetas/fondos").glob("*.toml"))
bien(len(recetas) >= 2, "hay recetas de ejemplo")
peores = []
for ruta in recetas:
    receta = F.cargar(ruta)
    for tema in temas:
        for modo in ("oscuro", "claro"):
            p = tema[modo]
            colores = plte(F.pintar(receta, p, 480, 270))
            for color in [p["texto"], *p["ansi"][1:]]:
                antes = T.contraste(color, p["fondo"])
                if antes < 1.5:
                    continue
                peor = min(T.contraste(color, "#%02x%02x%02x" % c) for c in colores)
                if peor < min(4.5, antes) - 1e-6:
                    peores.append(f"{ruta.stem} {tema['id']} {modo} {color}: {antes:.2f}→{peor:.2f}")
            if len(colores) < 3:
                peores.append(f"{ruta.stem} {tema['id']} {modo}: no dibuja nada")
bien(not peores, f"contraste en {len(recetas)} recetas × {len(temas)} temas × 2 modos", peores[:5])

# ── Imagen propia ───────────────────────────────────────────────────────
tmp = Path(tempfile.mkdtemp())
BLANCO, NEGRO = (255, 255, 255), (0, 0, 0)
VIVOS = [(230, 20, 20), (20, 200, 40), (30, 60, 240), (250, 220, 0), (220, 0, 200), (0, 210, 220)]
fotos = {}
for nombre, colores, grano in (("blanca", [BLANCO], 1), ("negra", [NEGRO], 1),
                               ("tablero", [BLANCO, NEGRO], 16), ("colores", VIVOS, 32)):
    hacer_png(tmp / f"{nombre}.png", colores, 160, 90, grano=grano)
    fotos[nombre] = foto.importar(tmp / f"{nombre}.png")
malos, pintadas = [], 0
inicio = time.monotonic()
for nombre, blob in fotos.items():
    for tema in temas:
        for modo in ("oscuro", "claro"):
            p = tema[modo]
            colores = colores_de(foto.pintar_foto(blob, p))
            pintadas += 1
            hex_ = ["#%02x%02x%02x" % c for c in colores]
            for color in [p["texto"], *p["ansi"][1:]]:
                antes = T.contraste(color, p["fondo"])
                if antes < 1.5:
                    continue
                peor = min(T.contraste(color, c) for c in hex_)
                if peor < min(4.5, antes) - 1e-6:
                    malos.append(f"{nombre} {tema['id']} {modo} {color}: {antes:.2f}→{peor:.2f}")
            if nombre == "colores" and len(colores) < 3:
                malos.append(f"{tema['id']} {modo}: la foto no se nota ({len(colores)} colores)")
bien(not malos, f"contraste en todos los píxeles de {pintadas} fondos con foto, y la de colores se nota",
     f"{len(malos)}: {malos[:5]}")
print(f"  ({time.monotonic() - inicio:.1f} s)")


def vale(que, ruta):
    try:
        blob = foto.importar(ruta)
        colores = colores_de(foto.pintar_foto(blob, temas[0]["oscuro"]))
    except F.ErrorFondo as e:
        bien(False, que, e)
    else:
        bien(len(colores) >= 2, que, colores)


hacer_png(tmp / "rgba.png", [(200, 40, 40, 255), (20, 120, 200, 128)], 64, 36, clase=6, grano=8)
hacer_png(tmp / "gris.png", [(20,), (230,)], 64, 36, clase=0, grano=8)
hacer_png(tmp / "paleta.png", [(0,), (1,)], 64, 36, clase=3, grano=8, paleta=[VIVOS[0], VIVOS[2]])
hacer_png(tmp / "16bits.png", [VIVOS[0], VIVOS[2]], 64, 36, bits=16, grano=8)
for nombre in ("rgba", "gris", "paleta", "16bits"):
    vale(f"PNG {nombre}", tmp / f"{nombre}.png")

jpg = tmp / "de verdad.jpg"
hacer_png(tmp / "origen.png", [VIVOS[0], VIVOS[2]], 64, 36, grano=8)
for programa in ("ffmpeg", "magick", "convert"):
    if not shutil.which(programa) or (programa == "convert" and os.name == "nt"):
        continue
    medio = ["-loglevel", "error", "-i"] if programa == "ffmpeg" else []
    subprocess.run([programa, *medio, str(tmp / "origen.png"), str(jpg)], capture_output=True, timeout=30)
    if jpg.is_file():
        break
hay_jpeg = jpg.is_file()
if hay_jpeg:
    vale("JPEG de verdad", jpg)
else:
    print("– JPEG de verdad: se omite (no hay ffmpeg ni ImageMagick)")
    jpg.write_bytes(b"\xff\xd8\xff\xc0\x00\x11\x08\x00\x10\x00\x10" + bytes(12))


def falla(que, llamada):
    try:
        llamada()
    except F.ErrorFondo:
        bien(True, que)
    else:
        bien(False, que, "no ha fallado")


ruta_programas = os.environ["PATH"]
os.environ["PATH"] = str(tmp / "sin programas")
try:
    foto.importar(jpg)
except F.ErrorFondo as e:
    bien("guárdala como PNG" in str(e), "JPEG sin ningún conversor: mensaje claro", e)
else:
    bien(False, "JPEG sin ningún conversor: mensaje claro", "no ha fallado")
os.environ["PATH"] = ruta_programas

for nombre, texto in {"sintaxis": "[[capa]\n", "forma": '[[capa]]\nforma="x"\ncolor="ansi1"\n',
                      "color fijo": '[[capa]]\nforma="circulo"\ncolor="#ff0000"\n',
                      "clave": '[[capa]]\nforma="circulo"\ncolor="ansi1"\nradoi=1\n',
                      "nan": '[[capa]]\nforma="circulo"\ncolor="ansi1"\nx=nan\n',
                      "desmedida": '[[capa]]\nforma="estrellas"\ncolor="ansi1"\ncantidad=100000\n',
                      "vacía": ""}.items():
    (tmp / "mala.toml").write_text(texto, encoding="utf-8")
    falla(f"receta rota ({nombre})", lambda: F.cargar(tmp / "mala.toml"))
falla("imagen que no existe", lambda: foto.importar(tmp / "no.png"))
hacer_png(tmp / "gigante.png", [NEGRO], tam=(20000, 20000))
falla("imagen de 20000×20000", lambda: foto.importar(tmp / "gigante.png"))
# Dice ser pequeña y, en una segunda cabecera, de 0 de ancho y altísima.
hacer_png(tmp / "falsa.png", [NEGRO], tam=(0, 100_000_000))
hacer_png(tmp / "doble.png", [NEGRO])
doble = (tmp / "doble.png").read_bytes()
(tmp / "doble.png").write_bytes(doble[:33] + (tmp / "falsa.png").read_bytes()[8:33] + doble[33:])
try:
    foto.leer_png((tmp / "falsa.png").read_bytes())
except ValueError:
    bien(foto.leer_png((tmp / "doble.png").read_bytes())[:2] == (16, 16), "PNG manipulado: manda la primera cabecera")
else:
    bien(False, "PNG de 0 de ancho", "no ha fallado")
(tmp / "pesada.png").write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(foto.MAX_IMAGEN))
falla("imagen de más de 15 MB", lambda: foto.importar(tmp / "pesada.png"))
(tmp / "texto.png").write_text("hola")
falla("archivo que no es una imagen", lambda: foto.importar(tmp / "texto.png"))
falla("imagen guardada dañada", lambda: foto.pintar_foto(b"roto", temas[0]["oscuro"]))

# ── ts-tema ─────────────────────────────────────────────────────────────
escenario = Path(sys.argv[1]).resolve()
home = tmp / "home con espacios"
ts = home / ".local/share/termstudy"
shutil.copytree(escenario / "share", ts / "datos")
for d in ("ghostty", "rio"):
    shutil.copytree(escenario / "config" / d, ts / "config" / d)
shutil.copytree(RAIZ / "tools", ts / "base/tools", ignore=shutil.ignore_patterns("__pycache__", "pruebas"))
shutil.copytree(RAIZ / "recetas", ts / "base/recetas")
falsos = tmp / "falsos"
falsos.mkdir()
for nombre, cuerpo in (("pkill", "exit 0"), ("rio", "echo rioterm ${RIO_V:-0.5.32}"),
                       ("gdbus", "echo '(<<uint32 2>>,)'")):
    (falsos / nombre).write_text(f"#!/bin/sh\n{cuerpo}\n")
    (falsos / nombre).chmod(0o755)
entorno = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "PYTHONUTF8": "1",
           "PATH": f"{falsos}{os.pathsep}{os.environ['PATH']}"}
entorno.pop("TS_BASE", None)


def tema(*args, codigo=0, **extra):
    r = subprocess.run([sys.executable, str(escenario / "bin/ts-tema"), *map(str, args)],
                       env=entorno | extra, capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != codigo or "Traceback" in r.stderr:
        bien(False, f"ts-tema {' '.join(map(str, args))}", f"{r.returncode} {r.stdout}{r.stderr}")
    return r.stdout


def enlace(donde: Path, destino: Path) -> bool:
    try:
        donde.symlink_to(destino, target_is_directory=destino.is_dir())
    except OSError:
        return False
    return True


def foto_config():
    """Lo que leen los terminales."""
    return {str(p.relative_to(ts)): p.read_bytes() for p in (ts / "config").rglob("*") if p.is_file()}


def linea_tema():
    return (ts / "config/ghostty/tema").read_text(encoding="utf-8").splitlines()[-1]


def imagenes():
    res = {}
    for m in ("claro", "oscuro"):
        ruta = ts / f"config/ghostty/themes/fondo-{m}"
        texto = ruta.read_text(encoding="utf-8") if ruta.is_file() else ""
        res[m] = dict(l.split(" = ", 1) for l in texto.splitlines() if l.startswith("background-image"))
    return res


def imagen(modo):
    return imagenes()[modo].get("background-image", "")


temas_json = json.loads((ts / "datos/temas.json").read_text(encoding="utf-8"))
primero, otro = temas_json[0]["id"], temas_json[1]["id"]
tema(primero)
apagado = foto_config()
# Lo de antes de que hubiera fondos, al pie de la letra.
t0 = temas_json[0]
temas_ghostty = ts / "config/ghostty/themes"
bien((ts / "config/ghostty/tema").read_text(encoding="utf-8")
     == f"# Tema elegido con 🎨 ({t0['nombre']}). Lo escribe ts-tema.\n"
        f"theme = light:{temas_ghostty / t0['claro']},dark:{temas_ghostty / t0['oscuro']}\n",
     "apagado: el tema se escribe como antes")
bien("liso" in tema("--fondo"), "apagado de serie")
tema("--reaplicar")
bien(foto_config() == apagado and not (ts / "datos/fondo.json").exists(), "apagado: nada nuevo")
tema("--fondo", "si", codigo=1)
tema("--fondo", "no")
bien(foto_config() == apagado, "«--fondo no» sin haber fondo: igual que antes")

tema("--fondo-probar", "colinas")
bien("fondo-claro" in linea_tema() and all(Path(imagen(m)).is_file() for m in ("claro", "oscuro")),
     "probar: imagen clara y oscura", imagenes())
bien(imagen("claro") != imagen("oscuro"), "una por modo")
bien(imagenes()["claro"]["background-image-opacity"] == "1", "opacidad 1: el PNG ya va mezclado")
bien(not (ts / "datos/fondo.json").exists(), "probar no guarda")
tema("--deshacer")
bien(foto_config() == apagado, "deshacer: idéntico a antes")

tema("--fondo-probar", "olas", "claro")
bien(linea_tema().endswith("fondo-claro") and "light:" not in linea_tema(), "probar solo el claro")
tema("--fondo", "si")
bien("light:" in linea_tema() and json.loads((ts / "datos/fondo.json").read_text())["nombre"] == "olas",
     "«--fondo si» guarda el que se probaba, en los dos modos")
antes = imagen("oscuro")
tema(otro)
ahora = imagen("oscuro")
bien(ahora != antes and otro in ahora and Path(ahora).is_file(), "cambiar de tema rehace el dibujo")
shutil.rmtree(ts / "cache")
tema("--reaplicar")
bien(Path(imagen("oscuro")).is_file(), "reaplicar (actualizar) conserva el fondo")
tema("--fondo-probar", "hojas")
tema("--deshacer")
bien("olas" in tema("--fondo"), "deshacer vuelve al guardado")
tema("--fondo", "no")
tema(primero)
bien(foto_config() == apagado, "desactivar: idéntico a antes")
tema("--fondo", "si")
bien(bool(imagen("claro")), "volver a ponerlo")

estudio = home / "Estudio"
estudio.mkdir(parents=True)
(estudio / "mala.toml").write_text("[[capa]\n")
shutil.copy(tmp / "gigante.png", estudio)
tema("--fondo-probar", estudio / "mala.toml", codigo=1)
tema("--fondo-probar", estudio / "no.png", codigo=1)
tema("--fondo-probar", estudio / "gigante.png", codigo=1)
tema("--fondo-probar", "colinas", "verde", codigo=2)
bien("puesto" in tema("--fondo") and "olas" in tema("--fondo") and not (ts / "cache/fondo-prueba").exists(),
     "un fondo que no vale no cambia nada")
(ts / "cache/fondo").rename(ts / "cache/fondo.antes")
(ts / "cache/fondo").write_text("")
antes = foto_config()
tema("--fondo-probar", "colinas", codigo=1)
bien(foto_config() == antes and not (ts / "cache/fondo-prueba").exists(),
     "si no se puede dibujar, no se toca nada")
(ts / "cache/fondo").unlink()
(ts / "cache/fondo.antes").rename(ts / "cache/fondo")

tema("--fondo-probar", "colinas")
tema(otro)
bien("probando" not in tema("--fondo") and "olas" in tema("--fondo"), "elegir un tema descarta la prueba")
tema(primero)

guardados = ts / "datos/fondo"
bien(len(list(guardados.iterdir())) == 1, "solo se guarda el último", list(guardados.iterdir()))
next(guardados.iterdir()).write_text("[[capa]\n")
tema("--reaplicar")
bien(imagenes() == {"claro": {}, "oscuro": {}} and "fondo-" not in linea_tema(),
     "receta guardada rota: se queda sin imagen, no sin tema")
next(guardados.iterdir()).unlink()
dicho = tema("--fondo", "si", codigo=1)
bien("Fondo puesto" not in dicho and "falta" in dicho, "«--fondo si» sin su archivo: lo dice", dicho)

# Datos dañados: como si no hubiera fondo.
bueno = {"tipo": "receta", "nombre": "olas", "archivo": "receta-0123456789.toml", "activo": True}
danados = [b"{", b"[]", b"\xff\xfe", b"[" * 100000, b'{"activo": true}']
danados += [json.dumps(bueno | cambio).encode() for cambio in (
    {"tipo": "otro"}, {"tipo": []}, {"nombre": 1}, {"archivo": "../../tema"}, {"archivo": None},
    {"tipo": "imagen"}, {"modo": "verde"}, {"modo": {}})]
malos = fallos
prueba = ts / "cache/fondo-prueba"
for dano in danados:
    for orden in (["--deshacer"], ["--reaplicar"], ["--modo"], ["--fondo"], [primero]):
        (ts / "datos/fondo.json").write_bytes(dano)
        prueba.mkdir(parents=True, exist_ok=True)
        (prueba / "estado.json").write_bytes(dano)
        tema(*orden)
    (ts / "datos/fondo.json").write_bytes(dano)
    tema("--fondo", "si", codigo=1)
    tema("--fondo", "no")
bien(fallos == malos and foto_config() == apagado, "fondo.json y estado.json dañados: nada se rompe")

mia = estudio / "mi foto.png"
hacer_png(mia, [(200, 40, 40), (20, 120, 200)], 64, 36, grano=8)
contenido = mia.read_bytes()
tema("--fondo-probar", mia)
primera = imagen("claro")
bien(Path(primera).is_file() and primera.endswith(".png"), "imagen propia: se pinta", imagenes())
tema("--fondo", "si")
bien(imagen("claro") == primera, "imagen propia: confirmada, la misma")
copias = [p for p in ts.rglob("*") if p.is_file() and p.read_bytes() == contenido]
bien(mia.read_bytes() == contenido and not copias, "el original no se toca ni se copia", copias)
hacer_png(estudio / "otra.png", VIVOS, 64, 36, grano=8)
tema("--fondo-probar", estudio / "otra.png")
tema("--fondo", "si")
bien(imagen("claro") != primera and Path(imagen("claro")).is_file(), "otra imagen: otra ruta")
bien([p.name[:7] for p in guardados.iterdir()] == ["imagen-"], "se quita la anterior", list(guardados.iterdir()))
shutil.copy(jpg, estudio / "mi foto.jpg")
if hay_jpeg:
    tema("--fondo-probar", estudio / "mi foto.jpg")
    bien("probando tu imagen" in tema("--fondo"), "imagen JPEG")
else:
    antes = foto_config()
    bien("guárdala como PNG" in tema("--fondo-probar", estudio / "mi foto.jpg", codigo=1)
         and foto_config() == antes, "imagen JPEG sin conversor: lo dice y no cambia nada")
tema("--deshacer")

# Solo de sus carpetas.
antes = foto_config()
dicho = tema("--fondo-probar", tmp / "colores.png", codigo=1)
bien("carpeta Estudio" in dicho and foto_config() == antes, "fuera de sus carpetas: no se coge", dicho)
if enlace(estudio / "enlace.png", tmp / "colores.png"):
    bien("carpeta Estudio" in tema("--fondo-probar", estudio / "enlace.png", codigo=1),
         "un enlace que sale de ellas, tampoco")
else:
    print("– enlaces simbólicos: se omite (no se pueden crear)")
for carpeta in ("Descargas", "Downloads", "Imágenes", "Pictures"):
    (home / carpeta).mkdir()
    shutil.copy(mia, home / carpeta / "f.png")
    tema("--fondo-probar", home / carpeta / "f.png")
(home / ".config").mkdir(exist_ok=True)
for carpeta in ("Bajadas", "Sueltas"):
    (home / carpeta).mkdir()
    shutil.copy(mia, home / carpeta / "f.png")
(home / ".config/user-dirs.dirs").write_text(
    'XDG_DOWNLOAD_DIR="$HOME/Bajadas"\nXDG_PICTURES_DIR="$HOME/"\n', encoding="utf-8")
tema("--fondo-probar", home / "Bajadas/f.png")
tema("--fondo-probar", home / "Sueltas/f.png", codigo=1)
tema("--deshacer")
(home / "en otro sitio").mkdir()
estudio.rename(home / "en otro sitio/Estudio")
if enlace(estudio, home / "en otro sitio/Estudio"):
    tema("--fondo-probar", estudio / "otra.png")
    tema("--deshacer")
else:
    (home / "en otro sitio/Estudio").rename(estudio)

# ── Rio ─────────────────────────────────────────────────────────────────
rio = ts / "config/rio/config.toml"
(ts / "datos/terminal").write_text("rio\n")
tema("--fondo", "no")
liso = rio.read_bytes()
tema("--fondo-probar", "colinas")
tema("--fondo", "si")
ventana = tomllib.loads(rio.read_text(encoding="utf-8"))["window"]
bien(Path(ventana.get("background-image", {}).get("path", "no")).is_file(), "Rio: imagen en [window]", ventana)
activos = ts / "config/rio/themes"


def mismos_colores():
    return (activos / "estudio-claro.toml").read_bytes() == (activos / "estudio-oscuro.toml").read_bytes()


bien(mismos_colores(), "Rio con fondo: los colores no cambian solos a otro modo")
tema("--modo")
bien(rio.read_bytes().count(b"background-image") == 1, "Rio: una sola línea al repetir")
tema("--fondo", "no")
bien(rio.read_bytes() == liso, "Rio: quitarlo deja la config como estaba")
bien(not mismos_colores(), "Rio sin fondo: claro y oscuro de nuevo")
if os.name != "nt":
    bien("no admite" in tema("--fondo", "si", RIO_V="0.4.0") and rio.read_bytes() == liso,
         "Rio antiguo: aviso y liso")
if os.name != "nt":
    antes = foto_config()
    bien("no admite" in tema("--fondo-probar", "colinas", codigo=1, RIO_V="0.4.0") and foto_config() == antes,
         "Rio antiguo: no prueba nada y lo dice")
tema("--fondo", "no")
tema("--fondo-probar", mia)
ruta = tomllib.loads(rio.read_text(encoding="utf-8"))["window"].get("background-image", {}).get("path", "no")
bien(Path(ruta).is_file() and mismos_colores(), "Rio: también imágenes propias", ruta)
tema("--deshacer")
bien(rio.read_bytes() == liso, "Rio: deshacer deja la config como estaba")

for nombre, config in {"comentario detrás": "a = 1\n[window] # la ventana\nopacity = 1.0\n",
                       "al final, sin salto": "a = 1\n\n[window]",
                       "con Windows": "a = 1\r\n  [window]  \r\nopacity = 1.0\r\n",
                       "sin [window]": "a = 1\n[fonts]\nsize = 3\n",
                       "sin [window] ni salto": "a = 1"}.items():
    rio.write_bytes(config.encode())
    tema("--fondo-probar", "colinas")
    tema("--fondo", "si")
    tema("--modo")
    leido = tomllib.loads(rio.read_text(encoding="utf-8"))
    puesta = Path(leido.get("window", {}).get("background-image", {}).get("path", "no")).is_file()
    una = rio.read_bytes().count(b"background-image") == 1
    tema("--fondo", "no")
    bien(puesta and una and rio.read_bytes() == config.encode(), f"Rio, [window] {nombre}", rio.read_bytes())
rio.write_bytes(b"window = 3\n")
tema("--fondo-probar", "colinas", codigo=1)
bien(rio.read_bytes() == b"window = 3\n" and not mismos_colores(), "Rio: si no cabe, no toca la config")
rio.write_bytes(liso)

# El instalador usa los módulos del repo: sin dejar nada en él.
def compilados(donde):
    return set(donde.rglob("*.pyc"))


antes = compilados(RAIZ)
tema("--fondo-probar", mia, TS_BASE=str(RAIZ))
tema("--deshacer", TS_BASE=str(RAIZ))
bien(compilados(RAIZ) == antes and not list((ts / "base").rglob("__pycache__")), "sin __pycache__ en la base")

(ts / "datos/superficie").write_text("app\n")
tema("--fondo-probar", "colinas", codigo=1)

# El perfil puede traer uno de partida; lo que elija la persona manda.
perfil = tmp / "perfil"
shutil.copytree(RAIZ / "perfiles/inicial", perfil)
with (perfil / "perfil.toml").open("a", encoding="utf-8") as f:
    f.write('\n[fondo]\nreceta = "hojas"\n')
esc2 = tmp / "esc2"
subprocess.run([sys.executable, str(RAIZ / "tools/perfil.py"), "preparar", str(perfil), str(esc2)],
               check=True, capture_output=True, timeout=60)
(ts / "datos/superficie").unlink()
(ts / "datos/terminal").unlink()
(ts / "datos/fondo.json").unlink()
escenario = esc2
tema("--reaplicar")
bien("hojas" in tema("--fondo"), "[fondo] receta del perfil, la primera vez")
tema("--fondo", "no")
tema("--reaplicar")
bien("liso" in tema("--fondo"), "quitado por la persona, se respeta")

(ts / "datos/fondo.json").write_text("{")
tema("--reaplicar")
bien("hojas" in tema("--fondo"), "fondo.json dañado: vale el del perfil")

shutil.rmtree(tmp, ignore_errors=True)
print("\nTodo bien" if not fallos else f"\n{fallos} fallos")
sys.exit(1 if fallos else 0)
