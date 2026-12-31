// ── TermStudy · el Gestor en la terminal ───────────────────────────────
// Lo que solo tiene sentido en el Estudio de terminal (Zellij, sus pestañas y
// los programas del Estudio): botones de modelo y esfuerzo, conversaciones,
// limpiar, asignaturas, lector de apuntes, indicador ⏳/✅ de la pestaña,
// ayuda, botones y temas. Cada hook pasa de largo si la sesión no es de la
// terminal (CLAUDE_CONFIG_DIR del Estudio).

import { atom, read, update } from 'claude-code'
import type { On, RenderElement, RenderInput, ToolCallResult } from 'claude-code'

import { botonSola, filaActualizacion, latirActualizacion } from './actualizar'
import {
  abrirPanel, adjuntar, ajustarTiempo, cargarBotones, comillas, CONFIRMAR_MS, cwdSegura, DATO_CADA_MS,
  ejecutar, empezar, entorno, ESPERA_MAX_MS, leerReloj, MIN, mmss, nombreModelo, otroDato, PANEL, pausar,
  POMODORO_INICIAL, ponerEnCuadro, reiniciar, RELOJ_INICIAL, RESPUESTA_LARGA_MS, restante, sincronizar,
  situar, sonar, terminarFase, TIEMPOS_INICIALES, TITULO, usarSkill,
} from './comun'
import type { Motor } from './comun'
import { DATOS } from './datos'
import type { GestorBoton } from '../types'

// Estado del panel ($.state) que usa este archivo.
const reloj = atom({ plugin: 'termstudy', key: 'reloj' } as const, RELOJ_INICIAL)
const ahora = atom({ plugin: 'termstudy', key: 'ahora' } as const, 0)
const pomodoro = atom({ plugin: 'termstudy', key: 'pomodoro' } as const, POMODORO_INICIAL)
const tiempos = atom({ plugin: 'termstudy', key: 'tiempos' } as const, TIEMPOS_INICIALES)
const hechosHoy = atom({ plugin: 'termstudy', key: 'hechosHoy' } as const, 0)
const dato = atom({ plugin: 'termstudy', key: 'dato' } as const, 0)
const modelo = atom({ plugin: 'termstudy', key: 'modelo' } as const, '')
const esfuerzo = atom({ plugin: 'termstudy', key: 'esfuerzo' } as const, 'medium')
const panelAbierto = atom({ plugin: 'termstudy', key: 'panelAbierto' } as const, false)
const confirmarLimpiar = atom({ plugin: 'termstudy', key: 'confirmarLimpiar' } as const, 0)
const carpetaPerdida = atom({ plugin: 'termstudy', key: 'carpetaPerdida' } as const, false)
const proximoExamen = atom({ plugin: 'termstudy', key: 'proximoExamen' } as const, '')
const botonesPanel = atom({ plugin: 'termstudy', key: 'botonesPanel' } as const, [] as GestorBoton[])
const masAbierto = atom({ plugin: 'termstudy', key: 'masAbierto' } as const, false)

const MODELOS = [
  { alias: 'haiku', etiqueta: '🐇 Haiku' },
  { alias: 'sonnet', etiqueta: '🦉 Sonnet' },
  { alias: 'opus', etiqueta: '🧠 Opus' },
] as const

const ESFUERZOS = [
  { nivel: 'low', etiqueta: 'bajo' },
  { nivel: 'medium', etiqueta: 'medio' },
  { nivel: 'high', etiqueta: 'alto' },
] as const

// Dígitos grandes (3×3) para el pomodoro.
const GRANDES: Record<string, readonly [string, string, string]> = {
  '0': ['█▀█', '█ █', '█▄█'],
  '1': ['▀█ ', ' █ ', '▄█▄'],
  '2': ['▀▀█', '█▀▀', '█▄▄'],
  '3': ['▀▀█', ' ▀█', '▄▄█'],
  '4': ['█ █', '▀▀█', '  █'],
  '5': ['█▀▀', '▀▀█', '▄▄█'],
  '6': ['█▀▀', '█▀█', '█▄█'],
  '7': ['▀▀█', '  █', '  █'],
  '8': ['█▀█', '█▀█', '█▄█'],
  '9': ['█▀█', '▀▀█', '▄▄█'],
  ':': [' ', '▪', '▪'],
}

function enGrande(texto: string): string[] {
  const filas = ['', '', '']
  for (const c of texto) {
    const g = GRANDES[c] ?? [' ', ' ', ' ']
    for (let i = 0; i < 3; i++) filas[i] += g[i] + ' '
  }
  return filas
}

// zellij: en Linux, su envoltura (bin/zellij); en Windows, el de opt/.
async function zellij($: Motor, args: readonly string[]) {
  const argv = entorno.windows ? [`${entorno.ts}/opt/zellij.exe`, ...args] : [`${entorno.ts}/bin/zellij`, ...args]
  return $.process.run(argv, { cwd: cwdSegura(), timeoutMs: 5000 })
}

async function cambiarModelo($: Motor, alias: string) {
  await $.command.run({ command: 'model', args: alias })
  await update($, modelo, () => alias)
}

async function cambiarEsfuerzo($: Motor, nivel: string) {
  await $.command.run({ command: 'effort', args: nivel })
  await update($, esfuerzo, () => nivel)
}

async function conversaciones($: Motor) {
  await $.command.run({ command: 'resume' })
}

// /clear con confirmación: primer clic arma, segundo clic (en 6 s) limpia.
async function limpiar($: Motor) {
  const t = await $.clock.now()
  const armado = await read($, confirmarLimpiar)
  if (t - armado < CONFIRMAR_MS) {
    await update($, confirmarLimpiar, () => 0)
    await $.command.run({ command: 'clear' })
    $.ui.toast('🧹 Conversación nueva. La anterior se recupera con 📜 Conversaciones', { timeoutMs: 6000 })
  } else {
    await update($, confirmarLimpiar, () => t)
    // Si no se confirma, el botón vuelve a su texto normal.
    $.clock.after(CONFIRMAR_MS + 100, () => {
      void update($, confirmarLimpiar, v => (v === t ? 0 : v))
    })
  }
}

// Recoge lo que «Preguntar a Claude» (Dolphin, explorador) dejó para esta pestaña.
async function recogerCola($: Motor) {
  if (!entorno.cola) return
  try {
    if (!(await $.fs.exists(entorno.cola))) return
    const texto = String(await $.fs.read(entorno.cola))
    const rutas = texto.split('\n').map(x => x.trim()).filter(Boolean)
    if (!rutas.length) return
    await $.fs.write(entorno.cola, '')
    await ponerEnCuadro($, rutas)
  } catch { /* se intentará en el siguiente latido */ }
}

async function nuevaAsignatura($: Motor) {
  try {
    const r = await ejecutar($, 'ts-nueva-asignatura', [], ESPERA_MAX_MS)
    const nombre = r.stdout.trim()
    if (nombre) $.ui.toast(`➕ ${nombre} creada: Claude te espera en su pestaña`, { timeoutMs: 6000 })
  } catch {
    $.ui.toast('No he podido crear la asignatura 😕', { timeoutMs: 5000 })
  }
}

// Quitar una asignatura: lo hace ts-quitar-asignatura, que pregunta y
// después reinicia el Estudio entero (no se cierran pestañas en caliente).
async function quitarAsignatura($: Motor) {
  if (!entorno.asignatura) return
  try {
    await ejecutar($, 'ts-quitar-asignatura', [entorno.asignatura], ESPERA_MAX_MS)
  } catch {
    $.ui.toast('No he podido quitar la asignatura 😕', { timeoutMs: 5000 })
  }
}

async function reiniciarEstudio($: Motor) {
  await ejecutar($, 'ts-reiniciar').catch(() => undefined)
}

// Si la carpeta de esta asignatura desaparece (borrada en Dolphin…), se avisa.
async function comprobarCarpeta($: Motor) {
  if (!entorno.carpeta) return
  try {
    const existe = await $.fs.exists(entorno.carpeta)
    if ((await read($, carpetaPerdida)) === existe) await update($, carpetaPerdida, () => !existe)
  } catch { /* nada */ }
}

// Próximo examen para el panel (ts-proximo no dice nada si no se quiere).
async function leerProximoExamen($: Motor) {
  try {
    const r = await ejecutar($, 'ts-proximo', [entorno.asignatura])
    const linea = r.stdout.trim()
    if ((await read($, proximoExamen)) !== linea) await update($, proximoExamen, () => linea)
  } catch { /* sin examen que enseñar */ }
}

function abrirAyuda($: Motor) {
  return ejecutar($, 'ts-ayuda', ['--abrir']).catch(() => undefined)
}

function abrirBotones($: Motor) {
  return ejecutar($, 'ts-botones', ['--abrir']).catch(() => undefined)
}

function abrirTemas($: Motor) {
  return ejecutar($, 'ts-tema', ['--abrir']).catch(() => undefined)
}

function irA($: Motor, pestana: string) {
  return zellij($, ['action', 'go-to-tab-name', pestana]).catch(() => undefined)
}

// Indicador ⏳ / ✅ en el nombre de la pestaña.
let marcaPendiente = false
async function marcarPestana($: Motor, estado: 'trabajando' | 'listo' | 'visto') {
  try {
    const r = await ejecutar($, 'ts-pestana', [estado])
    marcaPendiente = r.stdout.includes('✅')
  } catch { /* fuera de Zellij no hay pestaña que marcar */ }
}

// Apuntes que Claude crea o cambia en este turno: se abren en el lector al
// terminar. Las soluciones de ejercicios no: se verían antes de intentarlos.
const apuntesNuevos = new Set<string>()

// NFC: la tilde o el símbolo pueden llegar descompuestos (rutas de macOS o zip).
function esSolucion(ruta: string): boolean {
  const nombre = ruta.split(/[/\\]/).pop() ?? ''
  return /^✨\uFE0F? soluciones/i.test(nombre)
}

function apuntar(e: unknown, r: ToolCallResult) {
  const ruta = typeof e === 'object' && e !== null ? (e as { file_path?: unknown }).file_path : undefined
  if (typeof ruta === 'string' && ruta.toLowerCase().endsWith('.md') && !esSolucion(ruta) &&
    r.isError !== true && r.deny === undefined) {
    apuntesNuevos.add(ruta)
  }
}

// Al empezar la sesión del Estudio de terminal.
export async function empezarTerminal($: Motor) {

  await $.command.register({ name: 'gestor', description: 'Abre el Gestor: reloj, pomodoro, skills, modelo y esfuerzo' })
  await $.command.register({ name: 'dato', description: '@TEXTOS_DATO@' })

  await update($, dato, () => Math.floor(Math.random() * DATOS.length))
  await leerReloj($)
  await cargarBotones($)
  await sincronizar($)
  await leerProximoExamen($)
  try {
    const m = await $.session.model()
    await update($, modelo, () => m)
  } catch { /* sin modelo conocido */ }
  try {
    const fila = (await $.config.list()).find(row => row.key === 'effortLevel')
    if (fila && typeof fila.value === 'string' && fila.value) {
      const nivel = fila.value
      await update($, esfuerzo, () => nivel)
    }
  } catch { /* se queda en medio */ }

  // Un latido por segundo: pomodoro compartido, cola de archivos, reloj,
  // indicador de la pestaña y dato que rota.
  let latidos = 0
  latirActualizacion($, 0)
  $.clock.every(1000, () => {
    void (async () => {
      latidos += 1
      latirActualizacion($, latidos)
      await sincronizar($)
      const t = await $.clock.now()
      const p = await read($, pomodoro)
      if (p.corriendo) {
        await update($, ahora, () => t)
        if (t >= p.finEn) await terminarFase($)
      }
      await recogerCola($)
      if (latidos % 15 === 0) await leerReloj($)
      if (marcaPendiente && latidos % 3 === 0) await marcarPestana($, 'visto')
      if (latidos % 5 === 0) await comprobarCarpeta($)
      if (latidos % 4 === 0) await cargarBotones($)
      if (latidos % 60 === 0) await leerProximoExamen($)
      if (latidos % (DATO_CADA_MS / 1000) === 0) await otroDato($)
    })()
  })

  void abrirPanel($).catch(() => undefined)
  // En vez del ejemplo de programación en inglés del cuadro vacío.
  void $.prompt.suggest({ text: '@TEXTOS_SUGERENCIA@ @ESTUDIO_EMOJI@' }).catch(() => undefined)
}

// Al terminar cada respuesta (de la conversación principal).
export function terminarTurnoTerminal($: Motor, e: { agentId?: string; isAborted: boolean; durationMs: number }) {
  if (e.agentId !== undefined) return
  void marcarPestana($, 'listo')
  for (const ruta of apuntesNuevos) {
    void ejecutar($, 'ts-leer', ['--quieto', ruta]).catch(() => undefined)
  }
  apuntesNuevos.clear()
  if (!e.isAborted && e.durationMs >= RESPUESTA_LARGA_MS) void sonar($)
}

// ── Franja: dato curioso encima del cuadro de escribir ─────────────────
// null: que la pinte otro (hay una encuesta).
export async function franjaTerminal($: Motor, e: RenderInput<'AbovePrompt'>): Promise<RenderElement | null> {
  if (e.props.hasSurvey) return null
  const { Box, Text, Button } = $.ui.resolve(e)
  const i = await read($, dato)
  const abierto = await read($, panelAbierto)
  if (await read($, carpetaPerdida)) {
    return (
      <Box flexDirection="row" gap={1}>
        <Text color="warning" bold>🚮 La carpeta de esta asignatura ya no existe.</Text>
        <Button key="reiniciar" variant="primary" label="🔄 Reiniciar el Estudio" onPress={() => reiniciarEstudio($)} />
      </Box>
    )
  }
  return (
    <Box flexDirection="row" gap={1}>
      {!abierto && (
        <Button key="abrir-gestor" variant="primary" label={TITULO} onPress={() => abrirPanel($)} />
      )}
      <Text color="subtle" wrap="truncate-end">{DATOS[i % DATOS.length]}</Text>
      <Button key="otro-dato" plain label="↻" onPress={() => otroDato($)} />
      <Button key="ayuda" plain label="❓" onPress={() => abrirAyuda($)} />
    </Box>
  )
}

// ── Panel del Gestor ───────────────────────────────────────────────────
export async function gestorTerminal($: Motor, e: RenderInput<'Pane'>): Promise<RenderElement> {
  const { Box, Text, Button } = $.ui.resolve(e)
  const r = await read($, reloj)
  const p = await read($, pomodoro)
  const t = await read($, ahora)
  const hechos = await read($, hechosHoy)
  const m = nombreModelo(await read($, modelo))
  const ef = await read($, esfuerzo)
  const tm = await read($, tiempos)
  const armado = await read($, confirmarLimpiar)
  const ahoraMismo = await $.clock.now()
  const confirmando = ahoraMismo - armado < CONFIRMAR_MS
  const examen = await read($, proximoExamen)
  const mas = await read($, masAbierto)
  const lista = await read($, botonesPanel)
  const aVista = lista.filter(b => b.sitio === 'vista')
  const enMas = lista.filter(b => b.sitio === 'mas')

  const quedan = restante(p, t)
  const grande = enGrande(mmss(quedan))
  const titulo = p.fase === 'estudio' ? '🍅 Estudio' : '🌿 Descanso'
  const estado = p.corriendo ? '' : (quedan === tm[p.fase] * MIN ? ' · listo' : ' · en pausa')
  const tomates = hechos > 0 ? '🍅'.repeat(Math.min(hechos, 6)) + (hechos > 6 ? ` ×${hechos}` : '') : ''

  return (
    <Box flexDirection="column" paddingX={1} gap={1}>
      <Box flexDirection="column">
        <Box flexDirection="row" gap={1}>
          <Text><Text bold color="warning">{r.hora}</Text><Text color="subtle">  {r.fecha}</Text></Text>
          <Button key="tema" plain label="🎨" onPress={() => abrirTemas($)} />
        </Box>
        {examen !== '' && <Text color="success" wrap="truncate-end">{examen}</Text>}
        {await filaActualizacion($, e)}
      </Box>

      <Box flexDirection="column">
        <Text bold>{titulo}<Text color="subtle">{estado}</Text>  {tomates}</Text>
        {grande.map(fila => (
          <Text color={p.fase === 'estudio' ? 'warning' : 'success'}>{fila}</Text>
        ))}
        <Box flexDirection="row" gap={1} flexWrap="wrap">
          {p.corriendo
            ? <Button key="pausa" label="⏸ Pausa" onPress={() => pausar($)} />
            : <Button key="empezar" variant="primary" label="▶ Empezar" onPress={() => empezar($)} />}
          <Button key="reiniciar" label="↺" onPress={() => reiniciar($)} />
          <Button key="saltar" label="⏭" onPress={() => terminarFase($)} />
        </Box>
        <Box flexDirection="row" gap={1}>
          <Text>🍅</Text>
          <Button key="estudio-menos" plain label="−" onPress={() => ajustarTiempo($, 'estudio', -1)} />
          <Text bold>{tm.estudio}′</Text>
          <Button key="estudio-mas" plain label="+" onPress={() => ajustarTiempo($, 'estudio', 1)} />
          <Text>  🌿</Text>
          <Button key="descanso-menos" plain label="−" onPress={() => ajustarTiempo($, 'descanso', -1)} />
          <Text bold>{tm.descanso}′</Text>
          <Button key="descanso-mas" plain label="+" onPress={() => ajustarTiempo($, 'descanso', 1)} />
        </Box>
      </Box>

      <Box flexDirection="column">
        <Text bold>Estudiar</Text>
        <Box flexDirection="row" gap={1} flexWrap="wrap">
          {aVista.map(b => (
            <Button key={`skill-${b.comando}`} label={b.etiqueta} onPress={() => usarSkill($, b.comando)} />
          ))}
          <Button key="skills-mas" plain label={mas ? '➖ Menos' : '➕ Más'}
            onPress={() => update($, masAbierto, v => !v)} />
          {mas && enMas.map(b => (
            <Button key={`skill-${b.comando}`} label={b.etiqueta} onPress={() => usarSkill($, b.comando)} />
          ))}
          {mas && (
            <Button key="skills-ajustes" plain label="🔧 Botones" onPress={() => abrirBotones($)} />
          )}
          {mas && await botonSola($, e)}
        </Box>
      </Box>

      <Box flexDirection="column">
        <Text bold>Atajos</Text>
        <Box flexDirection="row" gap={1} flexWrap="wrap">
          <Button key="adjuntar" label="📎 Adjuntar" onPress={() => adjuntar($)} />
          <Button key="conversaciones" label="📜 Anteriores" onPress={() => conversaciones($)} />
          <Button
            key="limpiar"
            variant={confirmando ? 'primary' : 'secondary'}
            label={confirmando ? '🧹 ¿Seguro? Pulsa otra vez' : '🧹 Nueva'}
            onPress={() => limpiar($)}
          />
          <Button key="asignatura" label="➕ Asignatura" onPress={() => nuevaAsignatura($)} />
          <Button key="ir-repaso" label="🃏 Repaso" onPress={() => irA($, '🃏 Repaso')} />
          <Button key="ir-apuntes" label="📚 Apuntes" onPress={() => irA($, '📚 Apuntes')} />
          {entorno.asignatura !== '' && (
            <Button key="quitar-asignatura" label="🚮 Quitar asignatura" onPress={() => quitarAsignatura($)} />
          )}
        </Box>
      </Box>

      <Box flexDirection="column">
        <Text bold>Modelo <Text color="subtle">· ahora {m}</Text></Text>
        <Box flexDirection="row" gap={1} flexWrap="wrap">
          {MODELOS.map(x => (
            <Button
              key={`modelo-${x.alias}`}
              label={x.etiqueta}
              variant={m.toLowerCase() === x.alias ? 'primary' : 'secondary'}
              onPress={() => cambiarModelo($, x.alias)}
            />
          ))}
        </Box>
      </Box>

      <Box flexDirection="column">
        <Text bold>Esfuerzo <Text color="subtle">· más = piensa más y gasta más</Text></Text>
        <Box flexDirection="row" gap={1} flexWrap="wrap">
          {ESFUERZOS.map(x => (
            <Button
              key={`esfuerzo-${x.nivel}`}
              label={x.etiqueta}
              variant={ef === x.nivel ? 'primary' : 'secondary'}
              onPress={() => cambiarEsfuerzo($, x.nivel)}
            />
          ))}
        </Box>
      </Box>
    </Box>
  )
}

// ── Registro ────────────────────────────────────────────────────────────

// Los hooks que solo tiene la terminal (los compartidos los reparte register.tsx).
export function registrarTerminal(on: On) {
  on('prompt.submit', async ($, e, next) => {
    const r = await next(e)
    await situar($)
    if (entorno.modo === 'terminal') void marcarPestana($, 'trabajando')
    return r
  })

  // Apuntes que Claude crea o cambia: se abren en el lector al terminar. Solo
  // estas herramientas: un hook en tool.call que pueda tocar otras cambia cómo
  // corren (WebFetch, WebSearch…) en todas las sesiones con el plugin, y en la
  // app son todas las de la persona.
  on('tool.call', { tool: /^(Write|Edit|MultiEdit)$/ }, async ($, e, next) => {
    const r = await next(e)
    await situar($)
    if (entorno.modo === 'terminal') apuntar(e, r)
    return r
  })

  // Si se cambia el modelo o el esfuerzo escribiendo, el panel se entera.
  on('command.run', { command: 'model' }, async ($, e, next) => {
    const r = await next(e)
    await situar($)
    if (entorno.modo !== 'terminal') return r
    try {
      const m = await $.session.model()
      await update($, modelo, () => m)
    } catch { /* nada */ }
    return r
  })

  on('command.run', { command: 'effort' }, async ($, e, next) => {
    const r = await next(e)
    await situar($)
    if (entorno.modo !== 'terminal') return r
    const nivel = (e.args ?? '').trim()
    if (['low', 'medium', 'high', 'xhigh', 'max'].includes(nivel)) {
      await update($, esfuerzo, () => nivel)
    }
    return r
  })

}
