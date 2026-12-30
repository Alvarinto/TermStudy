#!/usr/bin/env python3
"""Perfiles de TermStudy: monta el «escenario» que instala install.sh.

  python3 tools/perfil.py preparar <perfil> <escenario> [--plataforma windows]
  python3 tools/perfil.py comprobar <perfil>
  python3 tools/perfil.py sellar <perfil>
  python3 tools/perfil.py emoji [--asignatura] <emoji>…
  python3 tools/perfil.py poner <perfil> seccion.clave=valor…
  python3 tools/perfil.py montar <perfil>

Un perfil es una carpeta con perfil.toml (contrato en defectos/perfil.toml)
y, si quiere, archivos con la misma ruta que los de la base (bin/, config/,
claude/, share/…). Preparar:

1. Copia las capas de la base al escenario; con --plataforma, encima la capa
   de esa plataforma (plataformas/<plataforma>/capa: misma ruta = sustituye,
   y su claude/settings.json se fusiona sumando las listas); y encima de
   todo, las del perfil (el perfil manda). claude/settings.json no se sustituye: se fusiona (lo del
   perfil gana; sus listas sustituyen a las de la base). quitar.txt lista
   rutas de la base que el perfil no quiere.
2. Genera los temas de Ghostty y share/temas.json (temas.toml del perfil o
   defectos/temas.toml).
3. En los archivos de texto, cambia @INCLUIR:ruta@ por el contenido de ese
   archivo del escenario y después los marcadores @SECCION_CLAVE@ por los
   valores del perfil. Un marcador de perfil desconocido es un error.
4. Escribe plugins/termstudy/hooks/datos.ts (desde share/datos.txt) y
   hooks/app-perfil.ts (persona, idioma, verbos y estilo para la app, desde
   claude/app/CLAUDE.md y claude/settings.json); monta el plugin de la app
   plugins/termstudy-estudio con las skills y los estilos de claude/; y
   share/perfil.json, share/sobrescritos.txt (archivos de la base que el
   perfil sustituye, con el sha256 de la versión sustituida) y perfil.env
   (variables P_* para install.sh).

Además comprueba que los emojis del perfil se pintan bien, que están los
seis tamaños del icono y que existe el estilo de Claude que nombra.
`emoji` dice si unos emojis sirven (con --asignatura, tampoco los de las
pestañas fijas): lo usa /mi-estudio antes de dar uno por bueno.

`poner` escribe valores en perfil.toml, comprobados (si alguno no vale, no
escribe ninguno): así /mi-estudio apunta cada respuesta según la oye.
`montar` hace la parte mecánica del perfil a partir de lo apuntado (nombre
del perfil e icono, guía, botón de Mi Estudio, emojis de ejemplo, comandos
del día con sus asignaturas, sonido) y dice qué falta, que es lo creativo
(lo hace /construir-estudio).

Sellar apunta en <perfil>/base.lock el sha256 de cada archivo de la base
que el perfil sustituye o quita; comprobar avisa si la base los ha cambiado
desde entonces (para revisar la versión del perfil tras una actualización).

Solo biblioteca estándar (Python ≥ 3.11).
"""

from __future__ import annotations

import hashlib
import json
import re
import shlex
import shutil
import sys
import tempfile
import tomllib
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import temas as gen_temas  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DEFECTOS = RAIZ / "defectos"
ESQUEMA_ACTUAL = 1
ESQUEMA_MIN = 1
CAPAS = ["assets", "bin", "claude", "config", "desktop", "envolturas", "estudio",
         "instalar", "lib", "plugins", "share"]
# Archivos del perfil que no son capas.
PROPIOS = {"perfil.toml", "temas.toml", "quitar.txt", "base.lock"}
SELLO = "base.lock"
SETTINGS = "claude/settings.json"
BINARIOS = {".png", ".wav", ".wasm", ".ttf", ".gz", ".zip"}
PREFIJOS = ("PERFIL_", "PERSONA_", "ESTUDIO_", "CLAUDE_", "TEXTOS_", "TEMAS_", "PANEL_",
            "REPASO_", "SISTEMA_", "FONDO_")
MARCADOR = re.compile(r"@([A-Z][A-Z0-9_]*)@")
INCLUIR = re.compile(r"@INCLUIR:([^@\s]+)@")
PROHIBIDOS = re.compile(r"[\"'\\$`\x00-\x1f]")
LADOS = (512, 256, 128, 64, 48, 32)
# Emojis de las pestañas fijas: una asignatura con el mismo se confunde.
FIJOS = {"🏡", "📚", "🃏", "🌿", "🐌"}
# Se pintan estrechos en el terminal y se montan sobre el texto.
ESTRECHOS = {"🕷", "⚠", "🗂", "🖱", "☀", "❤", "✏", "☁", "⭐"}


class ErrorPerfil(Exception):
    pass


# ── Perfil ──────────────────────────────────────────────────────────────

def cargar(perfil: Path) -> dict:
    """perfil.toml encima de los valores por defecto, validado."""
    defecto = tomllib.loads((DEFECTOS / "perfil.toml").read_text(encoding="utf-8-sig"))
    ruta = perfil / "perfil.toml"
    if not ruta.is_file():
        raise ErrorPerfil(f"falta {ruta}")
    try:
        propio = tomllib.loads(ruta.read_text(encoding="utf-8-sig"))
    except tomllib.TOMLDecodeError as e:
        raise ErrorPerfil(f"{ruta}: {e}") from e

    esquema = propio.get("esquema", ESQUEMA_ACTUAL)
    if not isinstance(esquema, int) or esquema > ESQUEMA_ACTUAL:
        raise ErrorPerfil(f"el perfil usa el esquema {esquema} y esta versión de "
                          f"TermStudy solo entiende hasta el {ESQUEMA_ACTUAL}: actualiza TermStudy")
    if esquema < ESQUEMA_MIN:
        raise ErrorPerfil(f"esquema {esquema} demasiado antiguo (mínimo {ESQUEMA_MIN})")
    propio = migrar(propio, esquema)

    datos = {"esquema": ESQUEMA_ACTUAL}
    for seccion, valores in defecto.items():
        if not isinstance(valores, dict):
            continue
        datos[seccion] = dict(valores)
        for clave, valor in propio.get(seccion, {}).items():
            if clave not in valores:
                aviso(f"{ruta.name}: [{seccion}] {clave} no existe en este esquema (se ignora)")
                continue
            datos[seccion][clave] = valor
    for seccion in propio:
        if seccion != "esquema" and seccion not in defecto:
            aviso(f"{ruta.name}: la sección [{seccion}] no existe en este esquema (se ignora)")

    for seccion, valores in datos.items():
        if not isinstance(valores, dict):
            continue
        for clave, valor in valores.items():
            if not isinstance(valor, str):
                raise ErrorPerfil(f"[{seccion}] {clave} debe ser texto")
            if PROHIBIDOS.search(valor):
                raise ErrorPerfil(f"[{seccion}] {clave} lleva comillas, \\, $, ` o saltos de "
                                  f"línea: {valor!r}")
    for clave in ("emoji", "emoji_secundario"):
        motivo = problema_emoji(datos["estudio"][clave])
        if motivo:
            raise ErrorPerfil(f"[estudio] {clave} = {datos['estudio'][clave]!r}: {motivo}")
    fondos = sorted(r.stem for r in (RAIZ / "recetas/fondos").glob("*.toml"))
    if datos["fondo"]["receta"] not in ["", *fondos]:
        raise ErrorPerfil(f"[fondo] receta = {datos['fondo']['receta']!r}: es vacío o una de "
                          f"{', '.join(fondos)}")
    return datos


def problema_emoji(e: str, asignatura: bool = False) -> str | None:
    """Por qué un emoji no sirve en el Estudio (None si sirve)."""
    if not e:
        return "está vacío"
    if len(e) == 1 and unicodedata.category(e) != "So":
        return "no es un emoji"
    if "\ufe0f" in e:
        return "lleva el selector VS16: se pinta estrecho y pisa el texto"
    if "\u200d" in e or len(e) > 1:
        return "es una combinación de varios emojis: muchos terminales lo pintan roto"
    if e in ESTRECHOS or unicodedata.east_asian_width(e) != "W":
        return "se pinta estrecho en el terminal y pisa el texto de al lado"
    if asignatura and e in FIJOS:
        return "ya es el de una pestaña fija (🏡 📚 🃏 🌿 🐌)"
    return None


def migrar(propio: dict, esquema: int) -> dict:
    """Pasa un perfil antiguo al esquema actual (aún no hay migraciones)."""
    return propio


def tokens(datos: dict, temas: dict) -> dict[str, str]:
    res = {}
    for seccion, valores in datos.items():
        if isinstance(valores, dict):
            for clave, valor in valores.items():
                res[f"{seccion}_{clave}".upper()] = valor
    defecto = next((t for t in temas["tema"] if t["id"] == temas["defecto"]), None)
    if defecto is None:
        raise ErrorPerfil(f"temas.toml: el tema por defecto «{temas['defecto']}» no existe")
    res["TEMAS_DEFECTO"] = defecto["id"]
    res["TEMAS_OSCURO"], res["TEMAS_CLARO"] = defecto["archivos"]
    res["TEMAS_LISTA"] = " · ".join(t["nombre"] for t in temas["tema"])
    return res


# ── Escenario ───────────────────────────────────────────────────────────

def es_texto(ruta: Path) -> bool:
    return ruta.suffix.lower() not in BINARIOS


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def unir(a, b):
    """Fusión de ajustes: diccionarios en profundidad; el resto, gana b."""
    if isinstance(a, dict) and isinstance(b, dict):
        r = dict(a)
        for k, v in b.items():
            r[k] = unir(a[k], v) if k in a else v
        return r
    return b


def capas_del_perfil(perfil: Path):
    for ruta in sorted(perfil.rglob("*")):
        rel = ruta.relative_to(perfil).as_posix()
        if ruta.is_file() and rel.split("/")[0] in CAPAS:
            yield rel, ruta


def sumar(a, b):
    """Fusión de la capa de plataforma: diccionarios en profundidad y listas
    sumadas sin repetir (añade permisos, no quita los de la base)."""
    if isinstance(a, dict) and isinstance(b, dict):
        r = dict(a)
        for k, v in b.items():
            r[k] = sumar(a[k], v) if k in a else v
        return r
    if isinstance(a, list) and isinstance(b, list):
        return a + [x for x in b if x not in a]
    return b


def poner_plataforma(salida: Path, plataforma: str) -> None:
    capa = RAIZ / "plataformas" / plataforma / "capa"
    if not capa.is_dir():
        raise ErrorPerfil(f"no hay capa para la plataforma «{plataforma}» ({capa})")
    for ruta in sorted(capa.rglob("*")):
        if not ruta.is_file() or "__pycache__" in ruta.parts:
            continue
        rel = ruta.relative_to(capa).as_posix()
        destino = salida / rel
        if rel == SETTINGS and destino.is_file():
            base = json.loads(destino.read_text(encoding="utf-8-sig"))
            suyo = json.loads(ruta.read_text(encoding="utf-8-sig"))
            destino.write_text(json.dumps(sumar(base, suyo), ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ruta, destino)


def preparar(perfil: Path, salida: Path, plataforma: str = "linux") -> dict:
    datos = cargar(perfil)
    if salida.exists():
        shutil.rmtree(salida)
    salida.mkdir(parents=True)

    for capa in CAPAS:
        if (RAIZ / capa).is_dir():
            shutil.copytree(RAIZ / capa, salida / capa, symlinks=True,
                            ignore=shutil.ignore_patterns("__pycache__"))
    if plataforma != "linux":
        poner_plataforma(salida, plataforma)

    sobrescritos = []
    for rel, ruta in capas_del_perfil(perfil):
        destino = salida / rel
        if rel == SETTINGS and destino.is_file():
            base = json.loads(destino.read_text(encoding="utf-8-sig"))
            suyo = json.loads(ruta.read_text(encoding="utf-8-sig"))
            destino.write_text(json.dumps(unir(base, suyo), ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
            continue
        if destino.is_file():
            sobrescritos.append(f"{rel}\t{sha256(destino)}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ruta, destino)

    quitar = perfil / "quitar.txt"
    if quitar.is_file():
        for linea in quitar.read_text(encoding="utf-8").splitlines():
            rel = linea.split("#")[0].strip()
            if not rel:
                continue
            objetivo = salida / rel
            if not objetivo.resolve().is_relative_to(salida.resolve()):
                raise ErrorPerfil(f"quitar.txt: ruta fuera del escenario: {rel}")
            if objetivo.is_dir():
                shutil.rmtree(objetivo)
            elif objetivo.exists():
                objetivo.unlink()
            else:
                aviso(f"quitar.txt: {rel} no existe en la base")

    toml_temas = perfil / "temas.toml" if (perfil / "temas.toml").is_file() else DEFECTOS / "temas.toml"
    temas = gen_temas.cargar(toml_temas)
    gen_temas.generar(temas, salida / "config/ghostty/themes", salida / "share/temas.json")
    gen_temas.generar_rio(temas, salida / "config/rio/temas")
    for a in gen_temas.avisos(temas):
        aviso(f"contraste bajo en el tema {a}")
    escenas = salida / "plugins/termstudy/hooks/escenas.ts"
    if escenas.is_file():
        conocidas = re.findall(r"^  \['([a-z0-9-]+)', \{ svg:", escenas.read_text(encoding="utf-8"), re.M)
        for t in temas["tema"]:
            if "escena" in t and t["escena"] not in conocidas:
                aviso(f"tema {t['id']}: no hay ninguna escena «{t['escena']}» (hay: {', '.join(conocidas)}); "
                      "en la app saldrá sin dibujo")

    valores = tokens(datos, temas)
    completar_claude(salida)
    renderizar(salida, valores)
    comprobar_escenario(salida, datos)

    escribir_datos_ts(salida)
    escribir_app_perfil_ts(salida, datos)
    montar_plugin_estudio(salida)
    (salida / "share/perfil.json").write_text(
        json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (salida / "share/sobrescritos.txt").write_text(
        "".join(f"{s}\n" for s in sobrescritos), encoding="utf-8")
    (salida / "perfil.env").write_text(
        "".join(f"P_{k}={shlex.quote(v)}\n" for k, v in sorted(valores.items())),
        encoding="utf-8")
    return {"datos": datos, "sobrescritos": sobrescritos}


# Apartados a los que remiten las skills: si el perfil trae su propio CLAUDE.md
# (de antes de que existieran), se le añaden al final.
APARTADOS = (
    ("claude/CLAUDE.md", "## Con su material", "claude/estudiar.md"),
    ("claude/CLAUDE.md", "## Dónde lo ve", "claude/donde.md"),
    ("claude/app/CLAUDE.md", "## Con su material", "claude/estudiar.md"),
    ("claude/app/CLAUDE.md", "## Dónde lo ve", "claude/app/donde.md"),
)


def completar_claude(salida: Path) -> None:
    for rel, titulo, trozo in APARTADOS:
        ruta = salida / rel
        if not ruta.is_file() or not (salida / trozo).is_file():
            continue
        texto = ruta.read_text(encoding="utf-8")
        if titulo not in texto and f"@INCLUIR:{trozo}@" not in texto:
            ruta.write_text(f"{texto.rstrip()}\n\n@INCLUIR:{trozo}@\n", encoding="utf-8")


def renderizar(salida: Path, valores: dict[str, str]) -> None:
    errores = []
    archivos = [r for r in sorted(salida.rglob("*")) if r.is_file() and es_texto(r)]
    textos = {}
    for ruta in archivos:
        try:
            textos[ruta] = ruta.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

    def incluir(m: re.Match) -> str:
        origen = salida / m.group(1)
        if not origen.is_file():
            errores.append(f"@INCLUIR:{m.group(1)}@: no existe")
            return m.group(0)
        # sin BOM: lo pone PowerShell 5.1 y en medio de otro archivo estorba
        return textos.get(origen, origen.read_text(encoding="utf-8")).lstrip("\ufeff").rstrip("\n")

    def sustituir(ruta: Path):
        def f(m: re.Match) -> str:
            nombre = m.group(1)
            if nombre in valores:
                return valores[nombre]
            if nombre.startswith(PREFIJOS):
                errores.append(f"{ruta.relative_to(salida)}: marcador desconocido @{nombre}@")
            return m.group(0)
        return f

    for ruta, texto in textos.items():
        nuevo = INCLUIR.sub(incluir, texto)
        nuevo = MARCADOR.sub(sustituir(ruta), nuevo)
        if nuevo != texto:
            ruta.write_text(nuevo, encoding="utf-8")
    if errores:
        raise ErrorPerfil("\n  ".join(["plantillas con errores:"] + errores))


def comprobar_escenario(salida: Path, datos: dict) -> None:
    """Lo que, si falta, rompería la instalación a medias o a Claude."""
    errores = []
    icono = datos["estudio"]["icono"]
    faltan = [str(lado) for lado in LADOS
              if not (salida / f"assets/icono/{icono}-{lado}.png").is_file()]
    if faltan:
        errores.append(f"faltan tamaños del icono «{icono}»: assets/icono/{icono}-"
                       f"{{{','.join(faltan)}}}.png")
    estilo = datos["claude"]["estilo"]
    nombres = []
    for ruta in sorted((salida / "claude/output-styles").glob("*.md")):
        m = re.search(r"^name:\s*(.+?)\s*$", ruta.read_text(encoding="utf-8"), re.M)
        if m:
            nombres.append(m.group(1))
    if estilo not in nombres:
        errores.append(f"[claude] estilo = «{estilo}», pero ningún claude/output-styles/*.md "
                       f"se llama así (hay: {', '.join(nombres) or 'ninguno'})")
    if errores:
        raise ErrorPerfil("\n  ".join(["el perfil está incompleto:"] + errores))


def escribir_datos_ts(salida: Path) -> None:
    """Los datos de la franja del mod (el mod no lee archivos al cargar)."""
    origen = salida / "share/datos.txt"
    destino = salida / "plugins/termstudy/hooks/datos.ts"
    if not destino.parent.is_dir():
        return
    datos = [l.strip() for l in origen.read_text(encoding="utf-8").splitlines() if l.strip()] \
        if origen.is_file() else []
    if not datos:
        datos = ["Pulsa ❓ si necesitas ayuda."]
    cuerpo = ",\n".join(f"  {json.dumps(d, ensure_ascii=False)}" for d in datos)
    destino.write_text(
        "// Generado por tools/perfil.py desde share/datos.txt del perfil.\n"
        "// No editar a mano.\n"
        f"export const DATOS: readonly string[] = [\n{cuerpo},\n]\n",
        encoding="utf-8")


# ── Sello: qué versión de la base sustituye el perfil ───────────────────

def escribir_app_perfil_ts(salida: Path, datos: dict) -> None:
    """Lo que el mod pone en las sesiones de la app dentro de ~/Estudio: la persona
    (claude/app/CLAUDE.md), el idioma y los verbos de claude/settings.json y el
    estilo de salida del perfil, que trae el plugin termstudy-estudio."""
    destino = salida / "plugins/termstudy/hooks/app-perfil.ts"
    if not destino.parent.is_dir():
        return
    plantilla = salida / "claude/app/CLAUDE.md"
    persona = plantilla.read_text(encoding="utf-8").strip() if plantilla.is_file() else ""
    ajustes_ruta = salida / SETTINGS
    ajustes = json.loads(ajustes_ruta.read_text(encoding="utf-8-sig")) if ajustes_ruta.is_file() else {}
    verbos = ajustes.get("spinnerVerbs")
    if not (isinstance(verbos, dict) and isinstance(verbos.get("verbs"), list)):
        verbos = None
    idioma = ajustes.get("language") if isinstance(ajustes.get("language"), str) else ""

    def js(valor) -> str:
        return json.dumps(valor, ensure_ascii=False, indent=2)

    destino.write_text(
        "// Generado por tools/perfil.py para el modo app. No editar a mano.\n"
        f"export const PERSONA: string = {js(persona)}\n"
        f"export const IDIOMA: string = {js(idioma)}\n"
        f"export const ESTILO: string = {js('termstudy-estudio:' + datos['claude']['estilo'])}\n"
        f"export const VERBOS: {{ mode: string; verbs: readonly string[] }} | null = {js(verbos)}\n",
        encoding="utf-8")


def montar_plugin_estudio(salida: Path) -> None:
    """El plugin de la app: las skills y los estilos de Claude del escenario (ya
    con los marcadores sustituidos), los mismos que la terminal instala en su
    CLAUDE_CONFIG_DIR."""
    destino = salida / "plugins/termstudy-estudio"
    if not destino.is_dir():
        return
    for capa in ("skills", "output-styles"):
        objetivo = destino / capa
        if objetivo.exists():
            shutil.rmtree(objetivo)
        origen = salida / "claude" / capa
        if origen.is_dir():
            shutil.copytree(origen, objetivo, ignore=shutil.ignore_patterns("__pycache__"))


def tocados(perfil: Path) -> list[str]:
    """Rutas de la base que el perfil sustituye o quita."""
    rutas = [rel for rel, _ in capas_del_perfil(perfil)
             if rel != SETTINGS and (RAIZ / rel).is_file()]
    quitar = perfil / "quitar.txt"
    if quitar.is_file():
        for linea in quitar.read_text(encoding="utf-8").splitlines():
            rel = linea.split("#")[0].strip()
            if rel and (RAIZ / rel).is_file():
                rutas.append(rel)
    return sorted(set(rutas))


def sellar(perfil: Path) -> list[str]:
    rutas = tocados(perfil)
    (perfil / SELLO).write_text(
        "# Versión de la base que sustituye o quita este perfil (tools/perfil.py sellar).\n"
        + "".join(f"{rel}\t{sha256(RAIZ / rel)}\n" for rel in rutas), encoding="utf-8")
    return rutas


def cambios_en_la_base(perfil: Path) -> list[str]:
    """Archivos que la base cambió desde el sello (o que nunca se sellaron)."""
    sellados = {}
    ruta = perfil / SELLO
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if linea and not linea.startswith("#") and "\t" in linea:
                rel, sha = linea.split("\t", 1)
                sellados[rel] = sha
    res = []
    for rel in tocados(perfil):
        if rel not in sellados:
            res.append(f"{rel} (sin sellar)")
        elif sellados[rel] != sha256(RAIZ / rel):
            res.append(f"{rel} (la base lo ha cambiado desde el sello)")
    return res


# ── Escribir el perfil (lo usan /mi-estudio y /construir-estudio) ──────

def escribir_toml(ruta: Path, datos: dict) -> None:
    """perfil.toml con las secciones en el orden del contrato (todo es texto
    sin comillas ni barras: lo garantiza cargar())."""
    orden = list(tomllib.loads((DEFECTOS / "perfil.toml").read_text(encoding="utf-8")))
    lineas = [f"# Perfil del Estudio (lo prepara /mi-estudio). Claves: defectos/perfil.toml",
              f"esquema = {datos.get('esquema', ESQUEMA_ACTUAL)}"]
    for seccion in sorted((k for k in datos if isinstance(datos[k], dict)),
                          key=lambda k: orden.index(k) if k in orden else len(orden)):
        if not datos[seccion]:
            continue
        lineas += ["", f"[{seccion}]"]
        lineas += [f'{clave} = "{valor}"' for clave, valor in datos[seccion].items()]
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(ruta)


def leer_propio(perfil: Path) -> dict:
    ruta = perfil / "perfil.toml"
    if not ruta.is_file():
        return {"esquema": ESQUEMA_ACTUAL}
    try:
        return tomllib.loads(ruta.read_text(encoding="utf-8-sig"))
    except tomllib.TOMLDecodeError as e:
        raise ErrorPerfil(f"{ruta}: {e}") from e


def poner(perfil: Path, pares: dict[str, str]) -> None:
    """Escribe seccion.clave=valor en perfil.toml si todo vale (si no, nada)."""
    defecto = tomllib.loads((DEFECTOS / "perfil.toml").read_text(encoding="utf-8"))
    propio = leer_propio(perfil)
    for nombre, valor in pares.items():
        seccion, _, clave = nombre.partition(".")
        if seccion not in defecto or not isinstance(defecto[seccion], dict) \
                or clave not in defecto[seccion]:
            raise ErrorPerfil(f"{nombre}: no existe (mira defectos/perfil.toml)")
        propio.setdefault(seccion, {})[clave] = valor.strip()
    perfil.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        prueba = Path(tmp)
        escribir_toml(prueba / "perfil.toml", propio)
        datos = cargar(prueba)          # lanza ErrorPerfil si algo no vale
    if datos["persona"]["trato"] not in ("femenino", "masculino", "neutro"):
        raise ErrorPerfil("persona.trato: femenino, masculino o neutro")
    escribir_toml(perfil / "perfil.toml", propio)


def nombre_corto(texto: str) -> str:
    """«Lucía Pérez» → «lucia» (minúsculas, sin tildes ni espacios)."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    palabra = re.sub(r"[^a-z0-9]+", " ", sin_tildes.lower()).split()
    return palabra[0] if palabra else "mio"


def asignaturas() -> list[tuple[str, str]]:
    """(nombre, emoji) de las carpetas de ~/Estudio que tienen .emoji."""
    estudio = Path.home() / "Estudio"
    res = []
    for d in sorted(estudio.iterdir()) if estudio.is_dir() else []:
        e = d / ".emoji"
        if d.is_dir() and not d.name.startswith(".") and e.is_file():
            res.append((d.name, e.read_text(encoding="utf-8-sig").strip()))
    return res


def montar(perfil: Path) -> list[str]:
    """La parte mecánica del perfil. Devuelve lo que falta (lo creativo)."""
    defecto = tomllib.loads((DEFECTOS / "perfil.toml").read_text(encoding="utf-8"))
    propio = leer_propio(perfil)
    datos = cargar(perfil)
    hecho, pares = [], {}

    def sin_tocar(seccion: str, clave: str) -> bool:
        return propio.get(seccion, {}).get(clave, defecto[seccion][clave]) == defecto[seccion][clave]

    nombre = propio.get("perfil", {}).get("nombre", "")
    if nombre in ("", "mio", "inicial", defecto["perfil"]["nombre"]):
        nombre = nombre_corto(datos["persona"]["nombre"])
        if nombre in ("inicial", "ejemplo"):
            nombre = "mio"
        pares["perfil.nombre"] = nombre
    if sin_tocar("estudio", "icono"):
        pares["estudio.icono"] = nombre
    pares["estudio.guia"] = f"{datos['estudio']['emoji']} Empieza aquí.md"
    mas = [b.strip() for b in datos["panel"]["mas"].split(",") if b.strip()]
    if not any(b.split("=")[0].strip() == "mi-estudio" for b in mas):
        pares["panel.mas"] = ", ".join(mas + ["mi-estudio"])
    suyas = asignaturas()
    if sin_tocar("textos", "emojis_asignaturas") and suyas:
        pares["textos.emojis_asignaturas"] = " ".join(e for _, e in suyas[:3])
    poner(perfil, pares)
    hecho.append("perfil.toml: " + ", ".join(f"{k} = {v}" for k, v in pares.items()))

    # Comandos del día con una asignatura suya en vez de «Historia».
    base_cmd = RAIZ / "share" / "comandos-del-dia.txt"
    if sys.platform == "win32" and (RAIZ / "plataformas/windows/capa/share/comandos-del-dia.txt").is_file():
        base_cmd = RAIZ / "plataformas/windows/capa/share/comandos-del-dia.txt"
    if suyas and base_cmd.is_file():
        carpeta = next((n for n, _ in suyas if " " not in n), suyas[0][0])
        en_orden = f'"{carpeta}"' if " " in carpeta else carpeta
        lineas = []
        for linea in base_cmd.read_text(encoding="utf-8").splitlines():
            orden, sep, texto = linea.partition("|")
            lineas.append(orden.replace("Historia", en_orden) + sep + texto.replace("Historia", carpeta))
        destino = perfil / "share" / "comandos-del-dia.txt"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")
        hecho.append(f"share/comandos-del-dia.txt con «{carpeta}»")

    sonido = perfil / "share" / "campanita.wav"
    if not sonido.is_file():
        sonido.parent.mkdir(parents=True, exist_ok=True)
        import subprocess
        subprocess.run([sys.executable, str(RAIZ / "tools" / "campanita.py"), "--sonido",
                        "campanita", "--salida", str(sonido)], check=True)
        hecho.append("share/campanita.wav (campanita: no había elegido otro)")

    for linea in hecho:
        print(f"✓ {linea}")
    datos = cargar(perfil)
    falta = []
    if not (perfil / "temas.toml").is_file():
        falta.append("temas.toml (lo deja /mi-estudio)")
    estilo = datos["claude"]["estilo"]
    estilos = list((perfil / "claude" / "output-styles").glob("*.md"))
    if estilo != defecto["claude"]["estilo"] and not any(
            re.search(rf"^name:\s*{re.escape(estilo)}\s*$", e.read_text(encoding="utf-8"), re.M)
            for e in estilos):
        falta.append(f"claude/output-styles/<nombre>.md con name: {estilo}")
    for rel in ("claude/persona.md", "claude/settings.json", "share/datos.txt",
                "fuentes/icono.toml"):
        if not (perfil / rel).is_file():
            falta.append(rel)
    if sin_tocar("textos", "dato"):
        falta.append("textos.dato (ts-perfil poner)")
    # Su Rincón (si no es el reloj de serie): programa, rincon.kdl y sus textos.
    if (perfil / "config" / "zellij" / "rincon.kdl").is_file():
        if not (perfil / "share" / "rincon-ayuda.md").is_file():
            falta.append("share/rincon-ayuda.md")
        falta += [f"textos.{c} (ts-perfil poner)" for c in ("rincon_claude", "rincon_ayuda")
                  if sin_tocar("textos", c)]
    return falta


# ── Órdenes ─────────────────────────────────────────────────────────────

def aviso(texto: str) -> None:
    print(f"aviso: {texto}", file=sys.stderr)


def main() -> int:
    args = sys.argv[1:]
    try:
        if len(args) in (3, 5) and args[0] == "preparar":
            plataforma = args[4] if len(args) == 5 and args[3] == "--plataforma" else "linux"
            if len(args) == 5 and args[3] != "--plataforma":
                raise ErrorPerfil(f"opción desconocida: {args[3]}")
            preparar(Path(args[1]).resolve(), Path(args[2]).resolve(), plataforma)
            return 0
        if len(args) == 2 and args[0] == "comprobar":
            with tempfile.TemporaryDirectory() as tmp:
                r = preparar(Path(args[1]).resolve(), Path(tmp) / "escenario")
            print(f"✓ perfil «{r['datos']['perfil']['nombre']}» (esquema {r['datos']['esquema']})")
            for s in r["sobrescritos"]:
                print(f"  sustituye a la base: {s.split(chr(9))[0]}")
            revisar = cambios_en_la_base(Path(args[1]).resolve())
            for rel in revisar:
                print(f"  ⚠ revisa: {rel}")
            if revisar:
                print("  (cuando lo hayas revisado: python3 tools/perfil.py sellar <perfil>)")
            return 0
        if len(args) >= 2 and args[0] == "emoji":
            asignatura = "--asignatura" in args
            malos = 0
            for e in (a for a in args[1:] if a != "--asignatura"):
                motivo = problema_emoji(e, asignatura)
                print(f"✓ {e}" if motivo is None else f"✗ {e}: {motivo}")
                malos += motivo is not None
            return 1 if malos else 0
        if len(args) >= 3 and args[0] == "poner":
            pares = {}
            for par in args[2:]:
                nombre, igual, valor = par.partition("=")
                if not igual:
                    raise ErrorPerfil(f"{par}: falta «=valor» (seccion.clave=valor)")
                pares[nombre.strip()] = valor
            poner(Path(args[1]).resolve(), pares)
            for nombre, valor in pares.items():
                print(f"✓ {nombre} = {valor.strip()}")
            return 0
        if len(args) == 2 and args[0] == "montar":
            falta = montar(Path(args[1]).resolve())
            print("Falta (lo creativo):" if falta else "✓ No falta nada mecánico ni creativo")
            for f in falta:
                print(f"  - {f}")
            return 0
        if len(args) == 2 and args[0] == "sellar":
            perfil = Path(args[1]).resolve()
            cargar(perfil)
            rutas = sellar(perfil)
            print(f"✓ sellado: {len(rutas)} archivos de la base en {perfil / SELLO}")
            return 0
    except ErrorPerfil as e:
        print(f"✗ perfil: {e}", file=sys.stderr)
        return 1
    print(__doc__.split("\n\n")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
