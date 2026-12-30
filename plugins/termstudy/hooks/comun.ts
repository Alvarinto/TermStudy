// ── TermStudy · lo común del Gestor (terminal y app) ───────────────────
// Entorno (modo terminal o app, carpetas), estado del panel, pomodoro
// compartido (archivo en disco: lo leen las pestañas, las sesiones de la app
// y el jardín del Rincón), reloj, datos curiosos, botones de skills y
// utilidades. La terminal y la app añaden lo suyo en terminal.tsx y app.tsx.

import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type {
  GestorBoton, GestorCompartido, GestorFase, GestorPomodoro, GestorReloj, GestorTemaInfo, GestorTiempos,
} from '../types'
import { DATOS } from './datos'

export type Motor = EngineInterface

export const PANEL = 'gestor'
export const TITULO = '@ESTUDIO_EMOJI@ @TEXTOS_GESTOR_TITULO@'
export const MIN = 60_000
export const TIEMPOS_INICIALES: GestorTiempos = { estudio: 25, descanso: 5 }
// Duraciones que se pueden elegir con − / + (minutos).
export const OPCIONES: Record<GestorFase, readonly number[]> = {
  estudio: [10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 75, 90],
  descanso: [3, 5, 10, 15, 20, 30],
}
export const DATO_CADA_MS = 10 * MIN
export const RESPUESTA_LARGA_MS = 20_000
export const CONFIRMAR_MS = 6000
// Lo máximo que la API deja esperar a un programa (elegir archivo, escribir un nombre).
export const ESPERA_MAX_MS = 10 * MIN - 5000
export const DIAS = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado']
export const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
  'septiembre', 'octubre', 'noviembre', 'diciembre']

// ── Estado del panel ($.state) ──────────────────────────────────────────

// Valores de partida que comparten los archivos del mod. Cada archivo declara
// los atom() que usa: el escáner de `claude plugin validate` solo admite
// read/update de un atom escrito en el mismo archivo.
export const RELOJ_INICIAL: GestorReloj = { hora: '--:--', fecha: '', dia: '' }
export const POMODORO_INICIAL: GestorPomodoro = {
  fase: 'estudio',
  corriendo: false,
  restanteMs: TIEMPOS_INICIALES.estudio * MIN,
  finEn: 0,
}

const reloj = atom({ plugin: 'termstudy', key: 'reloj' } as const, RELOJ_INICIAL)
const ahora = atom({ plugin: 'termstudy', key: 'ahora' } as const, 0)
const pomodoro = atom({ plugin: 'termstudy', key: 'pomodoro' } as const, POMODORO_INICIAL)
const tiempos = atom({ plugin: 'termstudy', key: 'tiempos' } as const, TIEMPOS_INICIALES)
const hechosHoy = atom({ plugin: 'termstudy', key: 'hechosHoy' } as const, 0)
const dato = atom({ plugin: 'termstudy', key: 'dato' } as const, 0)
const panelAbierto = atom({ plugin: 'termstudy', key: 'panelAbierto' } as const, false)
const botonesPanel = atom({ plugin: 'termstudy', key: 'botonesPanel' } as const, [] as GestorBoton[])

export type Sitio = 'vista' | 'mas' | 'oculto'
export const SITIOS: readonly Sitio[] = ['vista', 'mas', 'oculto']

// «resumir, esquema, supuesto=🚒 Supuesto» → [{ comando, propia }]. La etiqueta
// de las skills de la base está en share/botones.json (la leen el mod y
// ts-botones); una skill del perfil puede traer la suya («comando=🚒 Etiqueta»).
function botones(lista: string): { comando: string; propia: string }[] {
  return lista.split(',').map(x => x.trim()).filter(Boolean).map(x => {
    const [comando = '', propia = ''] = x.split('=').map(y => y.trim())
    return { comando, propia }
  }).filter(b => b.comando !== '')
}

// Los botones que pone el perfil ([panel] skills = a la vista; mas = en «➕ Más»).
// Valen cuando no hay panel.json, y las skills nuevas que traiga una
// actualización entran con su sitio de aquí.
const DEFECTO: { comando: string; propia: string; sitio: Sitio }[] = [
  ...botones('@PANEL_SKILLS@').map(b => ({ ...b, sitio: 'vista' as Sitio })),
  ...botones('@PANEL_MAS@').map(b => ({ ...b, sitio: 'mas' as Sitio })),
]

export function mmss(ms: number): string {
  const s = Math.max(0, Math.ceil(ms / 1000))
  const m = Math.floor(s / 60)
  return `${String(m).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
}

export function nombreModelo(m: string): string {
  const t = m.toLowerCase()
  if (t.includes('haiku')) return 'Haiku'
  if (t.includes('sonnet')) return 'Sonnet'
  if (t.includes('opus')) return 'Opus'
  return m || '…'
}

export function restante(p: GestorPomodoro, t: number): number {
  return p.corriendo ? Math.max(0, p.finEn - t) : p.restanteMs
}

export function comillas(ruta: string): string {
  return `"${ruta.replace(/"/g, '\\"')}"`
}

// ── Entorno de esta sesión ──────────────────────────────────────────────

// Se rellena en cuanto se sabe la carpeta de la sesión (situar): la carpeta
// personal, la del Estudio (TERMSTUDY, que exporta la envoltura de claude en
// Linux y ts-ventana en Windows; en la app, la de siempre), la plataforma, la
// cola de esta pestaña y el modo:
// - terminal: el Estudio de terminal, que arranca Claude Code con su propio
//   CLAUDE_CONFIG_DIR ($TS/claude);
// - app: la app de escritorio de Claude (CLAUDE_CODE_ENTRYPOINT), con el plugin
//   en ~/.claude; solo actúa si la carpeta de la sesión está dentro de
//   ~/Estudio (`dentro`), salvo el tema, que es de toda la app;
// - ajena: cualquier otro Claude Code con ~/.claude (el de terminal de la
//   persona…): el mod no hace nada, salvo dejar fuera termstudy-estudio.
// Dentro o fuera, la cola y la asignatura se deciden por la raíz de la sesión
// (`raiz`), que un `cd` del shell no mueve; `cwd` es la carpeta actual, con la
// que la protección resuelve las rutas relativas. La app arranca de antemano
// procesos «de repuesto» en una carpeta temporal (~/.claude/spares/…) y les da
// la raíz de la sesión al reclamarlos: mientras es esa, el entorno es
// `provisional` y se vuelve a calcular en cada situar.
// Las rutas van siempre con «/» (Windows las acepta igual).
export const entorno = {
  home: '', ts: '', windows: false, python: '', sonido: '',
  compartido: '', panel: '', etiquetas: '', cola: '', nombreCola: '', asignatura: '', carpeta: '', cwd: '',
  raiz: '', configuracion: '',
  modo: 'ajena' as 'terminal' | 'app' | 'ajena', estudio: '', dentro: false, listo: false, provisional: false,
}

// ¿Es la carpeta temporal de un proceso de repuesto de la app? Solo bajo la
// carpeta de configuración de Claude Code (~/.claude o CLAUDE_CONFIG_DIR).
export function esRepuesto(ruta: string): boolean {
  const bases = [`${entorno.home}/.claude`, entorno.configuracion].filter(b => b !== '' && b !== '/.claude')
  return bases.some(b => {
    const resto = dentroDe(ruta, `${b}/spares`)
    return resto !== null && resto !== ''
  })
}

// «\» → «/», sin barras repetidas (salvo el «//» de una ruta de red) ni la final.
export function barras(ruta: string): string {
  const r = ruta.replace(/\\/g, '/')
  const red = r.startsWith('//')
  const limpia = r.replace(/\/{2,}/g, '/').replace(/\/+$/, '')
  if (limpia === '' && r.startsWith('/')) return '/'
  return red ? `/${limpia}` : limpia
}

// En Windows las rutas no distinguen mayúsculas.
export const comparable = (ruta: string) => (entorno.windows ? ruta.toLowerCase() : ruta)

let preparando: Promise<void> | undefined

// Prepara el entorno una vez; los hooks que llegan antes de session.start
// (settings.read, plugin.register) también lo esperan. Si aún no se sabe la
// carpeta personal o la de la sesión, o es la de un repuesto, se vuelve a
// intentar en la siguiente llamada.
export async function situar($: Motor) {
  if (entorno.listo) return
  preparando ??= prepararEntorno($).finally(() => { preparando = undefined })
  await preparando
}

// Tras un cambio de carpeta: la actual siempre; si cambió la raíz (la app
// reclamó un repuesto, un /cd), todo de nuevo, sin aprovechar un cálculo en
// marcha que pudo leer la anterior.
export async function resituar($: Motor, cwd: string) {
  if (preparando) await preparando
  entorno.cwd = barras(cwd) || entorno.cwd
  const raiz = await raizDe($, entorno.cwd)
  if (entorno.listo && comparable(raiz) === comparable(entorno.raiz)) return
  entorno.listo = false
  await situar($)
}

// La raíz de la sesión o, si no se puede saber, la carpeta.
async function raizDe($: Motor, cwd: string): Promise<string> {
  try {
    return barras(await $.session.root()) || cwd
  } catch {
    return cwd
  }
}

// La ruta a la que lleva `ruta` si es (o pasa por) un enlace; si no se puede
// saber, la misma.
async function rutaReal($: Motor, ruta: string): Promise<string> {
  try {
    const { realPath } = await $.fs.stat(ruta, { resolve: true })
    return realPath ? barras(realPath) : ruta
  } catch {
    return ruta
  }
}

// Lo que queda de `ruta` dentro de `base` ('' si es la misma), o null si está fuera.
export function dentroDe(ruta: string, base: string): string | null {
  const r = comparable(ruta)
  const b = comparable(base)
  if (r === b) return ''
  return r.startsWith(b + '/') ? ruta.slice(base.length + 1) : null
}

async function prepararEntorno($: Motor) {
  let plataforma: string | undefined
  try {
    plataforma = (await $.session.info()).platform
  } catch { /* sin dato: se mira la variable OS */ }
  entorno.windows = plataforma === 'windows' || (await $.env.get('OS')) === 'Windows_NT'
  const home = entorno.windows
    ? (await $.env.get('USERPROFILE')) ?? (await $.env.get('HOME'))
    : await $.env.get('HOME')
  entorno.home = barras(home ?? '')
  if (!entorno.home) return  // sin carpeta personal no hay compartido ni cola
  entorno.ts = barras((await $.env.get('TERMSTUDY')) ?? '') || `${entorno.home}/.local/share/termstudy`
  const config = barras((await $.env.get('CLAUDE_CONFIG_DIR')) ?? '')
  entorno.configuracion = config
  const escritorio = (await $.env.get('CLAUDE_CODE_ENTRYPOINT')) === 'claude-desktop'
  entorno.modo = config !== '' && comparable(config) === comparable(`${entorno.ts}/claude`)
    ? 'terminal'
    : escritorio ? 'app' : 'ajena'
  entorno.python = `${entorno.ts}/opt/python/python.exe`
  entorno.sonido = `${entorno.ts}/datos/campanita.wav`
  const datos = `${entorno.ts}/datos`
  entorno.compartido = `${datos}/rincon-compartido.json`
  entorno.panel = `${datos}/panel.json`
  entorno.etiquetas = `${datos}/botones.json`
  const estudio = `${entorno.home}/Estudio`
  entorno.estudio = estudio
  const cwd = barras(await $.session.cwd())
  if (!cwd) return  // sin carpeta de la sesión no se decide nada
  entorno.cwd = cwd
  const raiz = await raizDe($, cwd)
  entorno.raiz = raiz
  entorno.asignatura = ''
  entorno.carpeta = ''
  // Un repuesto aún sin reclamar: fuera por ahora, y sin dar nada por decidido.
  const eraProvisional = entorno.provisional
  entorno.provisional = entorno.modo === 'app' && esRepuesto(raiz)
  if (entorno.provisional) {
    entorno.dentro = false
    return
  }
  // Por el texto o, si ~/Estudio o la carpeta son enlaces, por la ruta real.
  const resto = dentroDe(raiz, estudio) ?? dentroDe(await rutaReal($, raiz), await rutaReal($, estudio))
  entorno.dentro = resto !== null
  let cola = '_general'
  if (resto) {
    const primera = resto.split('/')[0] ?? ''
    if (primera && !primera.startsWith('.')) cola = primera
  }
  entorno.nombreCola = cola
  entorno.cola = `${datos}/adjuntar/${cola}.txt`
  if (cola !== '_general') {
    entorno.asignatura = cola
    entorno.carpeta = `${estudio}/${cola}`
  }
  entorno.listo = true
  // Lo que se dibujó o listó mientras era un repuesto se pide de nuevo.
  if (eraProvisional) {
    for (const evento of ['ui.render', 'command.describe', 'prompt.attachment'] as const) {
      try {
        $.ui.invalidate(evento)
      } catch { /* sin superficie que repintar */ }
    }
  }
}

// Las órdenes se lanzan desde la carpeta personal: la de la conversación
// puede haberse borrado (asignatura eliminada en Dolphin) y entonces ninguna
// orden podría arrancar.
export function cwdSegura(): string {
  return entorno.home || '/'
}

// ── Estado compartido entre pestañas (archivo en disco) ─────────────────

let ultimoCompartido = ''

export async function leerCompartido($: Motor): Promise<GestorCompartido | null> {
  if (!entorno.compartido) return null
  try {
    if (!(await $.fs.exists(entorno.compartido))) return null
    const texto = String(await $.fs.read(entorno.compartido))
    return JSON.parse(texto) as GestorCompartido
  } catch {
    return null
  }
}

export async function escribirCompartido($: Motor) {
  if (!entorno.compartido) return
  const c: GestorCompartido = {
    pomodoro: await read($, pomodoro),
    tiempos: await read($, tiempos),
    hechos: { dia: (await read($, reloj)).dia, cuenta: await read($, hechosHoy) },
  }
  ultimoCompartido = JSON.stringify(c)
  try {
    await $.fs.write(entorno.compartido, ultimoCompartido)
  } catch { /* si falla, cada pestaña sigue con lo suyo */ }
}

// Trae a esta pestaña lo que otra haya cambiado.
export async function sincronizar($: Motor) {
  const c = await leerCompartido($)
  if (!c) return
  const texto = JSON.stringify(c)
  if (texto === ultimoCompartido) return
  ultimoCompartido = texto
  await update($, pomodoro, () => c.pomodoro)
  await update($, tiempos, () => c.tiempos)
  const { dia } = await read($, reloj)
  await update($, hechosHoy, () => (c.hechos.dia === dia ? c.hechos.cuenta : 0))
}

// ── Acciones ────────────────────────────────────────────────────────────

// La campanita. En la app la toca la propia app (el WAV del perfil en base64);
// si no puede, y en la terminal, pw-play (o paplay) en Linux y winsound del
// Python propio en Windows.
export async function sonar($: Motor) {
  if (entorno.modo === 'app') {
    try {
      const { base64 } = await $.fs.read(entorno.sonido, { as: 'bytes' })
      await $.audio.play({ base64, mime: 'audio/wav' })
      return
    } catch { /* probar con los programas */ }
  }
  const opciones = entorno.windows
    ? [[entorno.python, '-c', 'import sys, winsound; winsound.PlaySound(sys.argv[1], winsound.SND_FILENAME)',
        entorno.sonido]]
    : [['pw-play', entorno.sonido], ['paplay', entorno.sonido]]
  for (const argv of opciones) {
    try {
      const r = await $.process.run(argv, { cwd: cwdSegura(), timeoutMs: 5000 })
      if (r.exitCode === 0) return
    } catch { /* probar el siguiente; sin sonido no pasa nada */ }
  }
}

export async function avisar($: Motor, texto: string) {
  $.ui.toast(texto, { timeoutMs: 10_000 })
  void $.ui.notify(texto, { title: '@TEXTOS_GESTOR_TITULO@' }).catch(() => undefined)
  await sonar($)
}

// Un programa del Estudio (bin/) con sus argumentos, sin shell: así vale igual
// en Linux y en Windows. En Windows los programas del Estudio son scripts de
// Python y se lanzan con el Python propio.
export async function ejecutar($: Motor, programa: string, args: readonly string[] = [], timeoutMs = 5000) {
  const ruta = `${entorno.ts}/bin/${programa}`
  const argv = entorno.windows ? [entorno.python, ruta, ...args] : [ruta, ...args]
  return $.process.run(argv, { cwd: cwdSegura(), timeoutMs })
}

const dos = (n: number) => String(n).padStart(2, '0')

export async function leerReloj($: Motor) {
  try {
    const d = new Date(await $.clock.now())
    const hora = `${dos(d.getHours())}:${dos(d.getMinutes())}`
    const fecha = `${DIAS[d.getDay()]} ${d.getDate()} de ${MESES[d.getMonth()]}`
    const dia = `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`
    const anterior = await read($, reloj)
    await update($, reloj, () => ({ hora, fecha, dia } as GestorReloj))
    if (anterior.dia && anterior.dia !== dia) {
      await update($, hechosHoy, () => 0)
    }
  } catch {
    // Si falla, el reloj se queda como estaba.
  }
}

export async function duracionMs($: Motor, fase: GestorFase): Promise<number> {
  return (await read($, tiempos))[fase] * MIN
}

// La versión del archivo común (0 si no existe), para escribirlo solo si nadie
// lo ha cambiado desde entonces.
async function versionCompartido($: Motor): Promise<number> {
  try {
    return (await $.fs.stat(entorno.compartido)).version ?? 0
  } catch {
    return 0
  }
}

export async function terminarFase($: Motor) {
  // Otra pestaña o sesión puede haberse adelantado: si ya cambió la fase, nada
  // que hacer. Y si dos llegan a la vez, el archivo común se escribe con
  // condición (ifVersion) y solo la que gana cambia de fase y avisa.
  const version = entorno.compartido ? await versionCompartido($) : null
  const enDisco = await leerCompartido($)
  const p = await read($, pomodoro)
  if (enDisco && (enDisco.pomodoro.finEn !== p.finEn || enDisco.pomodoro.fase !== p.fase)) {
    await sincronizar($)
    return
  }
  const t = await $.clock.now()
  const estudiando = p.fase === 'estudio'
  const descanso = await duracionMs($, 'descanso')
  const estudio = await duracionMs($, 'estudio')
  const nuevo: GestorPomodoro = estudiando
    ? { fase: 'descanso', corriendo: true, restanteMs: descanso, finEn: t + descanso }
    : { fase: 'estudio', corriendo: false, restanteMs: estudio, finEn: 0 }
  const cuenta = (await read($, hechosHoy)) + (estudiando ? 1 : 0)
  if (version !== null) {
    const c: GestorCompartido = {
      pomodoro: nuevo,
      tiempos: await read($, tiempos),
      hechos: { dia: (await read($, reloj)).dia, cuenta },
    }
    let escrito = false
    let carrera = false
    try {
      escrito = (await $.fs.write(entorno.compartido, JSON.stringify(c), { ifVersion: version })).isSet
      carrera = !escrito
    } catch (error) {
      // Otra escritura a la vez (ELOCKED, EBUSY): se toma la suya. Otro fallo
      // (permisos, disco): esta sesión cambia de fase igualmente, sin escribir
      // (y sin dar lo suyo por escrito, para no volver luego a lo del disco).
      carrera = /ELOCKED|EBUSY/.test(String(error))
    }
    if (carrera) {
      await sincronizar($)
      return
    }
    if (escrito) ultimoCompartido = JSON.stringify(c)
  }
  await update($, hechosHoy, () => cuenta)
  await update($, pomodoro, () => nuevo)
  await avisar($, estudiando
    ? `🍅 ¡Pomodoro terminado! Toca descansar ${descanso / MIN} minutos 🌿`
    : '🌿 Fin del descanso. ¿Otra ronda? Pulsa ▶ en el Gestor')
}

// − / + de los tiempos. Si esa fase está esperando sin empezar, se ve al momento;
// si ya está en marcha o en pausa, el cambio vale para la próxima vez.
export async function ajustarTiempo($: Motor, fase: GestorFase, paso: 1 | -1) {
  const opciones = OPCIONES[fase]
  const actual = (await read($, tiempos))[fase]
  let i = opciones.findIndex(m => m >= actual)
  if (i < 0) i = opciones.length - 1
  if (opciones[i] === actual || paso < 0) i += paso
  const nuevo = opciones[Math.max(0, Math.min(opciones.length - 1, i))] ?? actual
  const antes = actual * MIN
  const todos: GestorTiempos = { ...(await read($, tiempos)), [fase]: nuevo }
  await update($, tiempos, () => todos)
  await update($, pomodoro, p =>
    p.fase === fase && !p.corriendo && p.restanteMs === antes
      ? { ...p, restanteMs: nuevo * MIN }
      : p)
  await escribirCompartido($)
}

export async function empezar($: Motor) {
  const t = await $.clock.now()
  await update($, ahora, () => t)
  await update($, pomodoro, p =>
    p.corriendo ? p : { ...p, corriendo: true, finEn: t + p.restanteMs })
  await escribirCompartido($)
}

export async function pausar($: Motor) {
  const t = await $.clock.now()
  await update($, pomodoro, p =>
    p.corriendo ? { ...p, corriendo: false, restanteMs: Math.max(0, p.finEn - t) } : p)
  await escribirCompartido($)
}

export async function reiniciar($: Motor) {
  const estudio = await duracionMs($, 'estudio')
  await update($, pomodoro, () => ({
    fase: 'estudio', corriendo: false, restanteMs: estudio, finEn: 0,
  } as GestorPomodoro))
  await escribirCompartido($)
}

export async function otroDato($: Motor) {
  await update($, dato, n => (n + 1 + Math.floor(Math.random() * 7)) % DATOS.length)
}

export async function abrirPanel($: Motor) {
  const r = await $.ui.open({ id: PANEL, title: TITULO, columns: 38 })
  await update($, panelAbierto, () => r.isPlaced)
}

// En la app las skills son del plugin termstudy-estudio: /termstudy-estudio:<skill>.
export const PLUGIN_SKILLS = 'termstudy-estudio'

export function nombreSkill(comando: string): string {
  return entorno.modo === 'app' ? `${PLUGIN_SKILLS}:${comando}` : comando
}

// Los archivos adjuntados (textoAdjuntos) que siguen en el cuadro, para no
// perderlos al escribir encima. Se miran en el propio cuadro: lo ya enviado o
// borrado a mano no vuelve.
export async function adjuntosEnCuadro($: Motor): Promise<string> {
  try {
    const { text } = await $.prompt.read()
    const bloques = text.replace(/\r\n/g, '\n')
      .match(/Mira este archivo: "(?:\\.|[^"\\\n])*"|Mira estos archivos:(?:\n- "(?:\\.|[^"\\\n])*")+/g)
    return bloques ? `${bloques.join('\n')}\n` : ''
  } catch {
    return ''
  }
}

// Deja el comando de la skill escrito para que se añada el tema.
export async function usarSkill($: Motor, comando: string) {
  const nombre = nombreSkill(comando)
  const r = await $.prompt.fill({ text: `/${nombre} ${await adjuntosEnCuadro($)}`, mode: 'replace' })
  if (!r.isFilled) $.ui.toast(`Escribe /${nombre} y el tema en el cuadro de abajo`, { timeoutMs: 5000 })
}

export async function adjuntar($: Motor) {
  try {
    const r = await ejecutar($, 'ts-dialogo',
      ['archivos', 'Elige el archivo para Claude', `${entorno.home}/Estudio`], ESPERA_MAX_MS)
    const rutas = r.stdout.split('\n').map(x => x.trim()).filter(Boolean)
    if (rutas.length) await ponerEnCuadro($, rutas)
  } catch {
    $.ui.toast('No he podido abrir el selector de archivos 😕', { timeoutMs: 5000 })
  }
}

// Lo que se escribe en el cuadro con los archivos para Claude (el mismo texto
// que pone ts-app en una sesión nueva de la app).
export function textoAdjuntos(rutas: string[]): string {
  return rutas.length === 1
    ? `Mira este archivo: ${comillas(rutas[0] ?? '')}\n`
    : `Mira estos archivos:\n${rutas.map(x => `- ${comillas(x)}`).join('\n')}\n`
}

export const LISTO_EN_CUADRO = '📎 Listo en el cuadro: escribe tu pregunta y pulsa Enter'

export async function ponerEnCuadro($: Motor, rutas: string[]) {
  await $.prompt.fill({ text: textoAdjuntos(rutas), mode: 'append' })
  $.ui.toast(LISTO_EN_CUADRO, { timeoutMs: 6000 })
}

// ── Botones de skills (panel.json) ──────────────────────────────────────

let ultimosBotones = ''

export async function leerJson($: Motor, ruta: string): Promise<unknown> {
  return aJson(await leerTexto($, ruta))
}

export async function leerTexto($: Motor, ruta: string): Promise<string> {
  try {
    if (!(await $.fs.exists(ruta))) return ''
    return String(await $.fs.read(ruta))
  } catch {
    return ''
  }
}

function aJson(texto: string): unknown {
  try {
    return texto ? JSON.parse(texto) as unknown : null
  } catch {
    return null
  }
}

const esSitio = (x: unknown): x is Sitio => SITIOS.includes(x as Sitio)

// Cuáles botones salen y dónde. panel.json (lo que escribe 🔧 Botones) guarda
// el orden completo y solo los sitios que la persona cambió; el resto sale del
// perfil (DEFECTO), así lo que el perfil cambie después sigue llegando a lo
// que no se tocó. Las skills nuevas del perfil entran al final de su grupo.
// Solo repinta si algo cambia.
// Las skills que hay (null = no se sabe: no se filtra). La terminal mira su
// carpeta de skills; la app, los comandos del plugin termstudy-estudio.
// Las skills instaladas (carpetas con SKILL.md). Solo se recalcula cuando
// cambia panel.json o pasa un minuto. null = no se sabe (o
// salió vacío): entonces no se filtra y se pinta lo que diga el panel.
let instaladasCache: Set<string> | null = null
let instaladasTexto = ''
let instaladasEn = 0
const INSTALADAS_CADA_MS = 60_000

async function skillsInstaladas($: Motor, textoPanel: string): Promise<Set<string> | null> {
  const t = await $.clock.now()
  if (instaladasEn > 0 && textoPanel === instaladasTexto && t - instaladasEn < INSTALADAS_CADA_MS) {
    return instaladasCache
  }
  instaladasTexto = textoPanel
  instaladasEn = t
  try {
    const carpeta = `${entorno.ts}/claude/skills`
    const nombres: string[] = []
    for (const d of await $.fs.list(carpeta)) {
      if (d.kind !== 'file' && await $.fs.exists(`${carpeta}/${d.name}/SKILL.md`)) nombres.push(d.name)
    }
    instaladasCache = nombres.length > 0 ? new Set(nombres) : null
  } catch {
    instaladasCache = null
  }
  return instaladasCache
}

// En la app, las skills del plugin termstudy-estudio (sin el prefijo).

export const corto = (nombre: string) =>
  nombre.startsWith(`${PLUGIN_SKILLS}:`) ? nombre.slice(PLUGIN_SKILLS.length + 1) : nombre

const SKILLS_CADA_MS = 60_000
let skillsApp: Set<string> | null = null
let skillsEn = 0

// Lo último que se supo de las skills de la app (sin esperar a nada).
export const skillsConocidas = () => skillsApp

// Las skills que de verdad hay (sin el prefijo); null = no se sabe.
async function skillsDeLaApp($: Motor): Promise<Set<string> | null> {
  const t = await $.clock.now()
  if (skillsEn > 0 && t - skillsEn < SKILLS_CADA_MS) return skillsApp
  skillsEn = t
  try {
    const nombres = (await $.command.list()).filter(c => c.plugin === PLUGIN_SKILLS).map(c => corto(c.name))
    skillsApp = nombres.length > 0 ? new Set(nombres) : null
  } catch {
    skillsApp = null
  }
  return skillsApp
}

export async function cargarBotones($: Motor) {
  await situar($)
  const tabla = entorno.etiquetas ? await leerJson($, entorno.etiquetas) : null
  const nombres = (tabla && typeof tabla === 'object' ? tabla : {}) as Record<string, unknown>
  const etiqueta = (comando: string, propia: string) => {
    const base = nombres[comando]
    return propia || (typeof base === 'string' && base ? base : `/${comando}`)
  }
  const textoPanel = entorno.panel ? await leerTexto($, entorno.panel) : ''
  const guardado = aJson(textoPanel) as { orden?: unknown; sitios?: unknown; botones?: unknown } | null

  let orden: string[] = []
  let sitios: Record<string, unknown> = {}
  if (guardado && Array.isArray(guardado.orden)) {
    orden = (guardado.orden as unknown[]).filter((x): x is string => typeof x === 'string' && x !== '')
    if (guardado.sitios && typeof guardado.sitios === 'object') sitios = guardado.sitios as Record<string, unknown>
  } else if (guardado && Array.isArray(guardado.botones)) { // formato anterior
    for (const x of guardado.botones as { skill?: unknown; sitio?: unknown }[]) {
      if (x && typeof x.skill === 'string' && x.skill && esSitio(x.sitio)) {
        orden.push(x.skill)
        sitios[x.skill] = x.sitio
      }
    }
  }

  const delPerfil = new Map<string, { propia: string; sitio: Sitio }>()
  for (const d of DEFECTO) if (!delPerfil.has(d.comando)) delPerfil.set(d.comando, { propia: d.propia, sitio: d.sitio })

  const entradas: { comando: string; sitio: Sitio }[] = []
  const vistos = new Set<string>()
  for (const comando of orden) {
    if (vistos.has(comando)) continue
    vistos.add(comando)
    const propio = sitios[comando]
    entradas.push({ comando, sitio: esSitio(propio) ? propio : (delPerfil.get(comando)?.sitio ?? 'oculto') })
  }
  for (const [comando, d] of Array.from(delPerfil)) {
    if (vistos.has(comando)) continue
    vistos.add(comando)
    let ultimo = -1
    entradas.forEach((e, i) => { if (e.sitio === d.sitio) ultimo = i })
    entradas.splice(ultimo >= 0 ? ultimo + 1 : entradas.length, 0, { comando, sitio: d.sitio })
  }

  const instaladas = entorno.modo === 'app' ? await skillsDeLaApp($) : await skillsInstaladas($, textoPanel)
  const lista: GestorBoton[] = []
  for (const e of entradas) {
    if (instaladas && !instaladas.has(e.comando)) continue
    lista.push({ comando: e.comando, etiqueta: etiqueta(e.comando, delPerfil.get(e.comando)?.propia ?? ''), sitio: e.sitio })
  }
  const texto = JSON.stringify(lista)
  if (texto === ultimosBotones) return
  ultimosBotones = texto
  await update($, botonesPanel, () => lista)
}
