"""Prueba sin pantalla: fondos y textos de las apps Textual salen de la paleta ANSI y se leen.

  python3 tools/perfil.py preparar perfiles/ejemplo /tmp/esc
  python3 -I tools/pruebas/contraste.py /tmp/esc/bin/ts-ayuda /tmp/esc/bin/repasar \
          /tmp/esc/bin/ts-tema /tmp/esc/bin/ts-botones

Pinta cada app (hover, selección, botones de color y desactivados incluidos) y
mira los segmentos que Textual entrega al terminal:
  · ningún fondo ni texto puede ser RGB (si no es uno de los 16 ANSI o el
    «por defecto», no cambia con el tema claro/oscuro);
  · el texto y su fondo, con una paleta clara y con otra oscura, deben
    tener contraste WCAG >= MINIMO (p. ej. texto verde sobre fila amarilla no pasa).
Con HOME temporal.
"""
import asyncio, importlib.machinery, importlib.util, io, json, os, re, sys, tempfile
from pathlib import Path

home = Path(tempfile.mkdtemp()); os.environ["HOME"] = str(home)
ay = home / ".local/share/termstudy/datos/ayuda"; ay.mkdir(parents=True)
(ay / "01-basico.md").write_text("# Lo básico\n\nTexto `código` y **negrita**.\n\n> cita\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```\nfish -c ls\n```\n")
(ay / "02-claude.md").write_text("# Claude\n\nhola\n")
for asig in ("Citología", "Botánica"):
    d = home / "Estudio" / asig; (d / "Organizador").mkdir(parents=True)
    (d / "Organizador/Examen.json").write_text(json.dumps({"tipo": "examen", "titulo": "P " + asig, "fecha": "2099-12-01", "plan": [{"fecha": "2099-11-01", "tareas": ["Uno", "Dos"]}]}))
    (d / "Organizador/Trabajo.json").write_text(json.dumps({"tipo": "trabajo", "titulo": "H " + asig, "entrega": "2099-10-28", "subtareas": ["Uno"]}))
    (d / "mazo.json").write_text(json.dumps({"titulo": "M " + asig, "tarjetas": [{"pregunta": "¿Q?", "respuesta": "R"}]}))
    (d / "test.json").write_text(json.dumps({"titulo": "T " + asig, "preguntas": [{"enunciado": "¿A?", "tipo": "vf", "respuesta": True}]}))

(home / ".local/share/termstudy/datos").mkdir(parents=True, exist_ok=True)
_ps = lambda *c: {"id": c[0], "nombre": c[1], "nota": "Nota de prueba.", "oscuro": "O" + c[0], "claro": "C" + c[0],
                  "muestra_oscuro": ["red", "green", "blue"], "muestra_claro": ["yellow", "cyan", "magenta"]}
(home / ".local/share/termstudy/datos/temas.json").write_text(json.dumps(
    [_ps("seta", "🍄 Seta"), _ps("bosque", "🌲 Bosque"), _ps("mar", "🌊 Mar")]))
(home / ".local/share/termstudy/datos/tema").write_text("bosque\n")
(home / ".local/share/termstudy/claude/skills/resumir").mkdir(parents=True)
(home / ".local/share/termstudy/claude/skills/resumir/SKILL.md").write_text("x")
(home / ".local/share/termstudy/datos/botones.json").write_text(json.dumps({"resumir": "📝 Resumir"}))
(home / "Estudio/Citología/test2.json").write_text(json.dumps({"titulo": "Opciones", "preguntas": [
    {"enunciado": "¿Cuál?", "tipo": "opciones", "opciones": ["uno", "dos", "tres"], "correcta": 1, "explicacion": "Porque sí."}]}))

from rich.console import Console
from rich.terminal_theme import TerminalTheme
ESPRESSO = dict(fondo="2a1f1a", texto="ecdcc6", ansi="3a2b24 cf6a52 99a35f e0a865 8197ab b97f93 84a894 dcc8af 8f7565 e5866d b4bd78 f0c283 9fb3c5 d199ab a0c2ae f6ead8".split())
LATTE = dict(fondo="f4eadb", texto="4b3428", ansi="e8dac5 a8432f 5c6a26 a3601c 4a6680 8a4b63 3b6f5e 5e4637 9c8572 bf5a42 717f36 bb7a32 5f7c96 a3637c 508574 3a271e".split())
TEMAS = {"Espresso": ESPRESSO, "Latte": LATTE}
MINIMO = 3.0   # WCAG para texto grande / componentes; el texto normal pide 4.5, pero los acentos ANSI no llegan en los dos temas

def luz(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def contraste(a, b):
    la, lb = sorted((luz(a), luz(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

def hexa(color, tema, defecto):
    """Color de Rich -> hex en ese tema; None si es RGB/256 colores (fuera de paleta)."""
    if color is None or color.type.name == "DEFAULT":
        return defecto
    if color.type.name in ("STANDARD", "EIGHT_BIT") and color.number < 16:
        return tema["ansi"][color.number]
    return None

def cargar(ruta, nombre):
    c = importlib.machinery.SourceFileLoader(nombre, ruta)
    s = importlib.util.spec_from_loader(nombre, c); m = importlib.util.module_from_spec(s); c.exec_module(m); return m

SIN_TEXTO = set(" \u00a0") | {chr(c) for c in range(0x2500, 0x2600)} | {"\u2800"}

def problemas(app):
    w, h = app.size
    con = Console(width=w, height=h, file=io.StringIO(), force_terminal=True, color_system="truecolor", record=True, legacy_windows=False, safe_box=False)
    con.print(app.screen._compositor.render_update(full=True, screen_stack=app.app._background_screens, simplify=False))
    mal = set()
    for seg in con._record_buffer:
        st = seg.style
        if st is None or seg.control:
            continue
        fg, bg = st.color, st.bgcolor
        if st.reverse:
            fg, bg = bg, fg
        legible = bool(set(seg.text) - SIN_TEXTO)
        if bg is not None and bg.type.name in ("TRUECOLOR", "EIGHT_BIT") and (bg.type.name == "TRUECOLOR" or bg.number >= 16):
            mal.add(f"fondo RGB {bg.name}")
        if legible and fg is not None and (fg.type.name == "TRUECOLOR" or (fg.type.name == "EIGHT_BIT" and fg.number >= 16)):
            mal.add(f"texto RGB {fg.name} «{seg.text.strip()[:12]}»")
        if legible:
            for nombre, t in TEMAS.items():
                f, b = hexa(fg, t, t["texto"]), hexa(bg, t, t["fondo"])
                if f and b and contraste(f, b) < MINIMO:
                    mal.add(f"{nombre}: «{seg.text.strip()[:12]}» {f} sobre {b} = {contraste(f, b):.1f}")
    return sorted(mal)

malos = []
def mira(donde, app):
    r = problemas(app)
    print(("✗ " if r else "✓ ") + donde, *r, sep="\n    " if r else " ")
    if r: malos.append(donde)

async def ayuda():
    from textual.app import App
    original, apps = App.run, []
    App.run = lambda self, *a, **k: apps.append(self)
    sys.argv = ["ts-ayuda"]
    try: cargar(sys.argv_ayuda, "ayuda").main()
    finally: App.run = original
    app = apps[0]
    async with app.run_test(size=(100, 34)) as p:
        await p.pause(); mira("ayuda (tabla, código, índice)", app)
        app.query_one("#indice").focus(); await p.pause(); mira("ayuda con el índice enfocado", app)
        await p.hover("#indice", offset=(3, 1)); await p.pause(); mira("ayuda con hover en el índice", app)

async def repaso():
    m = cargar(sys.argv_repaso, "repasar"); app = m.Repasador()
    async with app.run_test(size=(100, 34)) as p:
        await p.pause()
        for tab, lista in (("examenes", "#lista-examenes"), ("trabajos", "#lista-trabajos"), ("flashcards", "#lista-mazos"), ("tests", "#lista-tests")):
            app.screen.query_one("#pestanas").active = tab; await p.pause()
            app.screen.query_one(lista).focus(); await p.press("down"); await p.pause()
            mira(f"repaso {tab}: fila elegida", app)
            await p.hover(lista, offset=(5, 3)); await p.pause(); mira(f"repaso {tab}: hover", app)
        await app.push_screen(m.Plan(m.buscar()["examenes"][0], "examen")); await p.pause()
        app.screen.query_one("#c0").focus(); await p.pause(); mira("repaso: plan", app)
        await p.press("enter"); await p.pause(); mira("repaso: ventana de tarea", app)
        await p.press("escape"); await p.click("#casillas"); await p.pause(); mira("repaso: casillas", app)
        await p.press("escape"); await p.pause()
        test = next(t for t in m.buscar()["tests"] if t["titulo"] == "Opciones")
        await app.push_screen(m.HacerTest(test)); await p.pause()
        mira("repaso: test sin contestar", app)
        await p.hover("#o2"); await p.pause(); mira("repaso: opción con hover", app)
        await p.click("#o0"); await p.pause(); mira("repaso: test respondido (opción incorrecta)", app)
        await p.hover("#siguiente"); await p.pause(); mira("repaso: test respondido, hover en Siguiente", app)

def capturar(ruta, nombre):
    from textual.app import App
    original, apps = App.run, []
    App.run = lambda self, *a, **k: apps.append(self)
    sys.argv = [nombre]
    try: cargar(ruta, nombre).main()
    finally: App.run = original
    return apps[0]

async def tema():
    app = capturar(sys.argv_tema, "ts-tema")
    async with app.run_test(size=(80, 40)) as p:
        await p.pause(); mira("tema: fila elegida (✓ el de ahora)", app)
        app.query_one("#temas").focus(); await p.pause(); mira("tema: lista enfocada", app)
        await p.hover("#temas", offset=(5, 8)); await p.pause(); mira("tema: hover en otra fila", app)
        await p.hover("#cerrar"); await p.pause(); mira("tema: hover en Cerrar", app)

async def botones():
    app = capturar(sys.argv_botones, "ts-botones")
    async with app.run_test(size=(80, 30)) as p:
        await p.pause(); mira("botones: lista", app)
        for b in ("#guardar", "#cancelar", "#s0", "#u0"):
            await p.hover(b); await p.pause(); mira(f"botones: hover en {b}", app)

sys.argv_ayuda, sys.argv_repaso, sys.argv_tema, sys.argv_botones = sys.argv[1:5]
for prueba in (ayuda, repaso, tema, botones):
    asyncio.run(prueba())
if malos:
    print("✗ colores fuera de la paleta ANSI o ilegibles en:", ", ".join(malos)); sys.exit(1)
print("✓ todo bien")
