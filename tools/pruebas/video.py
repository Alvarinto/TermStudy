#!/usr/bin/env python3
"""Pruebas de «ts-video» y del motor de vídeos, en un HOME temporal.

  python3 tools/pruebas/video.py

Monta el ejemplo, comprueba los rechazos, la copia al rehacer y que el HTML es
autónomo; con Chromium (o compatible), además revisa que no haya errores ni
textos pisados.
"""

import importlib.machinery
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
EJEMPLO = REPO / "tools/pruebas/video-ejemplo.js"
MOTOR = REPO / "claude/skills/video/motor"
FALLOS = []


def comprobar(que: str, bien: bool, detalle: str = "") -> None:
    print(("✓ " if bien else "✗ ") + que)
    if not bien:
        FALLOS.append(que)
        if detalle:
            print("    " + detalle.strip().replace("\n", "\n    "))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        probar(Path(tmp))
    print(f"\n{len(FALLOS)} fallos" if FALLOS else "\nTodo bien.")
    return 1 if FALLOS else 0


def probar(casa: Path) -> None:
    entorno = {**os.environ, "HOME": str(casa), "USERPROFILE": str(casa),
               "TERMSTUDY": str(casa / "ts"), "PYTHONUTF8": "1"}

    def ts(*args, **extra) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(REPO / "bin/ts-video"), *map(str, args)],
                              env={**entorno, **extra}, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120, check=False)

    def dice(r) -> str:
        return f"salida {r.returncode}\n{r.stdout}{r.stderr}"

    estudio = casa / "Estudio"
    carpeta = estudio / "Biología/Vídeos"
    video = carpeta / "✨ Vídeo - Muestrario </title> & más.html".replace("</title>", "de prueba")

    r = ts("montar", EJEMPLO, video)
    comprobar("monta el ejemplo", r.returncode == 0 and video.is_file(), dice(r))
    if not video.is_file():
        return
    pagina = video.read_text(encoding="utf-8")

    comprobar("lleva la protección contra conexiones", "default-src 'none'" in pagina)
    fuera = re.findall(r"""<[^>]+\s(?:src|href)\s*=|<link\b|@import\b|url\(\s*["']?(?:https?:|//)""",
                       pagina.split("<script>")[0])
    comprobar("el HTML es autónomo (sin src, href ni hojas de fuera)", not fuera, str(fuera))
    comprobar("no quedan huecos de la plantilla", not re.search(r"<!--ts:|/\*ts:", pagina))
    comprobar("no queda ningún archivo temporal", not list(carpeta.glob(".video-*")))

    marcadores = [f.name for f in MOTOR.iterdir()
                  if re.search(r"@[A-Z][A-Z0-9_]*@|@INCLUIR:", f.read_text(encoding="utf-8"))]
    comprobar("el motor no tiene nada que parezca un marcador de perfil", not marcadores, str(marcadores))

    navegador_lento(casa, video)

    def escenas(nombre: str, js: str) -> Path:
        ruta = casa / nombre
        ruta.write_text(js, encoding="utf-8")
        return ruta

    base = "video({ titulo: 'T', capitulos: [ { titulo: 'C', duracion: 4, subtitulos: [], dibujar(e, t) { %s } } ] });\n"

    for nombre, js in {
        "fetch": "fetch('datos.json')",
        "XMLHttpRequest": "new XMLHttpRequest()",
        "WebSocket": "new WebSocket('ws://x')",
        "import": "import('./x.js')",
        "src externo": "const i = new Image(); i.src = 'https://ejemplo.es/a.png'",
        "href externo": "document.body.setAttribute('href', '//ejemplo.es')",
        "plantilla con fetch": "const s = `a ${fetch('x')} b`",
        "location.assign": "location.assign('https://ejemplo.es')",
        "location.replace": "location.replace('https://ejemplo.es')",
        "globalThis.open": "globalThis.open('https://ejemplo.es')",
    }.items():
        salida = estudio / "✨ Vídeo - Rechazado.html"
        r = ts("montar", escenas("mala.js", base % js), salida)
        comprobar(f"rechaza {nombre}", r.returncode != 0 and not salida.exists()
                  and "sin conexión" in r.stderr, dice(r))

    for nombre, js in {
        "location": "const u = location", "location.href": "location.href = 'x'",
        "document.location": "document.location.reload()", "document.write": "document.write('a')",
        ".click()": "a.click()", "window[…]": "window['loca' + 'tion']", "self[…]": "self['fetch']",
        "globalThis[…]": "globalThis[x]", "history": "history.back()", "navigator": "navigator.language",
        "innerHTML": "document.body.innerHTML = 'x'",
        "src en un objeto": "Object.assign(new Image(), { src: 'https://ejemplo.es/a.png' })",
        "url() en un estilo": "document.body.style.background = 'url(https://ejemplo.es/a.png)'",
    }.items():
        salida = estudio / "✨ Vídeo - Rechazado.html"
        r = ts("montar", escenas("mala.js", base % js), salida)
        comprobar(f"rechaza {nombre}", r.returncode != 0 and not salida.exists(), dice(r))

    legitimo = base % ("const datos = {}; datos.history = 1; e.texto('a', { x: 640, y: 360, texto: "
                       "'El poster: https://a.es, <img src=\"https://a.es\">, a.href = \"//x\", "
                       "body { background: url(https://a.es) } @import y location.history.click()' })")
    r = ts("montar", escenas("legitimo.js", legitimo), estudio / "✨ Vídeo - Legítimo.html")
    comprobar("admite direcciones, HTML y CSS de ejemplo dentro de un texto", r.returncode == 0, dice(r))

    inocente = base % ("/* fetch( ) e import */ e.texto('a', { x: 640, y: 360, texto: "
                       "'Importa: fetch( ) y https://ejemplo.es </script><!-- fin' })")
    otro = estudio / "✨ Vídeo - Textos.html"
    r = ts("montar", escenas("inocente.js", inocente), otro)
    comprobar("admite esas palabras dentro de textos y comentarios", r.returncode == 0, dice(r))
    comprobar("protege «</script» dentro de las escenas",
              otro.is_file() and otro.read_text(encoding="utf-8").count("</script>") == 3)

    for que, ruta in {"fuera de ~/Estudio": casa / "✨ Vídeo - Fuera.html",
                      "con «..»": estudio / "../✨ Vídeo - Fuera.html",
                      "sin el nombre «✨ Vídeo - »": estudio / "apuntes.html",
                      "solo espacios tras el prefijo": estudio / "✨ Vídeo -   .html",
                      "en .copias": estudio / ".copias/✨ Vídeo - X.html",
                      "en .COPIAS (mayúsculas)": estudio / ".COPIAS/✨ Vídeo - X.html"}.items():
        r = ts("montar", EJEMPLO, ruta)
        comprobar(f"no escribe {que}", r.returncode != 0 and not ruta.exists(), dice(r))
    nfd = estudio / unicodedata.normalize("NFD", "✨ Vídeo - Tema NFD.html")
    r = ts("montar", escenas("nfd.js", base % ""), nfd)
    comprobar("con nombre en NFD saca bien el título",
              r.returncode == 0 and "<title>Tema NFD</title>" in nfd.read_text(encoding="utf-8"), dice(r))
    if os.name != "nt":
        (casa / "otro").mkdir()
        (estudio / "atajo").symlink_to(casa / "otro")
        r = ts("montar", EJEMPLO, estudio / "atajo/✨ Vídeo - Enlace.html")
        comprobar("no sigue un enlace hacia fuera", r.returncode != 0 and not list((casa / "otro").iterdir()),
                  dice(r))

    antes = video.read_bytes()
    r = ts("montar", EJEMPLO, video)
    comprobar("no pisa uno que ya existe", r.returncode != 0 and video.read_bytes() == antes, dice(r))
    r = ts("montar", escenas("nueva.js", base % ""), video, "--rehacer")
    copias = list((estudio / ".copias").rglob("*.html"))
    comprobar("--rehacer deja copia del anterior",
              r.returncode == 0 and len(copias) == 1 and copias[0].read_bytes() == antes
              and video.read_bytes() != antes, dice(r))
    ts("montar", EJEMPLO, video, "--rehacer")

    # Permiso del hook de la terminal: escenas en Vídeos/.escenas/*.js sí (con copia),
    # pero una copia en .copias/ o unos apuntes siempre preguntan.
    def hook(ruta: Path) -> str:
        entrada = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(ruta)}, "cwd": str(estudio)})
        p = subprocess.run([sys.executable, str(REPO / "claude/termstudy/permisos-estudio.py")],
                           input=entrada, env=entorno, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30, check=False)
        return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]

    borrador = carpeta / ".escenas/Tema.js"
    borrador.parent.mkdir(parents=True, exist_ok=True)
    borrador.write_text("// v1\n", encoding="utf-8")
    copia_escena = estudio / ".copias/2026-12-29/Biología/Vídeos/.escenas/Tema (10.00.00).js"
    copia_escena.parent.mkdir(parents=True, exist_ok=True)
    copia_escena.write_text("// copia\n", encoding="utf-8")
    otro_js = carpeta / "notas.js"
    otro_js.write_text("// nota\n", encoding="utf-8")
    comprobar("permisos-estudio: deja retocar Vídeos/.escenas/*.js con copia", hook(borrador) == "allow")
    comprobar("permisos-estudio: pregunta antes de tocar una copia en .copias/", hook(copia_escena) == "ask")
    comprobar("permisos-estudio: pregunta antes de tocar otro .js en Vídeos/", hook(otro_js) == "ask")

    # Con ~/Estudio enlazado a otra carpeta, y dos cambios seguidos: dos copias.
    if os.name != "nt":
        otra = casa / "enlazada"
        (otra / "real").mkdir(parents=True)
        (otra / "Estudio").symlink_to(otra / "real")
        apuntes = otra / "Estudio/apuntes.md"
        decisiones = []
        for version in ("original", "cambiado"):
            apuntes.write_text(version, encoding="utf-8")
            entrada = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(apuntes)}})
            p = subprocess.run([sys.executable, str(REPO / "claude/termstudy/permisos-estudio.py")],
                               input=entrada, env={**entorno, "HOME": str(otra)}, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=30, check=False)
            decisiones.append(json.loads(p.stdout or "{}").get("hookSpecificOutput", {}).get("permissionDecision"))
        guardadas = sorted(f.read_text(encoding="utf-8") for f in (otra / "real/.copias").rglob("*.md"))
        comprobar("permisos-estudio: con ~/Estudio enlazado pregunta y guarda las dos copias",
                  decisiones == ["ask", "ask"] and guardadas == ["cambiado", "original"],
                  f"{decisiones} {guardadas} {p.stderr}")

    r = ts("revisar", video, TS_NAVEGADOR="no-hay-ninguno")
    comprobar("sin navegador compatible avisa y no falla", r.returncode == 0 and "no hay Chromium" in r.stdout,
              dice(r))
    r = ts("revisar", video, TS_NAVEGADOR=sys.executable)
    comprobar("TS_NAVEGADOR no ejecuta un programa cualquiera", r.returncode == 0 and "no hay Chromium" in r.stdout,
              dice(r))
    suelto = escenas("suelto.html", "<html></html>")
    r = ts("revisar", suelto)
    comprobar("no revisa un HTML cualquiera", r.returncode != 0, dice(r))
    falso = escenas("falso.html", '<html><head><!-- <meta name="generator" content="ts-video"> '
                    'Content-Security-Policy --></head><body></body></html>')
    r = ts("revisar", falso)
    comprobar("no revisa un HTML con la marca y CSP comentadas", r.returncode != 0, dice(r))
    script_antes = escenas("antes.html", '<html><head><script>1</script>'
                           '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
                           'script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src data:; '
                           'base-uri \'none\'; form-action \'none\'">'
                           '<meta name="generator" content="ts-video"></head></html>')
    r = ts("revisar", script_antes)
    comprobar("no revisa un HTML con <script> antes de la CSP", r.returncode != 0, dice(r))

    r = ts("revisar", video)
    if "no hay Chromium" in r.stdout:
        print("· sin navegador: no se prueban las capturas")
        return
    capturas = list((casa / "ts/cache/videos").rglob("cap*.png"))
    comprobar("revisar: 3 capturas por capítulo", len(capturas) == 15, dice(r))
    for tema in ("claro", "oscuro"):
        if tema == "oscuro":
            r = ts("revisar", video, "--tema", tema)
        comprobar(f"el ejemplo no tiene errores ni textos pisados ({tema})",
                  r.returncode == 0 and "Sin errores ni textos pisados" in r.stdout, dice(r))
    todas = list((casa / "ts/cache/videos").rglob("cap*.png"))
    comprobar("revisar --tema oscuro conserva las capturas claras", len(todas) == 30, str(len(todas)))
    r = ts("revisar", video, "--en", "1:pregunta,resumen")
    comprobar("revisar --en captura pregunta y resumen sin borrar el resto",
              r.returncode == 0 and len(list((casa / "ts/cache/videos").rglob("cap*.png"))) == 32, dice(r))

    roto = estudio / "✨ Vídeo - Roto.html"
    js = ("video({ titulo: 'T', capitulos: [\n"
          "  { titulo: 'Bien', duracion: 4, dibujar(e) {\n"
          "    e.caja('a', { x: 100, y: 200, w: 300, h: 100, texto: 'Uno' });\n"
          "    e.texto('b', { x: 250, y: 250, texto: 'Encima' });\n"
          "    e.grupo('chico', { x: 300, y: 500, escala: 0.5 }, (g) => {\n"
          "      g.texto('mini', { x: 0, y: 0, texto: 'Muy pequeño' }); });\n"
          "    e.texto('c', { x: 1260, y: 500, texto: 'Se sale por la derecha' }); } },\n"
          "  { titulo: 'Mal', duracion: 4, dibujar(e) {\n"
          "    noExiste(e); } },\n"
          "] });\n")
    ts("montar", escenas("rota.js", js), roto)
    r = ts("revisar", roto)
    comprobar("dice el error de una escena y su línea",
              r.returncode == 1 and "noExiste" in r.stdout and "línea 9 de las escenas" in r.stdout, dice(r))
    comprobar("avisa de textos pisados", "se pisan «Uno» y «Encima»" in r.stdout, dice(r))
    comprobar("avisa de textos demasiado pequeños", "letra demasiado pequeña «Muy pequeño»" in r.stdout, dice(r))
    comprobar("avisa de textos que se salen", "se sale del escenario «Se sale" in r.stdout, dice(r))

    # Un dato que falta se dice una vez, con su ayuda, su nombre y la línea.
    js = ("video({ titulo: 'T', capitulos: [ { titulo: 'Falta', duracion: 4, dibujar(e) {\n"
          "  e.flecha('x', { de: [1, 2] }); } } ] });\n")
    falta = estudio / "✨ Vídeo - Falta.html"
    ts("montar", escenas("falta.js", js), falta)
    r = ts("revisar", falta)
    comprobar("dice qué dato falta, una sola vez y con su línea",
              r.stdout.count("flecha «x»: falta «a» (línea 2 de las escenas)") == 1, dice(r))

    # El mismo nombre en dos asignaturas: capturas en carpetas distintas.
    gemelo = estudio / "Historia/✨ Vídeo - Falta.html"
    ts("montar", casa / "falta.js", gemelo)
    ts("revisar", gemelo)
    carpetas = list((casa / "ts/cache/videos").glob("✨ Vídeo - Falta - *"))
    comprobar("cada vídeo tiene su carpeta de capturas", len(carpetas) == 2, str(carpetas))


def navegador_lento(casa: Path, video: Path) -> None:
    """Un navegador que tarda más que el primer intento, pero no que el segundo."""
    if os.name == "nt":
        return   # el navegador falso es un script de sh
    sys.dont_write_bytecode = True   # nada de __pycache__ en bin/
    cargador = importlib.machinery.SourceFileLoader("ts_video", str(REPO / "bin/ts-video"))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader("ts_video", cargador))
    cargador.exec_module(modulo)
    falso = casa / "navegador"
    falso.write_text("#!/bin/sh\necho x >> \"$0.veces\"\nsleep 2\n"
                     "echo '<pre id=\"ts-informe\">{\"errores\": []}</pre>'\n", encoding="utf-8")
    falso.chmod(0o755)
    modulo.LIMITE_CAPTURA = 1.3
    try:
        r = modulo.insistir(str(falso), video, "foto", None, time.monotonic() + 20)
    except modulo.Fallo as e:
        r = str(e)
    veces = (casa / "navegador.veces").read_text().count("x")
    comprobar("a un navegador lento le da más tiempo la segunda vez", r == {"errores": []} and veces == 2, f"{r} {veces}")


if __name__ == "__main__":
    sys.exit(main())
