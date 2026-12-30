"""Un plan nuevo no hereda las casillas de otro borrado; uno movido, sí las conserva.

  python3 -I tools/pruebas/plan-nuevo.py <escenario>/bin/repasar     (con Textual instalado)
"""
import importlib.machinery, importlib.util, json, os, sys, tempfile
from pathlib import Path

home = Path(tempfile.mkdtemp()); os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
carpeta = home / "Estudio/Historia/Organizador"; carpeta.mkdir(parents=True)
cargador = importlib.machinery.SourceFileLoader("repasar", sys.argv[1])
spec = importlib.util.spec_from_loader("repasar", cargador); r = importlib.util.module_from_spec(spec); cargador.exec_module(r)


def escribir(nombre, titulo, pasos):
    (carpeta / nombre).write_text(json.dumps({"tipo": "trabajo", "asignatura": "Historia", "titulo": titulo,
        "entrega": "2099-01-01", "subtareas": [{"texto": p} for p in pasos]}), encoding="utf-8")


def cargar():
    planes = r.buscar()["trabajos"]
    r.seguir_planes(planes)
    return {p["titulo"]: (p, r.marcadas(p)) for p in planes}


PASOS = ["Buscar fuentes", "Redactar", "Revisar"]
escribir("uno.json", "Ensayo 1", PASOS)
plan, _ = cargar()["Ensayo 1"]
for paso in PASOS:
    r.marcar(plan, r.clave(paso), True)
assert len(cargar()["Ensayo 1"][1]) == 3
escribir("uno.json", "Ensayo uno", PASOS)                     # otro título, mismas tareas
assert len(cargar()["Ensayo uno"][1]) == 3, "se pierden al cambiar el título"
(carpeta / "uno.json").unlink(); cargar()                     # borrado
escribir("dos.json", "Ensayo 2", ["Buscar fuentes", "Esquema", "Redactar", "Revisar"])
assert not cargar()["Ensayo 2"][1], "el nuevo hereda las casillas del borrado"
print("✓ un plan nuevo empieza sin marcar")
