// ── TermStudy · protección de los apuntes en la app ────────────────────
// En la terminal la hace claude/termstudy/permisos-estudio.py (hook de
// Claude Code) y las reglas de settings.json; en la app, el plugin no puede
// llevar ese hook ni esos permisos, así que los lleva el mod. Solo actúa en
// las sesiones de la app cuya carpeta está dentro de ~/Estudio (enApp):
// - escribir: archivo nuevo → sí; que ya existe o fuera del Estudio → pregunta
//   la persona; su perfil ($TS/perfil) → sí; la configuración y las
//   instrucciones de Claude (.claude, .git, .mcp.json…) nunca sin preguntar.
//   Antes de tocar uno que existe guarda copia en ~/Estudio/.copias/ y, si no
//   puede, no lo toca;
// - órdenes: nada de rm, sudo, Remove-Item…; las que escriben o mueven
//   archivos, las contesta la persona; ts-perfil/ts-tema/ts-sistema/ts-actualizar/
//   ts-progreso/ts-video con palabras sencillas y sin nada más → sí;
// - leer (el Estudio y las carpetas del Estudio) y la web → sí;
// - otras sesiones de la app: ni verlas ni crearlas ni moverlas.
// Un allow del mod se salta el clasificador del modo automático (como las
// reglas allow de la terminal), por eso solo se da a lo que no puede dañar, y
// nunca levanta un deny de más abajo ni un ask que venga de una regla, un hook
// u otro plugin. Un tool.check que falla se salta y la herramienta correría:
// por eso cada uno niega dentro del Estudio si falla.

import type { On } from 'claude-code'

import { enApp } from './app'
import { barras, comparable, dentroDe, entorno, situar } from './comun'
import type { Motor } from './comun'

const ESCRIBIR = /^(Write|Edit|MultiEdit|NotebookEdit)$/
const ORDENES = /^(Bash|PowerShell|Monitor)$/
const LEER = /^(Read|Glob|Grep|WebSearch|WebFetch)$/
// Nombres exactos: mcp__ccd_sidebar__move_sessions y el send_message de los
// conectores (Gmail…) siguen libres.
const ENTRE_SESIONES = /^(SendMessage|SendFile|SendToProject|RemoteTrigger|ListAgents|mcp__ccd_session_mgmt__.+|mcp__ccd_session__(start_session|hand_off_to_session|move_to_cloud)|mcp__ccd_window__open_session_in)$/

const NO_COPIA = 'No se pudo guardar la copia de seguridad en Estudio/.copias; el archivo no se ha tocado.'
const NO_COMPROBADO = 'TermStudy: no se ha podido comprobar si esto toca tus apuntes.'
const PAPELERA = 'Para borrar usa ts-papelera <archivo>: va a la Papelera y se puede recuperar.'
const APARECIO = 'El archivo apareció mientras tanto: vuelve a pedir permiso antes de cambiarlo.'
const ESCRIBE_ORDEN = 'Esta orden puede cambiar tus apuntes sin copia de seguridad (escribe, mueve o copia '
  + 'archivos, o lanza otras órdenes que TermStudy no puede comprobar). ¿Le dejas hacerlo?'
const PROGRAMA_ESTUDIO = 'Programa del Estudio, sin más órdenes encadenadas.'
const INSTALAR_PERFIL = '📦 Claude quiere instalar lo que habéis preparado para tu Estudio (puede incluir '
  + 'programas). Acepta solo si habéis terminado de prepararlo juntos.'
const ACTUALIZAR = '🔄 Claude quiere cambiar la versión del Estudio. Acepta solo si se lo has pedido; también '
  + 'puedes hacerlo tú con el botón del Gestor.'
const instalarSistema = (resto: string) => `📦 Claude quiere instalar programas en tu equipo: «${resto}». `
  + 'Acepta solo si te lo ha explicado y estás de acuerdo.'
const ENTRE_SESIONES_MOTIVO = 'En el Estudio cada asignatura es su propia conversación: no se pueden ver, '
  + 'crear ni mover otras sesiones desde aquí. Si hace falta algo de otra asignatura, díselo a la persona '
  + 'para que cambie de conversación.'

type Veredicto = { decision: 'allow' | 'ask' | 'deny'; reason: string }

type Base = { decision: string; rule?: string | undefined; hook?: string | undefined; plugin?: string | undefined }

// ¿Lo de debajo ya tiene la última palabra? Un deny siempre; un ask solo si
// viene de una regla, un hook u otro plugin (un ask sin más no se defiende).
// Se mira antes de dar un allow: lo de debajo no se convierte en allow.
const mandaBase = (base: Base) => base.decision === 'deny'
  || (base.decision === 'ask' && (base.rule !== undefined || base.hook !== undefined || base.plugin !== undefined))

const esObjeto = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null

// El primer texto no vacío que lleve alguna de esas claves ('' si no hay).
function texto(x: unknown, ...claves: string[]): string {
  if (!esObjeto(x)) return ''
  for (const clave of claves) {
    const v = x[clave]
    if (typeof v === 'string' && v !== '') return v
  }
  return ''
}

// ── Rutas ───────────────────────────────────────────────────────────────

// La ruta que pide la herramienta con «~» y «\» arreglados, y si es relativa
// (entonces se cuenta desde la carpeta de la sesión, que puede no ser la suya).
// Los «..» NO se pliegan aquí: los sigue el sistema, después de los enlaces
// (`atajo/..` no es la carpeta de `atajo`). null si no se puede saber.
function absoluta(pedida: string): { ruta: string; relativa: boolean } | null {
  let r = barras(pedida)
  if (r === '') return null
  if (r === '~' || r.startsWith('~/')) r = entorno.home + r.slice(1)
  const unidad = /^[A-Za-z]:/.test(r)
  // «C:cosa» es relativa a la carpeta actual de esa unidad: no se sabe cuál.
  if (entorno.windows && unidad && r[2] !== '/') return null
  if (r.startsWith('/') || (entorno.windows && unidad)) return { ruta: r, relativa: false }
  if (entorno.cwd === '') return null
  return { ruta: `${entorno.cwd}/${r}`, relativa: true }
}

type Resuelta = {
  /** Adónde lleva de verdad, con los enlaces y los «..» seguidos. */
  real: string
  existe: boolean
  archivo: boolean
}

// ¿Es `nombre` un enlace dentro de `padre`? (el listado no sigue los enlaces,
// y un enlace roto solo se ve ahí). Si no se puede mirar y no es porque falte,
// se da por enlace: la ruta no se resuelve y se pregunta.
async function esEnlace($: Motor, padre: string, nombre: string): Promise<boolean> {
  try {
    const n = comparable(nombre)
    return (await $.fs.list(padre)).some(d => d.isLink && comparable(d.name) === n)
  } catch (error) {
    return !/ENOENT|ENOTDIR/.test(String(error))
  }
}

// Dónde cae `ruta` de verdad. Si aún no existe (un Write nuevo), se resuelve la
// carpeta más cercana que sí exista y se le añade lo que falta. null si no se
// puede saber: un enlace roto (la herramienta escribiría donde apunta), un «.»
// o «..» que quita el ascenso (no se sabe adónde llevan), un error que no es
// «no existe» o una ruta sin resolver.
async function resolver($: Motor, ruta: string): Promise<Resuelta | null> {
  const resto: string[] = []
  let actual = ruta
  for (let i = 0; i < 64; i++) {
    try {
      const s = await $.fs.stat(actual, { resolve: true })
      if (!s.realPath) return null
      const base = barras(s.realPath.replace(/^[\\/]{2}\?[\\/]/, ''))
      return {
        real: resto.length === 0 ? base : `${base.replace(/\/$/, '')}/${resto.join('/')}`,
        existe: resto.length === 0,
        archivo: resto.length === 0 && s.kind === 'file',
      }
    } catch (error) {
      if (!/ENOENT|ENOTDIR/.test(String(error))) return null
    }
    if (actual === '/' || /^[A-Za-z]:\/?$/.test(actual)) return null
    const corte = actual.lastIndexOf('/')
    if (corte < 0) return null
    const nombre = actual.slice(corte + 1)
    if (nombre === '.' || nombre === '..') return null
    let padre = actual.slice(0, corte)
    if (padre === '') padre = '/'
    else if (/^[A-Za-z]:$/.test(padre)) padre += '/'
    if (await esEnlace($, padre, nombre)) return null
    resto.unshift(nombre)
    actual = padre
  }
  return null
}

// Una carpeta del Estudio, resuelta igual que los archivos para poder compararlas.
async function carpeta($: Motor, ruta: string): Promise<string> {
  return (await resolver($, ruta))?.real ?? ruta
}

const enCopias = (nombre: string) => {
  const n = comparable(nombre)
  return n === '.copias' || n.startsWith('.copias/')
}

// Lo que una página con instrucciones colgadas podría dejar para que la
// siguiente sesión lo ejecute. En el perfil, la configuración de Claude, de
// MCP y de git.
const sensiblePerfil = (nombre: string) => {
  const partes = nombre.toLowerCase().split('/')
  return partes.some(p => p === '.claude' || p === '.git') || partes[partes.length - 1] === '.mcp.json'
}

const ULTIMOS_SENSIBLES = new Set(['.mcp.json', '.gitmodules', '.envrc', 'claude.local.md'])
const CARPETAS_SENSIBLES = new Set(['.claude', '.git', '.vscode', '.idea'])

// En el Estudio, además, las tareas del editor, las instrucciones locales y el
// CLAUDE.md de cualquier sitio salvo el de cada asignatura (<carpeta>/CLAUDE.md,
// que escribe /nueva-asignatura).
const sensibleEstudio = (nombre: string) => {
  const partes = nombre.split('/')
  const bajas = partes.map(p => p.toLowerCase())
  const ultimo = bajas[bajas.length - 1] ?? ''
  if (bajas.some(p => CARPETAS_SENSIBLES.has(p)) || ULTIMOS_SENSIBLES.has(ultimo)) return true
  return ultimo === 'claude.md' && !(partes.length === 2 && partes[1] === 'CLAUDE.md')
}

type Sitio = {
  r: Resuelta | null
  /** Lo que queda dentro de $TS/perfil ('' o null: no está dentro). */
  perfil: string | null
  /** Lo que queda dentro de ~/Estudio ('' es el Estudio mismo; null: fuera). */
  nombre: string | null
}

// «a/./b/../c» → «a/c», como lo pliega el motor (y las herramientas) antes de
// mirar nada. Sin pasar de la raíz ni de la unidad («C:»).
function plegar(ruta: string): string {
  const salida: string[] = []
  ruta.split('/').forEach((parte, i) => {
    if (parte === '.' || (parte === '' && i > 0)) return
    if (parte === '..') {
      if (salida.length > 1) salida.pop()
      return
    }
    salida.push(parte)
  })
  const r = salida.join('/')
  if (/^[A-Za-z]:$/.test(r)) return `${r}/`
  return r === '' ? '/' : r
}

const padreReal = (ruta: string) => {
  const i = ruta.lastIndexOf('/')
  if (i <= 0) return '/'
  const padre = ruta.slice(0, i)
  return /^[A-Za-z]:$/.test(padre) ? `${padre}/` : padre
}

// La ruta con los «..» aplicados como los aplica el sistema: sobre lo que ya
// es de verdad (`atajo/..` es la carpeta de encima de adonde lleva `atajo`).
// null si hay que subir desde algo que no existe.
async function segunSistema($: Motor, ruta: string): Promise<string | null> {
  const raiz = ruta.startsWith('/') ? '/' : ruta.slice(0, 3)
  let acum = raiz
  for (const seg of ruta.slice(raiz.length).split('/')) {
    if (seg === '' || seg === '.') continue
    if (seg === '..') {
      const r = await resolver($, acum)
      if (!r?.existe) return null
      acum = padreReal(r.real)
    } else {
      acum = acum.endsWith('/') ? acum + seg : `${acum}/${seg}`
    }
  }
  return acum
}

async function situarCamino($: Motor, ruta: string | null): Promise<Sitio> {
  const r = ruta === null ? null : await resolver($, ruta)
  if (!r) return { r: null, perfil: null, nombre: null }
  const perfil = dentroDe(r.real, await carpeta($, `${entorno.ts}/perfil`))
  const nombre = dentroDe(r.real, await carpeta($, entorno.estudio))
  return { r, perfil: perfil || null, nombre }
}

// Dónde cae la ruta. Con «..» hay dos lecturas, la plegada (la del motor y las
// herramientas) y la del sistema, que pueden no coincidir si hay un enlace
// por medio: se miran las dos y vale la más estricta.
async function situarRuta($: Motor, ruta: string): Promise<Sitio[]> {
  const caminos: (string | null)[] = [plegar(ruta)]
  if (/(^|\/)\.\.(\/|$)/.test(ruta)) {
    const sistema = await segunSistema($, ruta)
    if (sistema === null || sistema !== caminos[0]) caminos.push(sistema)
  }
  const sitios: Sitio[] = []
  for (const c of caminos) sitios.push(await situarCamino($, c))
  return sitios
}

// ── Escribir ────────────────────────────────────────────────────────────

const deLaCopia = (s: Sitio) => s.r !== null && s.r.archivo && s.perfil === null
  && s.nombre !== null && !enCopias(s.nombre)

const fuera = (ruta: string) =>
  `⚠️ Claude quiere escribir FUERA de tu carpeta Estudio:\n   ${ruta}\nAcepta solo si se lo has pedido tú.`

const sinComprobar = (ruta: string, porque: string) =>
  `⚠️ Claude quiere escribir en un sitio donde no se puede comprobar dónde cae (${porque}):\n   ${ruta}\n`
  + 'Acepta solo si se lo has pedido tú.'

const delicado = (nombre: string) =>
  `🔒 Claude quiere escribir en «${nombre}», un archivo de configuración o de instrucciones para Claude que `
  + 'puede cambiar lo que se hace en las próximas sesiones.\nAcepta solo si se lo has pedido tú.'

// Los Write de archivo nuevo que se aprobaron (por su id): si al ejecutarse el
// archivo ya existe, alguien lo creó entre medias y hay que volver a preguntar.
const nuevosAprobados = new Set<string>()
const MAX_NUEVOS = 200

function recordarNuevo(id: string | undefined) {
  if (!id) return
  if (nuevosAprobados.size >= MAX_NUEVOS) {
    const primero = nuevosAprobados.values().next().value
    if (primero !== undefined) nuevosAprobados.delete(primero)
  }
  nuevosAprobados.add(id)
}

const ESCENA = /(^|\/)Vídeos\/\.escenas\/[^/]+\.js$/

type Juicio = Veredicto & { nuevo: boolean }

function juzgarSitio(herramienta: string, s: Sitio, pedida: string): Juicio {
  const no = (v: Veredicto) => ({ ...v, nuevo: false })
  if (!s.r) return no({ decision: 'ask', reason: sinComprobar(pedida, 'la ruta no se puede resolver') })
  if (s.perfil) {
    if (sensiblePerfil(s.perfil)) return no({ decision: 'ask', reason: delicado(s.perfil) })
    return no({ decision: 'allow', reason: `Preparando tu perfil del Estudio: ${s.perfil}` })
  }
  if (s.nombre === null) return no({ decision: 'ask', reason: fuera(s.r.real) })
  const nombre = s.nombre || '.'
  if (sensibleEstudio(nombre)) return no({ decision: 'ask', reason: delicado(nombre) })
  if (herramienta === 'Write' && !s.r.existe) {
    return { decision: 'allow', reason: `Archivo nuevo en tu Estudio: ${nombre}`, nuevo: true }
  }
  // El borrador que Claude retoca al hacer un vídeo no son apuntes: con su copia
  // y sin preguntar.
  if (s.r.existe && deLaCopia(s) && ESCENA.test(nombre.normalize('NFC'))) {
    return no({ decision: 'allow', reason: `Retocando el borrador de un vídeo: ${nombre}` })
  }
  const copia = deLaCopia(s) ? '\n🛟 Antes del cambio se guarda una copia del original en Estudio/.copias/' : ''
  return no({
    decision: 'ask',
    reason: `✏️ Claude quiere MODIFICAR «${nombre}», que ya existe.${copia}\n¿Le dejas hacer el cambio?`,
  })
}

const RANGO = { allow: 0, ask: 1, deny: 2 } as const

async function juzgarEscritura($: Motor, herramienta: string, pedida: string): Promise<Juicio> {
  const a = absoluta(pedida)
  if (a === null) {
    return { decision: 'ask', reason: sinComprobar(pedida, 'no se sabe a qué carpeta se refiere'), nuevo: false }
  }
  if (a.relativa) {
    return { decision: 'ask', reason: sinComprobar(pedida, 'es una ruta relativa'), nuevo: false }
  }
  // Si las dos lecturas de un «..» difieren, vale la más estricta.
  let peorJuicio: Juicio | undefined
  for (const s of await situarRuta($, a.ruta)) {
    const j = juzgarSitio(herramienta, s, pedida)
    if (peorJuicio === undefined || RANGO[j.decision] > RANGO[peorJuicio.decision]) peorJuicio = j
  }
  return peorJuicio ?? { decision: 'ask', reason: sinComprobar(pedida, 'la ruta no se puede resolver'), nuevo: false }
}

const dos = (n: number) => String(n).padStart(2, '0')

// Las copias se hacen de una en una: dos a la vez del mismo segundo elegirían
// el mismo nombre y la segunda pisaría el original de la primera.
let turnoCopia: Promise<void> = Promise.resolve()

// ~/Estudio/.copias/AAAA-MM-DD/<carpeta>/<nombre> (HH.MM.SS)<ext>; si ya hay una
// de ese segundo, con un número detrás. Si llegan a 100, falla en vez de pisar.
async function guardarCopia($: Motor, origen: string, nombre: string) {
  const anterior = turnoCopia
  let soltar: () => void = () => undefined
  turnoCopia = new Promise<void>(resolve => { soltar = resolve })
  await anterior
  try {
    const d = new Date(await $.clock.now())
    const partes = nombre.split('/')
    const archivo = partes.pop() ?? ''
    const punto = archivo.lastIndexOf('.')
    const con = punto > 0 && punto < archivo.length - 1
    const raiz = con ? archivo.slice(0, punto) : archivo
    const ext = con ? archivo.slice(punto) : ''
    const dia = `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`
    const hora = `${dos(d.getHours())}.${dos(d.getMinutes())}.${dos(d.getSeconds())}`
    const destinoDe = (n: number) => [entorno.estudio, '.copias', dia, ...partes,
      `${raiz} (${hora})${n > 1 ? ` ${n}` : ''}${ext}`].join('/')
    let n = 1
    while (n <= 100 && await $.fs.exists(destinoDe(n))) n++
    if (n > 100) throw new Error('ya hay 100 copias de este archivo en el mismo segundo')
    await $.fs.copy(origen, destinoDe(n))
  } finally {
    soltar()
  }
}

// ── Órdenes ─────────────────────────────────────────────────────────────

// 0: nada que decir; 1: escribe o mueve archivos (lo contesta la persona);
// 2: borra (se niega).
type Gravedad = 0 | 1 | 2
const peor = (a: Gravedad, b: Gravedad): Gravedad => (a > b ? a : b)

const MAX_NIVEL = 3
const ASIGNACION = /^[A-Za-z_][A-Za-z0-9_]*\+?=/
// Detrás de estas palabras viene otra orden (xargs rm, env rm, timeout 5 rm…).
const ENVOLTORIOS = new Set(['xargs', 'env', 'exec', 'command', 'builtin', 'nohup', 'time', 'nice', 'ionice',
  'timeout', 'stdbuf', 'setsid', 'doas', 'busybox'])
// Lo que ejecuta como orden el texto que le sigue (bash -c 'rm x', eval rm x…).
const SHELLS = new Set(['bash', 'sh', 'zsh', 'dash', 'fish', 'ksh', 'su'])
const INTERPRETES = new Set([...SHELLS, 'eval', 'iex', 'invoke-expression', 'powershell', 'pwsh', 'cmd'])
// Lo que lanza otra orden con lo que le sigue (find -exec rm {} \;).
const EXEC = new Set(['-exec', '-execdir', '-ok', '-okdir'])
const TERMINA_EXEC = /^[;+]$/
// Otros lanzadores de órdenes: no se sigue lo que lanzan, pero si entre sus
// palabras hay una de borrar se niega, y si no, pregunta la persona.
const LANZADORES = new Set(['watch', 'coproc', 'flock', 'script', 'systemd-run', 'runuser', 'sg', 'chroot', 'unshare',
  'strace', 'ltrace', 'parallel', 'wsl', 'setpriv', 'prlimit', 'taskset', 'chrt', 'firejail', 'bwrap', 'proot',
  'fakeroot'])
const INICIADORES = new Set(['start-process', 'saps', 'start'])
const PASAR = new Set(['{', '}', '!', 'then', 'do', 'else', 'elif', 'if', 'while', 'until'])
// Opciones de cada envoltorio que llevan un valor aparte (xargs -I {}, nice -n 10).
const CON_VALOR: Record<string, ReadonlySet<string>> = {
  xargs: new Set(['-I', '-n', '-P', '-L', '-s', '-d', '-E', '-a', '--max-args', '--max-procs', '--max-lines',
    '--max-chars', '--delimiter', '--arg-file', '--eof', '--process-slot-var']),
  timeout: new Set(['-s', '-k', '--signal', '--kill-after']),
  nice: new Set(['-n', '--adjustment']),
  ionice: new Set(['-c', '-n', '-p', '-P', '-u', '--class', '--classdata', '--pid', '--pgid', '--uid']),
  env: new Set(['-u', '-C', '-S', '--unset', '--chdir', '--split-string']),
  stdbuf: new Set(['-i', '-o', '-e', '--input', '--output', '--error']),
  doas: new Set(['-u', '-C', '-a']),
  exec: new Set(['-a']),
  time: new Set(['-f', '-o', '--format', '--output']),
}
const SIN_VALOR: ReadonlySet<string> = new Set()
// En PowerShell, una palabra que empieza así en lugar de orden es una expresión
// (un valor, un método, una cadena), no una llamada.
const EXPRESION = /^[$[(@'"0-9‘’“”‚‛„]/

const BORRAR = new Set(['rm', 'sudo', 'rmdir', 'unlink', 'shred', 'pkexec', 'run0'])
const BORRAR_WINDOWS = new Set([...BORRAR, 'del', 'erase'])
const BORRAR_PS = new Set(['remove-item', 'rm', 'ri', 'del', 'rmdir', 'rd', 'erase', 'sudo'])
const ESCRIBE = new Set(['mv', 'cp', 'tee', 'truncate', 'dd'])
const ESCRIBE_PS = new Set([...ESCRIBE, 'set-content', 'add-content', 'out-file', 'move-item', 'copy-item',
  'rename-item', 'clear-content', 'new-item', 'tee-object', 'sc', 'ac', 'mi', 'cpi', 'rni', 'clc', 'ni', 'move',
  'copy', 'ren'])
const GIT_ESCRIBE = new Set(['checkout', 'restore', 'reset', 'stash', 'rm', 'mv'])
// Se prueban sobre la orden en bruto (sin los acentos graves): entre comillas,
// con el nombre del método entrecomillado o partido por un acento grave siguen
// siendo lo mismo para PowerShell.
const PS_BORRA = /\[(?:system\.)?io\.(?:file|directory|fileinfo|directoryinfo)\]\s*::\s*['"‘’“”]?delete|\.\s*['"‘’“”]?delete['"‘’“”]?\s*\(/i
const PS_ESCRIBE = /\[(?:system\.)?io\.file\]\s*::\s*['"‘’“”]?(?:write|append|move|copy|replace|create|open)/i

// El shell expande lo que vale '\u0000' en la marca de la palabra (ver trocear).
const EXPANDIDO = '\u0000'
const SIMPLES_PS = '\'‘’‚‛'
const DOBLES_PS = '"“”„'
// Lo que, tras un «$», empieza una expansión (el «(» y las comillas van aparte).
const EXPANDE_BASH = /[A-Za-z0-9_{@*#?$!-]/
const EXPANDE_PS = /[A-Za-z0-9_{(:?^$]/
// «[b]ar» es un comodín; un «[» suelto (la orden `[ -f x ]`) no.
const CORCHETES = /\[[^\s\];&|()<>]*\]/y
const ESCAPES_ANSI: Record<string, string> = {
  '\\': '\\', '\'': '\'', '"': '"', n: '\n', t: '\t', r: '\r', a: '\x07', b: '\b', e: '\x1b', E: '\x1b', f: '\f',
  v: '\v',
}
const NUMERO_ANSI = /x([0-9a-fA-F]{1,2})|([0-7]{1,3})|u([0-9a-fA-F]{1,4})|U([0-9a-fA-F]{1,8})/y

type Palabra = {
  /** Como la ve el shell (sin comillas ni escapes). */
  texto: string
  /** Igual de larga que el texto: '\u0000' donde el shell expande (variables, $(…), comodines). */
  marca: string
  /** El primer carácter tal como se escribió (para saber si era una comilla). */
  inicio: string
}

type Troceado = {
  /** Cada orden, con sus palabras. */
  comandos: Palabra[][]
  /** Lo que se ejecuta dentro de la orden: $(…), `…` y los cuerpos de heredoc sin comillas. */
  internos: string[]
  /** La orden con lo entrecomillado vaciado (para ver redirecciones). */
  desnudo: string
}

type Heredoc = { marcador: string; tabs: boolean; literal: boolean }

// El cierre del paréntesis que abre `$(` en `desde - 1`, saltando lo que va
// entre comillas (un «)» entrecomillado no cierra nada).
function cierre(orden: string, desde: number, ps: boolean): number {
  const simples = ps ? SIMPLES_PS : '\''
  const dobles = ps ? DOBLES_PS : '"'
  const escape = ps ? '`' : '\\'
  let nivel = 1
  for (let i = desde; i < orden.length; i++) {
    const c = orden.charAt(i)
    if (simples.includes(c)) {
      i++
      while (i < orden.length && !simples.includes(orden.charAt(i))) i++
    } else if (dobles.includes(c)) {
      i++
      while (i < orden.length && !dobles.includes(orden.charAt(i))) i += orden.charAt(i) === escape ? 2 : 1
    } else if (!ps && c === '$' && orden.charAt(i + 1) === '\'') {
      i += 2
      while (i < orden.length && orden.charAt(i) !== '\'') i += orden.charAt(i) === '\\' ? 2 : 1
    } else if (c === escape) {
      i++
    } else if (c === '(') {
      nivel++
    } else if (c === ')' && --nivel === 0) {
      return i
    }
  }
  return orden.length
}

// El acento grave que cierra el que abre en `desde - 1` (con `\`` dentro).
function acentoGrave(orden: string, desde: number): number {
  let i = desde
  while (i < orden.length && orden.charAt(i) !== '`') i += orden.charAt(i) === '\\' ? 2 : 1
  return Math.min(i, orden.length)
}

const caracter = (punto: number) => (punto === 0 || punto > 0x10FFFF ? '' : String.fromCodePoint(punto))

// El contenido de unas comillas $'…' (con `desde` justo detrás de «$'»): los
// escapes del shell ya decodificados, y dónde acaban.
function ansiC(orden: string, desde: number): { texto: string; fin: number } {
  let texto = ''
  let i = desde
  while (i < orden.length) {
    const c = orden.charAt(i)
    if (c === '\'') return { texto, fin: i + 1 }
    if (c !== '\\') {
      texto += c
      i++
      continue
    }
    const d = orden.charAt(i + 1)
    const simple = ESCAPES_ANSI[d]
    NUMERO_ANSI.lastIndex = i + 1
    const numero = simple === undefined ? NUMERO_ANSI.exec(orden) : null
    if (simple !== undefined) {
      texto += simple
      i += 2
    } else if (numero) {
      const octal = numero[2] !== undefined
      texto += caracter(parseInt(numero[1] ?? numero[2] ?? numero[3] ?? numero[4] ?? '0', octal ? 8 : 16))
      i = NUMERO_ANSI.lastIndex
    } else {
      texto += c + d
      i += 2
    }
  }
  return { texto, fin: orden.length }
}

// Los $(…) y acentos graves de un texto que el shell expande (el cuerpo de un heredoc).
function internosDe(texto: string, internos: string[]) {
  for (let i = 0; i < texto.length; i++) {
    const c = texto.charAt(i)
    if (c === '\\') {
      i++
    } else if (c === '$' && texto.charAt(i + 1) === '(') {
      const fin = cierre(texto, i + 2, false)
      internos.push(texto.slice(i + 2, fin))
      i = fin
    } else if (c === '`') {
      const fin = acentoGrave(texto, i + 1)
      internos.push(texto.slice(i + 1, fin))
      i = fin
    }
  }
}

// Salta los cuerpos de los heredoc pendientes (hasta la línea igual a su marca)
// y devuelve dónde sigue la orden. Con marca sin comillas, el shell ejecuta lo
// que lleven dentro de $(…) y acentos graves.
function saltarCuerpos(orden: string, desde: number, pendientes: Heredoc[], internos: string[]): number {
  let i = desde
  for (const { marcador, tabs, literal } of pendientes) {
    let cuerpo = ''
    while (i < orden.length) {
      let fin = orden.indexOf('\n', i)
      if (fin < 0) fin = orden.length
      let linea = orden.slice(i, fin).replace(/\r$/, '')
      i = Math.min(fin + 1, orden.length)
      if (tabs) linea = linea.replace(/^\t+/, '')
      if (linea === marcador) break
      cuerpo += `${linea}\n`
    }
    if (!literal) internosDe(cuerpo, internos)
  }
  pendientes.length = 0
  return i
}

// ¿Lleva la orden en curso solo una asignación («$x =», «$x=», «$x +=»)?
const trasAsignacion = (palabras: Palabra[]) =>
  (palabras[0]?.texto.startsWith('$') ?? false) && (palabras[palabras.length - 1]?.texto.endsWith('=') ?? false)

// Parte la orden en comandos y palabras como lo hace el shell: sin cortar dentro
// de comillas, quitando las comillas y los escapes (en PowerShell, el acento
// grave; en Bash, la barra).
//
// Cada palabra lleva una marca paralela a su texto: '\u0000' en lo que el shell
// expande (variables, $(…), acentos graves y comodines). Así se sabe si el
// nombre de una orden es dinámico («$x a», «r?m x») sin adivinar su valor.
function trocear(orden: string, ps: boolean): Troceado {
  const comandos: Palabra[][] = []
  const internos: string[] = []
  const pendientes: Heredoc[] = []
  let actual: Palabra[] = []
  let palabra = ''
  let marca = ''
  let inicio = ''
  let hay = false
  let desnudo = ''
  const poner = (texto: string, dinamico = false) => {
    palabra += texto
    marca += dinamico ? EXPANDIDO.repeat(texto.length) : texto
    hay = true
  }
  const cerrarPalabra = () => {
    if (hay) actual.push({ texto: palabra, marca, inicio })
    palabra = ''
    marca = ''
    hay = false
  }
  const cerrarComando = () => {
    cerrarPalabra()
    if (actual.length > 0) comandos.push(actual)
    actual = []
  }
  const simples = ps ? SIMPLES_PS : '\''
  const dobles = ps ? DOBLES_PS : '"'
  const separadores = ps ? ';&|\n\r(){}' : ';&|\n\r()'
  const escape = ps ? '`' : '\\'
  const expande = ps ? EXPANDE_PS : EXPANDE_BASH
  let i = 0
  while (i < orden.length) {
    const c = orden.charAt(i)
    const sig = orden.charAt(i + 1)
    if (!hay) inicio = c
    if (simples.includes(c)) {
      let fin = i + 1
      while (fin < orden.length && !simples.includes(orden.charAt(fin))) fin++
      poner(orden.slice(i + 1, fin))
      desnudo += ' '
      i = fin + 1
    } else if (dobles.includes(c)) {
      let j = i + 1
      poner('')
      while (j < orden.length && !dobles.includes(orden.charAt(j))) {
        const d = orden.charAt(j)
        if (d === escape && j + 1 < orden.length) {
          poner(orden.charAt(j + 1))
          j += 2
        } else if (d === '$' && orden.charAt(j + 1) === '(') {
          const fin = cierre(orden, j + 2, ps)
          internos.push(orden.slice(j + 2, fin))
          poner(EXPANDIDO, true)
          j = fin + 1
        } else if (!ps && d === '`') {
          const fin = acentoGrave(orden, j + 1)
          internos.push(orden.slice(j + 1, fin))
          poner(EXPANDIDO, true)
          j = fin + 1
        } else {
          poner(d, d === '$' && expande.test(orden.charAt(j + 1)))
          j++
        }
      }
      desnudo += ' '
      i = j + 1
    } else if (!ps && c === '$' && sig === '\'') {
      const { texto, fin } = ansiC(orden, i + 2)
      poner(texto)
      desnudo += ' '
      i = fin
    } else if (!ps && c === '$' && sig === '"') {
      i++  // $"…" es "…" (con traducción)
    } else if (!ps && c === '$' && sig === '(') {
      const fin = cierre(orden, i + 2, false)
      internos.push(orden.slice(i + 2, fin))
      poner(EXPANDIDO, true)
      desnudo += ' '
      i = fin + 1
    } else if (!ps && c === '`') {
      const fin = acentoGrave(orden, i + 1)
      internos.push(orden.slice(i + 1, fin))
      poner(EXPANDIDO, true)
      desnudo += ' '
      i = fin + 1
    } else if (!ps && c === '<' && sig === '<' && orden.charAt(i + 2) !== '<' && orden.charAt(i - 1) !== '<') {
      // Heredoc: el cuerpo empieza en la línea siguiente y no son palabras.
      cerrarPalabra()
      let k = i + 2
      const tabs = orden.charAt(k) === '-'
      if (tabs) k++
      while (orden.charAt(k) === ' ' || orden.charAt(k) === '\t') k++
      let marcador = ''
      let literal = false
      while (k < orden.length && !/[\s;&|<>()]/.test(orden.charAt(k))) {
        const d = orden.charAt(k)
        if (d === '\'' || d === '"') {
          const fin = orden.indexOf(d, k + 1)
          const hasta = fin < 0 ? orden.length : fin
          marcador += orden.slice(k + 1, hasta)
          k = hasta + 1
          literal = true
        } else if (d === '\\') {
          marcador += orden.charAt(k + 1)
          k += 2
          literal = true
        } else {
          marcador += d
          k++
        }
      }
      pendientes.push({ marcador, tabs, literal })
      desnudo += ' '
      i = Math.min(k, orden.length)
    } else if (c === escape) {
      if (sig !== '\n') {
        poner(sig)
        desnudo += ' '
      }
      i += 2
    } else if (ps && c === '&' && sig === '&') {
      cerrarComando()
      desnudo += '&&'
      i += 2
    } else if (ps && c === '&' && !hay && (actual.length === 0 || trasAsignacion(actual))) {
      // El operador de llamada («& "Remove-Item" x», también tras «$null =»): la orden es la palabra siguiente.
      cerrarComando()
      poner(c)
      cerrarPalabra()
      desnudo += c
      i++
    } else if (separadores.includes(c)) {
      cerrarComando()
      desnudo += c
      i++
      if (c === '\n' && pendientes.length > 0) i = saltarCuerpos(orden, i, pendientes, internos)
    } else if (c === ' ' || c === '\t') {
      cerrarPalabra()
      desnudo += c
      i++
    } else {
      let dinamico = false
      if (c === '$') {
        dinamico = expande.test(sig)
      } else if (c === '*' || c === '?') {
        dinamico = true
      } else if (c === '[') {
        CORCHETES.lastIndex = i
        dinamico = ps || CORCHETES.test(orden)
      } else if (c === '{') {
        dinamico = !ps
      }
      poner(c, dinamico)
      desnudo += c
      i++
    }
  }
  cerrarComando()
  return { comandos, internos, desnudo }
}

// «'/bin/rm'» → «rm»; «Microsoft.PowerShell.Management\Remove-Item» → «remove-item».
function nombreDe(trozo: string): string {
  const base = trozo.split(/[\\/]/).pop() ?? ''
  return base.replace(/\.(exe|cmd|bat|ps1)$/i, '').toLowerCase()
}

// ¿Redirige la salida a un archivo? (no a /dev/null ni a otro descriptor: 2>&1)
function redirige(desnudo: string): boolean {
  for (const m of desnudo.matchAll(/>>?(&[0-9-]|\s*(?:\/dev\/null|\$null)\b)?/g)) {
    if (m[1] === undefined) return true
  }
  return false
}

// ¿Expande el shell algo de la palabra, o de su último componente (el nombre)?
const dinamica = (p: Palabra) => p.marca.includes(EXPANDIDO)
const nombreDinamico = (p: Palabra) => (p.marca.split(/[\\/]/).pop() ?? '').includes(EXPANDIDO)

// Lo que ejecuta una orden que lleva código en sus argumentos (bash -c 'rm x'):
// la peor gravedad de ese código, o null si `orden` no es un intérprete. Se
// sigue el intérprete que se invoca, no el shell del que se llama.
function interpretar(orden: string, args: string[], ps: boolean, nivel: number): Gravedad | null {
  const peorDe = (codigos: string[], enPs: boolean) =>
    codigos.reduce<Gravedad>((g, codigo) => peor(g, analizar(codigo, enPs, nivel + 1)), 0)
  // Solo los tokens con forma de opción: «-(Remove-Item x)» o «-; rm x» son código.
  const sinOpciones = (forma: RegExp) => args.filter(a => a === '' || !forma.test(a))
  // Sin saber qué opciones llevan valor, cada argumento que no es opción puede ser código.
  if (SHELLS.has(orden)) return peorDe(sinOpciones(/^[-+][A-Za-z0-9_-]*$/), false)
  if (orden === 'eval') return peorDe([args.join(' ')], ps)
  if (orden === 'iex' || orden === 'invoke-expression') return peorDe([sinOpciones(/^-[A-Za-z0-9_-]*$/).join(' ')], true)
  if (orden === 'powershell' || orden === 'pwsh') {
    if (args.some(a => /^[-/]e(c|n[a-z]*)?$/i.test(a))) return 1  // -EncodedCommand: no se ve lo que hace
    return peorDe(sinOpciones(/^-[A-Za-z0-9_-]*$/), true)
  }
  if (orden === 'cmd') {
    const c = args.findIndex(a => /^\/[ck]$/i.test(a))
    const codigos = (c >= 0 ? [args.slice(c + 1).join(' ')] : args.filter(a => !a.startsWith('/')))
      .map(a => a.replace(/\^/g, ''))
    return codigos.reduce<Gravedad>((g, codigo) => peor(g, peor(peorDe([codigo], false), peorDe([codigo], true))), 0)
  }
  return null
}

function juzgar(palabras: Palabra[], ps: boolean, nivel: number): Gravedad {
  if (nivel > MAX_NIVEL) return 1  // demasiado anidada para fiarse: que decida la persona
  let g: Gravedad = 0
  let todas = palabras
  // find -exec …: cada tramo hasta su «;» o «+» es una orden aparte.
  for (let n = 0; n < todas.length; n++) {
    if (!EXEC.has(todas[n]?.texto ?? '')) continue
    let fin = n + 1
    while (fin < todas.length && !TERMINA_EXEC.test(todas[fin]?.texto ?? '')) fin++
    g = peor(g, juzgar(todas.slice(n + 1, fin), ps, nivel + 1))
    n = fin
  }
  const prohibida = ps ? BORRAR_PS : entorno.windows ? BORRAR_WINDOWS : BORRAR
  let i = 0
  let llamada = false
  let envuelto = false
  // La orden de verdad: sin asignaciones ni envoltorios (timeout 5 rm x).
  for (let vuelta = 0; vuelta < 24 && i < todas.length; vuelta++) {
    const p = todas[i]
    if (p === undefined) break
    const w = p.texto
    if (PASAR.has(w.toLowerCase()) || ASIGNACION.test(w)) {
      i++
      continue
    }
    if (ps) {
      if (w === '&' || w === '.') {
        llamada = true  // el operador de llamada: la orden es la palabra siguiente
        i++
        continue
      }
      const m = /^\$[\w:.]+[+\-*/]?=(.*)$/.exec(w)
      if (m) {
        const resto = m[1] ?? ''
        if (resto) {
          todas = [{ texto: resto, marca: p.marca.slice(p.marca.length - resto.length), inicio: resto.charAt(0) },
            ...todas.slice(i + 1)]
          i = 0
        } else {
          i++
        }
        continue
      }
      if (/^\$[\w:.]+$/.test(w) && /^[+\-*/]?=$/.test(todas[i + 1]?.texto ?? '')) {
        i += 2
        continue
      }
    }
    const nombre = nombreDe(w)
    if (nombre === 'ts-perfil') {
      // «probar» ejecuta lo que se le pase; con un comodín o una expansión no se
      // sabe qué palabra será, así que se trata igual.
      let k = i + 1
      while ((todas[k]?.texto ?? '').startsWith('-')) k++
      const subcomando = todas[k]
      if (subcomando !== undefined && (nombreDe(subcomando.texto) === 'probar' || dinamica(subcomando))) {
        envuelto = true
        i = k + 1
        continue
      }
    }
    if (!ENVOLTORIOS.has(nombre)) break
    envuelto = true
    const conValor = CON_VALOR[nombre] ?? SIN_VALOR
    let j = i + 1
    let consulta = false
    while (j < todas.length) {
      const o = todas[j]?.texto ?? ''
      if (o.startsWith('-')) {
        if (nombre === 'command' && /^-[vV]/.test(o)) consulta = true  // command -v rm: solo mira
        if (nombre === 'env') {
          // env -S «rm x»: el valor es una orden entera.
          const dividida = o === '-S' || o === '--split-string' ? todas[j + 1]?.texto
            : o.startsWith('--split-string=') ? o.slice('--split-string='.length)
              : o.startsWith('-S') ? o.slice(2) : undefined
          if (dividida !== undefined) g = peor(g, analizar(dividida, ps, nivel + 1))
        }
        j += conValor.has(o) ? 2 : 1
      } else if (/^[0-9.]+[smhd]?$/.test(o) || ASIGNACION.test(o)) {
        j++
      } else {
        break
      }
    }
    if (consulta) return g
    i = j
  }
  const elegida = todas[i]
  if (elegida === undefined) return llamada ? peor(g, 1) : g  // «& (Get-Command rm)»
  if (ps && !llamada && EXPRESION.test(elegida.inicio)) return g  // un valor, no una llamada
  if (nombreDinamico(elegida)) g = peor(g, 1)
  const orden = nombreDe(elegida.texto)
  if (orden === '') return g
  if (prohibida.has(orden)) return 2
  const args = todas.slice(i + 1).map(a => a.texto)
  const nombres = args.map(nombreDe)
  // Red de seguridad: tras un envoltorio, una palabra de borrar entre los argumentos.
  if (envuelto && nombres.some(n => prohibida.has(n))) g = peor(g, 1)
  if (LANZADORES.has(orden)) return nombres.some(n => prohibida.has(n)) ? 2 : peor(g, 1)
  if (INICIADORES.has(orden)) {
    if (nombres.some(n => prohibida.has(n))) return 2
    return nombres.some(n => INTERPRETES.has(n) || n === '-verb') ? peor(g, 1) : g
  }
  const interpretado = interpretar(orden, args, ps, nivel)
  if (interpretado !== null) return peor(g, interpretado)
  if (orden === 'find' && args.includes('-delete')) return 2
  if (orden === 'rsync') {
    return peor(g, args.some(a => a.startsWith('--delete') || a === '--remove-source-files') ? 2 : 1)
  }
  if (orden === 'git') {
    let k = 0
    while (k < args.length && (args[k] ?? '').startsWith('-')) k += args[k] === '-C' || args[k] === '-c' ? 2 : 1
    const sub = (args[k] ?? '').toLowerCase()
    if (sub === 'clean') return 2
    return GIT_ESCRIBE.has(sub) ? peor(g, 1) : g
  }
  if ((orden === 'sed' || orden === 'perl') && args.some(a => /^-[A-Za-z]*i/.test(a) || a.startsWith('--in-place'))) {
    return peor(g, 1)
  }
  // tee a /dev/null (o sin archivos) no escribe nada.
  if (orden === 'tee' && !ps && args.every(a => a.startsWith('-') || a === '/dev/null')) return g
  return (ps ? ESCRIBE_PS : ESCRIBE).has(orden) ? peor(g, 1) : g
}

function analizar(orden: string, ps: boolean, nivel: number): Gravedad {
  if (nivel > MAX_NIVEL) return 1  // demasiado anidada para fiarse: que decida la persona
  const { comandos, internos, desnudo } = trocear(orden, ps)
  let g: Gravedad = redirige(desnudo) ? 1 : 0
  if (ps) {
    const limpio = orden.replace(/`/g, '')
    if (PS_BORRA.test(limpio)) g = 2
    else if (PS_ESCRIBE.test(limpio)) g = peor(g, 1)
  }
  for (const interno of internos) g = peor(g, analizar(interno, ps, nivel + 1))
  for (const palabras of comandos) g = peor(g, juzgar(palabras, ps, nivel))
  return g
}

// Monitor lleva la orden de cualquiera de los dos shells: en Windows se miran los dos.
function gravedadDe(herramienta: string, orden: string): Gravedad {
  const shells = herramienta === 'Bash' ? [false] : herramienta === 'PowerShell' ? [true]
    : entorno.windows ? [false, true] : [false]
  return shells.reduce<Gravedad>((g, ps) => peor(g, analizar(orden, ps, 0)), 0)
}

// ── Los programas del Estudio ───────────────────────────────────────────

// El aviso 📦 si algún comando troceado (también dentro de $(…)) instala algo con
// ts-perfil o ts-sistema, sin importar comillas, «>=», «[]» ni encadenamientos.
function instalacionPedida(orden: string, ps: boolean, nivel: number): string | null {
  if (nivel > MAX_NIVEL) return null
  const { comandos, internos } = trocear(orden, ps)
  for (const interno of internos) {
    const aviso = instalacionPedida(interno, ps, nivel + 1)
    if (aviso !== null) return aviso
  }
  for (const palabras of comandos) {
    let i = 0
    while (i < palabras.length && (ASIGNACION.test(palabras[i]?.texto ?? '') || (ps && palabras[i]?.texto === '&'))) i++
    const nombre = nombreDe(palabras[i]?.texto ?? '')
    if (nombre === 'ts-perfil') {
      let k = i + 1
      while ((palabras[k]?.texto ?? '').startsWith('-')) k++
      const sub = palabras[k]
      if (sub !== undefined && (sub.texto === 'instalar' || dinamica(sub))) return INSTALAR_PERFIL
    } else if (nombre === 'ts-sistema') {
      const sub = palabras[i + 1]
      if (sub !== undefined && (sub.texto === 'instalar' || sub.texto === 'pip' || dinamica(sub))) {
        return instalarSistema(palabras.slice(i + 1).map(p => p.texto).join(' '))
      }
    } else if (nombre === 'ts-actualizar') {
      const sub = palabras[i + 1]
      if (sub !== undefined && (/^(instalar|volver)$/.test(sub.texto) || dinamica(sub))) return ACTUALIZAR
    }
  }
  return null
}

function instalacionDe(herramienta: string, orden: string): string | null {
  const shells = herramienta === 'Bash' ? [false] : herramienta === 'PowerShell' ? [true]
    : entorno.windows ? [false, true] : [false]
  for (const ps of shells) {
    const aviso = instalacionPedida(orden, ps, 0)
    if (aviso !== null) return aviso
  }
  return null
}

// Palabras «planas» (letras, números, emojis y . _ = : , / + -; en PowerShell
// también «\») o enteras entre comillas ASCII (con espacios dentro). Todo lo
// demás (escapes, comodines, expansiones, comillas tipográficas, ^, %…) lo
// interpreta el shell de un modo que aquí no se comprueba. La lista es blanca
// y estricta porque ts-perfil probar, y lo que se le pase, ejecuta programas.
const CLASE_PLANA = '\\p{L}\\p{M}\\p{N}\\p{Extended_Pictographic}\\u200D\\uFE0F._=:,/+'
const palabraPlana = (extra: string) =>
  new RegExp(`[${CLASE_PLANA}${extra}-]+|'[${CLASE_PLANA}${extra} -]*'|"[${CLASE_PLANA}${extra} -]*"`, 'uy')
const PALABRAS_PLANAS = { bash: palabraPlana(''), ps: palabraPlana('\\\\') }
const HUECO = /[ \t]+/y

type Plana = { texto: string; entrecomillada: boolean }

// Todas las palabras de la orden, o null si algo no es una palabra plana.
function palabrasPlanas(orden: string, ps: boolean): Plana[] | null {
  const palabra = ps ? PALABRAS_PLANAS.ps : PALABRAS_PLANAS.bash
  const palabras: Plana[] = []
  let pos = 0
  while (pos < orden.length) {
    if (palabras.length > 0) {
      HUECO.lastIndex = pos
      if (!HUECO.test(orden)) return null
      pos = HUECO.lastIndex
    }
    palabra.lastIndex = pos
    const m = palabra.exec(orden)
    if (m === null) return null
    const entera = m[0]
    const entrecomillada = entera.startsWith('\'') || entera.startsWith('"')
    palabras.push({ texto: entrecomillada ? entera.slice(1, -1) : entera, entrecomillada })
    pos = palabra.lastIndex
  }
  return palabras
}

const SUBORDENES_PERFIL = new Set(['entorno', 'carpeta', 'comprobar', 'poner', 'montar', 'emoji', 'sellar', 'icono',
  'sonido', 'muestrario', 'copia', 'reiniciar'])

// Qué dice el mod de una orden que es solo un programa del Estudio con palabras
// sencillas; null si no lo es o no se puede asegurar (entonces decide lo de debajo).
function veredictoDelEstudio(orden: string, ps: boolean): Veredicto | null {
  const palabras = palabrasPlanas(orden.replace(/^[ \t\r\n]+|[ \t\r\n]+$/g, ''), ps)
  const programa = palabras?.[0]
  if (!palabras || programa === undefined || programa.entrecomillada) return null
  if (!/^ts-(perfil|tema|sistema|progreso|video|actualizar)$/.test(programa.texto)) return null
  const permitido: Veredicto = { decision: 'allow', reason: PROGRAMA_ESTUDIO }
  if (programa.texto === 'ts-progreso') return permitido  // solo lee; con paréntesis, & y demás no es plana: permiso normal
  const sub = palabras[1]
  if (sub === undefined) return permitido
  if (sub.entrecomillada) return null
  // Solo escribe «✨ Vídeo - ….html» en ~/Estudio, y con copia al rehacer.
  if (programa.texto === 'ts-video') return /^(montar|revisar)$/.test(sub.texto) ? permitido : null
  // Mirar no cambia nada; instalar o volver, solo si lo dice la persona.
  if (programa.texto === 'ts-actualizar') {
    if (/^(instalar|volver)$/.test(sub.texto)) return { decision: 'ask', reason: ACTUALIZAR }
    return /^(estado|mirar)$/.test(sub.texto) ? permitido : null
  }
  const resto = palabras.slice(1).map(p => p.texto).join(' ')
  if (programa.texto === 'ts-perfil') {
    if (sub.texto === 'instalar') return { decision: 'ask', reason: INSTALAR_PERFIL }
    return SUBORDENES_PERFIL.has(sub.texto) ? permitido : null
  }
  if (programa.texto === 'ts-tema') return /^(--[a-z-]+|[A-Za-z0-9_-]+)$/.test(sub.texto) ? permitido : null
  if (sub.texto === 'estado') return permitido
  if (sub.texto === 'instalar' || sub.texto === 'pip') return { decision: 'ask', reason: instalarSistema(resto) }
  return null
}

// ── Leer ────────────────────────────────────────────────────────────────

// Glob y Grep: un patrón absoluto o con «..» se sale de la carpeta que se les da.
const patronEscapa = (patron: string) => /^([/\\]|[A-Za-z]:)/.test(patron) || /(^|[/\\])\.\.([/\\]|$)/.test(patron)

async function legible($: Motor, pedida: string): Promise<boolean> {
  const a = absoluta(pedida)
  if (a === null) return false
  const zonas = [entorno.estudio, `${entorno.ts}/base`, `${entorno.ts}/perfil`, `${entorno.ts}/cache`]
  // Con dos lecturas de un «..», las dos tienen que caer en una zona de lectura.
  for (const { r } of await situarRuta($, a.ruta)) {
    if (!r) return false
    let dentro = false
    for (const zona of zonas) dentro ||= dentroDe(r.real, await carpeta($, zona)) !== null
    if (!dentro) return false
  }
  return true
}

// ── Registro ────────────────────────────────────────────────────────────

export function registrarProteccion(on: On) {
  on('tool.check', { tool: ESCRIBIR }, async ($, e, next) => {
    await situar($)
    if (!enApp()) return next(e)
    const base = await next(e)
    if (base.decision === 'deny') return base
    const pedida = texto(e.input, 'file_path', 'notebook_path')
    if (pedida === '') return base
    const { nuevo, decision, reason } = await juzgarEscritura($, e.tool, pedida)
    if (decision === 'allow' && mandaBase(base)) return base
    if (nuevo) recordarNuevo(e.tool_use_id)
    return { decision, reason }
  }).catch(($, e, next) => (enApp()
    ? { decision: 'deny', reason: NO_COMPROBADO }
    : entorno.listo ? next(e) : { decision: 'ask', reason: NO_COMPROBADO }))

  // La copia, justo antes de que la herramienta toque el archivo.
  on('tool.run', { tool: ESCRIBIR }, async ($, e, next) => {
    await situar($)
    if (!enApp()) return next(e)
    const pedida = texto(e, 'file_path', 'notebook_path')
    const a = pedida === '' ? null : absoluta(pedida)
    if (a !== null) {
      const sitios = await situarRuta($, a.ruta)
      // Lo aprobado como nuevo tiene que seguir siendo un sitio libre del Estudio:
      // que exista, no se pueda resolver (un enlace roto) o caiga fuera o en el
      // perfil, es otra cosa distinta de lo que se aprobó.
      const cambio = (s: Sitio) => !s.r || s.r.existe || s.nombre === null || s.perfil !== null
      if (nuevosAprobados.delete(String(e.tool_use_id)) && sitios.some(cambio)) return { deny: APARECIO }
      const hechas = new Set<string>()
      for (const s of sitios) {
        if (!s.r || s.nombre === null || !deLaCopia(s) || hechas.has(s.r.real)) continue
        hechas.add(s.r.real)
        try {
          await guardarCopia($, s.r.real, s.nombre)
        } catch (error) {
          $.ui.log(`Copia de ${s.nombre}: ${String(error)}`, { to: 'debug' })
          return { deny: NO_COPIA }
        }
      }
    }
    return next(e)
  }).catch(($, e, next) => (next.called ? next(e) : enApp() ? { deny: NO_COPIA } : next(e)))

  on('tool.check', { tool: ORDENES }, async ($, e, next) => {
    await situar($)
    if (!enApp()) return next(e)
    const base = await next(e)
    if (base.decision === 'deny') return base
    const orden = texto(e.input, 'command')
    if (orden === '') return base
    const g = gravedadDe(e.tool, orden)
    if (g === 2) return { decision: 'deny', reason: PAPELERA }
    const instalacion = instalacionDe(e.tool, orden)
    if (instalacion !== null) return { decision: 'ask', reason: instalacion }
    if (g === 1) return { decision: 'ask', reason: ESCRIBE_ORDEN }
    const programa = e.tool === 'Monitor' ? null : veredictoDelEstudio(orden, e.tool === 'PowerShell')
    if (programa === null || (programa.decision === 'allow' && mandaBase(base))) return base
    return programa
  }).catch(($, e, next) => (enApp()
    ? { decision: 'deny', reason: NO_COMPROBADO }
    : entorno.listo ? next(e) : { decision: 'ask', reason: NO_COMPROBADO }))

  on('tool.check', { tool: LEER }, async ($, e, next) => {
    await situar($)
    if (!enApp()) return next(e)
    const base = await next(e)
    if (mandaBase(base)) return base
    if (e.tool === 'WebSearch' || e.tool === 'WebFetch') {
      return { decision: 'allow', reason: 'Buscar en internet no toca tus apuntes.' }
    }
    if (e.tool === 'Glob' && patronEscapa(texto(e.input, 'pattern'))) return base
    if (e.tool === 'Grep' && patronEscapa(texto(e.input, 'glob'))) return base
    const pedida = e.tool === 'Read' ? texto(e.input, 'file_path') : texto(e.input, 'path') || entorno.cwd
    if (pedida !== '' && await legible($, pedida)) {
      return { decision: 'allow', reason: 'Leer en el Estudio no cambia nada.' }
    }
    return base
  }).catch(($, e, next) => (enApp() ? { decision: 'deny', reason: NO_COMPROBADO } : next(e)))

  on('tool.check', { tool: ENTRE_SESIONES }, async ($, e, next) => {
    await situar($)
    return enApp() ? { decision: 'deny', reason: ENTRE_SESIONES_MOTIVO } : next(e)
  }).catch(($, e, next) => (enApp() ? { decision: 'deny', reason: ENTRE_SESIONES_MOTIVO } : next(e)))

  on('tool.offer', { tool: ENTRE_SESIONES }, async ($, e, next) => {
    await situar($)
    return enApp() ? { isOffered: false, breakPromptCache: true } : next(e)
  }).catch(($, e, next) => (enApp() ? { isOffered: false } : next(e)))
}
