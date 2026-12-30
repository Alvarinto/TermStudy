"""Los formatos JSON que piden las skills, los que carga el Repaso.

  python3 tools/perfil.py preparar perfiles/ejemplo <carpeta>
  python3 -I tools/pruebas/formatos.py <carpeta>/bin/repasar      (con Textual instalado)

Saca los bloques ```json de claude/skills/{test,flashcards,examen,trabajo},
rellena los huecos («<…>», «…», «AAAA-MM-DD») y comprueba que no se pierde
ninguna pregunta, tarjeta ni tarea. Usa un HOME temporal.
"""
import importlib.machinery, importlib.util, itertools, json, os, re, sys, tempfile
from pathlib import Path

home = Path(tempfile.mkdtemp()); os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
SKILLS = Path(__file__).resolve().parents[2] / "claude/skills"

cargador = importlib.machinery.SourceFileLoader("repasar", sys.argv[1])
spec = importlib.util.spec_from_loader("repasar", cargador); r = importlib.util.module_from_spec(spec); cargador.exec_module(r)

BLOQUE = re.compile(r"^[ \t]*```json[ \t]*\n(.*?)^[ \t]*```", re.MULTILINE | re.DOTALL)
numero = itertools.count(1)


def rellenar(texto: str) -> str:
    texto = re.sub(r"AAAA-MM-DD", lambda _: f"2099-01-{next(numero) % 28 + 1:02}", texto)
    return re.sub(r"<[^<>\"\n]*>|…", lambda _: f"texto {next(numero)}", texto)


def cuantas(datos: dict) -> tuple[str, int]:
    """Qué es y cuántas cosas trae."""
    if datos.get("tipo") == "examen":
        return "examenes", sum(len(d["tareas"]) for d in datos["plan"])
    if datos.get("tipo") == "trabajo":
        return "trabajos", len(datos["subtareas"])
    if "tarjetas" in datos:
        return "mazos", len(datos["tarjetas"])
    return "tests", len(datos["preguntas"])


for skill, clase in (("test", "tests"), ("flashcards", "mazos"), ("examen", "examenes"), ("trabajo", "trabajos")):
    bloques = BLOQUE.findall((SKILLS / skill / "SKILL.md").read_text(encoding="utf-8"))
    assert bloques, f"{skill}: sin bloque json"
    for n, bloque in enumerate(bloques):
        datos = json.loads(rellenar(bloque))
        tipo, total = cuantas(datos)
        assert tipo == clase and total > 0, (skill, tipo, total)
        ruta = home / "Estudio/Asignatura" / f"{skill}-{n}.json"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        cargado = next((c for c in r.buscar()[clase] if c["ruta"] == ruta), None)
        assert cargado, f"{skill}: el Repaso no lo carga"
        hay = (len(r.tareas_de_examen(cargado)) if clase == "examenes"
               else len(r.tareas_de_trabajo(cargado)) if clase == "trabajos"
               else len(cargado["tarjetas" if clase == "mazos" else "preguntas"]))
        assert hay == total, f"{skill}: {hay} de {total}"
        print(f"✓ {skill}: {hay} de {total}")
print("✓ todo bien")
