"""Pruebas sin pantalla de fallos ya arreglados del Repaso: corchetes en lo que
escribe Claude, respuestas correctas escritas de varias formas, casillas que
sobreviven a cambios del plan (y al cambio de nombre de la asignatura) y
«Repetir los fallos» sin dar nota.

  python3 tools/perfil.py preparar perfiles/ejemplo <carpeta>
  python3 -I tools/pruebas/repaso-fallos.py <carpeta>/bin/repasar      (con Textual instalado)

Usa un HOME temporal: no toca nada del usuario.
"""
import asyncio, importlib.machinery, importlib.util, json, os, subprocess, sys, tempfile
from pathlib import Path

home = Path(tempfile.mkdtemp()); os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
ESTUDIO = home / "Estudio"
REPASADOR = Path(sys.argv[1]).resolve()

cargador = importlib.machinery.SourceFileLoader("repasar", str(REPASADOR))
spec = importlib.util.spec_from_loader("repasar", cargador); r = importlib.util.module_from_spec(spec); cargador.exec_module(r)

RARO = "[OH-] [H+] A[n] [/b] [1, 2] [sic] \\"


def escribir(ruta: str, datos: dict) -> None:
    destino = ESTUDIO / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")


def plano(pantalla, ident: str) -> str:
    widget = pantalla.query_one(ident)
    cosa = widget.label if isinstance(widget, r.Button) else widget.render()
    return getattr(cosa, "plain", str(cosa))


async def clic(pilot, ident: str) -> None:
    """Como una persona: pulsa cuando el botón ya está puesto, activo y quieto."""
    sitio = None
    for _ in range(100):
        await pilot.pause(0.02)
        boton = pilot.app.screen.query_one(ident)
        if boton.display and not boton.disabled and boton.region.area and boton.region == sitio:
            break
        sitio = boton.region
    await pilot.click(ident)
    await pilot.pause()


# ── Corchetes ───────────────────────────────────────────────────────────

async def corchetes():
    escribir("Química/Tests/t.json", {"titulo": RARO, "preguntas": [
        {"tipo": "opciones", "enunciado": RARO, "opciones": [RARO, "[b]no"], "correcta": 0, "explicacion": RARO},
        {"tipo": "corta", "enunciado": RARO, "respuesta": RARO, "explicacion": RARO}]})
    escribir("Química/Flashcards/m.json", {"titulo": RARO, "tarjetas": [{"pregunta": RARO, "respuesta": RARO}]})
    escribir("Química/Organizador/e.json", {"tipo": "examen", "titulo": RARO, "fecha": "2099-01-01", "hora": RARO,
                                            "temario": [RARO], "notas": RARO,
                                            "plan": [{"fecha": "2099-01-01", "tareas": [RARO]}]})
    escribir("Química/Organizador/t.json", {"tipo": "trabajo", "titulo": RARO, "entrega": "2099-01-01",
                                            "descripcion": RARO, "subtareas": [RARO]})
    app = r.Repasador()
    async with app.run_test(size=(120, 60)) as pilot:
        await pilot.pause()
        inicio = app.screen
        for lista in ("#lista-examenes", "#lista-trabajos", "#lista-mazos", "#lista-tests"):
            assert RARO in str(inicio.query_one(lista, r.OptionList).get_option_at_index(0).prompt), lista
        for cosa, tipo in ((inicio.examenes[0], "examen"), (inicio.trabajos[0], "trabajo")):
            await app.push_screen(r.Plan(cosa, tipo)); await pilot.pause()
            assert RARO in plano(app.screen, "#cabecera")
            assert all(RARO in str(getattr(s.render(), "plain", s.render()))
                       for s in app.screen.query(".bloque"))
            app.pop_screen(); await pilot.pause()

        await app.push_screen(r.Repaso([(inicio.mazos[0], inicio.mazos[0]["tarjetas"][0])], RARO)); await pilot.pause()
        for ident in ("#cabecera", "#pregunta", "#respuesta"):
            assert RARO in plano(app.screen, ident), ident
        app.screen.action_ver(); app.screen.action_valorar(1); await pilot.pause()
        assert RARO in plano(app.screen, "#cabecera")
        app.pop_screen(); await pilot.pause()

        await app.push_screen(r.HacerTest(inicio.tests[0])); await pilot.pause()
        for ident in ("#cabecera", "#pregunta", "#o0"):
            assert RARO in plano(app.screen, ident), ident
        await pilot.click("#o1"); await pilot.pause()
        assert plano(app.screen, "#correccion").count(RARO) == 2      # la correcta y la explicación
        await pilot.click("#siguiente"); await pilot.pause()
        await pilot.click("#ver-corta"); await pilot.pause()
        assert RARO in plano(app.screen, "#correccion")
        await pilot.click("#sabia"); await pilot.pause()
        assert RARO in plano(app.screen, "#correccion")
        await app.push_screen(r.ElegirCasillas()); await pilot.pause()
        opciones = app.screen.query_one("#estilos", r.OptionList)
        textos = [str(opciones.get_option_at_index(i).prompt) for i in range(opciones.option_count)]
        assert any("[ ]  [x]" in t for t in textos), textos
    print("✓ los corchetes se ven tal cual")


# ── La respuesta correcta ───────────────────────────────────────────────

def correctas():
    def opciones(valor, lista=("uno", "dos", "tres")):
        p = r.normalizar_pregunta({"tipo": "opciones", "enunciado": "e", "opciones": list(lista), "correcta": valor})
        return None if p is None else p["correcta"]

    for valor, esperado in ((1, 1), ("2", 2), ("B", 1), ("b", 1), ("tres", 2), (1.0, 1),
                            (3, None), (-1, None), ("D", None), (True, None), (None, None), ("cuatro", None),
                            (1.5, None), ("²", None), ("b)", 1), ("B.", 1), ("B) dos", 1), ("B) tres", None),
                            ("D) cuatro", None)):
        assert opciones(valor) == esperado, (valor, opciones(valor))
    assert opciones("2", ("1", "2", "3")) is None        # ¿posición 2 o el texto «2»?
    assert opciones("B", ("B", "A")) is None
    assert opciones("1492", ("1789", "1492", "1914")) == 1      # un año no es una posición
    assert opciones("F", ("Cl", "F", "Br")) == 1                # ni flúor la sexta
    assert opciones(0, [str(i) for i in range(9)]) is None      # más opciones que letras
    assert opciones(0, ("1", "2")) == 0
    assert opciones(0, ()) is None
    for valor, esperado in ((True, True), (False, False), ("true", True), ("False", False),
                            ("verdadero", True), ("FALSO", False), ("V", True), ("f", False),
                            ("sí", True), ("si\u0301", True), ("no", False),
                            (1, True), (0, False), ("1", True), ("0", False), (2, None), ("quizá", None), (None, None)):
        p = r.normalizar_pregunta({"tipo": "vf", "enunciado": "e", "correcta": valor})
        assert (p and p["correcta"]) == esperado, (valor, p)

    # Las que no se entienden no se preguntan, sin perder los resultados de antes.
    escribir("Mates/Tests/t.json", {"titulo": "Mal", "preguntas": [
        {"tipo": "vf", "enunciado": "uno", "correcta": "false"},
        {"tipo": "opciones", "enunciado": "dos", "opciones": ["a", "b"], "correcta": "z"}]})
    test = next(t for t in r.buscar()["tests"] if t["titulo"] == "Mal")
    assert [p["enunciado"] for p in test["preguntas"]] == ["uno"] and test["preguntas"][0]["correcta"] is False
    assert test["clave"] == r.clave("uno\ndos")
    print("✓ respuestas correctas")


# ── Repetir los fallos ──────────────────────────────────────────────────

async def repetir():
    escribir("Física/Tests/t.json", {"titulo": "Parcial", "preguntas": [
        {"tipo": "vf", "enunciado": "bien", "correcta": True},
        {"tipo": "vf", "enunciado": "mal", "correcta": "falso"}]})
    test = next(t for t in r.buscar()["tests"] if t["titulo"] == "Parcial")
    hoy = lambda: r.leer_json(r.HISTORIAL, {}).get(r.hoy().isoformat(), {}).get("tests", 0)
    antes = hoy()
    app = r.Repasador()
    async with app.run_test(size=(100, 50)) as pilot:
        await app.push_screen(r.HacerTest(test)); await pilot.pause()
        for _ in range(2):
            await clic(pilot, "#v")
            await clic(pilot, "#siguiente")
        assert "nota 5.0" in plano(app.screen, "#pregunta")
        await clic(pilot, "#repetir")
        await clic(pilot, "#f")
        await clic(pilot, "#siguiente")
        final = plano(app.screen, "#pregunta")
        assert "Has acertado 1 de 1" in final and "nota" not in final, final
    assert [(x["aciertos"], x["total"]) for x in r.resultados_de(test)] == [(1, 2)]
    assert hoy() == antes + 2
    print("✓ repetir los fallos no cambia la nota")


# ── Casillas ────────────────────────────────────────────────────────────

def examen(ruta: str, titulo: str, *dias) -> None:
    """dias: (número de día de enero de 2099, tarea, …)."""
    escribir(ruta, {"tipo": "examen", "titulo": titulo,
                    "plan": [{"fecha": f"2099-01-{d:02}", "tareas": list(t)} for d, *t in dias]})


def cargar(titulo: str) -> dict:
    planes = r.buscar()
    r.seguir_planes(planes["examenes"] + planes["trabajos"])
    return next(e for e in planes["examenes"] if e["titulo"] == titulo)


def marcadas(cosa: dict) -> list[str]:
    m = r.marcadas(cosa)
    return [t for t in r.tareas_de_examen(cosa) if r.clave(t) in m]


def k(dia: int, tarea: str) -> str:
    return f"2099-01-{dia:02}\n{tarea}"


def casillas():
    ruta = "Historia/Organizador/✨ Examen - Parcial.json"
    examen(ruta, "Parcial", (1, "Leer", "Test"), (5, "Test"))
    c = cargar("Parcial")
    r.marcar(c, k(1, "Leer"), True)
    r.marcar(c, k(1, "Test"), True)

    examen(ruta, "Parcial", (2, "Leer"), (5, "Test"))          # «Leer» se mueve; «Test» del 1 se quita
    c = cargar("Parcial")
    assert marcadas(c) == [k(2, "Leer")], marcadas(c)         # la del 5 ya estaba: no se toca
    assert r.clave(k(1, "Leer")) in r.marcadas(c)             # las antiguas no se borran

    r.marcar(c, k(2, "Leer"), False)                          # desmarcada: no vuelve sola
    assert marcadas(cargar("Parcial")) == []
    examen(ruta, "Parcial", (3, "Leer"), (5, "Test"))
    assert marcadas(cargar("Parcial")) == []

    r.marcar(cargar("Parcial"), k(3, "Leer"), True)           # en dos sitios: no se adivina
    examen(ruta, "Parcial", (6, "Leer"), (7, "Leer"))
    assert marcadas(cargar("Parcial")) == []

    r.marcar(cargar("Parcial"), k(6, "Leer"), True)
    examen(ruta, "Parcial final", (6, "Leer"), (7, "Leer"))   # cambia el título
    assert marcadas(cargar("Parcial final")) == [k(6, "Leer")]

    otro = "Historia/Organizador/otro.json"                   # otro plan usa la clave antigua
    examen(otro, "Parcial final", (8, "Otra"))
    cargar("Parcial final")
    examen(ruta, "Recuperación", (6, "Leer"))
    assert marcadas(cargar("Recuperación")) == []

    # Con marcas de antes de que existiera el archivo nuevo.
    viejo = "Historia/Organizador/viejo.json"
    examen(viejo, "Viejo", (1, "Repasar"))
    c = next(e for e in r.buscar()["examenes"] if e["titulo"] == "Viejo")
    r.marcar(c, k(1, "Repasar"), True)
    assert marcadas(cargar("Viejo")) == [k(1, "Repasar")]
    examen(viejo, "Viejo", (4, "Repasar"))
    assert marcadas(cargar("Viejo")) == [k(4, "Repasar")]
    assert str(home) not in r.TAREAS.read_text(encoding="utf-8")    # rutas relativas
    print("✓ las casillas siguen a sus tareas")


def renombrar():
    ruta = "Latín/Organizador/e.json"
    examen(ruta, "Uno", (1, "Declinar"))
    r.marcar(cargar("Uno"), k(1, "Declinar"), True)
    examen(ruta, "Dos", (1, "Declinar"))                      # título cambiado sin abrir el Repaso
    orden = REPASADOR.parent / "ts-renombrar-asignatura"
    subprocess.run([sys.executable, "-X", "utf8", str(orden), "--aplicar", "Latín", "Lengua latina"],
                   check=True, capture_output=True)
    registro = json.loads(r.TAREAS.read_text(encoding="utf-8"))
    assert "Lengua latina/Organizador/e.json" in registro and ruta not in registro
    c = cargar("Dos")
    assert marcadas(c) == [k(1, "Declinar")]
    examen("Lengua latina/Organizador/e.json", "Dos", (2, "Declinar"))
    assert marcadas(cargar("Dos")) == [k(2, "Declinar")]
    print("✓ cambiar el nombre de la asignatura conserva las casillas")


# ── Casillas: casos de la revisión ─────────────────────────────────────

def plan(titulo: str) -> list[str]:
    return marcadas(cargar(titulo))


def marca(titulo: str, *claves: str, hecho: bool = True) -> None:
    for c in claves:
        r.marcar(cargar(titulo), c, hecho)


def no_inventa():
    ruta = "A1/Organizador/e.json"
    t = "Flashcards T1"
    examen(ruta, "Uno", (1, t), (3, t))
    marca("Uno", k(1, t))
    examen(ruta, "Uno", (5, t))                       # se quita la hecha y se mueve la pendiente
    assert plan("Uno") == []
    examen(ruta, "Dos", (1, t), (3, t), (7, t))
    marca("Dos", k(1, t), k(3, t))
    examen(ruta, "Dos", (2, t), (4, t), (8, t))       # tantas como antes: por orden
    assert plan("Dos") == [k(2, t), k(4, t)], plan("Dos")
    examen(ruta, "Tres", (1, t), (3, t))
    marca("Tres", k(1, t))
    examen(ruta, "Tres", (3, t), (5, t))              # en medio queda una sin hacer
    assert plan("Tres") == []
    examen(ruta, "Cuatro", (1, t), (2, t))
    marca("Cuatro", k(1, t), k(2, t))
    examen(ruta, "Cuatro", (9, t))                    # todas las que se van estaban hechas
    assert plan("Cuatro") == [k(9, t)]
    print("✓ 1: no inventa marcas")


def misma_clave():
    a, b = "A2/Organizador/a.json", "A2/Organizador/b.json"
    examen(a, "Doble", (1, "De a"))
    examen(b, "Doble", (1, "De b"))
    marca("Doble", k(1, "De a"), k(1, "De b"))
    examen(a, "Doble", (2, "De a"))
    examen(b, "Doble", (3, "De b"))
    cargar("Doble")
    todo = r.marcadas(cargar("Doble"))
    assert {r.clave(k(2, "De a")), r.clave(k(3, "De b"))} <= todo
    print("✓ 2: dos archivos con la misma clave no se pisan")


def desmarcar():
    ruta = "A3/Organizador/e.json"
    examen(ruta, "Ida", (1, "Leer"))
    marca("Ida", k(1, "Leer"))
    examen(ruta, "Ida", (2, "Leer"))
    assert plan("Ida") == [k(2, "Leer")]
    marca("Ida", k(2, "Leer"), hecho=False)
    examen(ruta, "Ida", (3, "Otra"))                  # desaparece…
    cargar("Ida")
    examen(ruta, "Ida", (1, "Leer"))                  # …y vuelve más tarde a su primer día
    assert plan("Ida") == []
    marca("Ida", k(1, "Leer"))
    examen(ruta, "Vuelta", (1, "Leer"))
    assert plan("Vuelta") == [k(1, "Leer")]
    marca("Vuelta", k(1, "Leer"), hecho=False)
    examen(ruta, "Ida", (1, "Leer"))
    assert plan("Ida") == []
    print("✓ 3: lo desmarcado no vuelve solo")


def otro_nombre_de_archivo():
    vieja, nueva = "A4/Organizador/Examen - Viejo.json", "A4/Organizador/Examen - Nuevo.json"
    examen(vieja, "Viejo nombre", (1, "a", "b", "c"))
    marca("Viejo nombre", k(1, "a"))
    (ESTUDIO / vieja).unlink()
    examen(nueva, "Nuevo nombre", (1, "a", "b", "d"))
    assert plan("Nuevo nombre") == [k(1, "a")]
    (ESTUDIO / nueva).unlink()                        # dos candidatos: no se elige
    examen("A4/Organizador/x.json", "X", (1, "a", "b"))
    examen("A4/Organizador/y.json", "Y", (1, "a", "b"))
    assert plan("X") == [] and plan("Y") == []
    print("✓ 4: cambian el título y el nombre del archivo")


def disco_raro():
    ruta = "A5/Organizador/e.json"
    examen(ruta, "Raro", (1, "a"))
    marca("Raro", k(1, "a"))
    escribir_de_verdad = r.escribir_json

    def falla(destino, datos):
        if destino == r.TAREAS:
            raise OSError("disco lleno")
        escribir_de_verdad(destino, datos)

    r.escribir_json = falla
    try:
        examen(ruta, "Raro", (2, "a"))
        cargar("Raro")
    finally:
        r.escribir_json = escribir_de_verdad
    bueno = r.TAREAS.read_text(encoding="utf-8")
    for basura in (None, [], {ruta: None}, {ruta: []}, {ruta: {"titulo": 3, "actuales": None, "tareas": [],
                   "origen": 5, "antes": {}}}, {ruta: {"actuales": [1, {}], "tareas": {"z": [None, 2]},
                   "origen": {"z": None}}}):
        r.TAREAS.write_text(json.dumps(basura), encoding="utf-8")
        cargar("Raro")
        marca("Raro", k(2, "a"), hecho=False)
        marca("Raro", k(2, "a"))
    r.TAREAS.write_text(bueno, encoding="utf-8")
    print("✓ 5: ni un fallo al guardar ni datos raros cierran el Repaso")


def a_la_vez():
    ruta = "A6/Organizador/e.json"
    examen(ruta, "Vez", (1, "a", "b"))
    marca("Vez", k(1, "a"))
    examen(ruta, "Vez", (1, "b"), (2, "a"))
    pasar = r.pasar_marcas

    def mientras(*args):                              # otro Repaso marca entretanto
        c = next(e for e in r.buscar()["examenes"] if e["titulo"] == "Vez")
        r.marcar(c, k(1, "b"), True)
        return pasar(*args)

    r.pasar_marcas = mientras
    try:
        c = cargar("Vez")
    finally:
        r.pasar_marcas = pasar
    assert sorted(marcadas(c)) == sorted([k(1, "b"), k(2, "a")]), marcadas(c)
    print("✓ 6: no pisa lo marcado mientras tanto")


def en_cadena():
    a, b = "A7/Organizador/a.json", "A7/Organizador/b.json"
    examen(a, "P1", (1, "x", "y"))
    examen(b, "P2", (1, "x", "y"))
    marca("P1", k(1, "x"))
    marca("P2", k(1, "y"))
    examen(a, "P2", (1, "x", "y"))
    examen(b, "P3", (1, "x", "y"))
    assert plan("P2") == [k(1, "x")], plan("P2")
    assert plan("P3") == [k(1, "y")], plan("P3")
    print("✓ 7: al renumerar, cada archivo conserva lo suyo")


async def sin_respuesta_clara():
    escribir("A8/Tests/t.json", {"titulo": "Dudoso", "preguntas": [
        {"tipo": "vf", "enunciado": "e", "correcta": "quizá"}]})
    app = r.Repasador()
    async with app.run_test(size=(100, 50)) as pilot:
        await pilot.pause()
        lista = app.screen.query_one("#lista-tests", r.OptionList)
        opciones = [lista.get_option_at_index(i) for i in range(lista.option_count)]
        dudoso = next(o for o in opciones if "Dudoso" in str(o.prompt))
        assert "1 pregunta sin respuesta clara" in str(dudoso.prompt) and dudoso.disabled
    print("✓ normalizar: las preguntas dudosas se avisan")


asyncio.run(corchetes())
correctas()
asyncio.run(repetir())
casillas()
renombrar()
no_inventa()
misma_clave()
desmarcar()
otro_nombre_de_archivo()
disco_raro()
a_la_vez()
en_cadena()
asyncio.run(sin_respuesta_clara())
print("✓ todo bien")
