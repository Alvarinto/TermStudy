"""TermStudy · desinstalador para Windows (Configuración → Aplicaciones →
TermStudy → Desinstalar, o a mano con el Python del Estudio).

  python desinstalar.py [--todo] [--si]   (--si: sin preguntas ni ventanas)

Quita lo que apunta el manifiesto: el acceso del menú Inicio, el menú
contextual, la entrada de Aplicaciones, las fuentes y los programas del
Estudio. NUNCA toca ~/Estudio (tus apuntes). Tus datos del Estudio
(conversaciones con Claude, progreso del Repaso, tu perfil) se quedan, salvo
con --todo, que los manda a la Papelera de reciclaje. Claude Code se queda
(puede que lo uses fuera del Estudio).

Se ejecuta desde una copia temporal: la carpeta del Estudio (donde vive este
archivo y el Python que lo ejecuta) no se puede borrar mientras se usa.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOME = Path.home()
TS = HOME / ".local/share/termstudy"
MANIFIESTO = TS / "datos" / "manifiesto.txt"


def preguntar(texto: str) -> bool:
    """Ventanita de sí/no (tkinter); si no hay ventanas, por la consola."""
    try:
        import tkinter as tk
        from tkinter import messagebox
        r = tk.Tk()
        r.withdraw()
        r.attributes("-topmost", True)
        si = messagebox.askyesno("Desinstalar TermStudy", texto, parent=r)
        r.destroy()
        return bool(si)
    except Exception:  # noqa: BLE001
        return input(texto + " [s/N] ").strip().lower().startswith("s")


def avisar(texto: str, ventana: bool = True) -> None:
    print(texto)
    if not ventana:
        return
    try:
        import tkinter as tk
        from tkinter import messagebox
        r = tk.Tk()
        r.withdraw()
        messagebox.showinfo("Desinstalar TermStudy", texto, parent=r)
        r.destroy()
    except Exception:  # noqa: BLE001
        pass


def quitar_registro(clave: str) -> None:
    import winreg
    ruta = clave.removeprefix("HKCU\\")
    if "\\CurrentVersion\\Fonts\\" in ruta:   # un valor (una fuente), no una clave
        carpeta, valor = ruta.rsplit("\\", 1)
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, carpeta, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, valor)
        except OSError:
            pass
        return

    def borrar(r: str) -> None:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r) as k:
                hijas = []
                i = 0
                while True:
                    try:
                        hijas.append(winreg.EnumKey(k, i))
                        i += 1
                    except OSError:
                        break
            for h in hijas:
                borrar(f"{r}\\{h}")
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, r)
        except OSError:
            pass

    borrar(ruta)


def esperar_a(pid: int) -> None:
    """Hasta que acabe el proceso pid (como mucho 30 s)."""
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x00100000, False, pid)   # SYNCHRONIZE
    if h:
        k.WaitForSingleObject(h, 30000)
        k.CloseHandle(h)
    time.sleep(0.5)


def main() -> int:
    args = sys.argv[1:]
    # La consola de Windows no siempre es UTF-8 (cp1252 no tiene «✓»).
    for flujo in (sys.stdout, sys.stderr):
        if flujo is not None:
            flujo.reconfigure(encoding="utf-8", errors="replace")
    # Desde una copia temporal (ver arriba).
    if "--copia" not in args:
        tmp = Path(tempfile.mkdtemp(prefix="termstudy-desinstalar-"))
        py = tmp / "python"
        shutil.copytree(Path(sys.executable).parent, py)
        shutil.copy2(__file__, tmp / "desinstalar.py")
        # Este Python (el del Estudio) tiene sus archivos abiertos mientras
        # viva: la copia espera a que salga antes de quitar nada.
        subprocess.Popen([str(py / "python.exe"), "-X", "utf8", str(tmp / "desinstalar.py"),
                          "--copia", str(os.getpid()), *args])
        return 0
    esperar_a(int(args[args.index("--copia") + 1]))
    todo = "--todo" in args
    if not MANIFIESTO.is_file():
        avisar("No encuentro una instalación de TermStudy.", ventana="--si" not in args)
        return 1
    if "--si" not in args and not preguntar(
            "¿Desinstalar TermStudy?\n\nTus apuntes (carpeta Estudio) no se tocan. "
            + ("Tus conversaciones con Claude y tu progreso del Repaso irán a la Papelera."
               if todo else "Tus datos del Estudio se quedan, por si vuelves a instalarlo.")):
        print("No se ha tocado nada.")
        return 0

    zellij = TS / "opt" / "zellij.exe"
    if zellij.is_file():
        subprocess.run([str(zellij), "kill-session", "estudio"], capture_output=True, check=False)
        subprocess.run([str(zellij), "delete-session", "estudio"], capture_output=True, check=False)
    claude = HOME / ".local" / "bin" / "claude.exe"
    if claude.is_file():
        env = {**os.environ, "CLAUDE_CONFIG_DIR": str(TS / "claude")}
        subprocess.run([str(claude), "plugin", "uninstall", "termstudy@termstudy"], env=env,
                       capture_output=True, check=False)
        subprocess.run([str(claude), "plugin", "marketplace", "remove", "termstudy"], env=env,
                       capture_output=True, check=False)

    quitados = 0
    for linea in reversed(MANIFIESTO.read_text(encoding="utf-8").splitlines()):
        if linea.startswith("HKCU\\"):
            quitar_registro(linea)
            quitados += 1
            continue
        ruta = Path(linea)
        if not linea or HOME not in ruta.parents or ruta == HOME / "Estudio" \
                or (HOME / "Estudio") in ruta.parents and ruta.suffix != ".md":
            continue
        try:
            if ruta.is_dir():
                shutil.rmtree(ruta, ignore_errors=True)
            elif ruta.exists():
                ruta.unlink()
            quitados += 1
        except OSError:
            pass
    # Lo que se genera solo no es de nadie.
    for d in ("cache", "estado", "config", "opt", "bin", "lib", "base"):
        shutil.rmtree(TS / d, ignore_errors=True)
    MANIFIESTO.unlink(missing_ok=True)
    print(f"✓ {quitados} cosas quitadas")

    if todo:
        try:
            from send2trash import send2trash
            send2trash(str(TS))
            print("✓ tus datos del Estudio, en la Papelera de reciclaje")
        except Exception:  # noqa: BLE001
            print(f"• no he podido mandarlos a la Papelera: siguen en {TS}")
    avisar("TermStudy se ha desinstalado. Tus apuntes siguen en tu carpeta Estudio."
           + ("" if todo else f"\nTus datos del Estudio siguen en {TS}."),
           ventana="--si" not in args)   # --si: sin preguntas ni ventanas
    time.sleep(0.5)
    return 0


if __name__ == "__main__":
    sys.exit(main())
