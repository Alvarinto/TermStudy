"""Que Poppler funcione con el PATH del Estudio (CI de Windows): pdftoppm y
pdfinfo se lanzan por su nombre y sin shell, como hace Claude Code.

  python poppler-windows.py     (con TermStudy ya instalado)
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TS = Path(os.environ.get("TERMSTUDY") or Path.home() / ".local/share/termstudy")
sys.path.insert(0, str(TS / "lib"))
import ts_windows  # noqa: E402


def pdf_minimo() -> bytes:
    """Una página con una línea de texto en Helvetica."""
    texto = b"BT /F1 24 Tf 20 100 Td (TermStudy) Tj ET"
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(texto), texto),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf, donde = b"%PDF-1.4\n", []
    for n, objeto in enumerate(objetos, 1):
        donde.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (n, objeto)
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % d for d in donde)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objetos) + 1, xref)
    return pdf


def correr(*orden: str) -> str:
    r = subprocess.run(orden, capture_output=True, text=True, errors="replace", timeout=60, check=False)
    print(f"$ {' '.join(orden)}\n{r.stdout}{r.stderr}", end="", flush=True)
    if r.returncode != 0:
        sys.exit(f"{orden[0]} ha fallado ({r.returncode})")
    return r.stdout + r.stderr


if os.name == "nt" and not (TS / "opt/poppler/share/poppler/cMap").is_dir():
    sys.exit("faltan los datos de Poppler en opt/poppler/share/poppler")
ts_windows.preparar_entorno()
for programa in ("pdftoppm", "pdfinfo"):
    ruta = shutil.which(programa)
    if not ruta or Path(ruta).parent.resolve() != (TS / "opt/poppler/bin").resolve():
        sys.exit(f"{programa} no es el del Estudio: {ruta}")
correr("pdftoppm", "-v")
with tempfile.TemporaryDirectory() as tmp:
    pdf = Path(tmp) / "página de prueba.pdf"
    pdf.write_bytes(pdf_minimo())
    if "Pages:" not in correr("pdfinfo", str(pdf)):
        sys.exit("pdfinfo no dice las páginas")
    correr("pdftoppm", "-jpeg", "-r", "50", "-f", "1", "-l", "1", str(pdf), str(Path(tmp) / "hoja"))
    hojas = list(Path(tmp).glob("hoja*.jpg"))
    if not hojas or hojas[0].stat().st_size == 0:
        sys.exit("pdftoppm no ha escrito la página")
print("Poppler ok")
