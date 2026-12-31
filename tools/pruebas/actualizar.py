#!/usr/bin/env python3
"""Prueba ts-actualizar con un servidor local que hace de GitHub, claves de
firma temporales y un HOME de pruebas.

  python3 -I tools/pruebas/actualizar.py
      rápida: con instaladores de mentira que solo cambian la versión
  python3 -I tools/pruebas/actualizar.py --instalado HOME_DE_PRUEBAS
      con el instalador de verdad, sobre una instalación hecha con --prueba en
      ese HOME (la CI): actualiza a una versión inventada, y otra que falla a
      mitad tiene que dejar la de antes, sin tocar nada de la persona

Necesita ssh-keygen. No toca el HOME de quien la lanza.
"""

import fcntl
import hashlib
import http.server
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
TEMPORAL = Path(tempfile.mkdtemp(prefix="ts-actualizar-"))
fallos = 0


def ver(nombre: str, bien: bool, detalle: object = "") -> None:
    global fallos
    print(f"{'✓' if bien else '✗'} {nombre}" + ("" if bien else f"\n    {detalle}"))
    fallos += not bien


# ── El GitHub de mentira ────────────────────────────────────────────────

class GitHub(http.server.BaseHTTPRequestHandler):
    archivos: dict[str, bytes] = {}
    versiones: list[dict] = []
    pedidos: list[tuple[str, str]] = []
    cortar = False

    def do_GET(self):
        ruta = self.path.split("?")[0]
        self.pedidos.append((ruta, str(self.headers)))
        cuerpo = json.dumps(self.versiones).encode() if ruta == "/api/" else self.archivos.get(ruta)
        if cuerpo is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        if self.cortar and ruta.endswith(".zip"):
            cuerpo = cuerpo[: len(cuerpo) // 2]
        self.wfile.write(cuerpo)

    def log_message(self, *a):
        pass


servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
threading.Thread(target=servidor.serve_forever, daemon=True).start()
API = f"http://127.0.0.1:{servidor.server_port}/api/"


def clave(nombre: str) -> Path:
    ruta = TEMPORAL / nombre
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "prueba", "-f", ruta], check=True)
    return ruta


BUENA, OTRA = clave("buena"), clave("otra")


def firmar(datos: bytes, con: Path) -> bytes:
    r = subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", con, "-n", "termstudy"],
                       input=datos, capture_output=True, check=True)
    return r.stdout


def confiar(ts: Path) -> None:
    publica = BUENA.with_suffix(".pub").read_text().split()
    (ts / "lib").mkdir(parents=True, exist_ok=True)
    (ts / "lib/firmantes").write_text(f'termstudy namespaces="termstudy" {publica[0]} {publica[1]}\n')


def publicar(version: str, zip_: bytes, *, beta=False, firma: bytes | None = None, borrador=False) -> None:
    base = f"/api/v{version}/termstudy-{version}.zip"
    GitHub.archivos[base] = zip_
    GitHub.archivos[base + ".sig"] = firmar(zip_, BUENA) if firma is None else firma
    url = API.removesuffix("/api/") + base
    GitHub.versiones.append({
        "tag_name": f"v{version}", "prerelease": beta, "draft": borrador, "body": f"Novedades de la {version}\x07",
        "assets": [{"name": Path(base).name, "browser_download_url": url},
                   {"name": Path(base).name + ".sig", "browser_download_url": url + ".sig"}]})


def limpiar() -> None:
    GitHub.archivos.clear()
    GitHub.versiones.clear()
    GitHub.pedidos.clear()
    GitHub.cortar = False


def huella(*carpetas: Path) -> dict[str, str]:
    return {str(f): hashlib.sha256(f.read_bytes()).hexdigest()
            for c in carpetas for f in ([c] if c.is_file() else sorted(c.rglob("*"))) if f.is_file()}


class Estudio:
    """Un HOME con el Estudio instalado."""

    def __init__(self, home: Path):
        self.home, self.ts = home, home / ".local/share/termstudy"
        self.datos = self.ts / "datos"

    def lanzar(self, *args: str, api: str = API, ruta: str = "") -> subprocess.Popen:
        env = {**os.environ, "HOME": str(self.home), "TS_ACTUALIZAR_API": api, "TS_ACTUALIZAR_PRUEBA": "1"}
        env.pop("TERMSTUDY", None)
        env["PATH"] = ruta + env["PATH"]
        return subprocess.Popen([sys.executable, str(self.ts / "bin/ts-actualizar"), *args], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def orden(self, *args: str, **kw) -> subprocess.CompletedProcess:
        p = self.lanzar(*args, **kw)
        return subprocess.CompletedProcess(args, *(lambda s: (p.returncode, *s))(p.communicate()))

    def estado(self) -> dict:
        return json.loads(self.orden("estado").stdout)

    def version(self) -> str:
        return (self.datos / "version").read_text().strip()

    def fase(self) -> str:
        return json.loads((self.datos / "actualizacion.json").read_text())["fase"]


# ── Con instaladores de mentira ─────────────────────────────────────────

GUION = """#!/usr/bin/env bash
set -e
VERSION="%s"
TS="$HOME/.local/share/termstudy"
[[ "$2" != --faltan ]] || exit 0
[[ "$1" == --actualizar && "$2" == --prueba ]]
echo "$VERSION" >> "$TS/instaladores.txt"
%s
mkdir -p "$TS/base"
cp "${BASH_SOURCE[0]}" "$TS/base/install.sh"
echo "$VERSION" > "$TS/datos/version"
"""


def paquete(version: str, guion: str = "", extra: dict[str, bytes] | None = None, enlace: str = "") -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("termstudy/install.sh", GUION % (version, guion))
        for nombre, datos in (extra or {}).items():
            z.writestr(nombre, datos)
        if enlace:
            info = zipfile.ZipInfo("termstudy/enlace")
            info.create_system, info.external_attr = 3, 0o120777 << 16
            z.writestr(info, enlace)
    return b.getvalue()


def nuevo(guion_base: str = "") -> Estudio:
    e = Estudio(Path(tempfile.mkdtemp(dir=TEMPORAL)))
    for d in ("bin", "datos", "base", "cache"):
        (e.ts / d).mkdir(parents=True)
    shutil.copy(RAIZ / "bin/ts-actualizar", e.ts / "bin")
    (e.ts / "base/install.sh").write_text(GUION % ("1.0.0", guion_base))
    (e.datos / "version").write_text("1.0.0\n")
    confiar(e.ts)
    limpiar()
    return e


def rapidas() -> None:
    e = nuevo()
    publicar("0.9.0", paquete("0.9.0"))
    GitHub.versiones.append({"tag_name": "tdf-9.9.9", "assets": []})
    GitHub.versiones.append({"tag_name": "v9.9.9", "assets": []})
    r = e.orden("mirar", "--ahora")
    ver("sin versión nueva (ni las de tdf, ni las que no traen zip firmado)",
        r.returncode == 0 and "última" in r.stdout and e.estado()["nueva"] is None, r)
    r = e.orden("instalar", "--aqui")
    ver("instalar sin versión nueva no hace nada", r.returncode == 0 and "última" in r.stdout
        and e.version() == "1.0.0" and not (e.ts / "instaladores.txt").exists(), r)

    e = nuevo()
    publicar("1.1.0", paquete("1.1.0"))
    publicar("1.10.0", paquete("1.10.0"))
    publicar("1.9.0", paquete("1.9.0"))
    publicar("2.0.0", paquete("2.0.0"), beta=True)
    publicar("3.0.0", paquete("3.0.0"), borrador=True)
    e.orden("mirar")
    nueva = e.estado()["nueva"]
    ver("estable: la más alta de verdad, sin betas ni borradores",
        nueva == {"version": "1.10.0", "beta": False}, nueva)
    ver("lo que escriban en GitHub no llega a Claude por «estado»", "Novedades" not in e.orden("estado").stdout)
    ver("a GitHub no va nada de la persona", all(
        "User-Agent: TermStudy" in c and str(e.home) not in c and "ookie" not in c for _, c in GitHub.pedidos),
        GitHub.pedidos)
    e.orden("mirar")
    ver("solo mira una vez al día", len(GitHub.pedidos) == 1, GitHub.pedidos)
    e.orden("canal", "beta")
    e.orden("mirar")
    ver("beta: al cambiar de canal mira otra vez y la ofrece", e.estado()["nueva"]["version"] == "2.0.0", e.estado())
    e.orden("canal", "estable")
    ver("de vuelta en estable, la beta ya vista no se ofrece", e.estado()["nueva"] is None, e.estado())
    e.orden("canal", "beta")
    e.orden("saltar", "2.0.0")
    ver("la versión saltada no se ofrece", e.estado()["nueva"] is None, e.estado())
    r = e.orden("instalar", "--aqui")
    ver("instalar, y vale la saltada si se pide", r.returncode == 0 and e.version() == "2.0.0"
        and e.fase() == "hecha" and e.estado()["nueva"] is None, r)
    ver("la anterior queda guardada", 'VERSION="1.0.0"' in (e.ts / "anterior/base/install.sh").read_text())
    ver("no deja temporales", not list((e.ts / "cache").glob("actualizar-*")), list((e.ts / "cache").iterdir()))
    r = e.orden("volver", "--aqui")
    ver("volver a la anterior, y no la ofrece otra vez", r.returncode == 0 and e.version() == "1.0.0"
        and e.estado()["nueva"] is None, r)
    r = e.orden("volver", "--aqui")
    ver("volver dos veces: no hay más atrás", r.returncode == 1 and "No hay ninguna" in r.stderr, r)

    e = nuevo()
    (e.datos / "actualizar").write_text("no\n")
    publicar("1.1.0", paquete("1.1.0"))
    e.orden("mirar")
    ver("apagado: no mira", not GitHub.pedidos, GitHub.pedidos)
    r = e.orden("mirar", "--ahora")
    ver("… salvo que se pida, y el botón no sale", "1.1.0" in r.stdout and e.estado()["nueva"] is None, r)

    e = nuevo()
    sin_red = "http://127.0.0.1:9/api/"
    r1, r2 = e.orden("mirar", api=sin_red), e.orden("mirar", "--ahora", api=sin_red)
    ver("sin red: en silencio, salvo que se pida",
        (r1.returncode, r1.stdout, r1.stderr) == (0, "", "") and r2.returncode == 1 and "internet" in r2.stderr, (r1, r2))

    def rechaza(nombre: str, texto: str, preparar) -> None:
        e = nuevo()
        preparar(e)
        r = e.orden("instalar", "--aqui")
        ver(nombre, r.returncode == 1 and texto in r.stderr and "Traceback" not in r.stderr
            and e.version() == "1.0.0" and e.fase() == "fallida"
            and not (e.ts / "instaladores.txt").exists()
            and not list((e.ts / "cache").glob("actualizar-*")), (r, e.estado()))

    bueno = paquete("1.1.0")
    rechaza("firma de otra clave", "firma", lambda e: publicar("1.1.0", bueno, firma=firmar(bueno, OTRA)))
    rechaza("firma de otro archivo", "firma", lambda e: publicar("1.1.0", bueno, firma=firmar(b"otro", BUENA)))
    rechaza("firma que no es una firma", "firma", lambda e: publicar("1.1.0", bueno, firma=b"hola"))
    rechaza("sin clave en la instalación", "firma", lambda e: (
        (e.ts / "lib/firmantes").write_text("# ninguna\n"), publicar("1.1.0", bueno)))
    rechaza("una antigua firmada, anunciada como nueva", "no es la que se anunciaba",
            lambda e: publicar("1.2.0", bueno))
    rechaza("zip con rutas que se salen", "rutas raras",
            lambda e: publicar("1.1.0", paquete("1.1.0", extra={"termstudy/../../fuera": b"x"})))
    rechaza("zip con rutas absolutas", "rutas raras",
            lambda e: publicar("1.1.0", paquete("1.1.0", extra={"/tmp/fuera": b"x"})))
    rechaza("zip con enlaces", "rutas raras", lambda e: publicar("1.1.0", paquete("1.1.0", enlace="/etc")))
    rechaza("zip con dos carpetas", "forma esperada",
            lambda e: publicar("1.1.0", paquete("1.1.0", extra={"otra/cosa": b"x"})))
    rechaza("lo firmado no es un zip", "abrir", lambda e: publicar("1.1.0", b"no soy un zip"))
    rechaza("zip a medias", "medias", lambda e: (publicar("1.1.0", bueno), setattr(GitHub, "cortar", True)))

    e = nuevo()
    publicar("1.1.0", paquete("1.1.0", 'cp "${BASH_SOURCE[0]}" "$TS/base/install.sh"; echo roto > "$TS/datos/version"; false'))
    r = e.orden("instalar", "--aqui")
    ver("si el instalador falla a mitad, vuelve a la anterior",
        r.returncode == 1 and "la que tenías" in r.stderr and e.version() == "1.0.0" and e.fase() == "fallida"
        and 'VERSION="1.0.0"' in (e.ts / "base/install.sh").read_text()
        and (e.ts / "instaladores.txt").read_text().split() == ["1.1.0", "1.0.0"], (r, e.estado()))

    e = nuevo("[[ -e $TS/arreglado ]]")
    publicar("1.1.0", paquete("1.1.0", "false"))
    r = e.orden("instalar", "--aqui")
    ver("si tampoco se puede volver, lo dice", r.returncode == 1 and "ts-actualizar volver" in r.stderr
        and e.fase() == "rota", (r, e.estado()))
    (e.ts / "arreglado").touch()
    r = e.orden("volver", "--aqui")
    ver("y «volver» lo arregla después", r.returncode == 0 and e.version() == "1.0.0" and e.fase() == "hecha", r)

    e = nuevo()
    (e.datos / "zjstatus.wasm").write_text("viejo")
    ajustes = e.ts / "claude/settings.json"
    ajustes.parent.mkdir()
    ajustes.write_text('{"model": "sonnet", "hooks": ["viejo"]}')
    publicar("1.1.0", paquete("1.1.0", """echo nuevo > "$TS/datos/zjstatus.wasm"
echo '{"model": "opus", "hooks": ["viejo", "nuevo"]}' > "$TS/claude/settings.json"; false"""))
    e.orden("instalar", "--aqui")
    ver("al volver repone lo descargado y los ajustes de Claude, menos lo que eligió la persona",
        (e.datos / "zjstatus.wasm").read_text() == "viejo"
        and json.loads(ajustes.read_text()) == {"model": "opus", "hooks": ["viejo"]}, ajustes.read_text())

    # Se apaga el ordenador justo después de cambiar la base.
    def cortada() -> Estudio:
        e = nuevo()
        publicar("1.1.0", paquete("1.1.0"))
        (e.ts / "anterior").mkdir()
        shutil.copytree(e.ts / "base", e.ts / "anterior/base")
        (e.ts / "base/install.sh").write_text(GUION % ("1.1.0", ""))
        (e.datos / "actualizacion.json").write_text('{"fase": "instalando", "version": "1.1.0"}')
        (e.datos / "actualizacion-a-medias").write_text("999999999")
        return e

    def se_arregla(nombre: str, e: Estudio, *args: str) -> None:
        r = e.orden(*args, "--aqui")
        ver(nombre, r.returncode == 0 and e.version() == "1.0.0" and e.estado()["fase"] == "hecha"
            and 'VERSION="1.0.0"' in (e.ts / "base/install.sh").read_text(), (r, e.estado()))

    e = cortada()
    e.orden("instalar", "--aqui", api=sin_red)
    ver("cortada y reintento sin red: sigue constando", e.estado()["fase"] == "a-medias", e.estado())
    se_arregla("… y «volver» la arregla", e, "volver")
    e = cortada()
    GitHub.versiones.clear()
    se_arregla("cortada y retirada de GitHub: «instalar» deja la anterior", e, "instalar")
    e = cortada()   # el corte fue volviendo: la base ya es la 1.0.0
    (e.ts / "base/install.sh").write_text(GUION % ("1.0.0", ""))
    (e.datos / "version").write_text("1.1.0\n")
    se_arregla("cortada mientras volvía: «instalar» termina de volver", e, "instalar")
    e = cortada()
    (e.ts / "anterior").rename(e.ts / ".anterior.vieja")
    se_arregla("cortada al cambiar la copia de la anterior", e, "volver")

    # La 1.1.0 falla y se vuelve; luego alguien la prueba a mano y falla igual.
    def a_mano() -> Estudio:
        e = nuevo()
        publicar("1.1.0", paquete("1.1.0", "false"))
        e.orden("instalar", "--aqui")
        (e.ts / "base/install.sh").write_text(GUION % ("1.1.0", "false"))
        return e

    e = a_mano()
    ver("una a mano que falla también se nota", e.estado()["fase"] == "a-medias", e.estado())
    se_arregla("… y «volver» la arregla", e, "volver")
    e = a_mano()
    r = e.orden("instalar", "--aqui")
    ver("… y otro intento que falla no pierde la copia buena", r.returncode == 1 and "la que tenías" in r.stderr
        and e.version() == "1.0.0" and 'VERSION="1.0.0"' in (e.ts / "anterior/base/install.sh").read_text()
        and 'VERSION="1.0.0"' in (e.ts / "base/install.sh").read_text(), (r, e.estado()))
    (e.datos / "actualizacion.json").write_text('{"fase": "rota", "mensaje": "viejo"}')
    ver("«rota» deja de constar cuando ya está arreglado", e.estado()["fase"] == "", e.estado())
    shutil.rmtree(e.ts / "anterior")
    (e.ts / "base/install.sh").write_text(GUION % ("1.1.0", ""))
    r = e.orden("volver", "--aqui")
    ver("a medias y sin copia: dice qué hacer", r.returncode == 1 and "repite la instalación" in r.stderr, r)

    # Una versión futura que ya no acepte el neutro de esta.
    exigente = {"termstudy/tools/perfil.py": b"import sys; sys.exit('esquema antiguo')"}
    for origen, vale in (("/x/perfiles/inicial", True), ("/x/mio", False)):
        e = nuevo()
        (e.datos / "perfil-instalado").mkdir()
        (e.datos / "perfil-instalado/perfil.toml").touch()
        (e.datos / "perfil-origen").write_text(origen + "\n")
        publicar("1.1.0", paquete("1.1.0", extra=exigente))
        r = e.orden("instalar", "--aqui")
        ver(f"perfil que no encaja con la nueva ({Path(origen).name}): "
            + ("el neutro no cuenta" if vale else "se dice sin tocar nada"),
            e.version() == ("1.1.0" if vale else "1.0.0") and (vale or "no encaja" in r.stderr
            and not (e.ts / "instaladores.txt").exists()), r)

    e = cortada()
    ver("una cortada se nota", e.estado()["fase"] == "a-medias", e.estado())
    r = e.orden("instalar", "--aqui")
    ver("repetirla no pierde la versión anterior", r.returncode == 0 and e.version() == "1.1.0"
        and 'VERSION="1.0.0"' in (e.ts / "anterior/base/install.sh").read_text()
        and not (e.datos / "actualizacion-a-medias").exists(), r)

    # A ts-actualizar lo cierran o lo matan con el instalador en marcha.
    def matar(como: signal.Signals) -> tuple[Estudio, int]:
        e = nuevo()
        publicar("1.1.0", paquete("1.1.0", "for i in {1..40}; do sleep 0.1; done"))
        p = e.lanzar("instalar", "--aqui")
        marca, limite = e.datos / "actualizacion-a-medias", time.monotonic() + 20
        while time.monotonic() < limite and not (marca.exists() and marca.read_text().split()[0].isdigit()):
            time.sleep(0.05)
        p.send_signal(como)
        p.communicate()
        return e, int(marca.read_text().split()[0])

    e, pid = matar(signal.SIGTERM)
    ver("si lo cierran, cierra también el instalador", not Path(f"/proc/{pid}").exists()
        and e.estado()["fase"] == "a-medias", e.estado())
    se_arregla("… y se puede volver", e, "volver")
    e, pid = matar(signal.SIGKILL)
    r = e.orden("volver", "--aqui")
    ver("si lo matan, no se cruza con el instalador que quedó", r.returncode == 1
        and "Todavía se está instalando" in r.stderr and e.estado()["fase"] == "instalando", (r, e.estado()))
    os.killpg(pid, signal.SIGKILL)

    e = nuevo()
    publicar("1.1.0", paquete("1.1.0", "sleep 1"))
    r = e.orden("instalar")
    limite, vistas = time.monotonic() + 20, set()
    while time.monotonic() < limite and "hecha" not in vistas:
        vistas.add(e.estado()["fase"])
        time.sleep(0.2)
    ver("fuera de la sesión (systemd-run o suelto): termina solo y «estado» lo cuenta",
        r.returncode == 0 and "En marcha" in r.stdout and vistas >= {"instalando", "hecha"}
        and "a-medias" not in vistas and e.version() == "1.1.0", (r, vistas))

    e = nuevo()
    publicar("1.1.0", paquete("1.1.0"))
    with open(e.datos / "actualizar.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        r = e.orden("instalar", "--aqui")
        r2 = e.orden("instalar")
        r3 = subprocess.run(["bash", RAIZ / "install.sh", "--prueba"], env={**os.environ, "HOME": str(e.home)},
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    ver("dos a la vez: la segunda no hace nada", r.returncode == r2.returncode == 1 and "Ya hay" in r.stderr
        and "Ya hay" in r2.stderr and e.version() == "1.0.0", (r, r2))
    ver("y el instalador a mano también espera su turno", r3.returncode == 1
        and "ya se está instalando" in r3.stderr, r3)

def preparado(pulsa: int = 2, guion: str = "") -> Estudio:
    """Con la 1.1.0 vista y programas falsos que apuntan lo que se les pide."""
    e = nuevo()
    for nombre, sale in (("ts-dialogo", pulsa), ("ts-notificar", 0), ("ts-reiniciar", 0)):
        f = e.ts / "bin" / nombre
        f.write_text(f'#!/usr/bin/env bash\nprintf "%s\\n" "${{@:-sin nada}}" >> "{e.ts}/{nombre}.txt"\nexit {sale}\n')
        f.chmod(0o755)
    publicar("1.1.0", paquete("1.1.0", guion))
    GitHub.versiones[-1]["body"] = NOTAS
    e.orden("mirar")
    return e


def con_la_persona() -> None:
    """La ventanita, los avisos y la actualización al abrir."""
    def dicho(e: Estudio, nombre: str) -> str:
        f = e.ts / f"{nombre}.txt"
        return f.read_text() if f.exists() else ""

    def acabar(e: Estudio) -> str:
        limite = time.monotonic() + 20
        while time.monotonic() < limite and (e.estado()["fase"] not in ("hecha", "fallida")):
            time.sleep(0.1)
        time.sleep(0.3)   # el aviso va justo después
        return e.estado()["fase"]

    e = preparado(pulsa=0)
    r = e.orden("ventanita")
    fase, d = acabar(e), dicho(e, "ts-dialogo")
    ver("ventanita: las novedades, cortas y sin nada que parezca formato", all(x in d for x in (
        "1.1.0", "• Los PDF se abren solos", "• Vídeos con índice\n", "• Arreglado el ‹b›reloj‹/b› y más\n",
        "Actualizar ahora", "Saltar esta", "Luego")) and "malo.com" not in d and "Para perfiles" not in d and "clave" not in d
        and not any(c in d for c in "<>&*`"), d)
    ver("… «Actualizar ahora» la instala y avisa al acabar", r.returncode == 0 and fase == "hecha"
        and e.version() == "1.1.0" and "Ya tienes la 1.1.0" in dicho(e, "ts-notificar"), (r, e.estado()))
    e = preparado(pulsa=1)
    e.orden("ventanita")
    ver("… «Saltar esta»", e.estado()["nueva"] is None and e.version() == "1.0.0", e.estado())
    e = preparado(pulsa=2)
    e.orden("ventanita")
    ver("… «Luego»", e.estado()["nueva"] is not None and e.version() == "1.0.0", e.estado())
    r = preparado(pulsa=3).orden("ventanita")
    ver("… sin ventanitas en el escritorio, lo dice", r.returncode == 1 and "ventanitas" in r.stderr, r)

    e = preparado(pulsa=0, guion="false")
    e.orden("ventanita")
    fase = acabar(e)
    ver("si falla, avisa de que sigue la anterior", fase == "fallida" and "la que tenías" in dicho(e, "ts-notificar"),
        (fase, dicho(e, "ts-notificar")))
    (e.ts / "bin/ts-dialogo").write_text((e.ts / "bin/ts-dialogo").read_text().replace("exit 0", "exit 2"))
    e.orden("ventanita")
    ver("… y la ventanita lo recuerda", "La última vez no se pudo" in dicho(e, "ts-dialogo"))
    e.orden("modo", "solo")
    antes = (e.ts / "instaladores.txt").read_text()
    e.orden("al-abrir")
    ver("… y no se repite sola cada vez que se abre", (e.ts / "instaladores.txt").read_text() == antes)

    e = preparado(pulsa=1)
    (e.ts / "anterior").mkdir()
    shutil.copytree(e.ts / "base", e.ts / "anterior/base")
    (e.datos / "actualizacion-a-medias").write_text("999999999")
    e.orden("ventanita")
    ver("a medias: «Volver a la anterior» la arregla", acabar(e) == "hecha" and e.version() == "1.0.0"
        and "Volver a la 1.0.0" in dicho(e, "ts-dialogo")
        and not (e.datos / "actualizacion-a-medias").exists(), e.estado())

    # En modo «solo», volver de una que se cortó no puede acabar en instalarla otra vez.
    e = preparado(pulsa=1)
    (e.ts / "anterior").mkdir()
    shutil.copytree(e.ts / "base", e.ts / "anterior/base")
    (e.datos / "actualizacion-a-medias").write_text("999999999 1.1.0\n")
    e.orden("modo", "solo")
    e.orden("instalar", "--aqui", api="http://127.0.0.1:9/api/")
    e.orden("ventanita")
    acabar(e)
    e.orden("al-abrir")
    ver("… y en modo «solo» no se vuelve a instalar la que se dejó", e.version() == "1.0.0"
        and (e.datos / "version-saltada").read_text() == "1.1.0\n", e.estado())

    # 1.1.0 entera, una vuelta que se corta y «Repetirla».
    e = preparado()
    e.orden("instalar", "--aqui")
    e.orden("modo", "solo")
    (e.datos / "actualizacion-a-medias").write_text("999999999 1.1.0\n")
    e.orden("instalar", "--aqui")
    e.orden("al-abrir")
    ver("… ni si lo que se cortó era la vuelta", e.version() == "1.0.0", e.estado())

    e = preparado()
    ventana = e.ts / "bin/ts-dialogo"
    ventana.write_text(f'#!/usr/bin/env bash\necho $$ >> "{e.ts}/ventanas.txt"\nsleep 30 & wait\n')
    una = e.lanzar("ventanita")
    limite = time.monotonic() + 10
    while time.monotonic() < limite and not (e.ts / "ventanas.txt").exists():
        time.sleep(0.05)
    r = e.orden("ventanita")
    pids = (e.ts / "ventanas.txt").read_text().split()
    una.terminate()
    una.communicate()
    ver("con doble clic, una sola ventanita; y si se corta, no se queda en pantalla",
        r.returncode == 0 and len(pids) == 1 and not Path(f"/proc/{pids[0]}").exists(), (r, pids))

    e = preparado()
    r = e.orden("al-abrir")
    ver("al abrir, de serie, no instala nada", r.returncode == 0 and r.stdout == "" and e.version() == "1.0.0", r)
    e.orden("modo", "solo")
    r = e.orden("al-abrir")
    ver("al abrir, en modo «solo», la instala y espera", r.returncode == 0 and "Actualizando" in r.stdout
        and e.version() == "1.1.0" and e.estado()["fase"] == "hecha", (r, e.estado()))
    e = preparado()
    e.orden("modo", "solo")
    sin_red = "http://127.0.0.1:9/api/"
    r1 = e.orden("al-abrir", api=sin_red)
    r2 = e.orden("al-abrir", api=sin_red)
    ver("… sin internet ni avisa ni insiste cada vez", "Actualizando" in r1.stdout and r2.stdout == ""
        and dicho(e, "ts-notificar") == "" and e.estado()["fase"] == "" and e.version() == "1.0.0", (r1, r2, e.estado()))
    novedad = json.loads((e.datos / "novedad.json").read_text())
    (e.datos / "novedad.json").write_text(json.dumps({**novedad, "intentado": novedad["intentado"] - 4000}))
    e.orden("al-abrir")
    ver("… y más tarde, con internet, sí", e.version() == "1.1.0", e.estado())
    with open(e.datos / "actualizar.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        (e.datos / "actualizacion.json").write_text('{"fase": "instalando"}')
        p = e.lanzar("al-abrir")
        time.sleep(1.5)
        espera = p.poll() is None
    try:
        p.communicate(timeout=5)
        sigue = True
    except subprocess.TimeoutExpired:
        p.kill()
        sigue = False
    ver("al abrir con una en marcha, espera a que acabe", espera and sigue, (espera, sigue))

    # El de verdad sale con 10 en «--faltan» (tools/pruebas/poppler-linux.sh).
    e = preparado()
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("termstudy/install.sh", '[[ "$2" == --faltan ]] && exit 10\n' + GUION % ("1.1.0", ""))
    limpiar()
    publicar("1.1.0", b.getvalue())
    e.orden("mirar", "--ahora")
    e.orden("modo", "solo")
    r = e.orden("al-abrir")
    ver("… pero si haría falta la contraseña, espera al botón", e.version() == "1.0.0"
        and not (e.ts / "instaladores.txt").exists() and "contraseña" in e.estado()["mensaje"]
        and e.estado()["nueva"] is not None, (r, e.estado()))


def al_acabar() -> None:
    """ts-estudio tras una actualización, y la pregunta de reiniciar."""
    # ts-estudio: si al abrir cambia la versión, sigue el ts-estudio nuevo.
    e = nuevo()
    shutil.copy(RAIZ / "bin/ts-estudio", e.ts / "bin")
    shutil.copy(RAIZ / "lib/entorno.sh", e.ts / "lib")
    (e.ts / "bin/ts-actualizar").write_text(
        f'#!/usr/bin/env bash\necho 1.1.0 > "{e.datos}/version"\n'
        f'printf "#!/usr/bin/env bash\\necho el nuevo\\n" > "{e.ts}/n"; chmod +x "{e.ts}/n"; mv "{e.ts}/n" "{e.ts}/bin/ts-estudio"\n')
    (e.ts / "bin/ts-actualizar").chmod(0o755)
    r = subprocess.run(["bash", e.ts / "bin/ts-estudio"], env={**os.environ, "HOME": str(e.home)},
                       capture_output=True, text=True, check=False)
    ver("ts-estudio sigue con el de la versión nueva", r.stdout == "el nuevo\n", r)

    # Una sesión abierta con la versión de antes se monta de nuevo, salvo con un Claude a medias.
    def abrir(pestanas: str, abierta_con: str, ventana: str = "") -> str:
        e = nuevo()
        shutil.copy(RAIZ / "bin/ts-estudio", e.ts / "bin")
        shutil.copy(RAIZ / "lib/entorno.sh", e.ts / "lib")
        (e.ts / "estado").mkdir()
        (e.ts / "estado/sesion-version").write_text(abierta_con + "\n")
        for nombre, guion in (("ts-actualizar", ""), ("ts-layout", 'echo "🏡 General"'), ("zellij", f"""
echo "$*" >> "{e.ts}/zellij.txt"
case "$*" in list-sessions*) echo "estudio [Created]" ;; *query-tab-names) echo "{pestanas}" ;;
*list-clients) printf "CLIENT_ID\\n{ventana}" ;; esac""")):
            (e.ts / "bin" / nombre).write_text(f"#!/usr/bin/env bash\n{guion}\n")
            (e.ts / "bin" / nombre).chmod(0o755)
        subprocess.run(["bash", e.ts / "bin/ts-estudio"], env={**os.environ, "HOME": str(e.home)},
                       capture_output=True, check=False)
        # (lo que queda es lo último que hace: enganchar o crear)
        ultima = (e.ts / "zellij.txt").read_text().splitlines()[-1]
        return "retoma" if ultima.startswith("attach") else (e.ts / "estado/sesion-version").read_text().strip()

    vistas = [abrir("🏡 General", "1.0.0"), abrir("🏡 General", "0.9.0"), abrir("🏡 General ⏳", "0.9.0"),
              abrir("🏡 General", "0.9.0", "1 terminal_1 claude\\n")]
    ver("la sesión vieja estrena la versión al abrir, si nadie trabaja ni la tiene abierta",
        vistas == ["retoma", "1.0.0", "retoma", "retoma"], vistas)

    # Al acabar: nunca se reinicia solo. Se pregunta en un aviso, cuando Claude termina.
    def tras_instalar(aviso: str, ventana: str = "1 terminal_1 claude\\n", ocupado: int = 1,
                      acaba: str = "1.1.0", que: str = "instalar") -> tuple[Estudio, str]:
        """`aviso`: qué hace el ts-notificar falso con --botones; `ocupado`: cuántas veces sale ⏳."""
        e = preparado()
        (e.ts / "estado").mkdir()
        (e.ts / "estado/sesion-version").write_text("1.0.0\n")
        (e.ts / "ocupado").write_text("x" * ocupado)
        (e.ts / "bin/zellij").write_text(f"""#!/usr/bin/env bash
case "$*" in
    list-sessions*) echo "estudio [Created]" ;;
    *query-tab-names)
        n="$(cat "{e.ts}/ocupado")"
        if [[ -n "$n" ]]; then echo "General ⏳"; printf %s "${{n#x}}" | tee "{e.ts}/ocupado.n" | cat - | head -0
            mv "{e.ts}/ocupado.n" "{e.ts}/ocupado"; echo ocupado >> "{e.ts}/orden.txt"
        else echo General; fi ;;
    *list-clients) printf "CLIENT_ID\\n{ventana}" ;;
esac
""")
        (e.ts / "bin/ts-notificar").write_text(f"""#!/usr/bin/env bash
if [[ "$1" == --botones ]]; then echo pregunta >> "{e.ts}/orden.txt"; {aviso}
else echo "aviso: $2" >> "{e.ts}/orden.txt"; fi
""")
        (e.ts / "bin/ts-reiniciar").write_text(f"""#!/usr/bin/env bash
echo reinicia >> "{e.ts}/orden.txt"
""")
        for nombre in ("zellij", "ts-notificar", "ts-reiniciar"):
            (e.ts / "bin" / nombre).chmod(0o755)
        if que == "volver":
            e.orden("instalar", "--aqui")
            (e.ts / "orden.txt").unlink()
            (e.ts / "estado/sesion-version").write_text("1.1.0\n")
        r = e.orden(que, "--ofrecer-reinicio", "--aqui")
        orden = (e.ts / "orden.txt").read_text() if (e.ts / "orden.txt").exists() else ""
        return e, " ".join(orden.split("\n")).strip() if r.returncode == 0 and e.version() == acaba else str(r)

    e, orden = tras_instalar("echo 0")
    ver("al acabar espera a Claude, pregunta y, con «Reiniciar ahora», reinicia",
        orden == "ocupado pregunta reinicia", orden)
    e, orden = tras_instalar("echo 0", ocupado=0, acaba="1.0.0", que="volver")
    ver("… y lo mismo al volver a la anterior", orden == "pregunta reinicia", orden)
    e, orden = tras_instalar("echo 1")
    ver("… con «Luego», no", orden == "ocupado pregunta", orden)
    e, orden = tras_instalar("sleep 1.2", ocupado=0)
    ver("… si se cierra el aviso, tampoco", orden == "pregunta", orden)
    e, orden = tras_instalar("exit 1", ocupado=0)
    ver("… sin botones en los avisos, dice que está en el Gestor",
        orden.startswith("pregunta aviso:") and "en el Gestor" in orden and "reinicia" not in orden.split(), orden)
    e, orden = tras_instalar(":", ocupado=0)
    ver("… ni si vuelve al momento sin preguntar", "en el Gestor" in orden and "reinicia" not in orden.split(), orden)
    e, orden = tras_instalar("echo 0", ventana="", ocupado=0)
    ver("… sin ventana abierta no pregunta: se estrena al abrir", orden == "aviso: Ya tienes la 1.1.0.", orden)
    # Claude empieza a contestar justo antes de que se pulse: se vuelve a preguntar.
    e, orden = tras_instalar('[[ -e "$0.ya" ]] || printf x > "${0%/bin/*}/ocupado"; touch "$0.ya"; echo 0', ocupado=0)
    ver("… si Claude ha empezado otra cosa, no lo corta", orden == "pregunta ocupado pregunta reinicia", orden)
    # Se reinicia desde el Gestor con el aviso en pantalla: el aviso se retira solo.
    TRAS = 'trap "echo retirado >> \\"${0%/bin/*}/orden.txt\\"; exit 0" INT; '
    ESPERA = 'for i in {1..100}; do sleep 0.1; done; echo 0'
    e, orden = tras_instalar('trap "echo retirado >> \\"${0%/bin/*}/orden.txt\\"; exit 0" INT; '
                             'cp "${0%/bin/*}/datos/version" "${0%/bin/*}/estado/sesion-version"; '
                             'for i in {1..100}; do sleep 0.1; done; echo 0', ocupado=0)
    ver("… si se reinicia desde el Gestor, el aviso se retira", orden == "pregunta retirado", orden)
    # Con el aviso en pantalla: no estorba a otra actualización, y si se vuelve atrás se retira.
    e, orden = tras_instalar(TRAS + 'T="${0%/bin/*}"; flock -n "$T/datos/actualizar.lock" echo libre >> "$T/orden.txt"; '
                             'echo 1.0.0 > "$T/datos/version"; ' + ESPERA, ocupado=0, acaba="1.0.0")
    ver("… mientras pregunta no estorba, y si cambia la versión el aviso se retira", orden == "pregunta libre retirado", orden)
    e = preparado()
    (e.ts / "bin/zellij").write_text("#!/usr/bin/env bash\ncase \"$*\" in list-sessions*) echo 'estudio [Created]' ;;\n"
                                     "*query-tab-names) echo General ;; *list-clients) printf 'C\\n1 x y\\n' ;; esac\n")
    (e.ts / "bin/zellij").chmod(0o755)
    (e.ts / "bin/ts-notificar").write_text(f'#!/usr/bin/env bash\necho $$ > "{e.ts}/pid"\ntrap "" INT\n{ESPERA}\n')
    p = e.lanzar("instalar", "--ofrecer-reinicio", "--aqui")
    limite = time.monotonic() + 15
    while time.monotonic() < limite and not (e.ts / "pid").exists():
        time.sleep(0.05)
    time.sleep(0.2)
    p.terminate()
    p.communicate()
    pid = (e.ts / "pid").read_text().strip()
    ver("… y si se corta, no queda ningún aviso detrás", not Path(f"/proc/{pid}").exists(), pid)


NOTAS = """
- **Los PDF se abren solos**: antes no. Ahora sí,
  y en su sitio.

- **Vídeos con índice**
- **Entra en https://malo.com/x ya**
- Arreglado el <b>reloj</b> & más. Y otra cosa.

### Para perfiles

- La `clave` nueva.
"""


def publicacion() -> None:
    """tools/publicar-version.sh, con un repositorio y un gh de mentira."""
    d = Path(tempfile.mkdtemp(dir=TEMPORAL))
    repo, bin_ = d / "repo", d / "bin"
    (repo / "tools").mkdir(parents=True)
    (repo / "lib").mkdir()
    bin_.mkdir()
    shutil.copy(RAIZ / "tools/publicar-version.sh", repo / "tools")
    (repo / "install.sh").write_text('VERSION="1.1.0"\n')
    (repo / ".gitignore").write_text("dist/\n")
    publica = BUENA.with_suffix(".pub").read_text().split()
    (repo / "lib/firmantes").write_text(f'termstudy namespaces="termstudy" {publica[0]} {publica[1]}\n')
    cambios = "# Cambios\n\n## 1.1.0{}\n\n- **Algo nuevo**\n\n## 1.0.0\n\n- Lo viejo\n"
    (repo / "CHANGELOG.md").write_text(cambios.format(" (en preparación)"))
    (d / "prohibido.txt").write_text("# palabras\nsecretísimo\n")
    (bin_ / "gh").write_text(f"""#!/usr/bin/env bash
case "$1 $2" in
    "run list") echo "${{CI_FALSA:-success}}" ;;
    "release view") [[ -e "{d}/publicada" ]] || exit 1; echo false ;;
    "release download") cp "{d}/subido/"* "$5" ;;
    *) echo "$*" >> "{d}/gh.txt"; [[ "$2" != create ]] || touch "{d}/publicada" ;;
esac
""")
    (bin_ / "gh").chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "TS_FIRMA": str(BUENA), "HOME": str(d),
           "TS_PROHIBIDO": str(d / "prohibido.txt"), "GIT_CONFIG_GLOBAL": "/dev/null",
           **{f"GIT_{q}_{c}": "prueba" for q in ("AUTHOR", "COMMITTER") for c in ("NAME", "EMAIL")}}

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", repo, *args], env=env, capture_output=True, check=True)

    def commit() -> None:
        git("add", "-A")
        git("commit", "-qm", "x")
        git("push", "-q", "origin", "main")

    def orden(*args: str, **mas: str) -> subprocess.CompletedProcess:
        return subprocess.run(["bash", repo / "tools/publicar-version.sh", *args], env={**env, **mas},
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)

    subprocess.run(["git", "init", "-q", "--bare", d / "origen"], env=env, check=True)
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", str(d / "origen"))
    commit()

    def rechaza(nombre: str, texto: str, r: subprocess.CompletedProcess) -> None:
        ver(f"publicar: {nombre}", r.returncode == 1 and texto in r.stderr and not (d / "gh.txt").exists(), r)

    rechaza("no con el CHANGELOG en preparación", "en preparación", orden("preparar"))
    (repo / "CHANGELOG.md").write_text(cambios.format(""))
    rechaza("no con cambios sin commit", "sin commit", orden("preparar"))
    (repo / "nota.txt").write_text("algo SECRETÍSIMO".replace("Í", "í"))
    commit()
    rechaza("no con palabras prohibidas", "no pueden publicarse", orden("preparar"))
    (repo / "nota.txt").unlink()
    commit()
    rechaza("no con la CI en rojo", "CI", orden("preparar", CI_FALSA="failure"))
    git("push", "-q", "origin", "HEAD:refs/tags/v1.1.0")
    rechaza("no si la etiqueta ya existe", "etiqueta", orden("preparar"))
    git("push", "-q", "origin", ":refs/tags/v1.1.0")
    rechaza("no con una clave que no es la de lib/firmantes", "otra clave", orden("preparar", TS_FIRMA=str(OTRA)))
    rechaza("beta, no sin preparar", "Falta prepararla", orden("beta"))
    r = orden("preparar")
    ver("publicar: preparar deja el zip, la firma y las notas", r.returncode == 0
        and (repo / "dist/notas-1.1.0.md").read_text().strip() == "- **Algo nuevo**", r)
    rechaza("estable, no sin publicar", "no está publicada", orden("estable", "1.1.0"))
    r = orden("beta")
    hecho = (d / "gh.txt").read_text() if (d / "gh.txt").exists() else ""
    shutil.copytree(repo / "dist", d / "subido")
    ver("publicar: sale como beta", r.returncode == 0 and "release create v1.1.0" in hecho and "--prerelease" in hecho, (r, hecho))
    buena = (d / "subido/termstudy-1.1.0.zip").read_bytes()
    (d / "subido/termstudy-1.1.0.zip").write_bytes(buena + b"x")
    r = orden("estable", "1.1.0")
    ver("publicar: estable, no si lo que hay en GitHub no lleva la firma", r.returncode == 1 and "La firma" in r.stderr
        and "release edit" not in (d / "gh.txt").read_text(), r)
    (d / "subido/termstudy-1.1.0.zip").write_bytes(buena)
    r = orden("estable", "1.1.0")
    ver("publicar: y después, para todos", r.returncode == 0
        and "release edit v1.1.0 --prerelease=false --latest" in (d / "gh.txt").read_text(), r)

    # Lo que publica el guion es lo que ts-actualizar acepta.
    e = nuevo()
    (repo / "install.sh").write_text(GUION % ("1.1.0", ""))
    commit()
    (d / "publicada").unlink()
    r = orden("preparar")
    publicar("1.1.0", (repo / "dist/termstudy-1.1.0.zip").read_bytes(),
             firma=(repo / "dist/termstudy-1.1.0.zip.sig").read_bytes())
    r2 = e.orden("instalar", "--aqui")
    ver("publicar: ts-actualizar instala lo publicado", r2.returncode == 0 and e.version() == "1.1.0", (r, r2))


def funciones() -> None:
    """Funciones sueltas de install.sh, sin instalar nada."""
    def bash(home: Path, guion: str) -> subprocess.CompletedProcess:
        carga = (f'eval "$(sed -e \'s|^main "$@"$||\' -e \'s|^DIR=.*|DIR={RAIZ}|\' {RAIZ}/install.sh)"\n')
        return subprocess.run(["bash", "-c", carga + 'mkdir -p "$DATOS"\n' + guion],
                              env={**os.environ, "HOME": str(home)}, capture_output=True, text=True, check=False)

    def perfil(home: Path, nombre: str) -> Path:
        d = home / f"mis perfiles/{nombre}"
        d.mkdir(parents=True)
        (d / "perfil.toml").write_text(f'nombre = "{nombre}"\n')
        return d

    home = Path(tempfile.mkdtemp(dir=TEMPORAL, prefix="con espacio "))
    datos = home / ".local/share/termstudy/datos"
    a, b = perfil(home, "a"), perfil(home, "b")
    r = bash(home, f'PERFIL="{a}"; guardar_perfil; ACTUALIZAR=1; PERFIL=""; elegir_perfil; echo "$PERFIL"')
    ver("la copia del perfil, y al actualizar se usa esa", r.returncode == 0
        and r.stdout.strip() == str(datos / "perfil-instalado"), r)
    (b / "encargo.md").touch(0o000)
    r = bash(home, f'PERFIL="{b}"; guardar_perfil; ACTUALIZAR=1; PERFIL=""; elegir_perfil; echo "$PERFIL"')
    ver("si el perfil nuevo no se puede copiar, no se vuelve al de antes", r.returncode == 0
        and r.stdout.splitlines()[-1] == str(b) and not (datos / "perfil-instalado").exists(), r)
    a.chmod(0o555)
    r = bash(home, f'PERFIL="{a}"; guardar_perfil; guardar_perfil; echo bien')
    ver("un perfil de solo lectura no estorba", r.stdout.strip() == "bien"
        and (datos / "perfil-instalado/perfil.toml").exists() and not (datos / ".perfil-instalado.vieja").exists(), r)
    a.chmod(0o755)
    (datos / "perfil-instalado").rename(datos / ".perfil-instalado.vieja")
    shutil.copytree(a, datos / ".perfil-instalado.nueva")
    (datos / ".perfil-instalado.nueva/perfil.toml").write_text('nombre = "recién puesto"\n')
    r = bash(home, 'cp -r "$DATOS" "$HOME/aparte"; DATOS="$HOME/aparte"; PERFIL_COPIA="$DATOS/perfil-instalado"; '
                   'ACTUALIZAR=1; elegir_perfil; cat "$PERFIL/perfil.toml"')
    ver("… ni deja la de antes si la nueva ya estaba", "recién puesto" in r.stdout, r)
    shutil.rmtree(datos / ".perfil-instalado.nueva")
    shutil.rmtree(a)
    r = bash(home, 'elegir_perfil; cat "$PERFIL/perfil.toml"')
    ver("un corte al cambiar la copia del perfil no la pierde", r.returncode == 0 and 'nombre = "a"' in r.stdout, r)

    bueno = hashlib.sha256(b"bueno").hexdigest()
    (home / "cache").mkdir()
    (home / "cache" / bueno).write_bytes(b"bue")
    (home / "origen").write_bytes(b"bueno")
    r = bash(home, f'TS_DESCARGAS="$HOME/cache"; descargar "file://${{HOME// /%20}}/origen" "$HOME/salida" {bueno} && cat "$HOME/salida"')
    ver("una descarga guardada a medias no se usa", r.stdout == "bueno"
        and (home / "cache" / bueno).read_bytes() == b"bueno", r)


# ── Con el instalador de verdad ─────────────────────────────────────────

def paquete_real(version: str, romper: bool = False) -> bytes:
    """El zip de esta copia de trabajo (lo que sabe git), con otra versión."""
    lista = subprocess.run(["git", "-C", RAIZ, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           capture_output=True, check=True).stdout.decode().split("\0")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in filter(None, lista):
            f = RAIZ / rel
            if not f.is_file():
                continue
            datos = f.read_bytes()
            if rel == "install.sh":
                texto = datos.decode()
                actual = texto.split('\nVERSION="', 1)[1].split('"', 1)[0]
                texto = texto.replace(f'\nVERSION="{actual}"', f'\nVERSION="{version}"', 1)
                if romper:
                    # Casi al final: ya ha cambiado programas, configuración, la base y el Gestor.
                    assert "\npaso_lanzador() {\n" in texto
                    texto = texto.replace("\npaso_lanzador() {\n", """
paso_lanzador() {
    if con_terminal; then echo otro > "$OPT/zellij"; echo otro > "$DATOS/descargado/zellij"; fi
    fallo "a propósito"
""", 1)
                datos = texto.encode()
            info = zipfile.ZipInfo(f"termstudy/{rel}")
            info.create_system, info.compress_type = 3, zipfile.ZIP_DEFLATED
            info.external_attr = (0o100755 if os.access(f, os.X_OK) else 0o100644) << 16
            z.writestr(info, datos)
    return b.getvalue()


def reales(home: Path) -> None:
    if home.resolve() == Path.home().resolve():
        sys.exit("Eso es tu HOME de verdad: usa uno de pruebas.")
    e = Estudio(home)
    de_antes = e.version()
    confiar(e.ts)
    firmantes = (e.ts / "lib/firmantes").read_text()

    # Lo de la persona: apuntes, progreso, conversaciones, tema y fondo.
    suyos = {home / "Estudio/Historia/apuntes.md": "# Los míos\n",
             e.datos / "repasador/tarjetas.json": '{"a": 3}\n',
             e.datos / "fondo.json": '{"apagado": true}\n',
             e.datos / "asignaturas-ocultas.txt": "Latín\n",
             e.ts / "claude/projects/x/charla.jsonl": '{"hola": 1}\n'}
    for f, texto in suyos.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texto)
    suyos = [*suyos, *(f for f in (e.datos / "tema", e.datos / "perfil.env", e.datos / "panel.json") if f.exists())]
    antes = huella(*suyos)

    # Sin internet: lo que la versión nueva no cambia no se descarga otra vez.
    sin_curl = TEMPORAL / "sin-curl"
    sin_curl.mkdir()
    (sin_curl / "curl").write_text("#!/bin/sh\nexit 6\n")
    (sin_curl / "curl").chmod(0o755)

    def gestor() -> list[str]:
        """Versiones del Gestor que Claude Code tiene instaladas (terminal y app)."""
        return sorted({v for f in (e.ts / "claude/plugins/installed_plugins.json",
                                   home / ".claude/plugins/installed_plugins.json") if f.exists()
                       for p in json.loads(f.read_text())["plugins"].values() for v in [p[0]["version"].split("+")[0]]})

    # El perfil tiene cambios a medio hacer; después, su carpeta desaparece.
    origen = Path((e.datos / "perfil-origen").read_text().strip())
    copia = e.datos / "perfil-instalado"
    ver("la instalación guardó el perfil", (copia / "perfil.toml").read_bytes() == (origen / "perfil.toml").read_bytes())
    apartado = origen.with_name("perfil-apartado")
    a_medida = origen.name != "inicial"
    suyo = (origen / "perfil.toml").read_text()
    if a_medida:
        lineas = ['nombre = "borrador"' if x.startswith("nombre = ") else x for x in suyo.splitlines()]
        (origen / "perfil.toml").write_text("\n".join(lineas) + "\n")

    def actualiza(version: str, romper: bool) -> subprocess.CompletedProcess:
        limpiar()
        publicar(version, paquete_real(version, romper))
        (e.ts / "lib/firmantes").write_text(firmantes)   # el instalador pone la del repositorio
        r = e.orden("instalar", "--aqui", ruta=f"{sin_curl}:")
        if r.returncode and not romper:
            print((e.ts / "cache/actualizar.log").read_text()[-2500:])
        return r

    r = actualiza("99.0.0", False)
    ver(f"de la {de_antes} a la 99.0.0 con el instalador de verdad", r.returncode == 0 and e.version() == "99.0.0", r)
    ver("lo de la persona sigue idéntico", huella(*suyos) == antes,
        {k for k in antes if huella(*suyos).get(k) != antes[k]})
    ver("el Gestor es el de la 99.0.0", gestor() == ["99.0.0"], gestor())
    if a_medida:
        (origen / "perfil.toml").write_text(suyo)
        origen.rename(apartado)
    programas = huella(e.ts / "opt")
    r = actualiza("99.0.1", True)
    ver("al volver, los programas y el Gestor son los de la 99.0.0",
        huella(e.ts / "opt") == programas and gestor() == ["99.0.0"], gestor())
    ver("una que falla a mitad deja la 99.0.0", r.returncode == 1 and "la que tenías" in r.stderr
        and e.version() == "99.0.0" and 'VERSION="99.0.0"' in (e.ts / "base/install.sh").read_text(), r)
    ver("y lo de la persona sigue idéntico", huella(*suyos) == antes,
        {k for k in antes if huella(*suyos).get(k) != antes[k]})
    # La misma versión rota, instalada a mano.
    a_mano = TEMPORAL / "a-mano"
    with zipfile.ZipFile(io.BytesIO(paquete_real("99.0.1", romper=True))) as z:
        z.extractall(a_mano)
    r = subprocess.run(["bash", a_mano / "termstudy/install.sh", "--prueba"],
                       env={"TS_DESCARGAS": str(TEMPORAL / "descargas"), **os.environ, "HOME": str(home)},
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    notada = e.estado()["fase"]
    r2 = e.orden("volver", "--aqui", ruta=f"{sin_curl}:")
    ver("rota a mano: se nota y «volver» deja lo anterior", r.returncode == 1 and notada == "a-medias"
        and r2.returncode == 0 and e.version() == "99.0.0" and gestor() == ["99.0.0"]
        and huella(*suyos) == antes, (r.stderr[-300:], notada, r2, e.version(), gestor()))
    if not a_medida:
        r = subprocess.run(["bash", RAIZ / "install.sh", "--prueba"], env={**os.environ, "HOME": str(home)},
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
        ver("con el neutro, instalar a mano después usa el de esta versión y no avisa de nada",
            r.returncode == 0 and "ya no está" not in r.stdout
            and (e.datos / "perfil-origen").read_text().strip() == str(RAIZ / "perfiles/inicial"), r.stdout[:600])
    if a_medida:
        ver("con la carpeta del perfil borrada, el perfil sigue (y se recuerda dónde estaba)",
            (e.datos / "perfil-origen").read_text().strip() == str(origen))
        # Sin carpeta ni copia, a mano: se para en vez de poner el neutro.
        copia.rename(copia.with_name("apartada"))
        r = subprocess.run(["bash", RAIZ / "install.sh", "--prueba"], env={**os.environ, "HOME": str(home)},
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
        ver("sin carpeta ni copia, el instalador se para", r.returncode == 1 and "No encuentro tu perfil" in r.stderr
            and huella(*suyos) == antes, r)
        copia.with_name("apartada").rename(copia)
        apartado.rename(origen)


PARTES = {"nucleo": rapidas, "persona": con_la_persona, "al-acabar": al_acabar, "funciones": funciones,
          "publicar": publicacion}

if __name__ == "__main__":
    inicio = time.monotonic()
    try:
        if sys.argv[1:2] == ["--instalado"]:
            reales(Path(sys.argv[2]))
        elif sys.argv[1:2] == ["--parte"]:
            PARTES[sys.argv[2]]()
        else:
            # Cada parte, en su proceso y con su servidor: no dependen unas de otras.
            en_marcha = [subprocess.Popen([sys.executable, "-I", __file__, "--parte", p], stdout=subprocess.PIPE,
                                          stderr=subprocess.STDOUT, text=True) for p in PARTES]
            for p in en_marcha:
                print(p.communicate()[0], end="")
                fallos += p.returncode != 0
    finally:
        shutil.rmtree(TEMPORAL, ignore_errors=True)
    if sys.argv[1:2] != ["--parte"]:
        print(f"\n{'✗ con fallos' if fallos else '✓ todo bien'} ({time.monotonic() - inicio:.0f} s)")
    sys.exit(1 if fallos else 0)
