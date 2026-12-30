#!/usr/bin/env python3
"""Barra de estado cozy del Estudio (Claude Code statusLine).

Muestra: carpeta actual, cuánto se ha llenado la memoria de la
conversación y cuánto del límite de uso de 5 horas lleva gastado.
Colores ANSI por nombre: siguen a la paleta clara u oscura.
"""

import json
import sys
from pathlib import Path

AMARILLO, VERDE, ROJO, TENUE, RESET = (
    "\x1b[33m", "\x1b[32m", "\x1b[31m", "\x1b[90m", "\x1b[0m")
SEP = f"{TENUE}  ·  {RESET}"


def color_por_nivel(porcentaje):
    if porcentaje >= 85:
        return ROJO
    if porcentaje >= 60:
        return AMARILLO
    return VERDE


def numero(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def main():
    try:
        datos = json.load(sys.stdin)
    except json.JSONDecodeError:
        datos = {}

    partes = [f"{AMARILLO}@ESTUDIO_EMOJI@ @ESTUDIO_PRODUCTO@{RESET}"]

    carpeta = Path((datos.get("workspace") or {}).get("current_dir")
                   or datos.get("cwd") or Path.cwd())
    try:
        rel = carpeta.relative_to(Path.home())
        carpeta_txt = "~" if str(rel) == "." else str(rel)
    except ValueError:
        carpeta_txt = str(carpeta)
    partes.append(f"📂 {carpeta_txt}")

    memoria = numero((datos.get("context_window") or {}).get("used_percentage"))
    if memoria is not None:
        partes.append(f"🧠 memoria {color_por_nivel(memoria)}{memoria:.0f} %{RESET}")

    limites = (datos.get("rate_limits") or {}).get("five_hour") or {}
    uso = numero(limites.get("used_percentage"))
    if uso is not None:
        partes.append(f"⏳ uso (5 h) {color_por_nivel(uso)}{uso:.0f} %{RESET}")

    print(SEP.join(partes))


if __name__ == "__main__":
    main()
