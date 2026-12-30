"""Sintetiza el aviso del Gestor (fin de un pomodoro o de una respuesta larga).

  python3 tools/campanita.py
      la campanita de la base: share/campanita.wav
  python3 tools/campanita.py --sonido TIPO --salida ARCHIVO.wav
      otro sonido para un perfil (lo usa ts-perfil sonido)

Tipos: campanita (dos notas de campana, Mi6 y Si5), gota (una gota de agua),
pajarito (dos trinos), xilofono (tres notas que suben) y cuenco (un cuenco
tibetano, grave y largo). Todos suaves y cortos. Solo biblioteca estándar.
"""

import argparse
import math
import struct
import sys
import wave
from pathlib import Path

FRECUENCIA = 44100
VOLUMEN = 0.22


def campana(f0, inicio, duracion, muestras):
    # Parciales típicos de una campana pequeña (relación, amplitud, caída).
    parciales = [(1.0, 1.0, 2.2), (2.76, 0.35, 3.5), (5.40, 0.15, 5.0),
                 (8.93, 0.06, 7.0)]
    i0 = int(inicio * FRECUENCIA)
    for i in range(int(duracion * FRECUENCIA)):
        t = i / FRECUENCIA
        ataque = min(1.0, t / 0.004)
        valor = sum(a * math.exp(-c * t) * math.sin(2 * math.pi * f0 * r * t)
                    for r, a, c in parciales)
        if i0 + i < len(muestras):
            muestras[i0 + i] += valor * ataque


def barrido(f_ini, f_fin, inicio, duracion, caida, muestras, amplitud=1.0):
    """Un tono que cambia de altura (gotas y trinos)."""
    i0 = int(inicio * FRECUENCIA)
    fase = 0.0
    n = int(duracion * FRECUENCIA)
    for i in range(n):
        t = i / FRECUENCIA
        f = f_ini * (f_fin / f_ini) ** (i / n)
        fase += 2 * math.pi * f / FRECUENCIA
        ataque = min(1.0, t / 0.003)
        if i0 + i < len(muestras):
            muestras[i0 + i] += amplitud * ataque * math.exp(-caida * t) * math.sin(fase)


def nota(f0, inicio, duracion, muestras, parciales, amplitud=1.0):
    """Una nota con sus parciales (relación, amplitud, caída)."""
    i0 = int(inicio * FRECUENCIA)
    for i in range(int(duracion * FRECUENCIA)):
        t = i / FRECUENCIA
        ataque = min(1.0, t / 0.005)
        valor = sum(a * math.exp(-c * t) * math.sin(2 * math.pi * f0 * r * t)
                    for r, a, c in parciales)
        if i0 + i < len(muestras):
            muestras[i0 + i] += amplitud * valor * ataque


def campanita():
    muestras = [0.0] * int(2.0 * FRECUENCIA)
    campana(1318.5, 0.00, 1.9, muestras)   # Mi6
    campana(987.8, 0.16, 1.8, muestras)    # Si5
    return muestras


def gota():
    muestras = [0.0] * int(0.9 * FRECUENCIA)
    barrido(650, 1900, 0.0, 0.16, 18, muestras)
    barrido(900, 2300, 0.30, 0.12, 24, muestras, 0.35)   # el eco, más flojo
    return muestras


def pajarito():
    muestras = [0.0] * int(1.3 * FRECUENCIA)
    for k, inicio in enumerate((0.0, 0.11, 0.22, 0.60, 0.70)):
        barrido(2600 + 150 * k, 4200, inicio, 0.08, 20, muestras, 0.8)
    return muestras


def xilofono():
    muestras = [0.0] * int(1.6 * FRECUENCIA)
    madera = [(1.0, 1.0, 6.0), (3.93, 0.25, 14.0), (9.2, 0.05, 30.0)]
    for f0, inicio in ((784.0, 0.0), (987.8, 0.14), (1318.5, 0.28)):  # Sol5 Si5 Mi6
        nota(f0, inicio, 1.2, muestras, madera)
    return muestras


def cuenco():
    muestras = [0.0] * int(4.0 * FRECUENCIA)
    # Dos parciales casi iguales: el «batido» lento de un cuenco.
    nota(392.0, 0.0, 4.0, muestras, [(1.0, 1.0, 0.9), (1.004, 0.8, 0.9), (2.71, 0.3, 1.6),
                                      (5.1, 0.08, 2.6)])
    return muestras


SONIDOS = {"campanita": campanita, "gota": gota, "pajarito": pajarito,
           "xilofono": xilofono, "cuenco": cuenco}


def guardar(muestras, destino: Path) -> None:
    pico = max(abs(m) for m in muestras) or 1.0
    destino.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FRECUENCIA)
        w.writeframes(b"".join(
            struct.pack("<h", int(32767 * VOLUMEN * m / pico))
            for m in muestras))


def main() -> int:
    if len(sys.argv) == 1:
        destino = Path(__file__).resolve().parent.parent / "share" / "campanita.wav"
        guardar(campanita(), destino)
        print(f"ok  {destino.name}")
        return 0
    p = argparse.ArgumentParser(description="El aviso del Gestor.")
    p.add_argument("--sonido", required=True, choices=sorted(SONIDOS))
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    guardar(SONIDOS[a.sonido](), a.salida)
    print(f"✓ {a.sonido} en {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
