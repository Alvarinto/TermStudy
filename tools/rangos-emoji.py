#!/usr/bin/env python3
"""Rangos de symbol-map para Rio: solo emojis anchos que tiene Noto Emoji.

  python3 tools/rangos-emoji.py NotoEmoji.ttf   (necesita fonttools)

Los usa plataformas/windows/capa/config/rio/config.toml (emojis sin color
en Windows, issue #5).

Dentro de un rango solo hay caracteres de la fuente o sin asignar en Unicode
(nada que saldría como un cuadradito vacío). En Rio 0.5.2 el final del rango
no se incluye (start..end): se escribe el siguiente.
"""
import sys
import unicodedata

from fontTools.ttLib import TTFont

cmap = TTFont(sys.argv[1]).getBestCmap()
cps = sorted(c for c in cmap if c >= 0x2000 and unicodedata.east_asian_width(chr(c)) == "W"
             and unicodedata.category(chr(c)) == "So")
rangos = []
for c in cps:
    if rangos and all(unicodedata.category(chr(x)) == "Cn" for x in range(rangos[-1][1] + 1, c)):
        rangos[-1][1] = c
    else:
        rangos.append([c, c])
for a, b in rangos:
    print(f'    {{ start = "{a:04X}", end = "{b + 1:04X}", font-family = "Noto Emoji" }},')
print(f"# {len(cps)} emojis en {len(rangos)} rangos", file=sys.stderr)
