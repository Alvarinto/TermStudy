"""Prueba sin pantalla del plan del Repaso (tareas largas, ventanita, edición, casillas).

  python3 tools/perfil.py preparar perfiles/ejemplo /tmp/esc
  python3 -I tools/pruebas/repaso.py /tmp/esc/bin/repasar      (con Textual instalado)

Usa un HOME temporal: no toca nada del usuario.
"""
import asyncio, importlib.machinery, importlib.util, json, os, sys, tempfile
from pathlib import Path

home = Path(tempfile.mkdtemp()); os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
plan_dir = home / "Estudio/Citología/Organizador"; plan_dir.mkdir(parents=True)
LARGA = ("Repasar con calma el esquema completo de la mitosis y la meiosis, comparando cada fase "
         "con sus dibujos, apuntando las diferencias clave en una tabla y haciendo después las "
         "flashcards del tema tres sin mirar los apuntes hasta el final del todo")
ruta = plan_dir / "✨ Examen - Parcial.json"
ruta.write_text(json.dumps({"tipo": "examen", "asignatura": "citologia", "titulo": "Parcial",
                            "fecha": "2026-12-01", "plan": [{"fecha": "2026-11-01", "tareas": [LARGA, "Test del tema 2"]}]},
                           ensure_ascii=False), encoding="utf-8")

cargador = importlib.machinery.SourceFileLoader("repasar", sys.argv[1])
spec = importlib.util.spec_from_loader("repasar", cargador); r = importlib.util.module_from_spec(spec); cargador.exec_module(r)

async def main():
    cosa = r.buscar()["examenes"][0]
    assert cosa["asignatura"] == "Citología", cosa["asignatura"]
    app = r.Repasador()
    async with app.run_test(size=(90, 40)) as pilot:
        await app.push_screen(r.Plan(cosa, "examen")); await pilot.pause()
        t0 = app.screen.query_one("#c0", r.Tarea)
        lineas = t0.render().plain.split("\n")
        print("líneas de la tarea larga:", len(lineas), "| termina en …:", lineas[-1].endswith("…"))
        assert len(lineas) == 3 and lineas[-1].endswith("…")
        await pilot.click("#c0", offset=(0, 0)); await pilot.pause()
        print("clic en la casilla → hecha:", t0.hecha, "| guardada:", r.clave(t0.texto) in r.marcadas(cosa))
        assert t0.hecha and r.clave(t0.texto) in r.marcadas(cosa)
        await pilot.click("#c0", offset=(20, 1)); await pilot.pause()
        print("clic en el texto → ventanita:", type(app.screen).__name__)
        assert isinstance(app.screen, r.VerTarea)
        area = app.screen.query_one("#texto", r.TextArea)
        assert area.text == LARGA
        area.text = "Repasar mitosis y meiosis con tabla de diferencias"
        await pilot.click("#guardar"); await pilot.pause()
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        print("guardado en el JSON:", datos["plan"][0]["tareas"][0])
        print("sigue marcada con el texto nuevo:", r.clave(t0.texto) in r.marcadas(cosa), "| copia:", len(list((home / "Estudio/.copias").rglob("*.json"))))
        assert datos["plan"][0]["tareas"][0].startswith("Repasar mitosis") and r.clave(t0.texto) in r.marcadas(cosa)
        await pilot.click("#casillas"); await pilot.pause()
        assert isinstance(app.screen, r.ElegirCasillas)
        app.screen.query_one("#propio", r.Input).value = "✔️ ✖️"
        await app.screen.query_one("#propio", r.Input).action_submit(); await pilot.pause()
        print("pareja con VS16 rechazada:", isinstance(app.screen, r.ElegirCasillas))
        app.screen.query_one("#propio", r.Input).value = "🌑 🌕"
        await app.screen.query_one("#propio", r.Input).action_submit(); await pilot.pause()
        print("pareja propia aceptada:", r.estilo_casillas(), "| casilla ahora:", t0.render().plain[:2])
        assert r.estilo_casillas() == ("🌑", "🌕")

async def agrupacion():
    for asig, nombre, entrega in (("Botánica", "Herbario", "2026-10-28"), ("Zoología", "Informe de campo", "2027-02-01")):
        d = home / "Estudio" / asig / "Organizador"; d.mkdir(parents=True)
        (d / f"📋 Trabajo - {nombre}.json").write_text(json.dumps({
            "tipo": "trabajo", "titulo": nombre, "entrega": entrega,
            "subtareas": [{"texto": "Primer paso", "fecha": entrega}, "Segundo paso"]}, ensure_ascii=False), encoding="utf-8")
    app = r.Repasador()
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        inicio = app.screen
        inicio.query_one("#pestanas").active = "trabajos"; await pilot.pause()
        lista = inicio.query_one("#lista-trabajos", r.OptionList)
        def cabeceras():
            return [lista.get_option_at_index(i).prompt.__str__() for i in range(lista.option_count)
                    if lista.get_option_at_index(i).disabled]
        await pilot.click("#ag-trabajos-asignatura"); await pilot.pause()
        h = cabeceras(); print("por asignatura:", h)
        assert len(h) == 2 and any("Botánica" in x for x in h) and any("Zoología" in x for x in h)
        assert json.loads((home / ".local/share/termstudy/datos/repasador/ajustes.json").read_text())["agrupacion"] == "asignatura"
        await pilot.click("#ag-trabajos-fecha"); await pilot.pause()
        h = cabeceras(); print("por fecha:", h)
        assert len(h) == 2 and h[0] != h[1]
        assert r.agrupacion() == "fecha"
        txt = lista.get_option_at_index(1).prompt.__str__()
        print("cabecera del trabajo:", txt.split("\n")[1])
        assert "oct" in txt.split("\n")[1] and "entrega" not in txt
        await pilot.click("#ag-trabajos-junto"); await pilot.pause()
        assert cabeceras() == [] and r.agrupacion() == "junto"
        await app.push_screen(r.Plan(r.buscar()["trabajos"][0], "trabajo")); await pilot.pause()
        assert len(list(app.screen.query(".dia"))) == 2   # la fecha y «Cuando puedas» (la subtarea sin fecha)

asyncio.run(main())
asyncio.run(agrupacion())
print("✓ todo bien")
