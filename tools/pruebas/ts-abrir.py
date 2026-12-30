"""ts-abrir sin abrir nada de verdad: os.startfile y ts-externo son de mentira.

  python3 -I tools/pruebas/ts-abrir.py [bin/ts-abrir]

Usa un HOME temporal: no toca nada del usuario.
"""
import contextlib, importlib.machinery, importlib.util, io, os, subprocess, sys, tempfile
from pathlib import Path

home = Path(tempfile.mkdtemp()).resolve(); os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
os.environ["TERMSTUDY"] = str(home / "ts")
PROGRAMA = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "bin/ts-abrir").resolve()

cargador = importlib.machinery.SourceFileLoader("ts_abrir", str(PROGRAMA))
spec = importlib.util.spec_from_loader("ts_abrir", cargador); a = importlib.util.module_from_spec(spec); cargador.exec_module(a)

carpeta = home / "Estudio/Mates"; carpeta.mkdir(parents=True)
for nombre in ("tema 1.PDF", "apuntes.md", "foto.jpg", "programa.sh", "virus.exe", "enlace.desktop", "sin-tipo"):
    (carpeta / nombre).write_text("x", encoding="utf-8")
(home / "fuera.pdf").write_text("x", encoding="utf-8")

VALEN = [str(carpeta / "tema 1.PDF"), str(carpeta / "apuntes.md"), str(carpeta / "foto.jpg"),
         "~/Estudio/Mates/apuntes.md", str(carpeta), str(home / "Estudio"), "https://example.org/a?b=1&c=2"]
NO_VALEN = [str(carpeta / "programa.sh"), str(carpeta / "virus.exe"), str(carpeta / "enlace.desktop"),
            str(carpeta / "sin-tipo"), str(carpeta / "no-existe.pdf"), str(home / "fuera.pdf"), str(home),
            str(carpeta / "../../fuera.pdf"), "http://example.org", "file:///etc/passwd", "https://",
            "https://example.org/con espacio", "ftp://example.org/a.pdf", "https://[mal"]
try:
    (carpeta / "salida.pdf").symlink_to(home / "fuera.pdf")
    (carpeta / "disfraz.pdf").symlink_to(carpeta / "programa.sh")
    NO_VALEN += [str(carpeta / "salida.pdf"), str(carpeta / "disfraz.pdf")]
except OSError:
    pass   # Windows sin permiso para crear enlaces

# Windows: os.startfile, de mentira.
abiertos: list[str] = []
de_verdad = getattr(os, "startfile", None)
os.startfile = abiertos.append
for pedido in VALEN:
    assert a.main([pedido]) == 0, pedido
assert len(abiertos) == len(VALEN) and abiertos[-1] == VALEN[-1]
assert abiertos[4] == str(carpeta) + os.sep, abiertos[4]
abiertos.clear()
for pedido in NO_VALEN:
    assert a.main([pedido]) == 1, pedido
assert a.main([]) == 2 and a.main(["a", "b"]) == 2 and a.main([""]) == 2
assert abiertos == []

# --ver comprueba y escribe el destino, sin abrir nada.
direccion = "https://example.org/a?b=1&c=2"
salida = io.StringIO()
with contextlib.redirect_stdout(salida):
    assert a.main(["--ver", direccion]) == 0
assert salida.getvalue() == direccion + "\n" and abiertos == []
assert a.main(["--ver", str(carpeta / "programa.sh")]) == 1 and a.main(["--ver"]) == 2
if de_verdad is None:
    del os.startfile
else:
    os.startfile = de_verdad
print("✓ abre lo que debe y nada más")

# Linux: a través de ts-externo xdg-open (uno de mentira que apunta lo que le piden).
if os.name != "nt":
    externo = home / "ts/bin/ts-externo"; externo.parent.mkdir(parents=True)
    apunte = home / "apunte.txt"
    externo.write_text(f'#!/bin/sh\nprintf "%s|" "$@" > "{apunte}"\n', encoding="utf-8")
    externo.chmod(0o755)
    orden = [sys.executable, str(PROGRAMA)]
    assert subprocess.run(orden + [str(carpeta / "apuntes.md")], capture_output=True).returncode == 0
    assert apunte.read_text(encoding="utf-8") == f"xdg-open|{carpeta / 'apuntes.md'}|"
    no = subprocess.run(orden + [str(carpeta / "programa.sh")], capture_output=True, text=True)
    assert no.returncode == 1 and "No abro ese tipo" in no.stderr, no.stderr
    externo.write_text("#!/bin/sh\nexit 3\n", encoding="utf-8")
    mal = subprocess.run(orden + [str(carpeta / "apuntes.md")], capture_output=True, text=True)
    assert mal.returncode == 1 and "No he podido" in mal.stderr, mal.stderr
    print("✓ en Linux, con ts-externo xdg-open")
print("✓ todo bien")
