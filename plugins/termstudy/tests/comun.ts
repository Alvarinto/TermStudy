// Lo que comparten los tests del Gestor: el mundo de debajo del mod (lo que en
// una sesión pondría el motor), los sitios que dibuja y lo que deja hecho.
import { mock } from 'claude-code/testing'
import type { CommandInfo, On } from 'claude-code'

export const HOME = '/home/ana'
export const TS = `${HOME}/.local/share/termstudy`

export const PANEL = {
  plugin: 'termstudy',
  component: 'Pane',
  requestId: 'gestor',
  props: {
    title: 'Gestor',
    isFocused: false,
    bodyColumns: 40,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 30 },
    view: {},
  },
} as const

// El pie del cuadro (junto al modelo), con lo que pondría la app.
export const PIE = {
  plugin: 'termstudy',
  component: 'SessionMode',
  requestId: 'pie',
  props: { modes: [] as string[] },
} as const

// La franja encima del cuadro.
export const FRANJA = {
  plugin: 'termstudy',
  component: 'AbovePrompt',
  requestId: 'franja',
  props: {
    hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 3, bodyColumns: 80,
    scroll: { offset: 0, bodyRows: 3 }, view: {},
  },
} as const

// Lo que el motor pasa a prompt.compose al componer el prompt corto.
export const COMPONER = {
  model: 'claude-sonnet-5-5', promptModel: 'claude-sonnet-5-5', surfaces: ['desktop'] as const,
  tools: ['Bash', 'Read', 'Skill'], outputStyle: null, traits: ['lean'] as const,
}

// Dónde corre el mod: la app de escritorio, el Estudio de terminal o el Claude
// Code de terminal de la persona («ajena»).
export const ENTORNOS = {
  app: { HOME, PATH: '/usr/bin', CLAUDE_CODE_ENTRYPOINT: 'claude-desktop' },
  terminal: { HOME, TERMSTUDY: TS, CLAUDE_CONFIG_DIR: `${TS}/claude`, PATH: '/usr/bin' },
  ajena: { HOME, PATH: '/usr/bin', CLAUDE_CODE_ENTRYPOINT: 'cli' },
} as const

// Las variables que el mod cambió ($.env.set) y lo que dejó en la
// conversación ($.ui.log que no va solo al registro de depuración).
export const puesto: Record<string, string> = {}
export const registro: string[] = []

type Opciones = {
  /** La carpeta de la sesión (o cómo saberla, si cambia: un proceso de repuesto de la app). */
  cwd: string | (() => string)
  /** Su raíz, si no es la misma carpeta (un `cd` del shell mueve la carpeta, no la raíz). */
  raiz?: string | (() => string)
  /** Las variables de entorno (ENTORNOS o unas propias). */
  entorno: Readonly<Record<string, string>>
  /** Lo que responde $.command.list (las skills cargadas). */
  comandos?: CommandInfo[]
  /** Lo que contesta a tool.check lo de debajo del mod (por defecto, allow). */
  verificar?: (tool: string) => { decision: 'allow' | 'ask' | 'deny'; reason?: string; rule?: string; hook?: string }
}

// El motor de debajo; devuelve su reloj. ($.settings.read no se puede lanzar desde un test: lo
// que hace settings.read se prueba con ajustesDelEstudio y en la app.)
export function motor(on: On, { cwd, raiz = cwd, entorno, comandos = [], verificar }: Opciones) {
  for (const clave of Object.keys(puesto)) delete puesto[clave]
  registro.length = 0
  mock.env(on, entorno)
  mock.store(on)
  const reloj = mock.clock(on, { now: Date.UTC(2026, 11, 15, 9) })
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('command.list', () => ({ value: comandos }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('session.cwd', () => ({ value: typeof cwd === 'function' ? cwd() : cwd }))
  on('session.root', () => ({ value: typeof raiz === 'function' ? raiz() : raiz }))
  on('prompt.compose', () => ({ sections: [{ id: 'lean_body', text: 'cuerpo', scope: 'shared' as const }] }))
  on('tool.check', (_, e) => verificar?.(e.tool) ?? { decision: 'allow' as const })
  on('command.run', () => ({ text: 'el de la persona' }))
  on('command.describe', (_, e) => ({ description: e.description, isHidden: e.isHidden }))
  on('env.set', (_, e) => {
    puesto[e.name] = e.value ?? ''
    return { value: {} }
  })
  on('ui.log', (_, e) => {
    if (e.to !== 'debug') registro.push(String(e.text))
    return { value: undefined }
  })
  return { reloj }
}

// Un comando escrito por la persona en el cuadro.
export function escrito(command: string) {
  return { command, args: '', origin: { kind: 'composer' as const }, presentation: { isFullscreen: false, columns: 80 } }
}

// Una skill de la lista de comandos: del plugin del Estudio o de la persona.
export function skill(nombre: string, plugin?: string): CommandInfo {
  return plugin
    ? { name: `${plugin}:${nombre}`, description: nombre, source: 'plugin', plugin }
    : { name: nombre, description: nombre, source: 'user' }
}
