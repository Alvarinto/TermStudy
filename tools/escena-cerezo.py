"""Dibuja la escena del tema «Cerezo y ginkgo» de la app de escritorio.

  python3 tools/escena-cerezo.py
      plugins/termstudy/hooks/escena-cerezo.ts
  python3 tools/escena-cerezo.py --svg ARCHIVO.svg
      solo el SVG, para verlo en el navegador

Un cerezo en flor a la derecha, una rama de ginkgo arriba a la izquierda y
hojas y pétalos que caen; de día o de noche según el modo de la app. Con
semilla fija: sale siempre el mismo dibujo. El motor de Claude Code no admite
más de 131 072 caracteres ni imágenes o tipografías dentro del SVG. Quien pide
menos movimiento ve la escena quieta: cada pieza tiene su sitio en el atributo
`transform`, que la animación sustituye. Solo biblioteca estándar.
"""

import argparse
import math
import random
from pathlib import Path

SALIDA = Path(__file__).resolve().parent.parent / "plugins/termstudy/hooks/escena-cerezo.ts"
SEMILLA = 11
azar = random.Random(SEMILLA)

ESTILO = """
.s0{stop-color:#fbd3e0}.s1{stop-color:#fde3ea}.s2{stop-color:#fff1ec}
.sun{fill:#fff6ee}.halo{fill:#fff6ee;opacity:.35}
.m1{fill:#f7cbd9}.m2{fill:#f3bacd}.m3{fill:#eeaac2}
.w{fill:#6b4048}.ws{fill:none;stroke:#6b4048;stroke-width:4;stroke-linecap:round}.wl{fill:none;stroke:#8f5f66;stroke-width:4;stroke-linecap:round}
.c1{fill:#e58aac}.c2{fill:#f2a5c0}.c3{fill:#f9c3d5}.c4{fill:#fde0e9}
.f1{fill:#fff0f4}.f2{fill:#fbd0de}.h{fill:none;stroke:#d4567f;stroke-width:3.2;stroke-linecap:round}
.g1{fill:#f2c14a}.g2{fill:#e9ae35}.g3{fill:#f7d272}
.gs{fill:none;stroke:#c08a2a;stroke-width:2.6;stroke-linecap:round}.gv{fill:none;stroke:#b57f22;stroke-width:1;opacity:.5}
.p1{fill:#f08db0}.p2{fill:#fff3f6}.pt{fill:#fbd5e1}
.fa{animation:fa 30s linear infinite}.sw{animation:sw 6s ease-in-out infinite alternate}
.br{transform-origin:0 30px;animation:br 9s ease-in-out infinite alternate}
@keyframes fa{from{transform:translate(110px,-70px)}to{transform:translate(-150px,1070px)}}
@keyframes sw{from{transform:translate(-26px,0) rotate(-38deg)}to{transform:translate(26px,8px) rotate(42deg)}}
@keyframes br{from{transform:rotate(-.8deg)}to{transform:rotate(1.2deg)}}
@media (prefers-color-scheme:dark){
.s0{stop-color:#1f0f1b}.s1{stop-color:#341a2b}.s2{stop-color:#54283f}
.sun{fill:#b9788f}.halo{fill:#f6b9c8;opacity:.09}
.m1{fill:#44203a}.m2{fill:#371a2f}.m3{fill:#2a1324}
.w{fill:#5a3141}.ws{stroke:#5a3141}.wl{stroke:#7d4a5c}
.c1{fill:#7d3459}.c2{fill:#a94c78}.c3{fill:#cd6f98}.c4{fill:#e79ab8}
.f1{fill:#f9cbdb}.f2{fill:#e08fb0}.h{stroke:#8e2f58}
.g1{fill:#d9a23a}.g2{fill:#c48a2a}.g3{fill:#ecc25f}.gs{stroke:#8f6420}.gv{stroke:#7a5114}
.p1{fill:#d97a9f}.p2{fill:#f4c3d3}.pt{fill:#8a4263}
}"""


# ── Trazos ──────────────────────────────────────────────────────────────

def curva(puntos, pasos):
    """Los puntos de una curva suave (Catmull-Rom) que pasa por `puntos`."""
    p = [puntos[0], *puntos, puntos[-1]]
    res = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(pasos):
            t = k / pasos
            res.append(tuple(
                .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                      + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return [*res, puntos[-1]]


def rama(puntos, ancho, fin):
    """Una rama que se afina de `ancho` a `fin`: su contorno y su eje."""
    eje = curva(puntos, 5)
    izquierda, derecha = [], []
    for i, (x, y) in enumerate(eje):
        x0, y0 = eje[max(0, i - 1)]
        x1, y1 = eje[min(len(eje) - 1, i + 1)]
        largo = math.hypot(x1 - x0, y1 - y0) or 1
        t = i / (len(eje) - 1)
        medio = (ancho + (fin - ancho) * t ** .8) / 2 * (1 + azar.uniform(-.07, .07))
        nx, ny = -(y1 - y0) / largo * medio, (x1 - x0) / largo * medio
        izquierda.append((x + nx, y + ny))
        derecha.append((x - nx, y - ny))
    contorno = izquierda + derecha[::-1]
    return "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in contorno) + "Z", eje


def mata(x, y, radio):
    """Una mancha redondeada e irregular de flores (coordenadas relativas: ocupan menos)."""
    n = 7
    giro = azar.random() * 6
    vertices = []
    for i in range(n):
        a = giro + i * 2 * math.pi / n
        r = radio * azar.uniform(.78, 1.15)
        vertices.append((x + math.cos(a) * r * 1.12, y + math.sin(a) * r * .88))

    def medio(a, b):
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2

    inicio = medio(vertices[-1], vertices[0])
    ax, ay = round(inicio[0]), round(inicio[1])
    tramos = []
    for i, (vx, vy) in enumerate(vertices):
        fin = medio((vx, vy), vertices[(i + 1) % n])
        fx, fy = round(fin[0]), round(fin[1])
        tramos.append(f"{vx - ax:.0f} {vy - ay:.0f} {fx - ax:.0f} {fy - ay:.0f}")
        ax, ay = fx, fy
    return f"M{round(inicio[0])} {round(inicio[1])}q" + " ".join(tramos) + "z"


def flor(x, y, radio):
    """Una flor de cerezo: cinco pétalos con su muesca."""
    giro = azar.random() * 6
    aplaste = azar.uniform(.7, 1)
    d = ""
    for i in range(5):
        a = giro + i * 2 * math.pi / 5

        def en(r, da):
            return f"{x + math.cos(a + da) * r * radio:.1f} {y + math.sin(a + da) * r * radio * aplaste:.1f}"

        d += (f"M{x:.0f} {y:.0f}Q{en(.8, -.75)} {en(1, -.2)}L{en(.86, 0)}L{en(1, .2)}"
              f"Q{en(.8, .75)} {x:.0f} {y:.0f}")
    return d


# ── Cerezo (caja de 850×1130) ───────────────────────────────────────────

TRONCO = [(735, 1015), (706, 890), (728, 760), (690, 640), (704, 500)]
RAMAS = [
    ([(724, 770), (650, 655), (545, 590), (430, 565), (330, 590)], 40, 7),
    ([(692, 645), (610, 500), (500, 400), (370, 345), (225, 365)], 46, 7),
    ([(704, 510), (672, 370), (590, 250), (470, 180), (350, 170)], 44, 6),
    ([(704, 510), (760, 380), (800, 250), (790, 130)], 40, 7),
    ([(726, 750), (800, 640), (880, 580), (960, 560)], 36, 10),
]
RAICES = "M640 1012Q694 985 688 880L742 860Q752 975 830 1012Z"
CORTEZA = ("M712 990Q694 900 716 800T694 660M738 980Q716 900 734 790M700 640Q690 590 700 540"
           "M650 560Q600 480 520 420M690 480Q668 380 600 280")


def cerezo():
    madera, _ = rama(TRONCO, 96, 52)
    ramitas = ""
    puntas = []   # x, y y tamaño de las flores ahí
    for puntos, ancho, fin in RAMAS:
        d, eje = rama(puntos, ancho, fin)
        madera += d
        for i in range(int(len(eje) * .4), len(eje), 2):
            x, y = eje[i]
            puntas.append((x, y, .8))
            xa, ya = eje[max(0, i - 1)]
            rumbo = math.atan2(y - ya, x - xa)
            for lado in (-1, 1):
                a = rumbo + lado * azar.uniform(.5, 1.05)
                largo = azar.uniform(50, 105)
                fx, fy = x + math.cos(a) * largo, y + math.sin(a) * largo * .8
                cx = x + math.cos(a - lado * .25) * largo * .5
                cy = y + math.sin(a - lado * .25) * largo * .5
                ramitas += f"M{x:.0f} {y:.0f}Q{cx:.0f} {cy:.0f} {fx:.0f} {fy:.0f}"
                puntas.append((fx, fy, 1))

    def copa(cuantas, r0, r1, dispersion, dx, dy):
        d = ""
        for i in range(cuantas):
            x, y, k = puntas[i % len(puntas)] if cuantas >= len(puntas) else azar.choice(puntas)
            d += mata(x + azar.gauss(0, dispersion) + dx, y + azar.gauss(0, dispersion * .8) + dy,
                      azar.uniform(r0, r1) * k)
        return d

    def flores(cuantas, dispersion):
        sitios = []
        for _ in range(cuantas):
            x, y, _k = azar.choice(puntas)
            sitios.append((x + azar.gauss(0, dispersion), y + azar.gauss(0, dispersion), azar.uniform(8, 14)))
        return "".join(flor(*s) for s in sitios), "".join(f"M{x - 1.6:.1f} {y:.1f}h3.2" for x, y, _ in sitios)

    # De la sombra a la luz, con toques cada vez más pequeños.
    copas = [copa(len(puntas) + 34, 36, 56, 15, 6, 14), copa(len(puntas) + 30, 22, 37, 17, 0, 2),
             copa(130, 9, 19, 17, -5, -9), copa(110, 4, 8, 19, -6, -12)]
    claras, centros_claras = flores(58, 17)
    rosas, centros_rosas = flores(34, 19)
    return (f'<g id="cerezo"><path class="c1" d="{copas[0]}"/><path class="w" d="{RAICES}"/>'
            f'<path class="w" d="{madera}"/><path class="ws" d="{ramitas}"/><path class="wl" d="{CORTEZA}"/>'
            + "".join(f'<path class="c{i}" d="{copas[i - 1]}"/>' for i in (2, 3, 4))
            + f'<path class="f1" d="{claras}"/><path class="f2" d="{rosas}"/>'
              f'<path class="h" d="{centros_claras}{centros_rosas}"/></g>')


# ── Ginkgo ──────────────────────────────────────────────────────────────

def hoja_ginkgo():
    """El abanico con su muesca y sus nervios; el pecíolo nace en (0, 0)."""
    izquierda, derecha = [], []
    for lado, borde in ((-1, izquierda), (1, derecha)):
        for i in range(7):
            a = math.radians(8 + i * 11.2)
            r = 52 - i * .9 + (1.6 if i % 2 else -1.2)
            borde.append((lado * math.sin(a) * r, -math.cos(a) * r))

    def onda(a, b):
        return f"Q{(a[0] + b[0]) * .53:.1f} {(a[1] + b[1]) * .53:.1f} {b[0]:.1f} {b[1]:.1f}"

    vuelta = izquierda[::-1]
    d = f"M0 0C-7 -12 -26 -14 {vuelta[0][0]:.1f} {vuelta[0][1]:.1f}"
    d += "".join(onda(a, b) for a, b in zip(vuelta, vuelta[1:]))
    d += f"Q-3 -45 0 -31Q3 -45 {derecha[0][0]:.1f} {derecha[0][1]:.1f}"
    d += "".join(onda(a, b) for a, b in zip(derecha, derecha[1:]))
    d += "C26 -14 7 -12 0 0Z"
    nervios = ""
    for lado in (-1, 1):
        for grados in (12, 24, 36, 48, 60, 71):
            t = math.radians(grados)
            nervios += (f"M0 -2Q{lado * math.sin(t * .7) * 22:.0f} {-math.cos(t * .7) * 22:.0f} "
                        f"{lado * math.sin(t) * 45:.0f} {-math.cos(t) * 45:.0f}")
    return (f'<g id="k"><path class="gs" d="M0 -3Q3 14 -4 32"/><path d="{d}"/>'
            f'<path class="gv" d="{nervios}"/></g>')


PETALO = '<path id="p" d="M0 9C-9 3 -9 -7 -3 -10L0 -7L3 -10C9 -7 9 3 0 9Z"/>'


def rama_ginkgo():
    trozos = [rama([(-20, 30), (90, 62), (210, 70), (330, 108), (440, 112), (540, 150)], 20, 4),
              rama([(150, 66), (200, 130), (270, 180), (320, 235)], 10, 3),
              rama([(300, 98), (370, 60), (450, 40)], 8, 3)]
    sitios = []
    for _, eje in trozos:
        for i in range(3, len(eje)):
            for _ in range(1 if i % 2 else 2):
                x, y = eje[i]
                sitios.append((x + azar.uniform(-8, 8), y + azar.uniform(-2, 6),
                               azar.uniform(-55, 55), azar.uniform(.62, 1.05)))
    azar.shuffle(sitios)
    hojas = ""
    for i, (x, y, giro, z) in enumerate(sitios[:46]):
        # Cuelgan: el abanico mira hacia abajo y el pecíolo llega a la rama.
        g = 180 + giro
        t = math.radians(g)
        px, py = -math.sin(t) * 30 * z, math.cos(t) * 30 * z
        hojas += (f'<use href="#k" class="g{i % 3 + 1}" transform="translate({x - px:.0f} {y - py:.0f}) '
                  f'rotate({g:.0f}) scale({z:.2f})"/>')
    return f'<g class="br"><path class="w" d="{"".join(d for d, _ in trozos)}"/>{hojas}</g>'


# ── Lo que cae y el paisaje ─────────────────────────────────────────────

def cae(x, y, dura, desfase, vaiven, pieza):
    return (f'<g transform="translate({x:.0f} 0)"><g class="fa" transform="translate(0 {y:.0f})" '
            f'style="animation-duration:{dura:.0f}s;animation-delay:-{desfase:.0f}s">'
            f'<g class="sw" style="animation-duration:{vaiven:.1f}s">{pieza}</g></g></g>')


def lluvia():
    res = ""
    xs = [90, 260, 400, 560, 700, 850, 960, 1080, 1230, 1370, 1500]
    ys = [180, 760, 420, 880, 300, 640, 520, 820, 240, 700, 930]
    for i, (x, y) in enumerate(zip(xs, ys)):
        dura, z = azar.uniform(26, 42), azar.uniform(.42, .78)
        desfase, vaiven = azar.uniform(0, dura), azar.uniform(5, 8)
        res += cae(x, y, dura, desfase, vaiven, f'<use href="#k" class="g{i % 3 + 1}" '
                   f'transform="rotate({azar.uniform(-160, 160):.0f}) scale({z:.2f})"/>')
    for i in range(20):
        x, dura = 60 + i * 78 + azar.uniform(-25, 25), azar.uniform(18, 34)
        y, desfase, vaiven = azar.uniform(60, 940), azar.uniform(0, dura), azar.uniform(4, 7)
        res += cae(x, y, dura, desfase, vaiven, f'<use href="#p" class="p{i % 2 + 1}" '
                   f'transform="rotate({azar.uniform(0, 360):.0f}) scale({azar.uniform(.7, 1.25):.2f})"/>')
    return res


def hojas_del_suelo():
    return "".join(
        f'<use href="#k" class="g{i % 3 + 1}" transform="translate({azar.uniform(20, 1580):.0f} '
        f'{azar.uniform(945, 995):.0f}) scale(1 .5) rotate({azar.uniform(0, 360):.0f}) '
        f'scale({azar.uniform(.4, .7):.2f})"/>' for i in range(26))


def petalos_del_suelo():
    sitios = [(azar.uniform(0, 1600), azar.uniform(925, 998)) for _ in range(170)]
    return "".join(f"M{x:.0f} {y:.0f}q5 -5 11 -1q-4 6 -11 1" for x, y in sitios)


def colinas(altura, desnivel, semilla):
    suerte = random.Random(semilla)
    perfil = curva([(x, altura + suerte.uniform(-desnivel, desnivel)) for x in range(-100, 1800, 190)], 3)
    return "M-100 1000L" + "L".join(f"{x:.0f} {y:.0f}" for x, y in perfil) + "L1700 1000Z"


def escena() -> str:
    azar.seed(SEMILLA)
    # En este orden: comparten el azar.
    arbol, rama_, cayendo = cerezo(), rama_ginkgo(), lluvia()
    suelo, petalos = hojas_del_suelo(), petalos_del_suelo()
    # Anclada a la derecha: en una ventana estrecha se recorta el ginkgo, no el cerezo.
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" width="100%" height="100%" '
        f'preserveAspectRatio="xMaxYMax slice"><style>{ESTILO}</style><defs>'
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop class="s0" offset="0"/>'
        '<stop class="s1" offset=".5"/><stop class="s2" offset="1"/></linearGradient>'
        f'{hoja_ginkgo()}{PETALO}</defs><rect width="1600" height="1000" fill="url(#sky)"/>'
        '<circle class="halo" cx="780" cy="190" r="128"/><circle class="halo" cx="780" cy="190" r="100"/>'
        '<circle class="sun" cx="780" cy="190" r="72"/>'
        f'<path class="m1" d="{colinas(735, 45, 3)}"/><path class="m2" d="{colinas(825, 32, 8)}"/>'
        f'<path class="m3" d="{colinas(918, 14, 5)}"/><path class="pt" d="{petalos}"/>{suelo}'
        '<svg x="0" y="0" width="1600" height="1000" viewBox="0 -130 850 1130" '
        f'preserveAspectRatio="xMaxYMax meet">{arbol}</svg>'
        '<svg x="0" y="0" width="1600" height="1000" viewBox="0 0 1600 1000" '
        f'preserveAspectRatio="xMinYMin meet">{rama_}</svg>{cayendo}</svg>')


def modulo() -> str:
    return ("// Generado por tools/escena-cerezo.py: cambia el dibujo allí.\n"
            f"export const CEREZO = `{escena()}`\n")


def main() -> None:
    p = argparse.ArgumentParser(description="Dibuja la escena del tema «Cerezo y ginkgo».")
    p.add_argument("--svg", type=Path, help="guardar solo el SVG en este archivo")
    svg = p.parse_args().svg
    if svg:
        svg.write_text(escena(), encoding="utf-8", newline="\n")
    else:
        SALIDA.write_text(modulo(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
