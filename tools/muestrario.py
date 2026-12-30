#!/usr/bin/env python3
"""Muestrario de temas (y de iconos) para elegir con calma en el navegador.

  python3 tools/muestrario.py TEMAS.toml SALIDA.html [DIBUJO.toml | FONDO.toml …]

Cada tema sale como una ventana del Estudio de mentira (pestañas, una
conversación con Claude, el Gestor, un aviso…) en su versión oscura y en la
clara, con sus 16 colores y el contraste del texto. Con dibujos de icono
(los de tools/icono.py), también cómo queda el icono (de colores fijos: no
cambia con el tema). Con recetas de imagen de fondo (tools/fondo.py), cada
ventana sale además con ese dibujo detrás del texto. Lo abre ts-perfil
muestrario; la página no carga nada de fuera. Solo biblioteca estándar.
"""

from __future__ import annotations

import base64
import html
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fondo as gen_fondo  # noqa: E402
import icono as gen_icono  # noqa: E402
import temas as gen_temas  # noqa: E402

ESTILO = """
:root { color-scheme: light dark; --papel: #f6f4ef; --tinta: #26231f; --suave: #6b655c; --borde: #d9d3c7; }
@media (prefers-color-scheme: dark) { :root { --papel: #1c1b19; --tinta: #ece8df; --suave: #a59f94; --borde: #3a3732; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--papel); color: var(--tinta);
       font: 16px/1.5 system-ui, sans-serif; padding: 24px 16px 48px; }
main { max-width: 1180px; margin: 0 auto; }
h1 { font-size: 1.7rem; margin: 0 0 4px; }
h2 { font-size: 1.25rem; margin: 0; }
.nota, .ayuda { color: var(--suave); margin: 0 0 12px; }
section.tema { border: 1px solid var(--borde); border-radius: 14px; padding: 16px; margin: 20px 0; }
.cabeza { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; margin-bottom: 10px; }
.id { font: 13px ui-monospace, monospace; color: var(--suave); }
.parejas { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 14px; }
.ventana { border-radius: 10px; overflow: hidden; font: 13.5px/1.45 ui-monospace, "BlexMono Nerd Font", monospace;
           box-shadow: 0 2px 10px rgba(0,0,0,.18); }
.ventana .titulo { font: 12px system-ui, sans-serif; padding: 4px 10px; opacity: .8; }
.pestanas { display: flex; gap: 2px; padding: 2px 4px; flex-wrap: wrap; }
.caja { border: 1px solid; border-radius: 4px; padding: 2px 6px; margin-top: 8px; }
.pestanas span { padding: 1px 8px; border-radius: 3px; white-space: nowrap; }
.cuerpo { display: grid; grid-template-columns: 1fr 34%; min-height: 230px; }
.chat { padding: 8px 10px; }
.chat p { margin: 0 0 6px; }
.gestor { padding: 8px; }
.boton { display: inline-block; padding: 0 6px; margin: 2px 2px 0 0; border-radius: 3px; }
.grande { font-weight: 700; letter-spacing: 1px; }
.abajo { padding: 2px 10px; font-style: italic; }
.paleta { display: flex; flex-wrap: wrap; margin-top: 8px; gap: 2px; }
.paleta span { width: 22px; height: 18px; border-radius: 3px; display: inline-block; }
.contraste { font: 12px ui-monospace, monospace; color: var(--suave); margin-top: 6px; }
.malo { color: #c0392b; font-weight: 700; }
.iconos { display: flex; flex-wrap: wrap; gap: 18px; }
figure { margin: 0; text-align: center; }
figure img { image-rendering: pixelated; width: 128px; height: 128px; }
figcaption { font: 13px ui-monospace, monospace; color: var(--suave); }
"""


def e(texto: str) -> str:
    return html.escape(texto, quote=True)


def ventana(t: dict, modo: str, fondo_dibujo: tuple[str, dict] | None = None) -> str:
    p = t[modo]
    a = p["ansi"]
    color_fondo, texto = p["fondo"], p["texto"]

    def c(fg: str, bg: str | None = None, extra: str = "") -> str:
        return f' style="color:{fg};{f"background:{bg};" if bg else ""}{extra}"'

    pestanas = [("🏡 General", True), ("🧬 Genética", False), ("📚 Apuntes", False),
                ("🃏 Repaso", False), ("🌿 Rincón", False), ("🐌 Terminal", False)]
    barra = "".join(f'<span{c(a[0], a[4]) if activa else c(a[7], a[0])}>{e(n)}</span>'
                    for n, activa in pestanas)
    imagen, rotulo = "", ""
    if fondo_dibujo:
        nombre, receta = fondo_dibujo
        png = base64.b64encode(gen_fondo.pintar(receta, p, 480, 270)).decode()
        imagen = f"background-image:url(data:image/png;base64,{png});background-size:cover;"
        rotulo = f" · 🌄 {e(nombre)}"
    return f"""
<div class="ventana" style="background-color:{color_fondo};{imagen}color:{texto}">
  <div class="titulo" style="background:{a[0]};color:{a[7]}">{"🌙 Oscuro" if modo == "oscuro" else "☀️ Claro"}{rotulo}</div>
  <div class="pestanas" style="background:{a[0]}">{barra}</div>
  <div class="cuerpo">
    <div class="chat">
      <p{c(a[7], a[0], "padding:2px 6px;border-radius:3px")}>&gt; ¿Me explicas la mitosis?</p>
      <p><b{c(a[3])}>✨ La mitosis, paso a paso</b></p>
      <p>Una célula se divide en <b>dos iguales</b>:</p>
      <p><span{c(a[4])}>1.</span> Profase <span{c(a[8])}>· se ven los cromosomas</span></p>
      <p><span{c(a[4])}>2.</span> Metafase <span{c(a[8])}>· se ponen en fila</span></p>
      <p><span{c(a[2])}>✓ Guardado en 📚 Apuntes</span></p>
      <p><span{c(a[1])}>✗ No encuentro ese PDF</span> <span{c(a[6])}>(enlace)</span> <span{c(a[5])}>dato</span></p>
      <p class="caja" style="border-color:{a[4]}">&gt; <span{c(a[8])}>¿Qué estudiamos hoy?</span></p>
    </div>
    <div class="gestor" style="background:{a[0]}">
      <div><b{c(a[3])}>16:42</b> <span{c(a[8])}>lunes 3</span></div>
      <div class="grande"{c(a[3])}>🍅 25:00</div>
      <div><span class="boton"{c(a[0], a[4])}>▶ Empezar</span></div>
      <div style="margin-top:6px"><span class="boton"{c(texto, None, f"outline:1px solid {a[8]}")}>📝 Resumir</span>
      <span class="boton"{c(a[0], a[3])}>💡 Explicar</span></div>
    </div>
  </div>
  <div class="abajo"{c(a[8])}>¿no sabes qué hacer? pulsa ❓ encima de donde escribes a Claude</div>
</div>"""


def paleta(p: dict) -> str:
    return "".join(f'<span title="ANSI {i}: {c}" style="background:{c}"></span>'
                   for i, c in enumerate(p["ansi"]))


def contrastes(t: dict) -> str:
    trozos = []
    for modo in ("oscuro", "claro"):
        p = t[modo]
        for que, a, b in (("texto", p["texto"], p["fondo"]), ("7/0", p["ansi"][7], p["ansi"][0]),
                          ("15/0", p["ansi"][15], p["ansi"][0])):
            n = gen_temas.contraste(a, b)
            clase = ' class="malo"' if n < gen_temas.CONTRASTE_MIN else ""
            trozos.append(f'<span{clase}>{modo} {que} {n:.1f}:1</span>')
    return " · ".join(trozos)


def seccion_iconos(dibujos: list[Path]) -> str:
    if not dibujos:
        return ""
    figuras = []
    for ruta in dibujos:
        try:
            dibujo, rgb, _ = gen_icono.cargar_dibujo(ruta)
        except gen_icono.ErrorDibujo as err:
            figuras.append(f"<figure><figcaption class='malo'>{e(ruta.name)}: {e(str(err))}</figcaption></figure>")
            continue
        png = base64.b64encode(gen_icono.icono(128, dibujo, rgb)).decode()
        figuras.append(f'<figure><img alt="{e(ruta.stem)}" src="data:image/png;base64,{png}">'
                       f"<figcaption>{e(ruta.stem)}</figcaption></figure>")
    # Colores fijos: el icono no cambia con el tema.
    return ("<section class='tema'><div class='cabeza'><h2>🖼️ Iconos</h2></div>"
            "<p class='ayuda'>El icono del menú y de la barra de tareas.</p>"
            f"<div class='iconos'>{''.join(figuras)}</div></section>")


def es_fondo(ruta: Path) -> bool:
    try:
        datos = tomllib.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return "capa" in datos or "degradado" in datos


def generar(toml: Path, salida: Path, dibujos: list[Path]) -> None:
    datos = gen_temas.cargar(toml)
    fondos = []
    for ruta in [d for d in dibujos if es_fondo(d)]:
        try:
            fondos.append((ruta.stem, gen_fondo.cargar(ruta)))
        except gen_fondo.ErrorFondo as err:
            raise ValueError(str(err)) from err
    dibujos = [d for d in dibujos if not es_fondo(d)]
    partes = []
    for t in datos["tema"]:
        partes.append(f"""
<section class="tema">
  <div class="cabeza"><h2>{e(t['nombre'])}</h2><span class="id">{e(t['id'])}</span></div>
  <p class="nota">{e(t.get('nota', ''))}</p>
  {''.join(f'<div class="parejas" style="margin-bottom:14px">{ventana(t, "oscuro", f)}{ventana(t, "claro", f)}</div>' for f in fondos or [None])}
  <div class="paleta">{paleta(t['oscuro'])}</div>
  <div class="paleta">{paleta(t['claro'])}</div>
  <div class="contraste">Contraste (mínimo {gen_temas.CONTRASTE_MIN}:1): {contrastes(t)}</div>
</section>""")
    pagina = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Muestrario del Estudio</title><style>{ESTILO}</style></head>
<body><main>
<h1>🎨 Muestrario de tu Estudio</h1>
<p class="ayuda">Así se verían tus colores. Cada tema tiene versión oscura y clara: el Estudio
cambia solo entre ellas con el modo del ordenador. Mira con calma y dile a Claude cuáles te gustan
(puedes quedarte con varios).</p>
{seccion_iconos(dibujos)}
{''.join(partes)}
</main></body></html>
"""
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(pagina, encoding="utf-8", newline="\n")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    toml, salida = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        generar(toml, salida, [Path(a) for a in sys.argv[3:]])
    except (OSError, KeyError, ValueError) as err:
        print(f"✗ No he podido hacer el muestrario: {err}", file=sys.stderr)
        return 1
    print(f"✓ {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
