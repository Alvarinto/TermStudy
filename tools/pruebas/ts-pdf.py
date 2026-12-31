"""El PDF se abre con el visor que la persona tenga por defecto, y la ayuda lo
llama por su nombre. Con programas falsos y un HOME temporal: no abre nada.

  python3 tools/perfil.py preparar perfiles/inicial <carpeta>
  python3 -I tools/pruebas/ts-pdf.py <carpeta>
"""
import importlib.machinery, importlib.util, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ESC = Path(sys.argv[1]).resolve()
tmp = Path(tempfile.mkdtemp())
home, falsos, registro = tmp / "home", tmp / "falsos", tmp / "registro"
ts = home / ".local/share/termstudy"
for d in ("lib", "bin"):
    shutil.copytree(ESC / d, ts / d)
for f in (ESC / "envolturas").iterdir():
    shutil.copy(f, ts / "bin")
(ts / "datos").mkdir()
falsos.mkdir()
for f in (ts / "bin").iterdir():
    f.chmod(0o755)
for nombre in ("okular", "xdg-open"):
    (falsos / nombre).write_text(f'#!/bin/sh\necho "{nombre} $1" >> "{registro}"\n')
(falsos / "xdg-mime").write_text(f'#!/bin/sh\ncat "{tmp}/defecto" 2>/dev/null\n')
for f in falsos.iterdir():
    f.chmod(0o755)
pdf = home / "Mi tema.pdf"
pdf.write_bytes(b"%PDF-1.4")
entorno = {"HOME": str(home), "PATH": f"{ts / 'bin'}:{falsos}:/usr/bin:/bin", "LANG": "C.UTF-8",
           "XDG_RUNTIME_DIR": str(tmp), "XDG_CURRENT_DESKTOP": "KDE"}


def abrir(defecto: str, guardado: str | None, *opciones: str) -> str:
    (tmp / "defecto").write_text(defecto)
    visor = ts / "datos/visor-pdf"
    visor.unlink(missing_ok=True)
    if guardado:
        visor.write_text(guardado + "\n")
    registro.unlink(missing_ok=True)
    subprocess.run([str(ts / "bin/ts-pdf"), *opciones, str(pdf)], env=entorno, check=True, timeout=20)
    for _ in range(100):
        if registro.is_file() and registro.read_text().endswith("\n"):
            break
        time.sleep(0.05)
    return registro.read_text().strip() if registro.is_file() else ""


for guardado in (None, "sistema", "okular"):
    assert abrir("org.gnome.Evince.desktop\n", guardado) == f"xdg-open {pdf}", guardado
assert abrir("org.gnome.Evince.desktop\n", "sistema", "--sistema") == f"xdg-open {pdf}"
assert abrir("okularApplication_pdf.desktop\n", None) == f"xdg-open {pdf}"
assert abrir("", None) == f"okular {pdf}", "sin visor por defecto, Okular si está"
(falsos / "okular").unlink()
if not shutil.which("okular", path="/usr/bin:/bin"):
    assert abrir("", None) == f"xdg-open {pdf}"
print("✓ el PDF va al visor por defecto")

yazi = (ESC / "config/yazi/yazi.toml").read_text(encoding="utf-8")
assert "okular" not in yazi.lower() and 'use = ["visor", "pdf"' in yazi
print("✓ 📚 Apuntes no nombra ningún visor")

os.environ.update(entorno)
cargador = importlib.machinery.SourceFileLoader("ayuda", str(ts / "bin/ts-ayuda"))
ayuda = importlib.util.module_from_spec(importlib.util.spec_from_loader("ayuda", cargador))
cargador.exec_module(ayuda)
texto = (ESC / "share/ayuda/05-pdf.md").read_text(encoding="utf-8")
for defecto, si in (("org.gnome.Evince.desktop\n", False), ("org.kde.okular.desktop\n", True)):
    (tmp / "defecto").write_text(defecto)
    visto = ayuda.adaptar(texto, ayuda.datos_equipo())
    assert ("Okular" in visto) == si and "<!--" not in visto and "{{" not in visto, visto
    assert ("tu visor de PDF" in visto) != si
for ruta in (ESC / "share/ayuda").glob("*.md"):
    assert "<!--" not in ayuda.adaptar(ruta.read_text(encoding="utf-8"), ayuda.datos_equipo()), ruta
print("✓ la ayuda habla del visor que hay")
shutil.rmtree(tmp)
