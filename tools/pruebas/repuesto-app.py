#!/usr/bin/env python3
"""Procesos «de repuesto» de la app, con Claude Code de verdad y sin la app.

    python3 -I tools/pruebas/repuesto-app.py

Hace lo que hace la app de escritorio: arranca Claude Code en una carpeta
temporal (~/.claude/spares/…, `--await-claim`), le da después la de la sesión
(`claim_session`) y manda un mensaje. Una API falsa en local recibe lo que vería
el modelo: dentro de ~/Estudio, la persona, el estilo y las skills, y el puntero
de la sesión en su sitio; fuera, nada. Sin red, sin cuenta y sin gastar.

Necesita TermStudy instalado para la app en $HOME (`install.sh --prueba
--superficie app`), que tiene que ser un HOME de pruebas. El claude es $CLAUDE o,
si no, ~/.local/bin/claude. `claim_session` es interno de Claude Code: si una
versión nueva lo cambia, esto falla en «claim».
"""

import http.server
import json
import os
import pwd
import queue
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path.home()
CLAUDE = os.environ.get("CLAUDE") or str(HOME / ".local/bin/claude")
SESIONES = HOME / ".local/share/termstudy/datos/sesiones"
ESPERA = 20

# (carpeta de la sesión, ¿repuesto?, ¿es del Estudio?, su puntero)
CASOS = [
    ("Estudio", True, True, "_general.txt"),
    ("Estudio/Mates", True, True, "Mates.txt"),
    ("Estudio/Bio", False, True, "Bio.txt"),
    ("Documentos", True, False, None),
]


class Sesion:
    """Un Claude Code como el que arranca la app, con su API falsa."""

    def __init__(self, carpeta: Path, repuesto: bool, sesion: str):
        self.peticiones: list[str] = []
        peticiones = self.peticiones

        class Api(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                cuerpo = self.rfile.read(int(self.headers.get("content-length") or 0)).decode()
                if "/messages" in self.path and "count_tokens" not in self.path:
                    peticiones.append(cuerpo)
                self.send_response(400)
                self.send_header("content-type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"type":"error","error":{"type":"invalid_request_error","message":"prueba"}}')

            def do_GET(self):
                self.send_response(404)
                self.end_headers()

            def log_message(self, *_):
                pass

        self.api = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Api)
        threading.Thread(target=self.api.serve_forever, daemon=True).start()
        entorno = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "BUN_"))}
        entorno.update(CLAUDE_CODE_ENTRYPOINT="claude-desktop", CLAUDE_CODE_HOST_SESSION_ID=sesion,
                       CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", ANTHROPIC_API_KEY="de-prueba",
                       ANTHROPIC_BASE_URL=f"http://127.0.0.1:{self.api.server_port}")
        self.proceso = subprocess.Popen(
            [CLAUDE, "--output-format", "stream-json", "--input-format", "stream-json", "--verbose",
             "--setting-sources=user,project,local", *(["--await-claim"] if repuesto else [])],
            cwd=carpeta, env=entorno, text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.salida: queue.Queue[str] = queue.Queue()
        threading.Thread(target=lambda: [self.salida.put(x) for x in self.proceso.stdout], daemon=True).start()

    def escribir(self, mensaje: dict) -> None:
        self.proceso.stdin.write(json.dumps(mensaje) + "\n")
        self.proceso.stdin.flush()

    def pedir(self, id_: str, peticion: dict) -> None:
        self.escribir({"type": "control_request", "request_id": id_, "request": peticion})
        fin = time.monotonic() + ESPERA
        while time.monotonic() < fin:
            try:
                m = json.loads(self.salida.get(timeout=1))
            except queue.Empty:
                continue
            if m.get("type") == "control_response" and m["response"].get("request_id") == id_:
                assert m["response"]["subtype"] == "success", f"{peticion['subtype']}: {m['response'].get('error')}"
                return
        raise AssertionError(f"{peticion['subtype']}: sin respuesta")

    def mensaje(self, texto: str) -> str:
        """Lo que recibe el modelo con ese mensaje."""
        self.escribir({"type": "user", "message": {"role": "user", "content": texto},
                       "parent_tool_use_id": None, "session_id": ""})
        fin = time.monotonic() + ESPERA
        while time.monotonic() < fin:
            for p in list(self.peticiones):
                if json.loads(p).get("tools"):  # la conversación, no un título
                    return p
            time.sleep(0.1)
        raise AssertionError("el mensaje no llegó a la API")

    def cerrar(self) -> None:
        self.proceso.stdin.close()
        try:
            self.proceso.wait(5)
        except subprocess.TimeoutExpired:
            self.proceso.kill()
            self.proceso.wait()
        self.api.shutdown()


def probar(caso) -> list[str]:
    nombre, repuesto, dentro, puntero = caso
    carpeta = HOME / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    id_ = "local_" + nombre.replace("/", "-")
    arranque = carpeta
    if repuesto:
        arranque = HOME / f".claude/spares/spare-{os.getpid()}-{carpeta.name}"
        arranque.mkdir(parents=True)
    s = Sesion(arranque, repuesto, id_)
    fallos = []
    try:
        s.pedir("1", {"subtype": "initialize"})
        if repuesto:
            s.pedir("2", {"subtype": "claim_session", "cwd": str(carpeta), "include_initialize": True,
                          "workspace_trust": {"accepted": True, "directory": str(carpeta)}})
        visto = s.mensaje("hola")
        for que, hay in (("skills", "- termstudy-estudio:" in visto), ("estilo", "Output Style" in visto),
                         ("persona", "~/Estudio" in visto)):
            if hay != dentro:
                fallos.append(f"{que}: {'falta' if dentro else 'sale fuera del Estudio'}")
        if puntero:
            fin = time.monotonic() + 3
            while not (SESIONES / puntero).exists() and time.monotonic() < fin:
                time.sleep(0.1)
            texto = (SESIONES / puntero).read_text() if (SESIONES / puntero).exists() else ""
            if texto.split("\t")[0] != id_:
                fallos.append(f"puntero {puntero}: {texto!r}")
        elif any(f.read_text().startswith(id_ + "\t") for f in SESIONES.glob("*.txt")):
            fallos.append("deja puntero fuera del Estudio")
    except AssertionError as e:
        fallos.append(str(e))
    finally:
        s.cerrar()
    return fallos


def main() -> int:
    if HOME == Path(pwd.getpwuid(os.getuid()).pw_dir):
        print("Solo con un HOME de pruebas", file=sys.stderr)
        return 2
    with ThreadPoolExecutor() as hilos:
        resultados = list(hilos.map(probar, CASOS))
    for (nombre, repuesto, _, _), fallos in zip(CASOS, resultados):
        print(f"{'✗' if fallos else '✓'} ~/{nombre} ({'repuesto' if repuesto else 'en frío'})", *fallos, sep="\n    ")
    return 1 if any(resultados) else 0


if __name__ == "__main__":
    sys.exit(main())
