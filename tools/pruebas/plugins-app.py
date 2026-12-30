#!/usr/bin/env python3
"""Comprueba los plugins de la app en el ~/.claude de $HOME (para la CI y las
pruebas con un HOME temporal; nunca cambia nada).

    python3 -I tools/pruebas/plugins-app.py instalados   los dos, activados y leídos de datos/plugins-app
    python3 -I tools/pruebas/plugins-app.py quitados     ni los plugins ni el marketplace «termstudy»

El claude es $CLAUDE o, si no, ~/.local/bin/claude (el oficial que instala el
instalador cuando no hay otro).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
CLAUDE = os.environ.get("CLAUDE") or str(HOME / ".local/bin/claude")
PLUGINS_APP = HOME / ".local/share/termstudy/datos/plugins-app"
NOMBRES = ("termstudy", "termstudy-estudio")


def claude(*args: str) -> list:
    entorno = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    salida = subprocess.run([CLAUDE, "plugin", *args, "--json"], env=entorno,
                            check=True, capture_output=True, text=True).stdout
    return json.loads(salida)


def main(que: str) -> int:
    plugins = {p["id"]: p for p in claude("list")}
    mercados = [m for m in claude("marketplace", "list") if m.get("name") == "termstudy"]
    fallos = []
    if que == "instalados":
        for nombre in NOMBRES:
            p = plugins.get(f"{nombre}@termstudy")
            if not (p and p.get("enabled") and p.get("scope") == "user"
                    and p.get("readFromFolder") == str(PLUGINS_APP / nombre)):
                fallos.append(f"{nombre}: {p}")
        if [m.get("path") for m in mercados] != [str(PLUGINS_APP)]:
            fallos.append(f"marketplace: {mercados}")
    elif que == "quitados":
        fallos += [i for i in plugins if i.endswith("@termstudy")]
        fallos += [f"marketplace: {m}" for m in mercados]
    else:
        print(__doc__, file=sys.stderr)
        return 2
    for f in fallos:
        print(f"✗ {f}", file=sys.stderr)
    if not fallos:
        print(f"✓ plugins de la app {que}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
