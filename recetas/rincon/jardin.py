#!/usr/bin/env ts-python
"""🍄 Rincón «Jardín»: un jardincito tranquilo para los descansos.

Receta de TermStudy (recetas/rincon): /construir-estudio la copia en el
perfil (bin/ts-rincon-jardin) y la adapta a la persona (animales, plantas,
textos). Se pone en config/zellij/rincon.kdl:

    pane command="ts-rincon-jardin" name="Jardín · haz clic en la hierba"

- Cada pomodoro terminado hoy hace crecer una flor (lo lee del Gestor:
  datos/rincon-compartido.json).
- Un clic en la hierba planta una seta (se guardan en datos/jardin.json; las
  más antiguas se marchitan cuando no caben).
- De vez en cuando pasa algún animalito; si le haces clic, saluda.
- De día sale el sol y de noche la luna y las estrellas; abajo, un dato
  curioso del perfil (datos/datos.txt) que cambia cada minuto.

Solo colores ANSI (sigue al tema) y emojis anchos sin VS16. Ctrl+C sale.
"""

from __future__ import annotations

import curses
import datetime as dt
import json
import os
import random
import signal
import sys
import time
from pathlib import Path

TS = Path(os.environ.get("TERMSTUDY") or Path.home() / ".local/share/termstudy")
DATOS = TS / "datos"
COMPARTIDO = DATOS / "rincon-compartido.json"
GUARDADO = DATOS / "jardin.json"
CURIOSOS = DATOS / "datos.txt"

TITULO = "🌿 Tu jardín · haz clic en la hierba para plantar una seta"
SETAS = ["🍄"]
FLORES = ["🌷", "🌻", "🌼", "🌸", "🌺"]
BROTE = "🌱"
# (emoji, por dónde va: suelo o cielo, pasos por segundo, lo que dice)
ANIMALES = [
    ("🐌", "suelo", 1, "Sin prisa, pero sin pausa."),
    ("🐞", "suelo", 3, "¡Hola! Sigue así."),
    ("🦔", "suelo", 3, "Un descanso y a seguir."),
    ("🐇", "suelo", 6, "¡Qué bien lo llevas!"),
    ("🐦", "cielo", 5, "¡Pío! Bebe un poco de agua."),
    ("🦋", "cielo", 3, "Estira la espalda un momento."),
    ("🐝", "cielo", 6, "Bzz… ¡a por el siguiente!"),
]
CADA_ANIMAL = (12, 35)          # segundos entre animalitos
MAX_SETAS = 40

# Colores ANSI (0-15): pares de curses con el fondo del terminal.
VERDE, AMARILLO, TENUE, TEXTO = 2, 3, 8, 7


def leer_json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def guardar_setas(setas: list[dict]) -> None:
    try:
        DATOS.mkdir(parents=True, exist_ok=True)
        tmp = GUARDADO.with_suffix(".tmp")
        tmp.write_text(json.dumps({"setas": setas}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, GUARDADO)
    except OSError:
        pass


def pomodoros_hoy() -> int:
    c = leer_json(COMPARTIDO, {})
    hechos = c.get("hechos") if isinstance(c, dict) else None
    if not isinstance(hechos, dict):
        return 0
    # El Gestor apunta el día como AAAA-MM-DD: los de otro día no cuentan.
    if hechos.get("dia") != dt.date.today().isoformat():
        return 0
    try:
        return max(0, int(hechos.get("cuenta") or 0))
    except (TypeError, ValueError):
        return 0


def curiosos() -> list[str]:
    try:
        return [l.strip() for l in CURIOSOS.read_text(encoding="utf-8").splitlines() if l.strip()]
    except OSError:
        return []


class Jardin:
    def __init__(self, pantalla) -> None:
        self.p = pantalla
        guardado = leer_json(GUARDADO, {})
        self.setas: list[dict] = [s for s in guardado.get("setas", []) if isinstance(s, dict)] \
            if isinstance(guardado, dict) else []
        self.animal: dict | None = None
        self.proximo = time.time() + random.uniform(3, 8)
        self.mensaje, self.mensaje_hasta = "", 0.0
        self.datos = curiosos() or ["Respira hondo: lo estás haciendo bien."]
        self.dato, self.minuto = random.choice(self.datos), -1
        self.colores = self.preparar_colores()

    # ── pintar ──────────────────────────────────────────────────────────
    def preparar_colores(self) -> dict[int, int]:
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
            real = n if curses.COLORS >= 16 else n % 8
            try:
                curses.init_pair(n + 1, real, fondo)
                pares[n] = curses.color_pair(n + 1) | (curses.A_BOLD if n >= 8 > curses.COLORS else 0)
            except curses.error:
                pares[n] = 0
        return pares

    def poner(self, y: int, x: int, texto: str, color: int = TEXTO, extra: int = 0) -> None:
        alto, ancho = self.p.getmaxyx()
        if not (0 <= y < alto) or x >= ancho - 1:
            return
        try:
            self.p.addstr(y, max(0, x), texto, self.colores.get(color, 0) | extra)
        except curses.error:
            pass  # la última columna o un emoji que no cabe: no pasa nada

    def suelo(self) -> int:
        alto, _ = self.p.getmaxyx()
        return max(4, alto - 5)

    def pintar(self) -> None:
        self.p.erase()
        alto, ancho = self.p.getmaxyx()
        ahora = dt.datetime.now()
        suelo = self.suelo()
        de_dia = 7 <= ahora.hour < 21

        self.poner(0, 2, TITULO, TENUE)
        self.poner(1, ancho - 8, ahora.strftime("%H:%M"), AMARILLO, curses.A_BOLD)
        if de_dia:
            self.poner(2, ancho - 10, "🌞", AMARILLO)
        else:
            self.poner(2, ancho - 10, "🌙", AMARILLO)
            rnd = random.Random(ahora.toordinal())
            for _ in range(max(3, ancho // 8)):
                self.poner(rnd.randint(2, max(2, suelo - 3)), rnd.randint(1, max(1, ancho - 3)),
                           rnd.choice("·.*"), AMARILLO if rnd.random() < .3 else TENUE)

        # Flores: una por pomodoro de hoy (y un brote si aún no hay ninguno).
        n = pomodoros_hoy()
        rnd = random.Random(dt.date.today().toordinal())
        huecos = list(range(3, max(4, ancho - 3), 4))
        rnd.shuffle(huecos)
        if n == 0:
            self.poner(suelo, huecos[0] if huecos else 3, BROTE, VERDE)
        for i in range(min(n, len(huecos))):
            self.poner(suelo, huecos[i], FLORES[i % len(FLORES)])
        for s in self.setas:
            self.poner(suelo + 1, int(s.get("x", 0)), s.get("e", SETAS[0]))

        hierba = ("ʷ" * ancho)[: max(0, ancho - 1)]
        self.poner(suelo + 2, 0, hierba, VERDE)
        self.poner(suelo + 3, 0, ("‿" * ancho)[: max(0, ancho - 1)], TENUE)

        if self.animal:
            a = self.animal
            self.poner(a["y"], int(a["x"]), a["e"])
            if a.get("dice_hasta", 0) > time.time():
                self.poner(a["y"] - 1, max(0, int(a["x"]) - 2), f"💬 {a['dice']}", TEXTO)

        if ahora.minute != self.minuto:
            self.minuto = ahora.minute
            self.dato = random.choice(self.datos)
        if self.mensaje and time.time() < self.mensaje_hasta:
            self.poner(alto - 1, 2, self.mensaje, AMARILLO, curses.A_BOLD)
        else:
            self.poner(alto - 1, 2, self.dato[: max(0, ancho - 4)], VERDE)
        self.p.refresh()

    # ── vida ────────────────────────────────────────────────────────────
    def mover(self, dt_s: float) -> None:
        _, ancho = self.p.getmaxyx()
        if self.animal is None and time.time() >= self.proximo:
            e, por, velocidad, dice = random.choice(ANIMALES)
            izquierda = random.random() < .5
            y = self.suelo() + 1 if por == "suelo" else random.randint(3, max(3, self.suelo() - 3))
            self.animal = {"e": e, "por": por, "v": velocidad * (1 if izquierda else -1),
                           "x": 0 if izquierda else ancho - 3, "y": y, "base": y, "dice": dice}
        if self.animal:
            a = self.animal
            a["x"] += a["v"] * dt_s
            if a["por"] == "cielo":
                a["y"] = a["base"] + (1 if int(a["x"]) % 6 < 3 else 0)
            if a["x"] < -2 or a["x"] > ancho:
                self.animal = None
                self.proximo = time.time() + random.uniform(*CADA_ANIMAL)

    def clic(self, y: int, x: int) -> None:
        a = self.animal
        if a and abs(y - a["y"]) <= 1 and int(a["x"]) - 1 <= x <= int(a["x"]) + 2:
            a["dice_hasta"] = time.time() + 4
            return
        if y >= self.suelo():
            x = max(1, min(x, self.p.getmaxyx()[1] - 3))
            self.setas = [s for s in self.setas if abs(int(s.get("x", 0)) - x) > 1]
            self.setas.append({"x": x, "e": random.choice(SETAS)})
            self.setas = self.setas[-MAX_SETAS:]
            guardar_setas(self.setas)
            self.mensaje, self.mensaje_hasta = "🍄 ¡Una seta nueva!", time.time() + 3


def bucle(pantalla) -> None:
    curses.curs_set(0)
    curses.mousemask(curses.BUTTON1_PRESSED | curses.BUTTON1_CLICKED)
    curses.mouseinterval(0)
    pantalla.timeout(200)
    jardin = Jardin(pantalla)
    antes = time.time()
    while True:
        ahora = time.time()
        jardin.mover(ahora - antes)
        antes = ahora
        jardin.pintar()
        tecla = pantalla.getch()
        if tecla == curses.KEY_MOUSE:
            try:
                _, x, y, _, estado = curses.getmouse()
            except curses.error:
                continue
            if estado & (curses.BUTTON1_PRESSED | curses.BUTTON1_CLICKED):
                jardin.clic(y, x)


def main() -> int:
    signal.signal(signal.SIGINT, lambda *_: sys.exit(0))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    os.environ.setdefault("ESCDELAY", "25")
    curses.wrapper(bucle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
