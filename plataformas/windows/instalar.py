"""TermStudy · instalador para Windows (lo lanza instalar.ps1 con el Python propio).

  python instalar.py [--perfil CARPETA] [--estrenar] [--prueba]

Todo por usuario, sin administrador ni reinicios, en ~/.local/share/termstudy
(la misma estructura que en Linux). Fuera de esa carpeta solo pone, y lo apunta
en el manifiesto: ~/Estudio (con la guía), las fuentes en la carpeta de fuentes
del usuario, el acceso directo del menú Inicio, «Preguntar a Claude» en el menú
contextual del Explorador, la entrada para desinstalar en Configuración →
Aplicaciones y, si no estaba, Claude Code (su instalador oficial).

--prueba: no toca el registro ni el menú Inicio (para probar en una carpeta de
usuario de pruebas: USERPROFILE=<carpeta>).

Versiones fijadas con su sha256 (principio 4). TS_DESCARGAS=<carpeta> reutiliza
lo ya descargado. Idempotente: se puede ejecutar para actualizar; lo que cambia
se guarda antes en copias/<fecha>/.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

DIR = Path(__file__).resolve().parents[2]          # la carpeta de TermStudy
HOME = Path.home()
TS = HOME / ".local/share/termstudy"
BIN, OPT, CONFIG, DATOS, CACHE = TS / "bin", TS / "opt", TS / "config", TS / "datos", TS / "cache"
CLAUDE_DIR = TS / "claude"
PYTHON = OPT / "python" / "python.exe"
PYTHONW = OPT / "python" / "pythonw.exe"
FECHA = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
BACKUP = TS / "copias" / FECHA
MANIFIESTO = DATOS / "manifiesto.txt"

GH = "https://github.com"
DESCARGAS = {  # nombre: (url, sha256)
    "rio": (f"{GH}/raphamorim/rio/releases/download/v0.5.2/Rio-portable-x86_64.exe",
            "1e0beeba48cc089da28a660afda6c9971df0dc0a30c0203a5a50061e632f9be7"),
    "zellij": (f"{GH}/zellij-org/zellij/releases/download/v0.45.1/zellij-x86_64-pc-windows-msvc.zip",
               "b854e7b223e67d0705c5f685ef50541c38a57981b13624d09c92bed419b6f80d"),
    "yazi": (f"{GH}/sxyazi/yazi/releases/download/v26.9.1/yazi-x86_64-pc-windows-msvc.zip",
             "7c033e5f2de6355fd03d865319053fc97db780275974ed17653c057f5d0f8d21"),
    "mado": (f"{GH}/hidekingerz/mado/releases/download/v1.8.1/mado_1.8.1_windows_amd64.zip",
             "03558b13f3be9c341b9112a256f472f6de5b54700b018e4b892dc6f01b497a86"),
    # Los botones 🔎 Buscar y 🔍 En apuntes de yazi (en Linux, paquetes del sistema).
    "fd": (f"{GH}/sharkdp/fd/releases/download/v10.5.0/fd-v10.5.0-x86_64-pc-windows-msvc.zip",
           "a227701b8551c35a9931d9f6da75503cf86d88e182d71fb849a70864c5d57cd7"),
    "ripgrep": (f"{GH}/BurntSushi/ripgrep/releases/download/15.2.0/ripgrep-15.2.0-x86_64-pc-windows-msvc.zip",
                "71b2fef860abe467217a538ff31de02f5258807c0129f771846f87bd029aafc5"),
    "starship": (f"{GH}/starship/starship/releases/download/v1.27.0/starship-x86_64-pc-windows-msvc.zip",
                 "7764f861805376af2812dd78c84fadc16b714cf3f346baed9b597bfda8484403"),
    "zjstatus": (f"{GH}/dj95/zjstatus/releases/download/v0.25.0/zjstatus.wasm",
                 "282ceab219e56e1908c9fac33907241fe6c3e1ef7d85faab3e5f438cef87b8fe"),
    "blex": (f"{GH}/ryanoasis/nerd-fonts/releases/download/v3.5.1/IBMPlexMono.zip",
             "0d79b601877b33804cb633f466dea9527b5cd1df812f74d95e2d7417a0b1adf4"),
    "simbolos": (f"{GH}/ryanoasis/nerd-fonts/releases/download/v3.5.1/NerdFontsSymbolsOnly.zip",
                 "fdca3682534f6f65e1ccb2345b0362ccf67d9b8eca7c8025330946e93e2473bc"),
    # Emojis sin color, mientras Rio pinte mal los de color en Windows (issue #1):
    # la config de Rio de Windows se los manda a esta fuente con symbol-map.
    "notoemoji": ("https://raw.githubusercontent.com/google/fonts/"
                  "e7db6ca603fd4862010383ff17ffd6cc4ffac1c0/ofl/notoemoji/NotoEmoji%5Bwght%5D.ttf",
                  "de6c18832938afc99caf132b39d6a30a19bac7f2e812e28db2535b4608d27551"),
    # pdftoppm y pdfinfo: Claude Code los usa para leer solo unas páginas de un
    # PDF. Al cambiar de versión, revisar POPPLER_BIN y TERCEROS.md.
    "poppler": (f"{GH}/oschwartz10612/poppler-windows/releases/download/v26.09.0-0/Release-26.09.0-0.zip",
                "7a6f256a0ddf7536182246a5733331bf4677cbcc34f4663774947ad34556c8d0"),
}
# Lo que importan pdftoppm.exe y pdfinfo.exe (y sus DLL), incluido el runtime de
# Visual C++; las api-ms-win-* ya son parte de Windows 10.
POPPLER_BIN = ["pdftoppm.exe", "pdfinfo.exe", "poppler.dll", "deflate.dll", "freetype.dll",
               "icudt78.dll", "icuuc78.dll", "jpeg8.dll", "lcms2.dll", "Lerc.dll",
               "libcrypto-3-x64.dll", "libcurl.dll", "liblzma.dll", "libpng16.dll", "libssh2.dll",
               "openjp2.dll", "psl-5.dll", "tiff.dll", "zlib.dll", "zstd.dll",
               "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"]
# poppler-data (letras de PDF en otros alfabetos) y sus licencias.
POPPLER_DATOS = ("cidToUnicode", "cMap", "nameToUnicode", "unicodeMap",
                 "COPYING", "COPYING.adobe", "COPYING.gpl2")
FUENTES = [f"BlexMonoNerdFont-{v}.ttf" for v in (
    "Regular", "Bold", "Italic", "BoldItalic", "Medium", "MediumItalic",
    "SemiBold", "SemiBoldItalic", "Light", "LightItalic")] + ["SymbolsNerdFontMono-Regular.ttf"]
NOTO_EMOJI = "NotoEmoji.ttf"

ARGS: argparse.Namespace
P: dict[str, str] = {}             # valores del perfil (perfil.env)
SRC: Path                          # el escenario
TOCADOS: list[str] = []


# ── Mensajes ────────────────────────────────────────────────────────────

def paso(texto: str) -> None:
    print(f"\n\x1b[1;33m🌱 {texto}\x1b[0m", flush=True)


def ok(texto: str) -> None:
    print(f"   \x1b[32m✓\x1b[0m {texto}", flush=True)


def aviso(texto: str) -> None:
    print(f"   \x1b[35m•\x1b[0m {texto}", flush=True)


def fallo(texto: str) -> None:
    print(f"\n\x1b[1;31m✗ {texto}\x1b[0m", file=sys.stderr, flush=True)
    sys.exit(1)


# ── Utilidades ──────────────────────────────────────────────────────────

def barras(ruta: Path | str) -> str:
    return str(ruta).replace("\\", "/")


def apuntar(algo: Path | str) -> None:
    TOCADOS.append(str(algo))


def guardar_copia(destino: Path) -> None:
    if destino.is_file():
        try:
            rel = destino.relative_to(HOME)
        except ValueError:
            rel = Path(destino.name)
        copia = BACKUP / rel
        copia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(destino, copia)


def plantilla(texto: str) -> str:
    """@HOME@, @TS@ y @PY@ con «/» (Windows las acepta y no hay que escaparlas)."""
    return (texto.replace("@HOME@", barras(HOME)).replace("@TS@", barras(TS))
            .replace("@PY@", barras(PYTHON)))


def poner(origen: Path, destino: Path) -> None:
    """Copia (pasada por plantilla si es texto) y la apunta en el manifiesto."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    datos = origen.read_bytes()
    try:
        datos = plantilla(datos.decode("utf-8")).encode("utf-8")
    except UnicodeDecodeError:
        pass
    if destino.is_file() and destino.read_bytes() != datos:
        guardar_copia(destino)
    destino.write_bytes(datos)
    apuntar(destino)


def poner_dir(origen: Path, destino: Path) -> None:
    for f in sorted(origen.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts:
            poner(f, destino / f.relative_to(origen))


def descargar(nombre: str, opcional: bool = False) -> Path:
    """Si es opcional, un fallo es un OSError en vez de parar la instalación."""
    url, sha = DESCARGAS[nombre]
    cache = Path(os.environ.get("TS_DESCARGAS") or (CACHE / "descargas"))
    cache.mkdir(parents=True, exist_ok=True)
    ruta = cache / sha
    if ruta.is_file() and hashlib.sha256(ruta.read_bytes()).hexdigest() == sha:
        return ruta
    tmp = ruta.with_suffix(".tmp")
    try:
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
    except (OSError, http.client.HTTPException) as e:
        error = f"No se pudo descargar {url} ({e}). ¿Hay conexión a internet?"
    else:
        bien = hashlib.sha256(tmp.read_bytes()).hexdigest() == sha
        error = "" if bien else f"El archivo descargado no es el esperado: {url}"
    if error:
        tmp.unlink(missing_ok=True)
        if opcional:
            raise OSError(error)
        fallo(error)
    os.replace(tmp, ruta)
    return ruta


def sacar_de_zip(zip_ruta: Path, nombres: list[str], destino: Path) -> None:
    """Saca esos archivos (estén en la carpeta que estén dentro del zip)."""
    with zipfile.ZipFile(zip_ruta) as z:
        for nombre in nombres:
            miembro = next((m for m in z.namelist() if m.rsplit("/", 1)[-1] == nombre), None)
            if miembro is None:
                fallo(f"{zip_ruta.name} no trae {nombre}")
            final = destino / nombre
            final.parent.mkdir(parents=True, exist_ok=True)
            tmp = final.with_name(final.name + ".nuevo")
            with z.open(miembro) as a, open(tmp, "wb") as b:
                shutil.copyfileobj(a, b)
            reemplazar(tmp, final)


def reemplazar(nuevo: Path, final: Path) -> None:
    """Un ejecutable abierto no se puede pisar en Windows, pero sí renombrar."""
    if final.exists():
        try:
            final.unlink()
        except OSError:
            viejo = final.with_name(f"{final.name}.viejo-{FECHA}")
            final.rename(viejo)
    os.replace(nuevo, final)
    apuntar(final)


def leer_env(ruta: Path) -> dict[str, str]:
    valores = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if "=" in linea:
            k, v = linea.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] == "'":
                v = v[1:-1].replace("'\"'\"'", "'")
            valores[k.strip()] = v
    return valores


def ejecutar(*orden: str | Path, **kw) -> subprocess.CompletedProcess:
    return subprocess.run([str(x) for x in orden], check=False, **kw)


def powershell(guion: str, **env: str) -> int:
    return subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
                           "Bypass", "-Command", guion], env={**os.environ, **env},
                          check=False).returncode


# ── Pasos ───────────────────────────────────────────────────────────────

def paso_comprobar() -> None:
    paso("Comprobando el sistema")
    if os.name != "nt":
        fallo("Este instalador es para Windows (en Linux: bash install.sh).")
    ver = sys.getwindowsversion()
    if (ver.major, ver.build) < (10, 17763):
        fallo("Hace falta Windows 10 (versión 1809 o posterior) o Windows 11.")
    ok(f"Windows {ver.major} (compilación {ver.build})")
    if ARGS.prueba:
        aviso("Modo prueba: ni registro, ni menú Inicio, ni fuentes del sistema")


def elegir_perfil() -> Path:
    """Sin --perfil: qué perfil toca. Si había uno a medida y no queda ni su
    carpeta ni la copia, se para: instalar el neutro sería perderlo."""
    guardado, copia = DATOS / "perfil-origen", DATOS / "perfil-instalado"
    inicial = DIR / "perfiles" / "inicial"
    nueva, vieja = DATOS / ".perfil-instalado.nueva", DATOS / ".perfil-instalado.vieja"
    if vieja.exists() and not copia.exists():
        # Un corte justo al cambiar la copia: si se apartó la vieja, la nueva está entera.
        (nueva if nueva.exists() else vieja).rename(copia)
    origen = guardado.read_text(encoding="utf-8").strip() if guardado.is_file() else ""
    if origen and (Path(origen) / "perfil.toml").is_file():
        perfil = Path(origen)
    elif (DIR / "perfil" / "perfil.toml").is_file():
        perfil = DIR / "perfil"
    elif (copia / "perfil.toml").is_file():
        perfil = copia
    elif origen and Path(origen).parts[-2:] != ("perfiles", "inicial"):
        fallo(f"No encuentro tu perfil: estaba en {origen} y ya no está. No he cambiado nada.\n"
              "   Si lo tienes en otra carpeta, instala con --perfil <carpeta>.\n"
              f"   Para empezar con el neutro: --perfil \"{inicial}\"")
    else:
        perfil = inicial
    # El neutro es de la base: siempre el de esta versión, no el de la anterior.
    if Path(origen).parts[-2:] == ("perfiles", "inicial") and perfil in (Path(origen), copia):
        perfil = inicial
    elif perfil == copia:
        aviso(f"La carpeta de tu perfil ya no está ({origen}): uso la copia que guardé al instalarlo")
    return perfil


def guardar_perfil(perfil: Path) -> None:
    """Solo al acabar bien: apunta de dónde salió el perfil y guarda una copia, por
    si su carpeta desaparece. Si no puede copiarlo, aparta la copia que había: es
    de otro perfil y engañaría."""
    copia = DATOS / "perfil-instalado"
    if perfil == copia.resolve():   # la copia no es el origen
        return
    nueva, vieja = DATOS / ".perfil-instalado.nueva", DATOS / ".perfil-instalado.vieja"
    for resto in (nueva, vieja):
        shutil.rmtree(resto, ignore_errors=True)
    try:
        shutil.copytree(perfil, nueva, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        if copia.exists():
            copia.rename(vieja)
        nueva.rename(copia)
    except (OSError, shutil.Error) as e:
        aviso(f"No he podido guardar una copia de tu perfil ({e}): no borres {perfil}")
        if copia.exists():
            BACKUP.mkdir(parents=True, exist_ok=True)
            copia.rename(BACKUP / "perfil-instalado")
    (DATOS / "perfil-origen").write_text(str(perfil) + "\n", encoding="utf-8")
    shutil.rmtree(vieja, ignore_errors=True)


def preparar_perfil() -> Path:
    global SRC, P
    perfil = Path(ARGS.perfil or elegir_perfil()).resolve()
    if not (perfil / "perfil.toml").is_file():
        fallo(f"No encuentro el perfil: falta {perfil / 'perfil.toml'}")
    paso("Preparando el perfil")
    SRC = Path(tempfile.mkdtemp(prefix="termstudy-")) / "escenario"
    r = ejecutar(sys.executable, DIR / "tools" / "perfil.py", "preparar", perfil, SRC,
                 "--plataforma", "windows")
    if r.returncode != 0:
        fallo("El perfil tiene errores (mira los mensajes de arriba)")
    anterior = leer_env(DATOS / "perfil.env").get("P_PERFIL_NOMBRE", "") \
        if (DATOS / "perfil.env").is_file() else ""
    P = leer_env(SRC / "perfil.env")
    DATOS.mkdir(parents=True, exist_ok=True)
    ok(f"perfil «{P['P_PERFIL_NOMBRE']}» ({perfil})")
    if anterior == "inicial" and P["P_PERFIL_NOMBRE"] != "inicial":
        ARGS.estrenar = True
    if ARGS.estrenar:
        ok("perfil nuevo: tema, fondo, modelo y esfuerzo de partida del perfil")
        for elegido in (DATOS / "tema", DATOS / "fondo.json", *(DATOS / "fondo").glob("*")):
            if elegido.is_file():
                guardar_copia(elegido)
                elegido.unlink()
    return perfil


def paso_programas() -> None:
    paso("Instalando Rio, Zellij, yazi, mado, starship y los buscadores")
    OPT.mkdir(parents=True, exist_ok=True)
    tmp = OPT / "rio.exe.nuevo"
    shutil.copyfile(descargar("rio"), tmp)
    reemplazar(tmp, OPT / "rio.exe")
    ok("Rio (la ventana del Estudio)")
    sacar_de_zip(descargar("zellij"), ["zellij.exe"], OPT)
    sacar_de_zip(descargar("yazi"), ["yazi.exe", "ya.exe"], OPT)
    sacar_de_zip(descargar("mado"), ["mado.exe"], OPT)
    sacar_de_zip(descargar("starship"), ["starship.exe"], OPT)
    sacar_de_zip(descargar("fd"), ["fd.exe"], OPT)
    sacar_de_zip(descargar("ripgrep"), ["rg.exe"], OPT)
    ok("zellij, yazi, mado, starship, fd y ripgrep")
    DATOS.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(descargar("zjstatus"), DATOS / "zjstatus.wasm")
    apuntar(DATOS / "zjstatus.wasm")
    ok("zjstatus (barra en español)")


def paso_poppler() -> None:
    """Opcional: si algo falla se avisa y la instalación sigue. Va entero en
    opt/poppler, con sus DLL, y esa carpeta queda al final del PATH (ts_windows y
    el mod): Claude Code lo lanza sin shell (un .cmd no le vale) y sus DLL no se
    ponen delante de las de nadie. Busca sus datos en ../share/poppler."""
    paso("Instalando Poppler (para los PDF)")
    aviso("Poppler: abre los PDF por páginas, para que Claude lea solo las que hacen falta y gastes menos")
    sitio = OPT / "poppler"
    nuevo = None
    try:
        zip_ruta = descargar("poppler", opcional=True)
        OPT.mkdir(parents=True, exist_ok=True)
        nuevo = Path(tempfile.mkdtemp(prefix=".poppler-", dir=OPT))
        with zipfile.ZipFile(zip_ruta) as z:
            for miembro in z.namelist():
                partes = miembro.split("/")[1:]     # sin la carpeta poppler-<versión>
                if miembro.endswith("/") or ".." in partes or re.search(r"[\\:]", miembro):
                    continue
                if partes[:2] == ["Library", "bin"] and len(partes) == 3 and partes[2] in POPPLER_BIN:
                    final = nuevo / "bin" / partes[2]
                elif partes[:2] == ["share", "poppler"] and len(partes) > 2 and partes[2] in POPPLER_DATOS:
                    final = nuevo.joinpath(*partes)
                else:
                    continue
                final.parent.mkdir(parents=True, exist_ok=True)
                with z.open(miembro) as de, open(final, "wb") as a:
                    shutil.copyfileobj(de, a)
        faltan = [n for n in POPPLER_BIN if not (nuevo / "bin" / n).is_file()]
        faltan += [n for n in POPPLER_DATOS if not (nuevo / "share/poppler" / n).exists()]
        if faltan:
            raise OSError(f"el zip no trae {', '.join(faltan)}")
        # De una pieza: o queda la nueva entera o la que había.
        if sitio.exists():
            viejo = Path(tempfile.mkdtemp(prefix=".poppler-viejo-", dir=OPT)) / "poppler"
            os.replace(sitio, viejo)
            try:
                os.replace(nuevo, sitio)
            except OSError:
                os.replace(viejo, sitio)
                raise
            shutil.rmtree(viejo.parent, ignore_errors=True)
        else:
            os.replace(nuevo, sitio)
        ok("Poppler")
    except Exception as e:  # noqa: BLE001 — opcional: nada de esto corta la instalación
        aviso(f"No he podido instalar Poppler ({e})")
        aviso("No pasa nada: el Estudio funciona igual, solo que con los PDF largos Claude gasta más. "
              "Puedes repetir el instalador más adelante.")
    finally:
        if nuevo:
            shutil.rmtree(nuevo, ignore_errors=True)
    for f in sitio.rglob("*"):      # también lo de antes, si hoy ha fallado
        if f.is_file():
            apuntar(f)


def paso_python() -> None:
    paso("Preparando los módulos de Python del Estudio")
    # Los programas del Estudio empiezan por «#!/usr/bin/env python3»: desde
    # Git Bash (la herramienta Bash de Claude Code en Windows) ese python3 era
    # el atajo de la Tienda de Microsoft. Con este, el del Estudio va primero
    # en el PATH (ts_windows.preparar_entorno).
    python3 = PYTHON.with_name("python3.exe")
    if not python3.is_file() or python3.stat().st_size != PYTHON.stat().st_size:
        shutil.copy2(PYTHON, python3)
    pip = [str(PYTHON), "-m", "pip"]
    if ejecutar(*pip, "--version", capture_output=True).returncode != 0:
        ejecutar(PYTHON, "-m", "ensurepip", "--default-pip", capture_output=True)
    r = ejecutar(*pip, "install", "--quiet", "--disable-pip-version-check", "--no-warn-script-location", "--no-deps",
                 "--require-hashes", "-r", DIR / "plataformas" / "windows" / "requisitos.txt")
    if r.returncode != 0:
        fallo("No se pudieron instalar los módulos de Python (requisitos.txt)")
    ok("Textual, send2trash y windows-curses")
    extra = P.get("P_SISTEMA_PIP", "").split()
    if extra:
        if ejecutar(*pip, "install", "--quiet", "--disable-pip-version-check", "--no-warn-script-location", *extra).returncode:
            fallo(f"No se pudieron instalar los módulos del perfil: {' '.join(extra)}")
        ok(" ".join(extra))


def paso_fuentes() -> None:
    paso("Instalando las fuentes")
    if ARGS.prueba:
        destino = TS / "prueba" / "fuentes"
    else:
        destino = Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Fonts"
    destino.mkdir(parents=True, exist_ok=True)
    sacar_de_zip(descargar("blex"), FUENTES[:-1], destino)
    sacar_de_zip(descargar("simbolos"), FUENTES[-1:], destino)
    tmp = destino / (NOTO_EMOJI + ".nuevo")
    shutil.copyfile(descargar("notoemoji"), tmp)
    reemplazar(tmp, destino / NOTO_EMOJI)
    if not ARGS.prueba:
        import ctypes
        import winreg
        clave = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, clave) as k:
            for nombre in FUENTES + [NOTO_EMOJI]:
                ruta = str(destino / nombre)
                winreg.SetValueEx(k, f"{Path(nombre).stem} (TrueType)", 0, winreg.REG_SZ, ruta)
                ctypes.windll.gdi32.AddFontResourceW(ruta)
                apuntar(f"HKCU\\{clave}\\{Path(nombre).stem} (TrueType)")
        # WM_FONTCHANGE a todas las ventanas (sin esperar a las que no contestan).
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001D, 0, 0, 0x0002, 1000, None)
    ok("BlexMono, Symbols Nerd Font y Noto Emoji (solo para tu usuario)")


def paso_configs() -> None:
    paso(f"Colocando la configuración del Estudio (en {TS})")
    c = SRC / "config"
    for d in ("zellij", "yazi", "mado", "glow", "rio", "powershell"):
        if (c / d).is_dir():
            poner_dir(c / d, CONFIG / d)
    poner(c / "starship.toml", CONFIG / "starship.toml")
    poner_dir(SRC / "share", DATOS)
    poner_dir(SRC / "lib", TS / "lib")
    poner(SRC / "perfil.env", DATOS / "perfil.env")
    ok("zellij, yazi, mado, rio, starship y PowerShell")

    # Programas del Estudio: en Windows, solo los de Python (los de bash tienen
    # su versión en Python en la capa de Windows). Cada uno con su atajo .cmd
    # para poder llamarlo por su nombre (Claude, yazi, la terminal).
    BIN.mkdir(parents=True, exist_ok=True)
    for s in sorted((SRC / "bin").iterdir()):
        if not s.is_file() or "python" not in s.open(encoding="utf-8", errors="replace").readline():
            continue
        poner(s, BIN / s.name)
        atajo = BIN / f"{s.name}.cmd"
        atajo.write_text(f'@"%~dp0..\\opt\\python\\python.exe" -X utf8 "%~dp0{s.name}" %*\r\n', encoding="utf-8")
        apuntar(atajo)
    ok("programas del Estudio (ts-estudio, repasar…)")

    entorno = {**os.environ, "TERMSTUDY": str(TS), "PYTHONUTF8": "1"}
    subprocess.run([str(PYTHON), str(BIN / "ts-botones"), "--crear", P.get("P_PANEL_SKILLS", ""),
                    P.get("P_PANEL_MAS", "")], env=entorno, check=False)
    (DATOS / "terminal").write_text("rio\n", encoding="utf-8")
    if subprocess.run([str(PYTHON), str(BIN / "ts-tema"), "--reaplicar"],
                      env={**entorno, "TS_BASE": str(DIR)},
                      check=False).returncode != 0:
        aviso("No he podido aplicar el tema elegido")
    ok("tema de colores")

    # Permiso de la barra de zjstatus concedido de antemano (si no, Zellij
    # pregunta en inglés en cada pestaña). Zellij lo guarda en su caché.
    wasm = barras(DATOS / "zjstatus.wasm")
    # (En Windows, %LOCALAPPDATA%\Zellij\cache: lo dice «zellij setup --check».)
    permisos = Path(os.environ.get("LOCALAPPDATA", HOME)) / "Zellij" / "cache"
    # La clave es la ruta tal cual sale del layout («file:C:/…» → «C:/…»). Nada
    # de barras invertidas: en KDL son escapes, Zellij no puede leer el archivo
    # y entonces lo descarta entero (y pregunta en cada pestaña). Por eso
    # también se quita lo nuestro que dejaron versiones anteriores.
    entrada = (f'"{wasm}" {{\n    ChangeApplicationState\n    RunCommands\n'
               f'    ReadApplicationState\n}}\n')
    for ruta in (permisos / "permissions.kdl", CACHE / "zellij" / "permissions.kdl"):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        actual = ruta.read_text(encoding="utf-8") if ruta.is_file() else ""
        actual = re.sub(r'(?m)^"[^"\n]*zjstatus\.wasm" \{[^}]*\}\n?', "", actual)
        ruta.write_text(actual + entrada, encoding="utf-8")

    estudio = HOME / "Estudio"
    estudio.mkdir(parents=True, exist_ok=True)
    guia = estudio / P["P_ESTUDIO_GUIA"]
    poner(SRC / "estudio" / "guia.md", guia)
    ok(f"carpeta Estudio con la guía «{guia.stem}»")
    pendiente = DATOS / "perfil-pendiente"
    if P["P_PERFIL_NOMBRE"] == "inicial":
        if not pendiente.exists():
            pendiente.write_text(datetime.date.today().isoformat() + "\n", encoding="utf-8")
    else:
        pendiente.unlink(missing_ok=True)


def paso_base() -> None:
    destino = TS / "base"
    if DIR.resolve() == destino.resolve():
        apuntar(destino)
        return
    paso("Guardando una copia de TermStudy para poder rehacer tu Estudio")
    nueva = TS / ".base.nueva"
    shutil.rmtree(nueva, ignore_errors=True)
    def fuera(carpeta: str, nombres: list[str]) -> set[str]:
        """Sin historial, binarios ni el perfil de un fork (solo en la raíz)."""
        raiz = Path(carpeta).resolve() == DIR.resolve()
        return {n for n in nombres if n == "__pycache__"
                or (raiz and n in {".git", "vendor", "perfil", "node_modules", "dist"})}

    shutil.copytree(DIR, nueva, ignore=fuera)
    if destino.exists():
        shutil.rmtree(destino, ignore_errors=True)
    nueva.rename(destino)
    apuntar(destino)
    ok(f"en {destino}")


def claude_real() -> str | None:
    candidato = HOME / ".local" / "bin" / "claude.exe"
    return str(candidato) if candidato.is_file() else shutil.which("claude")


def paso_claude() -> None:
    paso("Instalando Claude Code")
    real = claude_real()
    if real:
        v = ejecutar(real, "--version", capture_output=True, text=True).stdout.strip()
        ok(f"Claude Code ya estaba instalado ({v}): se usa ese")
        return
    version = re.search(r'^CLAUDE_VERSION="([^"]+)"', (DIR / "install.sh").read_text(encoding="utf-8"),
                        re.M).group(1)
    CLAUDE_DIR.mkdir(parents=True, exist_ok=True)
    r = powershell("& ([scriptblock]::Create((Invoke-RestMethod https://claude.ai/install.ps1))) "
                   + version, CLAUDE_CONFIG_DIR=str(CLAUDE_DIR))
    real = claude_real()
    if r != 0 or not real:
        fallo("No se pudo instalar Claude Code")
    ok(f"Claude Code {version}")


def fusionar_settings(nuestro: Path, destino: Path) -> None:
    """Como en Linux: nuestras claves mandan, las listas se unen sin repetir y,
    salvo al estrenar perfil, se respetan el modelo y el esfuerzo elegidos."""
    nuevo = json.loads(plantilla(nuestro.read_text(encoding="utf-8")))
    try:
        actual = json.loads(destino.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        actual = {}
    guardar_copia(destino)

    def unir(a, b):
        if isinstance(a, dict) and isinstance(b, dict):
            r = dict(a)
            for k, v in b.items():
                r[k] = unir(a[k], v) if k in a else v
            return r
        if isinstance(a, list) and isinstance(b, list):
            return a + [x for x in b if x not in a]
        return b

    if not ARGS.estrenar:
        for k in ("model", "effortLevel"):
            if k in actual:
                nuevo.pop(k, None)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(unir(actual, nuevo), ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
    apuntar(destino)


def paso_claude_config() -> None:
    paso(f"Preparando a Claude como compañero de estudio (en {CLAUDE_DIR})")
    c = SRC / "claude"
    poner(c / "CLAUDE.md", CLAUDE_DIR / "CLAUDE.md")
    for d in ("output-styles", "themes", "skills", "termstudy"):
        poner_dir(c / d, CLAUDE_DIR / d)
    fusionar_settings(c / "settings.json", CLAUDE_DIR / "settings.json")
    ok("modo tutora, skills de estudio, barra de estado y protección de apuntes")


def paso_mod() -> None:
    paso("Instalando el Gestor (mod de Claude Code)")
    claude = claude_real()
    if not claude:
        fallo("Falta Claude Code")
    destino = DATOS / "plugins"
    shutil.rmtree(destino, ignore_errors=True)
    shutil.copytree(SRC / "plugins", destino)
    # Claude no recachea un plugin con la misma versión: la versión lleva el
    # hash del contenido, así que cualquier cambio del mod la cambia.
    h = hashlib.sha256()
    for f in sorted((destino / "termstudy").rglob("*")):
        if f.is_file():
            h.update(f.read_bytes())
    version = re.search(r'^VERSION="([^"]+)"', (DIR / "install.sh").read_text(encoding="utf-8"),
                        re.M).group(1) + "+" + h.hexdigest()[:8]
    manifiesto = destino / "termstudy" / ".claude-plugin" / "plugin.json"
    manifiesto.write_text(re.sub(r'"version":\s*"[^"]*"', f'"version": "{version}"',
                                 manifiesto.read_text(encoding="utf-8")), encoding="utf-8")
    apuntar(destino)
    env = {**os.environ, "CLAUDE_CONFIG_DIR": str(CLAUDE_DIR)}

    def cl(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([claude, *args], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", check=False)

    def dice(r: subprocess.CompletedProcess) -> str:
        return (r.stderr.strip() or r.stdout.strip() or "(nada)")[-600:]

    if "termstudy" not in cl("plugin", "marketplace", "list").stdout:
        r = cl("plugin", "marketplace", "add", str(destino))
        if r.returncode != 0:
            fallo(f"No se pudo añadir el marketplace del Gestor. Claude Code dice: {dice(r)}")
    else:
        cl("plugin", "marketplace", "update", "termstudy")
    if "termstudy" not in cl("plugin", "list").stdout:
        r = cl("plugin", "install", "termstudy@termstudy")
        if r.returncode != 0:
            fallo(f"No se pudo instalar el Gestor. Claude Code dice: {dice(r)}")
    elif cl("plugin", "update", "termstudy@termstudy").returncode != 0:
        aviso("No se ha podido actualizar el Gestor; cierra el Estudio y vuelve a instalar")
    ok("panel con reloj, pomodoro, modelo y esfuerzo + datos curiosos")


def icono_ico(pngs: dict[int, bytes]) -> bytes:
    """Un .ico con PNG dentro (Windows Vista y posteriores lo entienden)."""
    lados = sorted(pngs)
    cabecera = struct.pack("<HHH", 0, 1, len(lados))
    entradas, datos = b"", b""
    desplazamiento = 6 + 16 * len(lados)
    for lado in lados:
        png = pngs[lado]
        entradas += struct.pack("<BBBBHHII", lado % 256, lado % 256, 0, 0, 1, 32, len(png),
                                desplazamiento + len(datos))
        datos += png
    return cabecera + entradas + datos


def paso_lanzador() -> None:
    paso("Creando el acceso del Estudio en el menú Inicio")
    icono = P["P_ESTUDIO_ICONO"]
    pngs = {lado: (SRC / "assets" / "icono" / f"{icono}-{lado}.png").read_bytes()
            for lado in (256, 128, 64, 48, 32)}
    ico = DATOS / f"{icono}.ico"
    ico.write_bytes(icono_ico(pngs))
    apuntar(ico)
    producto = P["P_ESTUDIO_PRODUCTO"]
    if ARGS.prueba:
        aviso("Modo prueba: sin acceso en el menú Inicio, menú contextual ni entrada de desinstalar")
        return
    menu = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    lnk = menu / f"{producto}.lnk"
    r = powershell(
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:TS_LNK);"
        "$s.TargetPath = $env:TS_DESTINO; $s.Arguments = $env:TS_ARGS;"
        "$s.WorkingDirectory = $env:TS_CARPETA; $s.IconLocation = $env:TS_ICO;"
        "$s.Description = $env:TS_DESCRIPCION; $s.Save()",
        TS_LNK=str(lnk), TS_DESTINO=str(PYTHONW), TS_ARGS=f'"{BIN / "ts-ventana"}"',
        TS_CARPETA=str(HOME / "Estudio"), TS_ICO=str(ico), TS_DESCRIPCION=P["P_ESTUDIO_DESCRIPCION"])
    if r == 0:
        apuntar(lnk)
        ok(f"«{producto}» en el menú Inicio (para anclarlo a la barra: clic derecho → Anclar)")
    else:
        aviso("No he podido crear el acceso del menú Inicio")

    import winreg
    preguntar = r"Software\Classes\*\shell\TermStudyPreguntar"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, preguntar) as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f"{P['P_ESTUDIO_EMOJI']} Preguntar a Claude")
        winreg.SetValueEx(k, "Icon", 0, winreg.REG_SZ, str(ico))
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, preguntar + r"\command") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f'"{PYTHONW}" "{BIN / "ts-preguntar"}" "%1"')
    apuntar(f"HKCU\\{preguntar}")
    ok(f"«{P['P_ESTUDIO_EMOJI']} Preguntar a Claude» en el clic derecho del Explorador")

    desinstalar = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\TermStudy"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, desinstalar) as k:
        for nombre, valor in (
                ("DisplayName", producto), ("DisplayIcon", str(ico)), ("Publisher", "TermStudy"),
                ("DisplayVersion", re.search(r'^VERSION="([^"]+)"',
                                             (DIR / "install.sh").read_text(encoding="utf-8"),
                                             re.M).group(1)),
                ("InstallLocation", str(TS)),
                ("UninstallString",
                 f'"{PYTHON}" "{TS / "base" / "plataformas" / "windows" / "desinstalar.py"}"')):
            winreg.SetValueEx(k, nombre, 0, winreg.REG_SZ, valor)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
    apuntar(f"HKCU\\{desinstalar}")
    ok("se desinstala desde Configuración → Aplicaciones")


def limpiar_obsoletos() -> None:
    """Lo que la instalación anterior puso y esta ya no (p. ej. el acceso del
    menú Inicio con el nombre de antes) se retira a la copia, nunca se borra.
    El manifiesto queda con lo de ahora."""
    anteriores = MANIFIESTO.read_text(encoding="utf-8").splitlines() if MANIFIESTO.is_file() else []
    ahora = set(TOCADOS)
    retirados = 0
    for linea in anteriores:
        if not linea or linea in ahora:
            continue
        if linea.startswith("HKCU\\"):
            continue  # las claves del registro llevan siempre el mismo nombre
        ruta = Path(linea)
        if ruta.is_file():
            try:
                rel = ruta.relative_to(HOME)
            except ValueError:
                continue
            destino = BACKUP / "retirado" / rel
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(ruta), destino)
            retirados += 1
    MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
    MANIFIESTO.write_text("".join(f"{x}\n" for x in dict.fromkeys(TOCADOS)), encoding="utf-8")
    if retirados:
        paso("Limpiando lo que la versión anterior usaba y esta ya no")
        ok(f"{retirados} archivos retirados (guardados en {BACKUP / 'retirado'})")


def guardar_manifiesto() -> None:
    limpiar_obsoletos()
    version = re.search(r'^VERSION="([^"]+)"', (DIR / "install.sh").read_text(encoding="utf-8"),
                        re.M).group(1)
    (DATOS / "version").write_text(version + "\n", encoding="utf-8")


def main() -> int:
    global ARGS
    p = argparse.ArgumentParser(description="Instala TermStudy en Windows.")
    p.add_argument("--perfil")
    p.add_argument("--estrenar", action="store_true")
    p.add_argument("--prueba", action="store_true")
    ARGS = p.parse_args()
    os.environ["PYTHONUTF8"] = "1"
    # Lanzado desde Claude Code (ts-perfil instalar): fuera su inspector de Bun
    # (cada «claude» de aquí intentaría abrirlo en el mismo puerto y saldría
    # con EADDRINUSE antes de hacer nada).
    for k in [k for k in os.environ if k.startswith("BUN_INSPECT")]:
        del os.environ[k]
    os.system("")  # activa los colores ANSI en la consola de Windows
    paso_comprobar()
    perfil = preparar_perfil()
    print("\x1b[1;33m🌱 Instalando TermStudy en Windows\x1b[0m", flush=True)
    paso_programas()
    paso_poppler()
    paso_python()
    paso_fuentes()
    paso_configs()
    paso_base()
    paso_claude()
    paso_claude_config()
    paso_mod()
    paso_lanzador()
    guardar_perfil(perfil)
    guardar_manifiesto()
    shutil.rmtree(SRC.parent, ignore_errors=True)
    producto = P["P_ESTUDIO_PRODUCTO"]
    print(f"\n\x1b[1;33m{P['P_ESTUDIO_EMOJI']} ¡Listo! Abre «{producto}» desde el menú Inicio.\x1b[0m")
    print(f"   La primera vez, Claude te pedirá iniciar sesión: lee «{Path(P['P_ESTUDIO_GUIA']).stem}» "
          "en tu carpeta Estudio.")
    print(f"   Todo lo del Estudio está en {TS} (tu configuración no se ha tocado).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
