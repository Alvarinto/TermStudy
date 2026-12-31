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

    def orden(self, *args: str, api: str = API) -> subprocess.CompletedProcess:
        env = {**os.environ, "HOME": str(self.home), "TS_ACTUALIZAR_API": api, "TS_ACTUALIZAR_PRUEBA": "1"}
        env.pop("TERMSTUDY", None)
        return subprocess.run([sys.executable, str(self.ts / "bin/ts-actualizar"), *args],
                              env=env, capture_output=True, text=True, check=False)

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
        nueva == {"version": "1.10.0", "beta": False, "notas": "Novedades de la 1.10.0"}, nueva)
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
    ver("la anterior queda guardada", 'VERSION="1.0.0"' in (e.ts / "base-anterior/install.sh").read_text())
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

    # Se apaga el ordenador justo después de cambiar la base.
    e = nuevo()
    publicar("1.1.0", paquete("1.1.0"))
    shutil.copytree(e.ts / "base", e.ts / "base-anterior")
    (e.ts / "base/install.sh").write_text(GUION % ("1.1.0", ""))
    (e.datos / "actualizacion.json").write_text('{"fase": "instalando", "version": "1.1.0"}')
    ver("una cortada se nota", e.estado()["fase"] == "a-medias", e.estado())
    r = e.orden("instalar", "--aqui")
    ver("repetirla no pierde la versión anterior", r.returncode == 0 and e.version() == "1.1.0"
        and 'VERSION="1.0.0"' in (e.ts / "base-anterior/install.sh").read_text(), r)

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
    ver("dos a la vez: la segunda no hace nada", r.returncode == r2.returncode == 1 and "Ya hay" in r.stderr
        and "Ya hay" in r2.stderr and e.version() == "1.0.0", (r, r2))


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
                    # Ya ha cambiado programas, configuración y la base.
                    assert "\npaso_mod() {\n" in texto
                    texto = texto.replace("\npaso_mod() {\n", '\npaso_mod() {\n    fallo "a propósito"\n', 1)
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

    # El perfil venía de una carpeta que ya no está, y hay un borrador a medias.
    origen = Path((e.datos / "perfil-origen").read_text().strip())
    copia = e.datos / "perfil-instalado"
    ver("la instalación guardó el perfil", (copia / "perfil.toml").read_bytes() == (origen / "perfil.toml").read_bytes())
    apartado = origen.with_name("perfil-apartado")
    a_medida = origen.name != "inicial"
    if a_medida:
        origen.rename(apartado)

    def actualiza(version: str, romper: bool) -> subprocess.CompletedProcess:
        limpiar()
        publicar(version, paquete_real(version, romper))
        (e.ts / "lib/firmantes").write_text(firmantes)   # el instalador pone la del repositorio
        r = e.orden("instalar", "--aqui")
        if r.returncode:
            print((e.ts / "cache/actualizar.log").read_text()[-2500:])
        return r

    r = actualiza("99.0.0", False)
    ver(f"de la {de_antes} a la 99.0.0 con el instalador de verdad", r.returncode == 0 and e.version() == "99.0.0", r)
    ver("lo de la persona sigue idéntico", huella(*suyos) == antes,
        {k for k in antes if huella(*suyos).get(k) != antes[k]})
    r = actualiza("99.0.1", True)
    ver("una que falla a mitad deja la 99.0.0", r.returncode == 1 and "la que tenías" in r.stderr
        and e.version() == "99.0.0" and 'VERSION="99.0.0"' in (e.ts / "base/install.sh").read_text(), r)
    ver("y lo de la persona sigue idéntico", huella(*suyos) == antes,
        {k for k in antes if huella(*suyos).get(k) != antes[k]})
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


if __name__ == "__main__":
    inicio = time.monotonic()
    try:
        if sys.argv[1:2] == ["--instalado"]:
            reales(Path(sys.argv[2]))
        else:
            rapidas()
    finally:
        shutil.rmtree(TEMPORAL, ignore_errors=True)
    print(f"\n{'✗ ' + str(fallos) + ' fallos' if fallos else '✓ todo bien'} ({time.monotonic() - inicio:.0f} s)")
    sys.exit(1 if fallos else 0)
