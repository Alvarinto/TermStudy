"""Prueba sin pantalla de 🔧 ts-botones (cambiar sitio, orden, guardar, cancelar).

  python3 tools/perfil.py preparar perfiles/ejemplo /tmp/esc
  python3 -I tools/pruebas/botones.py /tmp/esc/bin/ts-botones      (con Textual instalado)

Usa un HOME temporal: no toca nada del usuario.
"""
import asyncio, importlib.machinery, importlib.util, json, os, sys, tempfile
from pathlib import Path

home = Path(tempfile.mkdtemp()); os.environ["HOME"] = str(home); os.environ.pop("TERMSTUDY", None)
ts = home / ".local/share/termstudy"
for nombre in ("resumir", "esquema", "glosario", "nueva-asignatura"):
    (ts / "claude/skills" / nombre).mkdir(parents=True); (ts / "claude/skills" / nombre / "SKILL.md").write_text("x")
(ts / "datos").mkdir(parents=True)
(ts / "datos/botones.json").write_text(json.dumps({"resumir": "📝 Resumir", "esquema": "🧩 Esquema"}))
(ts / "datos/perfil.env").write_text("P_PANEL_SKILLS='resumir, esquema'\nP_PANEL_MAS='glosario'\n")
# La persona no ha tocado nada salvo el orden; «borrada» ya no está instalada.
(ts / "datos/panel.json").write_text(json.dumps({"version": 1, "orden": ["resumir", "borrada", "esquema"],
                                                  "sitios": {"borrada": "vista"}}))

cargador = importlib.machinery.SourceFileLoader("botones", sys.argv[1])
spec = importlib.util.spec_from_loader("botones", cargador); b = importlib.util.module_from_spec(spec); cargador.exec_module(b)
panel = ts / "datos/panel.json"
def leer():
    """(skill, sitio efectivo) en el orden guardado: sitio guardado o, si no, el del perfil."""
    d = json.loads(panel.read_text())
    perfil = {"resumir": "vista", "esquema": "vista", "glosario": "mas"}
    return [(k, d["sitios"].get(k, perfil.get(k, "oculto"))) for k in d["orden"]]

def ejecutar(guion):
    # La app se construye dentro de main(): se captura con run_test sobre la clase.
    from textual.app import App
    original = App.run
    clases = []
    def run(self, *a, **k):
        clases.append(self); return None
    App.run = run
    try:
        b.main()
    finally:
        App.run = original
    return clases[0]

async def main():
    sys.argv = [sys.argv[0]]
    antes = panel.read_text()
    app = ejecutar(None)
    async with app.run_test(size=(80, 30)) as pilot:
        await pilot.pause()
        # Se ve: resumir, esquema, glosario («borrada» no está instalada; nueva-asignatura no es botón)
        await pilot.click("#s0"); await pilot.pause()        # resumir: vista → mas
        await pilot.click("#d0"); await pilot.pause()        # baja resumir
        await pilot.click("#cancelar"); await pilot.pause()
    assert panel.read_text() == antes
    print("cancelar no toca nada")
    app = ejecutar(None)
    async with app.run_test(size=(80, 30)) as pilot:
        await pilot.pause()
        await pilot.click("#s0"); await pilot.pause()
        await pilot.click("#d0"); await pilot.pause()
        await pilot.click("#guardar"); await pilot.pause()
    d = json.loads(panel.read_text())
    print("guardado:", d)
    assert d["orden"] == ["esquema", "borrada", "resumir", "glosario"], d
    assert d["sitios"] == {"resumir": "mas", "borrada": "vista"}, d  # solo lo distinto del perfil; la no instalada se conserva
    assert not list(panel.parent.glob("panel.*.tmp"))
    # El perfil cambia glosario a la vista: como no se tocó, se mueve; resumir (tocada) se queda.
    (ts / "datos/perfil.env").write_text("P_PANEL_SKILLS='resumir, esquema, glosario'\nP_PANEL_MAS=''\n")
    assert [(e["skill"], e["sitio"]) for e in b.estado_completo(b.partida_del_perfil())
            if e["skill"] != "borrada"] == [("esquema", "vista"), ("resumir", "mas"), ("glosario", "vista")]
    # --crear no pisa un panel.json existente
    sys.argv = [sys.argv[0], "--crear", "esquema", "resumir"]
    b.main()
    assert json.loads(panel.read_text()) == d
    panel.unlink(); b.main()
    assert json.loads(panel.read_text())["orden"] == ["esquema", "resumir"]

asyncio.run(main())
print("✓ todo bien")
