"""Genera los temas de color del Estudio (selector 🎨) a partir de un temas.toml.

Cada tema es una pareja oscuro/claro de Ghostty que cambia sola con el modo
del escritorio. Mantienen la convención del Estudio: el color ANSI 0 es el
tono del fondo (paneles) y el 7/15 el del texto; 1-6 conservan su papel
(rojo = error, verde = bien, amarillo = acento…). Todo lo demás usa los
colores ANSI, así que cambia con ellos.

  python3 tools/temas.py <temas.toml> <carpeta de temas de Ghostty> <temas.json>

Con `escena = "<nombre>"`, el tema lleva además un dibujo de fondo en la app
(plugins/termstudy/hooks/escenas.ts); en la terminal es solo la paleta.

Escribe «<prefijo> <Id> Oscuro|Claro» (salvo los temas con `archivos`, que
están hechos a mano en esa misma carpeta) y temas.json, que leen ts-tema y el
mod en la app (con las paletas completas).
Avisa si algún contraste de texto baja de 4,5:1. Solo biblioteca estándar.
"""

import json
import sys
import tomllib
from pathlib import Path

CONTRASTE_MIN = 4.5
# La pestaña elegida y los botones (texto 0 sobre 4) son interfaz: basta 3:1.
CONTRASTE_UI = 3.0


def cargar(ruta: Path) -> dict:
    datos = tomllib.loads(ruta.read_text(encoding="utf-8-sig"))
    datos.setdefault("tema", [])
    for t in datos["tema"]:
        # Con `archivos`, el tema está hecho a mano en la carpeta de temas.
        t["a_mano"] = "archivos" in t
        t.setdefault("archivos", archivos_de(datos["prefijo"], t["id"]))
    return datos


def archivos_de(prefijo: str, ident: str) -> list[str]:
    nombre = ident.capitalize()
    return [f"{prefijo} {nombre} Oscuro", f"{prefijo} {nombre} Claro"]


def luminancia(color: str) -> float:
    canales = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lineal = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canales]
    return 0.2126 * lineal[0] + 0.7152 * lineal[1] + 0.0722 * lineal[2]


def contraste(a: str, b: str) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def avisos(datos: dict) -> list[str]:
    """Contrastes por debajo del mínimo (texto/fondo, ANSI 7/15 sobre 0 y 0 sobre 4)."""
    res = []
    for t in datos["tema"]:
        for modo in ("oscuro", "claro"):
            p = t[modo]
            pares = [("texto", p["texto"], p["fondo"], CONTRASTE_MIN),
                     ("ansi 7 sobre 0", p["ansi"][7], p["ansi"][0], CONTRASTE_MIN),
                     ("ansi 15 sobre 0", p["ansi"][15], p["ansi"][0], CONTRASTE_MIN),
                     ("ansi 0 sobre 4 (pestaña elegida)", p["ansi"][0], p["ansi"][4], CONTRASTE_UI)]
            for que, delante, detras, minimo in pares:
                c = contraste(delante, detras)
                if c < minimo:
                    res.append(f"{t['id']} ({modo}): {que} {c:.1f}:1")
    return res


def tema_ghostty(nombre: str, nota: str, modo: str, p: dict) -> str:
    lineas = [
        f"# {nombre} ({modo}). {nota}",
        "# Generado por tools/temas.py: cambia las paletas en temas.toml.",
        "",
        f"background = {p['fondo']}",
        f"foreground = {p['texto']}",
        f"cursor-color = {p['cursor']}",
        f"cursor-text = {p['fondo']}",
        f"selection-background = {p['sel_fondo']}",
        f"selection-foreground = {p['sel_texto']}",
        "",
    ]
    lineas += [f"palette = {i}={c}" for i, c in enumerate(p["ansi"])]
    return "\n".join(lineas) + "\n"


NOMBRES_ANSI = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]


def tema_rio(nombre: str, nota: str, modo: str, p: dict) -> str:
    lineas = [
        f"# {nombre} ({modo}). {nota}",
        "# Generado por tools/temas.py: cambia las paletas en temas.toml.",
        "",
        "[colors]",
        f'background = "{p["fondo"]}"',
        f'foreground = "{p["texto"]}"',
        f'cursor = "{p["cursor"]}"',
        f'selection-background = "{p["sel_fondo"]}"',
        f'selection-foreground = "{p["sel_texto"]}"',
    ]
    for i, nombre_ansi in enumerate(NOMBRES_ANSI):
        lineas.append(f'{nombre_ansi} = "{p["ansi"][i]}"')
        lineas.append(f'light-{nombre_ansi} = "{p["ansi"][i + 8]}"')
    return "\n".join(lineas) + "\n"


def generar_rio(datos: dict, dir_temas: Path) -> None:
    """Los mismos temas para Rio: <archivo>.toml (también los hechos a mano)."""
    dir_temas.mkdir(parents=True, exist_ok=True)
    for t in datos["tema"]:
        for modo, archivo in zip(("oscuro", "claro"), t["archivos"]):
            (dir_temas / f"{archivo}.toml").write_text(
                tema_rio(t["nombre"], t["nota"], modo, t[modo]), encoding="utf-8", newline="\n")


def paleta(p: dict) -> dict:
    return {"fondo": p["fondo"], "texto": p["texto"], "ansi": list(p["ansi"])}


def generar(datos: dict, dir_temas: Path, ruta_json: Path) -> None:
    dir_temas.mkdir(parents=True, exist_ok=True)
    for t in datos["tema"]:
        if t["a_mano"]:
            continue
        for modo, archivo in zip(("oscuro", "claro"), t["archivos"]):
            (dir_temas / archivo).write_text(tema_ghostty(t["nombre"], t["nota"], modo, t[modo]),
                                             encoding="utf-8", newline="\n")
    salida = [{"id": t["id"], "nombre": t["nombre"], "nota": t["nota"],
               "oscuro": t["archivos"][0], "claro": t["archivos"][1],
               "muestra_oscuro": [t["oscuro"]["fondo"]] + t["oscuro"]["ansi"][1:7],
               "muestra_claro": [t["claro"]["fondo"]] + t["claro"]["ansi"][1:7],
               # Paletas completas: el mod las pinta en la app sin los temas de Ghostty.
               "paleta_oscuro": paleta(t["oscuro"]),
               "paleta_claro": paleta(t["claro"]),
               **({"escena": t["escena"]} if "escena" in t else {})}
              for t in datos["tema"]]
    ruta_json.parent.mkdir(parents=True, exist_ok=True)
    ruta_json.write_text(json.dumps(salida, ensure_ascii=False, indent=1),
                         encoding="utf-8", newline="\n")


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__.strip().splitlines()[8], file=sys.stderr)
        return 2
    toml, dir_temas, ruta_json = (Path(a) for a in sys.argv[1:])
    datos = cargar(toml)
    generar(datos, dir_temas, ruta_json)
    for a in avisos(datos):
        print(f"aviso: contraste bajo en {a}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
