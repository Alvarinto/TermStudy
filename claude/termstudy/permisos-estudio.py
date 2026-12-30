#!/usr/bin/env python3
"""Hook PreToolUse del Estudio: protege los apuntes.

- Archivo NUEVO dentro de ~/Estudio  → se crea sin preguntar.
- Archivo que YA EXISTE              → copia de seguridad en ~/Estudio/.copias/
                                        y se le pregunta, explicando qué pasa.
- Su perfil (~/.local/share/termstudy/perfil, lo que prepara
  /mi-estudio)                        → sin preguntar (ts-perfil copia guarda
                                        el anterior antes de rehacerlo).
- Las escenas de un vídeo de /video (Vídeos/.escenas/*.js, que son de
  Claude, no apuntes)                 → copia, sin preguntar.
- Cualquier cosa FUERA de ~/Estudio  → se le pregunta con un aviso claro.
"""

import datetime
import json
import shutil
import sys
import unicodedata
from pathlib import Path

ESTUDIO = Path.home() / "Estudio"
PERFIL = Path.home() / ".local/share/termstudy/perfil"


def es_escena(relativa):
    """Vídeos/.escenas/<tema>.js: el borrador que Claude retoca al hacer un vídeo."""
    partes = [unicodedata.normalize("NFC", p) for p in relativa.parts]
    if any(p.lower() == ".copias" for p in partes):
        return False
    return (len(partes) >= 3 and partes[-3:-1] == ["Vídeos", ".escenas"]
            and len(partes[-1]) > 3 and partes[-1].endswith(".js"))


def responder(decision, motivo):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": motivo,
        }
    }, ensure_ascii=False))
    sys.exit(0)


def guardar_copia(ruta):
    """Copia el archivo a ~/Estudio/.copias/AAAA-MM-DD/… con la hora."""
    ahora = datetime.datetime.now()
    # «ruta» llega sin enlaces: ~/Estudio, igual (puede ser un enlace).
    estudio = ESTUDIO.resolve()
    relativa = ruta.relative_to(estudio)
    carpeta = estudio / ".copias" / ahora.strftime("%Y-%m-%d") / relativa.parent
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f"{ruta.stem} ({ahora:%H.%M.%S})"
    destino = carpeta / f"{nombre}{ruta.suffix}"
    # Dos cambios en el mismo segundo: la primera copia (el original) no se pisa.
    i = 2
    while destino.exists():
        destino = carpeta / f"{nombre} {i}{ruta.suffix}"
        i += 1
    shutil.copy2(ruta, destino)
    return destino.relative_to(estudio)


def main():
    try:
        datos = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    herramienta = datos.get("tool_name", "")
    entrada = datos.get("tool_input") or {}
    ruta_texto = entrada.get("file_path") or entrada.get("notebook_path")
    if not ruta_texto:
        sys.exit(0)

    ruta = Path(ruta_texto).expanduser()
    if not ruta.is_absolute():
        ruta = Path(datos.get("cwd") or Path.cwd()) / ruta
    ruta = ruta.resolve()
    estudio = ESTUDIO.resolve()
    dentro = ruta == estudio or estudio in ruta.parents
    perfil = PERFIL.resolve()
    if perfil in ruta.parents:
        responder("allow", f"Preparando tu perfil del Estudio: {ruta.relative_to(perfil)}")

    if not dentro:
        responder("ask",
                  f"⚠️ Claude quiere escribir FUERA de tu carpeta Estudio:\n"
                  f"   {ruta}\n"
                  f"Acepta solo si se lo has pedido tú.")

    nombre = ruta.relative_to(estudio)
    if herramienta == "Write" and not ruta.exists():
        responder("allow", f"Archivo nuevo en tu Estudio: {nombre}")

    copia = ""
    guardada = False
    if ruta.is_file():
        try:
            copia = (f"\n🛟 Por si acaso, ya hay una copia del original en "
                     f"Estudio/{guardar_copia(ruta)}")
            guardada = True
        except OSError:
            copia = "\n(No se ha podido guardar copia del original.)"

    if guardada and es_escena(nombre):
        responder("allow", f"Retocando el borrador de un vídeo: {nombre}")

    responder("ask",
              f"✏️ Claude quiere MODIFICAR «{nombre}», que ya existe."
              f"{copia}\n¿Le dejas hacer el cambio?")


if __name__ == "__main__":
    main()
