"""Lo que comparten el Repaso (bin/repasar) y ts-progreso: dónde está cada
cosa, cómo se lee lo que escribe Claude y cómo se guarda el progreso (claves,
cajas y casillas). Sin dependencias y sin escribir nada: escribir es cosa del
Repaso.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Callable

ESTUDIO = Path.home() / "Estudio"
DATOS = Path.home() / ".local/share/termstudy/datos/repasador"
INTERVALOS = [0, 1, 3, 7, 14, 30]   # días por caja
CAJA_MAX = len(INTERVALOS) - 1
DIAS_SEMANA = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun",
         "jul", "ago", "sep", "oct", "nov", "dic"]


LETRAS = "ABCDEFGH"


# ── Utilidades ──────────────────────────────────────────────────────────

def hoy() -> dt.date:
    return dt.date.today()


def clave(texto: str) -> str:
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()[:16]


def leer_json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def asignatura_de(ruta: Path, datos: dict) -> str:
    """La carpeta manda: es la asignatura de su pestaña (y la del aviso del
    panel). El campo «asignatura» del JSON solo cuenta fuera de una carpeta."""
    partes = ruta.relative_to(ESTUDIO).parts
    if len(partes) > 1:
        return partes[0]
    return str(datos.get("asignatura") or "General")


def fecha_de(texto) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(texto)[:10])
    except ValueError:
        return None


def fecha_bonita(d: dt.date) -> str:
    return f"{DIAS_SEMANA[d.weekday()]} {d.day} {MESES[d.month - 1]}"


def cuenta_atras(d: dt.date | None) -> str:
    if d is None:
        return "sin fecha"
    n = (d - hoy()).days
    if n < 0:
        return "ya pasó"
    if n == 0:
        return "¡es hoy!"
    if n == 1:
        return "¡mañana!"
    return f"en {n} días"


def normalizar_pregunta(p: dict) -> dict | None:
    """La pregunta con la respuesta correcta como la usa el test (posición en
    «opciones», sí/no en «vf»), o None si no se sabe cuál es: mejor no
    preguntarla que corregir al revés."""
    tipo = p.get("tipo")
    valor = p.get("correcta")
    if tipo == "vf":
        if not isinstance(valor, bool):
            texto = unicodedata.normalize("NFC", str(valor)).strip().lower()
            if texto in ("true", "verdadero", "v", "sí", "si", "1"):
                valor = True
            elif texto in ("false", "falso", "f", "no", "0"):
                valor = False
            else:
                return None
        return {**p, "correcta": valor}
    if tipo != "opciones":
        return p
    opciones = p.get("opciones")
    if not isinstance(opciones, list) or not 0 < len(opciones) <= len(LETRAS) or isinstance(valor, bool):
        return None
    posibles: set[int] = set()
    if isinstance(valor, (int, float)):
        if valor != valor or valor not in range(len(opciones)):
            return None
        posibles.add(int(valor))
    elif isinstance(valor, str):
        texto = valor.strip()
        posibles.update(i for i, o in enumerate(opciones) if str(o).strip() == texto)
        # «B», «b)», «B.» o «B) el texto de la B».
        letra = re.fullmatch(r"([A-Ha-h])(?:\s*[).](?:\s+(.+))?)?", texto, re.DOTALL)
        if letra and not (letra[2] and posibles):
            i = LETRAS.index(letra[1].upper())
            # Si trae texto, tiene que ser el de esa opción.
            if letra[2] and (i >= len(opciones) or str(opciones[i]).strip() != letra[2].strip()):
                return None
            if i < len(opciones):    # «F» entre flúor, cloro y bromo no es la sexta
                posibles.add(i)
        elif texto.isascii() and texto.isdigit() and int(texto) < len(opciones):
            posibles.add(int(texto))     # «1492» es un año, no una posición
    # Ninguna lectura, o dos que no coinciden (opciones «1», «2»… y «"2"»).
    if len(posibles) != 1:
        return None
    correcta = posibles.pop()
    return {**p, "correcta": correcta}


def _leer_archivo(ruta: Path, hallado: dict) -> None:
    datos = leer_json(ruta, None)
    if not isinstance(datos, dict):
        return
    titulo = str(datos.get("titulo") or ruta.stem.lstrip("✨ "))
    asignatura = asignatura_de(ruta, datos)
    # Con la que se guardaban las casillas hasta la 1.2 (el campo del JSON).
    asignatura_antes = str(datos.get("asignatura") or asignatura)
    tipo = datos.get("tipo")
    if tipo == "examen":
        plan = []
        for dia in datos.get("plan") or []:
            if isinstance(dia, dict) and isinstance(dia.get("tareas"), list):
                tareas = [str(t) for t in dia["tareas"] if str(t).strip()]
                if tareas:
                    plan.append({"fecha": fecha_de(dia.get("fecha")), "tareas": tareas})
        hallado["examenes"].append({
            "ruta": ruta, "titulo": titulo, "asignatura": asignatura,
            "asignatura_antes": asignatura_antes,
            "fecha": fecha_de(datos.get("fecha")),
            "hora": str(datos.get("hora") or ""), "lugar": str(datos.get("lugar") or ""),
            "temario": [str(t) for t in datos.get("temario") or []],
            "notas": str(datos.get("notas") or ""), "plan": plan})
    elif tipo == "trabajo":
        subtareas = []
        for s in datos.get("subtareas") or []:
            if isinstance(s, dict) and str(s.get("texto", "")).strip():
                subtareas.append({"texto": str(s["texto"]), "fecha": fecha_de(s.get("fecha"))})
            elif isinstance(s, str) and s.strip():
                subtareas.append({"texto": s, "fecha": None})
        hallado["trabajos"].append({
            "ruta": ruta, "titulo": titulo, "asignatura": asignatura,
            "asignatura_antes": asignatura_antes,
            "entrega": fecha_de(datos.get("entrega")),
            "descripcion": str(datos.get("descripcion") or ""), "subtareas": subtareas})
    elif isinstance(datos.get("tarjetas"), list):
        tarjetas = [t for t in datos["tarjetas"]
                    if isinstance(t, dict) and t.get("pregunta") and t.get("respuesta")]
        if tarjetas:
            hallado["mazos"].append({"ruta": ruta, "titulo": titulo, "tarjetas": tarjetas,
                                     "asignatura": asignatura})
    elif isinstance(datos.get("preguntas"), list):
        escritas = [p for p in datos["preguntas"]
                    if isinstance(p, dict) and p.get("enunciado")]
        preguntas = [q for q in map(normalizar_pregunta, escritas) if q is not None]
        if escritas:
            hallado["tests"].append({"ruta": ruta, "titulo": titulo, "preguntas": preguntas,
                                     "dudosas": len(escritas) - len(preguntas),
                                     # Con todas, también las descartadas: no se
                                     # pierden los resultados de antes.
                                     "clave": clave("\n".join(str(p.get("enunciado")) for p in escritas)),
                                     "asignatura": asignatura})


def buscar(errores: list[Path] | None = None) -> dict[str, list[dict]]:
    """Devuelve lo encontrado en ~/Estudio: mazos, tests, examenes y trabajos.
    Con `errores`, un archivo que no se entiende se apunta ahí y se salta."""
    hallado: dict[str, list[dict]] = {"mazos": [], "tests": [], "examenes": [], "trabajos": []}
    if not ESTUDIO.exists():
        return hallado
    for ruta in sorted(ESTUDIO.rglob("*.json")):
        if any(p.startswith(".") for p in ruta.relative_to(ESTUDIO).parts):
            continue
        try:
            _leer_archivo(ruta, hallado)
        except Exception:
            if errores is None:
                raise
            errores.append(ruta)
    return hallado


# ── Progreso ────────────────────────────────────────────────────────────

TARJETAS = DATOS / "tarjetas.json"
RESULTADOS = DATOS / "tests.json"
ORGANIZADOR = DATOS / "organizador.json"
TAREAS = DATOS / "organizador-tareas.json"
AJUSTES = DATOS / "ajustes.json"
HISTORIAL = DATOS / "historial.json"


def progreso_antiguo() -> dict | None:
    """El progreso de los archivos por mazo de la 1.0/1.1, junto; None si no
    hace falta (ya existe TARJETAS o no hay nada guardado). No escribe."""
    if TARJETAS.exists() or not DATOS.exists():
        return None
    cajas: dict[str, int] = {}
    proximas: dict[str, str] = {}
    for ruta in sorted(DATOS.glob("*.json")):
        if ruta.name.startswith("test-") or ruta in (HISTORIAL, RESULTADOS, ORGANIZADOR, TAREAS):
            continue
        p = leer_json(ruta, {})
        if not isinstance(p, dict) or not isinstance(p.get("cajas"), dict):
            continue
        for k, caja in p["cajas"].items():
            proxima = str(p.get("proximas", {}).get(k) or "")
            # Si la misma tarjeta estaba en dos mazos, gana el repaso más reciente.
            if k not in cajas or proxima > proximas.get(k, ""):
                cajas[k] = int(caja)
                if proxima:
                    proximas[k] = proxima
    return {"cajas": cajas, "proximas": proximas}


def leer_progreso() -> dict:
    p = leer_json(TARJETAS, {})
    return {"cajas": p.get("cajas", {}), "proximas": p.get("proximas", {})}


def resultados_antiguos(test: dict) -> list:
    """Resultados de la 1.1, guardados según la ruta del test."""
    return leer_json(DATOS / f"test-{clave(str(test['ruta']))}.json", [])


def toca_hoy(progreso: dict, tarjeta: dict) -> bool:
    k = clave(tarjeta["pregunta"])
    if k not in progreso["cajas"]:
        return True
    proxima = progreso["proximas"].get(k)
    return proxima is None or proxima <= hoy().isoformat()


def aprendidas(progreso: dict, mazo: dict) -> int:
    return sum(1 for t in mazo["tarjetas"] if progreso["cajas"].get(clave(t["pregunta"]), 0) >= 3)


# ── Exámenes y trabajos: las casillas marcadas ──────────────────────────

def clave_plan(cosa: dict, asignatura: str | None = None) -> str:
    return clave(f"{asignatura or cosa['asignatura']}\n{cosa['titulo']}")


def textos(x) -> list[str]:
    """Los textos de una lista leída de disco; lo que no encaje, fuera."""
    return [s for s in x if isinstance(s, str)] if isinstance(x, list) else []


def leer_organizador() -> dict:
    todo = leer_json(ORGANIZADOR, {})
    return todo if isinstance(todo, dict) else {}


def marcas_en(todo: dict, cosa: dict) -> set[str]:
    # Hasta la 1.2 la clave usaba el campo «asignatura» del JSON (que podía no
    # coincidir con la carpeta): se siguen leyendo y al marcar se pasan a la nueva.
    for k in (clave_plan(cosa), clave_plan(cosa, cosa.get("asignatura_antes"))):
        if k in todo:
            return set(textos(todo[k]))
    return set()


def marcadas(cosa: dict, todo: dict | None = None) -> set[str]:
    if todo is None:
        todo = leer_organizador()
    if not isinstance(todo, dict):     # dañado: como si no hubiera marcas
        todo = {}
    return marcas_en(todo, cosa)


def limpiar_registro(datos) -> dict[str, dict]:
    """Lo que se sabe de cada archivo de plan (por su ruta), solo con lo que
    tenga la forma esperada."""
    limpio = {}
    for ruta, p in (datos.items() if isinstance(datos, dict) else ()):
        if not isinstance(p, dict):
            continue
        tareas, origen = p.get("tareas"), p.get("origen")
        limpio[ruta] = {
            "titulo": p["titulo"] if isinstance(p.get("titulo"), str) else None,
            "antes": textos(p.get("antes")),
            "actuales": textos(p.get("actuales")),
            "tareas": {k: textos(v) for k, v in (tareas.items() if isinstance(tareas, dict) else ())
                       if len(textos(v)) == 2},
            "origen": {k: textos(v) for k, v in (origen.items() if isinstance(origen, dict) else ())}}
    return limpio


def leer_registro() -> dict[str, dict]:
    """TAREAS, ya limpio."""
    return limpiar_registro(leer_json(TAREAS, {}))


def olvidar(cosa: dict, k: str, todo: dict) -> set[str]:
    """Al desmarcar: las claves que hay que quitar (la casilla y aquellas de las
    que vino), para que no vuelva sola si la tarea regresa a su día. También las
    quita en `todo` de los títulos que tuvo el plan."""
    registro = leer_registro()
    ruta = cosa["ruta"].relative_to(ESTUDIO).as_posix()
    suyo = registro.pop(ruta, None)
    if not suyo:
        return {k}
    asignatura = ruta.partition("/")[0]
    vecinos = [p for r, p in registro.items() if r.partition("/")[0] == asignatura]
    # Las que ahora son otra casilla (de este plan o de otro igual) no se tocan.
    ocupadas = set(suyo["actuales"])
    for p in vecinos:
        if p["titulo"] == cosa["titulo"]:
            ocupadas.update(p["actuales"])
    fuera = {k} | (set(suyo["origen"].get(k, [])) - ocupadas)
    for titulo in suyo["antes"]:
        antigua = clave_plan({**cosa, "titulo": titulo})
        if antigua in todo and not any(p["titulo"] == titulo for p in vecinos):
            todo[antigua] = sorted(set(textos(todo[antigua])) - fuera)
    return fuera


SIN_REGISTRO = {"titulo": None, "antes": [], "actuales": [], "tareas": {}, "origen": {}}


def casillas_de(cosa: dict) -> dict[str, list[str]]:
    """{clave de la casilla: [fecha, texto]} de un examen o un trabajo."""
    if "plan" in cosa:
        return {clave(f"{dia['fecha']}\n{t}"): [str(dia["fecha"]), t]
                for dia in cosa["plan"] for t in dia["tareas"]}
    return {clave(s["texto"]): [str(s["fecha"]), s["texto"]] for s in cosa["subtareas"]}


def renombrados(registro: dict, vivos: dict) -> dict[str, str]:
    """{ruta nueva: ruta antigua} de los planes cuyo archivo cambió de nombre:
    uno que ya no está y otro nuevo en su carpeta con las mismas tareas (al
    menos dos y la mitad), sin más candidatos por ningún lado."""
    parejas = []
    for vieja, p in registro.items():
        if vieja in vivos or os.path.exists(ESTUDIO / vieja):
            continue
        antes = {p["tareas"][k][1] for k in p["actuales"] if k in p["tareas"]}
        for nueva, (_, actual) in vivos.items():
            if nueva in registro or nueva.rpartition("/")[0] != vieja.rpartition("/")[0]:
                continue
            comunes = len(antes & {texto for _, texto in actual.values()})
            if comunes >= 2 and 2 * comunes >= len(antes):
                parejas.append((nueva, vieja))
    nuevas = [n for n, _ in parejas]
    viejas = [v for _, v in parejas]
    return {n: v for n, v in parejas if nuevas.count(n) == 1 and viejas.count(v) == 1}


def por_texto(claves, fichas: dict) -> dict[str, list[tuple]]:
    """{texto: [(orden por fecha, clave), …]}, cada lista ordenada."""
    grupos: dict[str, list[tuple]] = {}
    for k in claves:
        if k in fichas:
            fecha, texto = fichas[k]
            grupos.setdefault(texto, []).append(((fecha == "None", fecha), k))
    for grupo in grupos.values():
        grupo.sort()
    return grupos


def pasar_marcas(marcas: set[str], antes: dict, actual: dict) -> tuple[set[str], dict]:
    """Las marcas tras mover tareas de día, y de qué casillas viene cada una.
    Ante la duda, sin marcar. Para cada texto: si desaparecen tantas casillas
    como aparecen, cada una hereda de su pareja (por orden de fecha); si no,
    solo pasan cuando todas las que se van estaban hechas y no llegan más."""
    vistas = set(antes["actuales"])
    fuera = por_texto(vistas - actual.keys(), antes["tareas"])
    dentro = por_texto(actual.keys() - vistas, actual)
    quietas = por_texto(actual.keys() & vistas, actual)
    resultado = set(marcas)
    origen = dict(antes["origen"])
    for texto, nuevas in dentro.items():
        viejas = fuera.get(texto)
        if not viejas:
            continue
        mismas = len(viejas) == len(nuevas)
        for i, (orden, k) in enumerate(nuevas):
            desde = [viejas[i]] if mismas else viejas
            tramo = [o for o, _ in desde] + [orden]
            # Si en medio queda una igual sin hacer, no se sabe cuál se ha movido.
            hecha = (len(nuevas) <= len(viejas) and all(v in marcas for _, v in desde)
                     and not any(min(tramo) <= o <= max(tramo) and q not in marcas
                                 for o, q in quietas.get(texto, [])))
            if hecha:
                resultado.add(k)
            else:
                resultado.discard(k)
            if mismas or hecha:
                de = [x for _, v in desde for x in (v, *antes["origen"].get(v, []))]
                origen[k] = [x for x in dict.fromkeys(de) if x != k]
    return resultado, origen


def cambios_marcas(planes: list[dict], guardado: dict, partida: dict,
                   pasar: Callable = pasar_marcas) -> tuple[dict, Callable[[dict], bool]]:
    """Las marcas van por «fecha + tarea» y por «asignatura + título»: si Claude
    mueve una tarea de día, cambia el título o el nombre del archivo, se pasan a
    la clave nueva. Para eso TAREAS recuerda, de cada archivo de plan, su título
    y qué fecha y texto es cada casilla.

    No escribe: de `guardado` (TAREAS, ya limpio) y `partida` (ORGANIZADOR)
    devuelve el registro nuevo y una función que aplica los cambios de marcas
    sobre un ORGANIZADOR y dice si ha cambiado algo."""
    registro = dict(guardado)
    vivos = {}
    for cosa in planes:
        actual = casillas_de(cosa)
        if actual:   # sin tareas, quizá a medio escribir: se queda lo que se sabía
            vivos[cosa["ruta"].relative_to(ESTUDIO).as_posix()] = (cosa, actual)
    for nueva, vieja in renombrados(registro, vivos).items():
        registro[nueva] = registro.pop(vieja)
    # Un plan nuevo no hereda las casillas de otro que ya no está: se olvida el de
    # un archivo borrado, y el que ha cambiado de título y de casi todas sus tareas.
    for ruta in list(registro):
        if not (ESTUDIO / ruta).exists():
            del registro[ruta]
        elif ruta in vivos and registro[ruta]["titulo"] != vivos[ruta][0]["titulo"]:
            viejas = {t for _, t in registro[ruta]["tareas"].values()}
            if 2 * len(viejas & {t for _, t in vivos[ruta][1].values()}) < len(viejas):
                del registro[ruta]
    # Todos los planes se calculan contra cómo estaba todo antes de empezar.
    previo = dict(registro)
    claves = {ruta: clave_plan(cosa) for ruta, (cosa, _) in vivos.items()}
    poner: dict[str, set[str]] = {}
    quitar: dict[str, set[str]] = {}
    for ruta, (cosa, actual) in vivos.items():
        antes = previo.get(ruta, SIN_REGISTRO)
        plan = claves[ruta]
        inicial = marcas_en(partida, cosa)
        marcas, titulos, viejo = inicial, antes["antes"], antes["titulo"]
        if viejo is not None and viejo != cosa["titulo"]:
            antiguo = {**cosa, "titulo": viejo}
            k = clave_plan(antiguo)
            # Si otro plan ya tenía ese título, sus marcas son suyas.
            compartida = any(r != ruta and claves[r] == k and previo.get(r, SIN_REGISTRO)["titulo"] == viejo
                             for r in vivos)
            if k != plan and not compartida:
                marcas, titulos = marcas_en(partida, antiguo), [*titulos, viejo]
                # Uno recién creado con el título que queda libre empieza de cero.
                for r, (_, suyas) in vivos.items():
                    if claves[r] == k and r not in previo:
                        quitar.setdefault(k, set()).update(suyas)
        resultado, origen = pasar(marcas, antes, actual)
        ajenas = set().union(*(a for r, (_, a) in vivos.items() if r != ruta and claves[r] == plan))
        poner.setdefault(plan, set()).update(resultado - inicial)
        quitar.setdefault(plan, set()).update(inicial - resultado - ajenas)
        registro[ruta] = {"titulo": cosa["titulo"],
                          "antes": [t for t in dict.fromkeys(titulos) if t != cosa["titulo"]],
                          "tareas": {**antes["tareas"], **actual}, "actuales": sorted(actual),
                          "origen": origen}

    def aplicar(todo: dict) -> bool:
        cambiado = False
        for ruta, (cosa, _) in vivos.items():
            plan = claves[ruta]
            base = marcas_en(todo, cosa)
            final = (base | poner.get(plan, set())) - quitar.get(plan, set())
            if final != base:
                todo[plan] = sorted(final)
                cambiado = True
        return cambiado

    return registro, aplicar


def calcular_marcas(planes: list[dict], guardado: dict, original: dict) -> tuple[dict, bool, dict]:
    """Como quedarán las casillas cuando el Repaso las ponga al día, sin guardar
    nada: las marcas, si han cambiado y el registro nuevo."""
    # Un ORGANIZADOR dañado cuenta como vacío (y así no hay nada que guardar).
    todo = dict(original) if isinstance(original, dict) else {}
    registro, aplicar = cambios_marcas(planes, limpiar_registro(guardado), todo)
    cambiado = aplicar(todo)
    return todo, cambiado, registro


def tareas_de_examen(examen: dict) -> list[str]:
    return [f"{dia['fecha']}\n{t}" for dia in examen["plan"] for t in dia["tareas"]]


def tareas_de_trabajo(trabajo: dict) -> list[str]:
    return [s["texto"] for s in trabajo["subtareas"]]


def hechas(cosa: dict, tareas: list[str], todo: dict | None = None) -> int:
    m = marcadas(cosa, todo)
    return sum(1 for t in tareas if clave(t) in m)
