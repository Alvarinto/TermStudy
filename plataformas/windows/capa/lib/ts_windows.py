"""TermStudy en Windows · lo común de los programas del Estudio (bin/).

En Windows no hay bash: los programas que en Linux son scripts de bash aquí
son de Python (los de esta capa, con el mismo nombre) y comparten esto. Todo
vive en ~/.local/share/termstudy, con la misma estructura que en Linux, así el
resto del Estudio (repasar, ts-tema, ts-layout, el mod…) no cambia.

Sin señales POSIX ni systemd: lo que en Linux se lanza con `systemd-run` aquí
es un proceso desligado (`lanzar_aparte`), y el visor de apuntes se pide por
archivo (ts-leer deja el pedido, ts-apuntes lo recoge).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
TS = Path(os.environ.get("TERMSTUDY") or HOME / ".local/share/termstudy")
ESTUDIO = HOME / "Estudio"
BIN = TS / "bin"
OPT = TS / "opt"
DATOS = TS / "datos"
CONFIG = TS / "config"
CACHE = TS / "cache"
PYTHON = OPT / "python" / "python.exe"
VISOR = CACHE / "visor"          # pedidos al visor de 📚 Apuntes

# DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP: no muere con la sesión de Zellij.
DESLIGADO = 0x00000008 | 0x00000200
CREATE_NEW_CONSOLE = 0x00000010
SIN_VENTANA = 0x08000000         # CREATE_NO_WINDOW


def python() -> str:
    return str(PYTHON if PYTHON.is_file() else Path(sys.executable))


def limpiar_claude(v: dict | os._Environ) -> None:
    """Fuera lo que Claude Code pone a lo que lanza. Si el Estudio se abre
    desde una sesión de Claude (ts-perfil reiniciar, ts-perfil instalar), el
    Claude nuevo se creería una sesión hija y no guardaría las conversaciones
    (CLAUDE_CODE_CHILD_SESSION), y el inspector de Bun heredado (BUN_INSPECT)
    hace que cualquier «claude» salga con EADDRINUSE. Se quedan las
    CLAUDE_CODE_USE_* (el proveedor que haya elegido la persona)."""
    for k in [k for k in v if k.startswith("BUN_INSPECT")]:
        del v[k]
    if "CLAUDECODE" not in v:
        return
    for k in [k for k in v if k in ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT")
              or (k.startswith("CLAUDE_CODE_") and not k.startswith("CLAUDE_CODE_USE_"))]:
        del v[k]


def preparar_entorno() -> None:
    """Las variables del Estudio (las pone ts-ventana; así también valen los
    programas que se lanzan desde fuera, como «Preguntar a Claude»)."""
    v = os.environ
    limpiar_claude(v)
    v["TERMSTUDY"] = str(TS)
    v["CLAUDE_CONFIG_DIR"] = str(TS / "claude")
    v["ZELLIJ_CONFIG_DIR"] = str(CONFIG / "zellij")
    v["YAZI_CONFIG_HOME"] = str(CONFIG / "yazi")
    v["STARSHIP_CONFIG"] = str(CONFIG / "starship.toml")
    v["STARSHIP_CACHE"] = str(CACHE / "starship")
    v["RIO_CONFIG_HOME"] = str(CONFIG / "rio")
    v["PYTHONUTF8"] = "1"
    v["PYTHONIOENCODING"] = "utf-8"
    v.setdefault("EDITOR", "notepad")
    rutas = [str(BIN), str(OPT), str(PYTHON.parent), str(PYTHON.parent / "Scripts"),
             str(HOME / ".local" / "bin")]
    actuales = v.get("PATH", "").split(os.pathsep)
    # Poppler (pdftoppm, para los PDF), al final: sus DLL no tapan las de nadie.
    poppler = str(OPT / "poppler" / "bin")
    v["PATH"] = os.pathsep.join([r for r in rutas if r not in actuales] + actuales
                                + ([] if poppler in actuales else [poppler]))


def estudio(programa: str, *args: str) -> list[str]:
    """La orden para un programa del Estudio (scripts de Python sin extensión)."""
    return [python(), str(BIN / programa), *args]


def zellij(*args: str, timeout: float = 10) -> subprocess.CompletedProcess:
    try:
        return subprocess.run([str(OPT / "zellij.exe"), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        return subprocess.CompletedProcess(args, 1, "", "")


def lanzar_aparte(orden: list[str]) -> None:
    """Un proceso que sobrevive a la sesión (lo que en Linux hace systemd-run)."""
    subprocess.Popen(orden, creationflags=DESLIGADO, close_fds=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def esperar_tamano() -> None:
    """Al arrancar la sesión, un panel puede no tener tamaño todavía."""
    for _ in range(100):
        try:
            if os.get_terminal_size().columns > 0:
                return
        except OSError:
            pass
        time.sleep(0.3)


def escribir(ruta: Path, texto: str) -> None:
    """Escritura atómica (quien lee nunca ve el archivo a medias)."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(f"{ruta.name}.{os.getpid()}.tmp")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, ruta)


def leer(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def claude() -> str | None:
    """El Claude Code de verdad (claude.exe del instalador oficial)."""
    return shutil.which("claude")


def pestanas() -> list[str]:
    """Las pestañas de la sesión, sin las marcas ⏳/✅."""
    salida = zellij("action", "query-tab-names").stdout
    return [l.rstrip().removesuffix(" ⏳").removesuffix(" ✅") for l in salida.splitlines() if l.strip()]
