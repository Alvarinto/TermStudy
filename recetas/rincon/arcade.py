#!/usr/bin/env ts-python
"""🕹️ Rincón «Arcade»: un menú de juegos de terminal para los descansos.

Receta de TermStudy (recetas/rincon): /construir-estudio la copia en el
perfil (bin/ts-rincon-arcade), pone en JUEGOS los que la persona quiera y
estén en los repositorios oficiales (ts-sistema estado), los instala
(ts-sistema instalar y [sistema] paquetes del perfil) y la pone en
config/zellij/rincon.kdl:

    pane command="ts-rincon-arcade" name="Arcade · clic en un juego"

Clic (o flechas y Enter) en un juego para jugar; al salir del juego se
vuelve aquí. Los que no estén instalados salen apagados. Solo colores ANSI
(sigue al tema) y emojis anchos sin VS16. Ctrl+C sale.
"""

from __future__ import annotations

import curses
import os
import shutil
import signal
import subprocess
import sys

TITULO = "🎮 Arcade · elige un juego para tu descanso"
PIE = "Clic o ↑ ↓ y Enter para jugar · al terminar el juego vuelves aquí"
# (orden para lanzarlo, emoji, nombre, de qué va, cómo se sale del juego).
# El primer elemento de la orden es el programa que tiene que estar instalado.
JUEGOS = [
    (["nudoku"], "🔢", "Sudoku", "Sudokus de los de toda la vida", "q para salir"),
    (["bastet"], "🧱", "Tetris", "El de las piezas que caen (¡pero con mala idea!)", "q para salir"),
    (["moon-buggy"], "🚙", "Moon Buggy", "Salta los cráteres de la luna con el espacio", "q para salir"),
    (["ninvaders"], "👾", "Invasores", "Los marcianitos de siempre", "q para salir"),
    (["nethack"], "🐉", "NetHack", "Una aventura enorme en una mazmorra", "S para guardar y salir"),
    (["asciiquarium"], "🐠", "Pecera", "No es un juego: peces nadando para relajarse", "q para salir"),
    (["cmatrix"], "💚", "Matrix", "La lluvia de letras verdes", "q para salir"),
]

VERDE, AMARILLO, TENUE, TEXTO, AZUL = 2, 3, 8, 7, 4


def colores() -> dict[int, int]:
    pares = {}
    if not curses.has_colors():
        return pares
    curses.start_color()
    try:
        curses.use_default_colors()
        fondo = -1
    except curses.error:
        fondo = 0
    for n in range(16):
        try:
            curses.init_pair(n + 1, n if curses.COLORS >= 16 else n % 8, fondo)
            pares[n] = curses.color_pair(n + 1)
        except curses.error:
            pares[n] = 0
    return pares


def poner(p, c, y: int, x: int, texto: str, color: int = TEXTO, extra: int = 0) -> None:
    alto, ancho = p.getmaxyx()
    if 0 <= y < alto and x < ancho - 1:
        try:
            p.addstr(y, max(0, x), texto[: max(0, ancho - 1 - x)], c.get(color, 0) | extra)
        except curses.error:
            pass


def jugar(p, orden: list[str]) -> None:
    curses.def_prog_mode()
    curses.endwin()
    try:
        subprocess.call(orden)
    except OSError:
        pass
    curses.reset_prog_mode()
    p.clear()
    p.refresh()


def bucle(p) -> None:
    curses.curs_set(0)
    curses.mousemask(curses.BUTTON1_PRESSED | curses.BUTTON1_CLICKED)
    curses.mouseinterval(0)
    p.keypad(True)
    p.timeout(1000)
    c = colores()
    elegido = 0
    while True:
        hay = [shutil.which(j[0][0]) is not None for j in JUEGOS]
        p.erase()
        poner(p, c, 1, 2, TITULO, AMARILLO, curses.A_BOLD)
        filas = {}
        for i, (orden, emoji, nombre, nota, salir) in enumerate(JUEGOS):
            y = 3 + i * 3
            filas[y] = filas[y + 1] = i
            marca = "▶ " if i == elegido else "  "
            if hay[i]:
                poner(p, c, y, 2, f"{marca}{emoji} {nombre}", AMARILLO if i == elegido else TEXTO,
                      curses.A_BOLD)
                poner(p, c, y + 1, 7, f"{nota} · {salir}", TENUE)
            else:
                poner(p, c, y, 2, f"{marca}{emoji} {nombre}", TENUE)
                poner(p, c, y + 1, 7, "sin instalar: pídeselo a Claude", TENUE)
        alto, _ = p.getmaxyx()
        poner(p, c, alto - 1, 2, PIE, VERDE)
        p.refresh()

        tecla = p.getch()
        if tecla in (curses.KEY_UP, ord("k")):
            elegido = (elegido - 1) % len(JUEGOS)
        elif tecla in (curses.KEY_DOWN, ord("j")):
            elegido = (elegido + 1) % len(JUEGOS)
        elif tecla in (curses.KEY_ENTER, 10, 13) and hay[elegido]:
            jugar(p, JUEGOS[elegido][0])
        elif tecla == curses.KEY_MOUSE:
            try:
                _, _, y, _, estado = curses.getmouse()
            except curses.error:
                continue
            if y in filas and estado & (curses.BUTTON1_PRESSED | curses.BUTTON1_CLICKED):
                elegido = filas[y]
                if hay[elegido]:
                    jugar(p, JUEGOS[elegido][0])


def main() -> int:
    signal.signal(signal.SIGINT, lambda *_: sys.exit(0))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    os.environ.setdefault("ESCDELAY", "25")
    curses.wrapper(bucle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
