"""Prueba de ts-progreso: lo que cuenta de mazos, tests y planes, y que no
escribe nada. Los datos se guardan con las propias funciones del Repaso.

  python3 tools/perfil.py preparar perfiles/ejemplo <carpeta>
  python3 -I tools/pruebas/progreso.py <carpeta>/bin/repasar      (con Textual instalado)

Usa un HOME temporal: no toca nada del usuario.
"""
import datetime as dt
import importlib.machinery, importlib.util, json, os, shutil, subprocess, sys, tempfile, unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
home = Path(tempfile.mkdtemp()); os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
ESTUDIO = home / "Estudio"
REPASADOR = Path(sys.argv[1]).resolve()

cargador = importlib.machinery.SourceFileLoader("repasar", str(REPASADOR))
spec = importlib.util.spec_from_loader("repasar", cargador); r = importlib.util.module_from_spec(spec); cargador.exec_module(r)

# Como queda instalado (bin/ y lib/ dentro del HOME): así un __pycache__ se ve.
TS = home / ".local/share/termstudy"
for carpeta in ("bin", "lib"):
    shutil.copytree(REPASADOR.parent.parent / carpeta, TS / carpeta, ignore=shutil.ignore_patterns("__pycache__"))
ORDEN = TS / "bin" / "ts-progreso"


def arbol() -> dict:
    return {p.relative_to(home).as_posix(): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
            for p in home.rglob("*")}


def progreso(*args: str, en: Path = home, codigo: int = 0) -> str:
    antes = arbol()
    # -S: sin los módulos instalados (ni Textual): solo la biblioteca de Python.
    p = subprocess.run([sys.executable, "-I", "-S", str(ORDEN), *args], cwd=en, capture_output=True,
                       text=True, encoding="utf-8", timeout=60)
    assert p.returncode == codigo and "Traceback" not in p.stderr, (p.returncode, p.stdout, p.stderr)
    assert arbol() == antes, "ts-progreso ha escrito algo"
    return p.stdout


def escribir(ruta: str, datos) -> Path:
    destino = ESTUDIO / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(datos if isinstance(datos, str) else json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    return destino


def fecha(dias: int) -> str:
    return (r.hoy() + dt.timedelta(days=dias)).isoformat()


# ── Vacío ───────────────────────────────────────────────────────────────

assert "Todavía no hay nada" in progreso()
ESTUDIO.mkdir()
(ESTUDIO / "Historia").mkdir()
assert "Todavía no hay nada" in progreso("historia")
assert "Todavía no hay nada" in progreso(en=ESTUDIO / "Historia")

# ── Datos ───────────────────────────────────────────────────────────────

ASIG = "Biología celular"
tarjetas = [{"pregunta": f"Pregunta {i}", "respuesta": "r"} for i in range(1, 6)]
tarjetas[0]["pregunta"] = "¿Qué es la mitosis?\nCon \x1b[31msalto\u202e y " + "muy larga " * 30
escribir(f"{ASIG}/Flashcards/m.json", {"titulo": "La célula", "tarjetas": tarjetas})
for t, titulo in (("a", "Hecho"), ("b", "Pendiente")):
    escribir(f"{ASIG}/Tests/{t}.json", {"titulo": titulo, "preguntas": [
        {"tipo": "vf", "enunciado": titulo, "correcta": True}]})
escribir(f"{ASIG}/Organizador/e.json", {"tipo": "examen", "titulo": "Parcial", "fecha": fecha(5), "plan": [
    {"fecha": fecha(-2), "tareas": ["Leer el tema 1", "Test del tema 1"]},
    {"fecha": fecha(0), "tareas": ["Flashcards de hoy"]},
    {"fecha": fecha(3), "tareas": ["Simulacro"]}]})
escribir(f"{ASIG}/Organizador/t.json", {"tipo": "trabajo", "titulo": "Informe", "entrega": fecha(-1),
                                        "subtareas": [{"texto": "Buscar fuentes", "fecha": fecha(-3)}, "Redactar"]})

# Guardado como lo hace el Repaso: cajas, resultados y casillas.
cartas = r.buscar()["mazos"][0]["tarjetas"]
cajas, proximas = {}, {}
for t, caja in zip(cartas, (0, 3, 1)):                     # quedan dos sin estrenar
    cajas[r.clave(t["pregunta"])] = caja
    proximas[r.clave(t["pregunta"])] = fecha(r.INTERVALOS[caja])
r.guardar_progreso({"cajas": cajas, "proximas": proximas})
hecho = next(t for t in r.buscar()["tests"] if t["titulo"] == "Hecho")
r.guardar_resultado(hecho, 9, 10)
r.guardar_resultado(hecho, 6, 10)
examen = r.buscar()["examenes"][0]
r.seguir_planes([examen] + r.buscar()["trabajos"])
r.marcar(examen, f"{fecha(-2)}\nLeer el tema 1", True)


def datos(*args: str, **mas) -> dict:
    return json.loads(progreso(*args, "--json", **mas))


def comprobar() -> None:
    d = datos("BIOLOGIA CELULAR")
    assert not d["avisos"], d["avisos"]
    a, = d["asignaturas"]
    assert a["nombre"] == ASIG
    m, = a["mazos"]
    assert (m["total"], m["sin_estrenar"], m["aprendidas"], m["hoy"]) == (5, 2, 1, 3), m
    assert len(m["cuestan"]) == 1 and m["cuestan"][0].startswith("¿Qué es la mitosis? Con [31msalto y muy")
    hecho, pendiente = sorted(a["tests"], key=lambda t: t["titulo"])
    assert (hecho["veces"], hecho["mejor"]["aciertos"], hecho["ultima"]["aciertos"]) == (2, 9, 6), hecho
    assert hecho["ultima"]["fecha"] == fecha(0) and pendiente["veces"] == 0
    planes = {p["titulo"]: p for p in a["planes"]}
    e, t = planes["Parcial"], planes["Informe"]
    assert (e["dias"], e["hechas"], e["total"]) == (5, 1, 4), e
    assert [x["texto"] for x in e["atrasadas"]] == ["Test del tema 1"]
    assert [x["texto"] for x in e["hoy"]] == ["Flashcards de hoy"]
    assert (t["dias"], t["hechas"], t["total"]) == (-1, 0, 2)
    assert [(x["texto"], x["fecha"]) for x in t["atrasadas"]] == [("Buscar fuentes", fecha(-3))]


comprobar()
texto = progreso("biologia", "celular")
for trozo in ("## Cómo va: Biología celular", "Examen «Parcial»: en 5 días", "1 de 4 tareas hechas",
              "Test del tema 1", "Para hoy:", "2 sin estrenar", "Otra vez", "¿Qué es la mitosis?",
              "2 veces", "mejor 9/10", "última 6/10", "Sin hacer: «Pendiente»"):
    assert trozo in texto, (trozo, texto)
assert "\x1b" not in texto and "\u202e" not in texto and len(texto.splitlines()) <= 60
assert max(map(len, texto.splitlines())) < 200
assert progreso(en=ESTUDIO / ASIG / "Tests") == texto
# NFD (como lo escriben algunos sistemas) y en el resumen de todas.
assert progreso(unicodedata.normalize("NFD", ASIG)) == texto
general = progreso(en=ESTUDIO)
assert "**Biología celular**" in general and "Historia" not in general and len(general.splitlines()) < 10, general
no = progreso("Latín", codigo=1)
assert "No hay ninguna asignatura «Latín»" in no and "Biología celular, Historia" in no, no
print("✓ mazos, tests, planes, nombres con tilde y resumen")

# Una tarea que Claude mueve de día conserva su marca aunque el Repaso no se haya abierto.
plan = ESTUDIO / ASIG / "Organizador/e.json"
cambiado = json.loads(plan.read_text(encoding="utf-8"))
cambiado["titulo"] = "Primer parcial"
plan.write_text(json.dumps(cambiado, ensure_ascii=False), encoding="utf-8")
p = next(p for p in datos(ASIG)["asignaturas"][0]["planes"] if p["tipo"] == "examen")
assert p["hechas"] == 1, p
print("✓ las casillas siguen al plan sin guardar nada")

# ── Un trabajo vencido no tapa lo que viene; hoy y atrasadas en General ──


def plan_de(carpeta: str, nombre: str, tipo: str, dias: int, tareas: list[tuple[int, str]]) -> None:
    pasos = [{"fecha": fecha(d), "texto": t} for d, t in tareas]
    escribir(f"{carpeta}/Organizador/{nombre}.json",
             {"tipo": tipo, "titulo": nombre, "entrega": fecha(dias), "subtareas": pasos} if tipo == "trabajo" else
             {"tipo": tipo, "titulo": nombre, "fecha": fecha(dias),
              "plan": [{"fecha": p["fecha"], "tareas": [p["texto"]]} for p in pasos]})


for i, dias in enumerate((-30, -2, -20, -10)):
    plan_de("Latín", f"Vencido {i}", "trabajo", dias, [(dias, f"atrasada {i}")])
plan_de("Latín", "Que viene", "examen", 6, [(0, "declinaciones"), (0, "vocabulario")])
plan_de("Latín", "Lejano", "trabajo", 40, [(0, "buscar tema"), (0, "cuarta de hoy"), (-1, "atrasada del lejano")])
orden = [p["titulo"] for p in datos("Latín")["asignaturas"][0]["planes"]]
assert orden == ["Que viene", "Lejano", "Vencido 1", "Vencido 3", "Vencido 2", "Vencido 0"], orden
detalle = progreso("Latín")
assert "Examen «Que viene»" in detalle and "Trabajo «Lejano»" in detalle, detalle
linea = next(x for x in progreso(en=ESTUDIO).splitlines() if x.startswith("- **Latín**"))
for trozo in ("examen «Que viene» en 6 días", "hoy 4 tareas: declinaciones; vocabulario; buscar tema y 1 más",
              "5 tareas atrasadas"):
    assert trozo in linea, (trozo, linea)
print("✓ lo que viene va delante; el resumen dice lo de hoy y lo atrasado")

# ── Nombres parecidos: gana el exacto ───────────────────────────────────

for nombre in ("Fisica", "Física", "física"):
    (ESTUDIO / nombre).mkdir(exist_ok=True)
pedidas = ["Fisica", "Física"]
if len([p for p in ESTUDIO.iterdir() if p.name.casefold() == "física"]) == 2:   # Windows no distingue mayúsculas
    pedidas.append("física")
for nombre in pedidas:
    assert datos(nombre)["asignaturas"][0]["nombre"] == nombre, nombre
print("✓ entre nombres parecidos, el exacto")

# ── Muchas cosas: la salida no pasa de 60 líneas ────────────────────────

for i in range(30):
    escribir(f"Historia/Flashcards/{i}.json", {"titulo": f"Mazo {i}", "tarjetas": [{"pregunta": "p", "respuesta": "r"}]})
    escribir(f"Historia/Organizador/{i}.json", {"tipo": "trabajo", "titulo": f"T{i}", "entrega": fecha(3),
                                                "subtareas": [{"texto": f"paso {j}", "fecha": fecha(-1)}
                                                              for j in range(20)]})
muchas = progreso("Historia")
assert len(muchas.splitlines()) <= 60 and " más" in muchas, muchas
print("✓ salida corta")

# ── Archivos dañados ────────────────────────────────────────────────────

escribir(f"{ASIG}/Tests/roto.json", "{ esto no es json")
escribir(f"{ASIG}/Organizador/raro.json", {"tipo": "examen", "plan": 5})
escribir(f"{ASIG}/Flashcards/numero.json", {"tarjetas": [{"pregunta": 3, "respuesta": "r"}]})
malo = progreso(ASIG)
for nombre in ("roto.json", "raro.json", "numero.json"):
    assert any(nombre in linea and "Aviso" in linea for linea in malo.splitlines()), (nombre, malo)
for guardado, contenido in ((r.TARJETAS, "[1]"), (r.RESULTADOS, "{"), (r.ORGANIZADOR, '{"x": 5}'),
                            (r.TAREAS, '{"Biología celular/Organizador/e.json": {"actuales": 7}}')):
    guardado.write_text(contenido, encoding="utf-8")
    progreso(ASIG)
    progreso()
print("✓ lo dañado se salta con aviso")

# Un organizador.json que no es un objeto: el Repaso lo lee como vacío y no lo pisa.
r.TAREAS.write_text("{}", encoding="utf-8")      # el de arriba quedó dañado a propósito
for contenido in ("[1]", "5", '"x"'):
    r.ORGANIZADOR.write_text(contenido, encoding="utf-8")
    hallado = r.buscar([])
    planes = [c for c in hallado["examenes"] if c["titulo"] == "Primer parcial"]
    r.seguir_planes(planes)
    assert not r.marcadas(planes[0])
    assert r.ORGANIZADOR.read_text(encoding="utf-8") == contenido, contenido
print("✓ el organizador dañado no se pisa al leer")

# ── De la 1.0/1.1: se lee sin migrar ────────────────────────────────────

for guardado in (r.TARJETAS, r.RESULTADOS, r.ORGANIZADOR, r.TAREAS):
    guardado.unlink()
(r.DATOS / "abc.json").write_text(json.dumps({"cajas": cajas, "proximas": proximas}), encoding="utf-8")
(r.DATOS / f"test-{r.clave(str(hecho['ruta']))}.json").write_text(
    json.dumps([{"fecha": fecha(-9), "aciertos": 1, "total": 1}]), encoding="utf-8")
d = datos(ASIG)["asignaturas"][0]
assert next(m for m in d["mazos"] if m["titulo"] == "La célula")["aprendidas"] == 1
assert next(t for t in d["tests"] if t["titulo"] == "Hecho")["veces"] == 1
assert not r.TARJETAS.exists() and not r.RESULTADOS.exists()
print("✓ el progreso antiguo se lee y no se migra")
