// ── TermStudy · el Gestor en la app de escritorio de Claude ──────────────
// En la app el plugin vive en ~/.claude (ámbito de usuario) y carga en todas
// las sesiones de la persona (también en su Claude Code de terminal, modo
// «ajena», donde no hace nada salvo dejar fuera termstudy-estudio). En todas
// las de la app pone el tema elegido (la app solo tiene uno) y, junto al
// modelo, 🎨 para cambiarlo. Lo demás, solo en las sesiones dentro de
// ~/Estudio (entorno.dentro):
// - admite el plugin termstudy-estudio (skills y estilo) solo ahí
//   (plugin.register) y, por si se registrara antes que este mod, fuera lo
//   esconde del menú (command.describe) y niega sus skills (tool.check);
// - pone el estilo, el idioma y los verbos del Estudio (settings.read) y la
//   persona (prompt.compose); los programas del Estudio, en el PATH;
// - Gestor (reloj, pomodoro compartido con la terminal, botones de skills,
//   modelo a la vista) y su botón junto al modelo, franja con el dato y el
//   pomodoro, y clic derecho sobre el chat;
// - los archivos de «Preguntar a Claude» (ts-app) al cuadro (cola-app.ts).
// Sin botones de modelo ni esfuerzo: /model y /effort guardan la elección en
// ~/.claude/settings.json (todas las sesiones); la app tiene su selector.

import { atom, read, update } from 'claude-code'
import type { On, RenderElement, RenderInput, Settings, ThemeColors } from 'claude-code'

import { filaActualizacion, latirActualizacion } from './actualizar'
import { ESTILO, IDIOMA, PERSONA, VERBOS } from './app-perfil'
import { apuntarSesion, latirSesion, recogerColaApp } from './cola-app'
import {
  abrirPanel, adjuntosEnCuadro, ajustarTiempo, cargarBotones, corto, DATO_CADA_MS, empezar, entorno, leerJson,
  leerReloj, leerTexto, MIN, mmss, nombreModelo, nombreSkill, otroDato, PANEL, pausar, PLUGIN_SKILLS,
  POMODORO_INICIAL, reiniciar, RELOJ_INICIAL, RESPUESTA_LARGA_MS, restante, sincronizar, situar,
  skillsConocidas, sonar, terminarFase, TIEMPOS_INICIALES, TITULO, usarSkill,
} from './comun'
import type { Motor } from './comun'
import { DATOS } from './datos'
import { escenaDe, fondoDe, hayEscena, TARJETAS } from './escenas'
import { construirTema, leerGhostty } from './tema'
import type { Paleta } from './tema'
import type { GestorBoton, GestorTemaInfo } from '../types'

// Estado del panel ($.state) que usa este archivo.
const reloj = atom({ plugin: 'termstudy', key: 'reloj' } as const, RELOJ_INICIAL)
const ahora = atom({ plugin: 'termstudy', key: 'ahora' } as const, 0)
const pomodoro = atom({ plugin: 'termstudy', key: 'pomodoro' } as const, POMODORO_INICIAL)
const tiempos = atom({ plugin: 'termstudy', key: 'tiempos' } as const, TIEMPOS_INICIALES)
const hechosHoy = atom({ plugin: 'termstudy', key: 'hechosHoy' } as const, 0)
const dato = atom({ plugin: 'termstudy', key: 'dato' } as const, 0)
const modelo = atom({ plugin: 'termstudy', key: 'modelo' } as const, '')
const botonesPanel = atom({ plugin: 'termstudy', key: 'botonesPanel' } as const, [] as GestorBoton[])
const masAbierto = atom({ plugin: 'termstudy', key: 'masAbierto' } as const, false)
const temas = atom({ plugin: 'termstudy', key: 'temas' } as const, [] as GestorTemaInfo[])
const temaActual = atom({ plugin: 'termstudy', key: 'temaActual' } as const, '')

const SIN_TEMA = 'ninguno'
const PANEL_TEMAS = 'temas'
// «🍅 24:55» en una línea, con algo de margen.
const ANCHO_POMODORO = 9
// Lo seleccionado que se pasa a una skill desde el clic derecho, como mucho.
const LARGO_CITA = 1500

export const enApp = () => entorno.modo === 'app' && entorno.dentro
const esObjeto = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null

// ── Ajustes y persona del Estudio ───────────────────────────────────────

// Lo del Estudio encima de lo que dan los ajustes de la persona: solo las
// claves que el Estudio decide (estilo, idioma y verbos); lo demás, igual.
export function ajustesDelEstudio(ajustes: Settings): Settings {
  return {
    ...ajustes,
    outputStyle: ESTILO,
    ...(IDIOMA !== '' ? { language: IDIOMA } : {}),
    ...(VERBOS !== null ? { spinnerVerbs: VERBOS } : {}),
  }
}

// Los programas del Estudio (ts-papelera…) al principio del PATH: llega al
// Bash de las sesiones que empiezan después (no al de una ya abierta).
async function ponerRuta($: Motor) {
  const sep = entorno.windows ? ';' : ':'
  const bin = entorno.windows ? `${entorno.ts}/bin`.replace(/\//g, '\\') : `${entorno.ts}/bin`
  const actual = (await $.env.get('PATH')) ?? ''
  // Sin PATH conocido no se toca: dejarlo solo con $TS/bin quitaría todo lo demás.
  if (actual === '') {
    $.ui.log('PATH desconocido: no se añaden los programas del Estudio', { to: 'debug' })
    return
  }
  if (actual.split(sep).includes(bin)) return
  // En Windows, Poppler (pdftoppm, para los PDF) va aparte y al final: sus DLL no tapan las de nadie.
  const cola = entorno.windows ? `${sep}${entorno.ts}/opt/poppler/bin`.replace(/\//g, '\\') : ''
  const r = await $.env.set('PATH', `${bin}${sep}${actual}${cola}`)
  if (r.deny !== undefined) $.ui.log(`PATH sin los programas del Estudio: ${r.deny}`, { to: 'debug' })
}

// ── Tema ────────────────────────────────────────────────────────────────

// id → nombre y paletas oscura y clara: las de temas.json o, si es de una
// instalación anterior sin ellas, el nombre del tema de Ghostty. `escena`: el
// dibujo de fondo, si lo lleva (escenas.ts).
type TemaLeido = { nombre: string; oscuro: Paleta | string; claro: Paleta | string; escena?: string }
const temasLeidos = new Map<string, TemaLeido>()

const HEX = /^#[0-9a-fA-F]{6}$/

function paletaDe(x: unknown): Paleta | null {
  if (!esObjeto(x) || typeof x.fondo !== 'string' || typeof x.texto !== 'string' || !Array.isArray(x.ansi)) return null
  const ansi = x.ansi.filter((c): c is string => typeof c === 'string' && HEX.test(c)).map(c => c.toLowerCase())
  if (!HEX.test(x.fondo) || !HEX.test(x.texto) || ansi.length !== 16) return null
  return { fondo: x.fondo.toLowerCase(), texto: x.texto.toLowerCase(), ansi }
}

// Solo nombres de archivo: nada de rutas ni «..».
const archivoDe = (x: unknown) =>
  typeof x === 'string' && x !== '' && !x.includes('/') && !x.includes('\\') && !x.startsWith('.') ? x : null

async function cargarTemas($: Motor) {
  temasLeidos.clear()
  const lista = await leerJson($, `${entorno.ts}/datos/temas.json`)
  const info: { id: string; nombre: string }[] = []
  if (Array.isArray(lista)) {
    for (const t of lista) {
      if (!esObjeto(t) || typeof t.id !== 'string' || typeof t.nombre !== 'string') continue
      const oscuro = paletaDe(t.paleta_oscuro) ?? archivoDe(t.oscuro)
      const claro = paletaDe(t.paleta_claro) ?? archivoDe(t.claro)
      if (oscuro === null || claro === null) continue
      const escena = typeof t.escena === 'string' ? { escena: t.escena } : {}
      temasLeidos.set(t.id, { nombre: t.nombre, oscuro, claro, ...escena })
      info.push({ id: t.id, nombre: t.nombre })
    }
  }
  await update($, temas, () => info)
}

async function paleta($: Motor, p: Paleta | string): Promise<Paleta | null> {
  if (typeof p !== 'string') return p
  return leerGhostty(await leerTexto($, `${entorno.ts}/config/ghostty/themes/${p}`))
}

// El elegido en la app ($.store, compartido entre sus sesiones) o, la
// primera vez, el de la terminal (datos/tema).
async function temaElegido($: Motor): Promise<string> {
  const guardado = await $.store.get('tema')
  if (typeof guardado === 'string' && (guardado === SIN_TEMA || temasLeidos.has(guardado))) return guardado
  const terminal = (await leerTexto($, `${entorno.ts}/datos/tema`)).trim()
  if (temasLeidos.has(terminal)) return terminal
  return temasLeidos.keys().next().value ?? SIN_TEMA
}

// Los colores y, si el tema la lleva, su escena. Lo que falle de la escena no
// deja a la persona sin tema: primero sin tarjetas (una app anterior rechaza
// entero un tema con `style`) y luego solo los colores.
async function pintar($: Motor, colors: ThemeColors, escena: string | undefined) {
  if (escena === undefined) return $.theme.set({ colors })
  if (!hayEscena(escena)) {
    $.ui.log(`Escena desconocida: ${escena}`, { to: 'debug' })
    return $.theme.set({ colors })
  }
  const backdrop = fondoDe(escena)
  for (const tema of [{ colors, backdrop, style: TARJETAS }, { colors, backdrop }]) {
    try {
      return await $.theme.set(tema)
    } catch (error) {
      $.ui.log(`Escena ${escena}: ${String(error)}`, { to: 'debug' })
    }
  }
  return $.theme.set({ colors })
}

// `avisar`: si lo eligió la persona (si no, lo que falle va al registro de
// depuración y no molesta en cada sesión de la app).
async function aplicarTema($: Motor, id: string, avisar: boolean): Promise<boolean> {
  if (id === SIN_TEMA) {
    await $.theme.clear()
    await update($, temaActual, () => SIN_TEMA)
    return true
  }
  const t = temasLeidos.get(id)
  if (!t) return false
  const oscuro = await paleta($, t.oscuro)
  const claro = await paleta($, t.claro)
  if (!oscuro || !claro) {
    const texto = `No he podido leer los colores de ${t.nombre} 😕`
    if (avisar) $.ui.toast(texto, { timeoutMs: 6000 })
    else $.ui.log(texto, { to: 'debug' })
    return false
  }
  const hecho = construirTema(t.nombre, oscuro, claro)
  if (hecho.colores === undefined) {
    const texto = `La app no pintaría ${t.nombre}: ${hecho.aviso}`
    if (avisar) $.ui.toast(texto, { timeoutMs: 10_000 })
    else $.ui.log(texto, { to: 'debug' })
    return false
  }
  const r = await pintar($, hecho.colores, t.escena)
  if (!r.isDrawn) $.ui.log(`Tema ${t.nombre} sin pintar: ${r.reason}`, { to: 'debug' })
  await update($, temaActual, () => id)
  return true
}

async function elegirTema($: Motor, id: string) {
  if (!(await aplicarTema($, id, true))) return
  try {
    await $.store.set('tema', id)
  } catch {
    $.ui.toast('El tema se ve, pero no he podido guardarlo para la próxima vez 😕', { timeoutMs: 6000 })
  }
}

// Al empezar cualquier sesión de la app: el tema elegido (o, la primera vez,
// el de la terminal). Sin tema elegido no se llama a $.theme.clear(): borraría
// el de otro mod en cada arranque y recarga.
export async function ponerTemaGuardado($: Motor) {
  try {
    await cargarTemas($)
    const id = await temaElegido($)
    if (id === SIN_TEMA) await update($, temaActual, () => SIN_TEMA)
    else await aplicarTema($, id, false)
  } catch (error) {
    $.ui.log(`Tema: ${String(error)}`, { to: 'debug' })
  }
}

async function abrirTemas($: Motor) {
  await cargarTemas($)
  await $.ui.open({ id: PANEL_TEMAS, title: '🎨 Tema', columns: 30 })
}

// ── Acciones ────────────────────────────────────────────────────────────

async function leerModelo($: Motor) {
  try {
    const m = await $.session.model()
    if ((await read($, modelo)) !== m) await update($, modelo, () => m)
  } catch { /* sin modelo conocido */ }
}

// Clic derecho sobre un trozo seleccionado del chat.
const MENU = [
  { skill: 'flashcards', etiqueta: '🃏 Flashcards de esto', nota: 'Tarjetas para repasar' },
  { skill: 'explicar', etiqueta: '💡 Explícamelo', nota: 'Con ejemplos y sin prisa' },
  { skill: 'glosario', etiqueta: '📖 Al glosario', nota: 'Términos y definiciones' },
] as const

async function pedir($: Motor, skill: string, cita: string) {
  const nombre = nombreSkill(skill)
  const adjuntos = await adjuntosEnCuadro($)
  const texto = `/${nombre} «${cita}»${adjuntos ? `\n${adjuntos}` : ''}`
  const r = await $.prompt.fill({ text: texto, mode: 'replace' })
  if (!r.isFilled) $.ui.toast(`Escribe /${nombre} y el tema en el cuadro de abajo`, { timeoutMs: 5000 })
}

// La parte de la app (Gestor, puntero, PATH, latido) arranca una vez, la
// primera vez que la sesión se ve dentro de ~/Estudio: al empezar o, en un
// proceso de repuesto de la app, cuando ya tiene su carpeta. Al reclamarlo no
// llega ningún aviso (ni CwdChanged: medido), así que lo hace el primer dibujo
// de la franja o, como tarde, el primer mensaje, antes de cualquier orden.
let empezada = false
export const appEmpezada = () => empezada

export async function arrancarApp($: Motor) {
  if (empezada || !enApp()) return
  empezada = true
  await empezarApp($)
}

// Al empezar una sesión de la app dentro de ~/Estudio.
async function empezarApp($: Motor) {

  await $.command.register({ name: 'gestor', description: 'Abre el Gestor: reloj, pomodoro y skills de estudio' })
  await $.command.register({ name: 'dato', description: '@TEXTOS_DATO@' })

  await ponerRuta($).catch(error => $.ui.log(`PATH: ${String(error)}`, { to: 'debug' }))
  await apuntarSesion($)
  await update($, dato, () => Math.floor(Math.random() * DATOS.length))
  await leerReloj($)
  await cargarBotones($)
  await sincronizar($)
  await leerModelo($)

  // Un latido por segundo: pomodoro compartido, archivos de «Preguntar a
  // Claude», reloj, modelo, botones y dato. Si uno tarda más de un segundo,
  // el siguiente no se solapa.
  let latidos = 0
  let ocupado = false
  latirActualizacion($, 0)
  $.clock.every(1000, () => {
    if (ocupado) return
    ocupado = true
    void (async () => {
      latidos += 1
      latirActualizacion($, latidos)
      await sincronizar($)
      await recogerColaApp($).catch(error => $.ui.log(`Cola: ${String(error)}`, { to: 'debug' }))
      const t = await $.clock.now()
      const p = await read($, pomodoro)
      if (p.corriendo) {
        await update($, ahora, () => t)
        if (t >= p.finEn) await terminarFase($)
      }
      if (latidos % 15 === 0) {
        await leerReloj($)
        await leerModelo($)
        await latirSesion($)
      }
      if (latidos % 4 === 0) await cargarBotones($)
      if (latidos % (DATO_CADA_MS / 1000) === 0) await otroDato($)
    })()
      .catch(error => $.ui.log(`Latido: ${String(error)}`, { to: 'debug' }))
      .finally(() => { ocupado = false })
  })

  void abrirPanel($).catch(() => undefined)
  void $.prompt.suggest({ text: '@TEXTOS_SUGERENCIA@ @ESTUDIO_EMOJI@' }).catch(() => undefined)
}

// Al terminar cada respuesta: campanita si ha sido larga.
export function terminarTurnoApp($: Motor, e: { agentId?: string; isAborted: boolean; durationMs: number }) {
  if (e.agentId === undefined && !e.isAborted && e.durationMs >= RESPUESTA_LARGA_MS) void sonar($)
}

// ── Franja encima del cuadro: pomodoro (si corre) y dato curioso ───────
// null: que la pinte otro (hay una encuesta).
export async function franjaApp($: Motor, e: RenderInput<'AbovePrompt'>): Promise<RenderElement | null> {
  if (e.props.hasSurvey) return null
  const { Box, Text, Button } = $.ui.resolve(e)
  const i = await read($, dato)
  const p = await read($, pomodoro)
  const tiempo = p.corriendo ? mmss(restante(p, await read($, ahora))) : ''
  // ↻ antes del dato y el pomodoro al fondo a la derecha, en un hueco de ancho
  // fijo que está siempre (vacío si no corre): al arrancarlo o cambiar el dato,
  // nada se mueve ni se parte. Un dato largo ocupa hasta cuatro líneas y lo
  // demás queda centrado en vertical. El botón del Gestor va junto al modelo.
  return (
    <Box flexDirection="row" gap={1} alignItems="center">
      <Box key="izquierda" flexDirection="row" gap={1} flexGrow={1} flexShrink={1} alignItems="center">
        <Button key="otro-dato" plain label="↻" onPress={() => otroDato($)} />
        <Text color="subtle" wrap="wrap" maxLines={4}>{DATOS[i % DATOS.length]}</Text>
      </Box>
      <Box key="pomodoro" width={ANCHO_POMODORO} flexShrink={0} justifyContent="flex-end">
        <Text bold tabular wrap="truncate-end" color={p.fase === 'estudio' ? 'warning' : 'success'}>
          {tiempo !== '' ? `${p.fase === 'estudio' ? '🍅' : '🌿'} ${tiempo}` : ''}
        </Text>
      </Box>
    </Box>
  )
}

// ── Panel del Gestor ───────────────────────────────────────────────────
export async function gestorApp($: Motor, e: RenderInput<'Pane'>): Promise<RenderElement> {
  const { Box, Text, Button, Progress } = $.ui.resolve(e)
  const escritorio = e.surface === 'desktop'
  const r = await read($, reloj)
  const p = await read($, pomodoro)
  const tm = await read($, tiempos)
  const quedan = restante(p, await read($, ahora))
  const total = tm[p.fase] * MIN
  const hechos = await read($, hechosHoy)
  const tomates = hechos > 0 ? '🍅'.repeat(Math.min(hechos, 6)) + (hechos > 6 ? ` ×${hechos}` : '') : ''
  const titulo = p.fase === 'estudio' ? '🍅 Estudio' : '🌿 Descanso'
  const estado = p.corriendo ? '' : (quedan === total ? ' · listo' : ' · en pausa')
  const tiempo = mmss(quedan)
  const colorFase = p.fase === 'estudio' ? 'warning' : 'success'
  const grande = escritorio ? { size: 'title', tabular: true } as const : {}
  const controles = p.corriendo
    ? <Button key="pausa" label="⏸ Pausa" onPress={() => pausar($)} />
    : <Button key="empezar" variant="primary" label="▶ Empezar" onPress={() => empezar($)} />

  // Minimizado (ventanita flotante de la app): solo lo esencial.
  if (e.props.placement === 'widget') {
    return (
      <Box flexDirection="column">
        <Text color="subtle">{r.hora} · {titulo}</Text>
        <Text bold color={colorFase} {...grande}>{tiempo}</Text>
        {controles}
      </Box>
    )
  }

  const m = nombreModelo(await read($, modelo))
  const lista = await read($, botonesPanel)
  const mas = await read($, masAbierto)

  return (
    <Box flexDirection="column" paddingX={1} gap={1}>
      <Box flexDirection="row" gap={1}>
        <Text><Text bold color="warning">{r.hora}</Text><Text color="subtle">  {r.fecha}</Text></Text>
        <Button key="tema" plain label="🎨" onPress={() => abrirTemas($)} />
      </Box>
      {await filaActualizacion($, e)}

      <Box flexDirection="column">
        <Text bold>{titulo}<Text color="subtle">{estado}</Text>  {tomates}</Text>
        <Text bold color={colorFase} {...grande}>{tiempo}</Text>
        <Progress label={titulo} value={total > 0 ? 1 - quedan / total : 0} valueText={tiempo} color={colorFase} />
        <Box flexDirection="row" gap={1} flexWrap="wrap">
          {controles}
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
          {lista.filter(b => b.sitio === 'vista').map(b => (
            <Button key={`skill-${b.comando}`} label={b.etiqueta} onPress={() => usarSkill($, b.comando)} />
          ))}
          <Button key="skills-mas" plain label={mas ? '➖ Menos' : '➕ Más'} onPress={() => update($, masAbierto, v => !v)} />
          {mas && lista.filter(b => b.sitio === 'mas').map(b => (
            <Button key={`skill-${b.comando}`} label={b.etiqueta} onPress={() => usarSkill($, b.comando)} />
          ))}
        </Box>
      </Box>

      <Box flexDirection="column">
        <Text bold>Modelo <Text color="subtle">· ahora {m}</Text></Text>
        <Text color="subtle" wrap="wrap">Modelo y esfuerzo se cambian en el selector de la app, junto al cuadro de escribir.</Text>
      </Box>
    </Box>
  )
}

// ── Registro ────────────────────────────────────────────────────────────

// Donde se admiten las skills y el estilo del Estudio: la terminal del Estudio
// y las sesiones de la app dentro de ~/Estudio. En el resto (otras sesiones de
// la app, el Claude Code de terminal de la persona), fuera.
const conEstudio = () => entorno.modo === 'terminal' || enApp()

// Los hooks que solo tiene la app (los compartidos los reparte register.tsx).

export function registrarApp(on: On) {
  // Qué se decidió con termstudy-estudio al cargarlo en esta sesión.
  let estudioJuzgado: 'admitido' | 'provisional' | 'rechazado' | undefined

  // Las skills y el estilo del Estudio, solo donde toca (conEstudio). En un
  // proceso de repuesto aún no se sabe la carpeta: se admite, y la segunda capa
  // (abajo) lo esconde y niega sus skills si resulta ser fuera de ~/Estudio.
  on('plugin.register', async ($, e, next) => {
    if (e.name !== PLUGIN_SKILLS) return next(e)
    await situar($)
    if (entorno.provisional) {
      estudioJuzgado = 'provisional'
      return next(e)
    }
    if (!conEstudio()) {
      estudioJuzgado = 'rechazado'
      return { refuse: 'TermStudy: solo en las sesiones de la carpeta Estudio' }
    }
    estudioJuzgado = 'admitido'
    return next(e)
  }).catch(($, e, next) => {
    if (next.called) return next(e)
    return e.name === PLUGIN_SKILLS ? { refuse: 'TermStudy: no se ha podido comprobar la carpeta' } : next(e)
  })

  // Segunda capa, por si termstudy-estudio se registró antes que este mod:
  // fuera de ~/Estudio, sus comandos no salen en el menú…
  on('command.describe', async ($, e, next) => {
    const r = await next(e)
    if (e.provider.plugin !== PLUGIN_SKILLS) return r
    await situar($)
    return conEstudio() ? r : { ...r, isHidden: true }
  })

  // …y el modelo no puede usar sus skills: con el prefijo, nunca; por el nombre
  // corto, solo si no hay otra (de la persona) que se llame igual.
  const skillDe = (input: unknown) => (esObjeto(input) && typeof input.skill === 'string' ? input.skill : '')
  const conPrefijo = (skill: string) => skill.startsWith(`${PLUGIN_SKILLS}:`)
  on('tool.check', { tool: 'Skill' }, async ($, e, next) => {
    await situar($)
    if (conEstudio() || estudioJuzgado === 'rechazado') return next(e)
    const skill = skillDe(e.input)
    let delEstudio = conPrefijo(skill)
    if (!delEstudio) {
      const comandos = await $.command.list()
      const nombre = corto(skill)
      const suyo = comandos.some(c => c.plugin === PLUGIN_SKILLS && corto(c.name) === nombre)
      const ajeno = comandos.some(c => c.plugin !== PLUGIN_SKILLS && corto(c.name) === nombre)
      delEstudio = suyo && !ajeno
    }
    if (delEstudio) {
      return { decision: 'deny', reason: 'Esta skill es del Estudio: solo se usa en las sesiones de la carpeta Estudio.' }
    }
    return next(e)
  }).catch(($, e, next) => (!conEstudio() && conPrefijo(skillDe(e.input)) ? { decision: 'deny' } : next(e)))

  // …ni escrita entera en el cuadro (un comando escondido sigue funcionando así):
  // fuera, su texto es un aviso…
  const SOLO_ESTUDIO = 'Esta skill es del Estudio: solo se usa en las sesiones de la carpeta Estudio. ' +
    'Díselo a la persona y no hagas nada más con ella.'
  on('skill.prompt', async ($, e, next) => {
    if (e.pluginName !== PLUGIN_SKILLS) return next(e)
    await situar($)
    return conEstudio() ? next(e) : { text: SOLO_ESTUDIO }
  }).catch(($, e, next) => {
    if (next.called) return next(e)
    return e.pluginName === PLUGIN_SKILLS && !conEstudio() ? { text: SOLO_ESTUDIO } : next(e)
  })

  // …y el modelo no las ve en su lista de skills.
  on('prompt.attachment', { type: 'skill_listing' }, async ($, e, next) => {
    await situar($)
    if (conEstudio()) return next(e)
    const text = e.text.split('\n').filter(l => !l.includes(`${PLUGIN_SKILLS}:`)).join('\n')
    return next({ ...e, text })
  })

  // Estilo, idioma y verbos del Estudio (lo que en la terminal da su
  // settings.json), solo en la lectura de todos los ajustes juntos.
  on('settings.read', async ($, e, next) => {
    const r = await next(e)
    if (e.source !== undefined || r.deny !== undefined) return r
    await situar($)
    return enApp() ? { value: ajustesDelEstudio(r.value) } : r
  })

  // La persona del Estudio (variante app de claude/CLAUDE.md), al final.
  on('prompt.compose', async ($, e, next) => {
    const r = await next(e)
    await situar($)
    await arrancarApp($).catch(error => $.ui.log(`Arranque: ${String(error)}`, { to: 'debug' }))
    if (!enApp() || PERSONA === '' || e.traits.includes('bare')) return r
    return { sections: [...r.sections, { id: 'termstudy:persona', text: PERSONA, scope: 'session' as const }] }
  })

  // ── Al pie del cuadro, junto al modelo: [👾 Gestor] [🎨] ────────────────
  // 🎨 en todas las sesiones de la app (el tema es de toda la app); el botón
  // del Gestor, siempre a la vista en las del Estudio, para que nada aparezca
  // ni se mueva. (El pomodoro va en la franja: aquí la app pinta los botones
  // antes que los textos, y como botón salía pequeño y sin color.)
  on('ui.render', { component: 'SessionMode' }, async ($, e, next) => {
    await situar($)
    if (entorno.modo !== 'app' || e.surface !== 'desktop') return next(e)
    const { Box, Button, Text } = $.ui.resolve(e)
    // El texto de los botones, a tamaño normal: el del pie es pequeño.
    return (
      <Box flexDirection="row" gap={1}>
        {enApp() && (
          <Button key="abrir-gestor" variant="secondary" label={TITULO} onPress={() => abrirPanel($)}>
            <Text size="body">{TITULO}</Text>
          </Button>
        )}
        <Button key="tema" plain label="Tema" onPress={() => abrirTemas($)}>
          <Text size="body">🎨</Text>
        </Button>
        {await next(e)}
      </Box>
    )
  })

  // ── Panel 🎨 Tema (en cualquier sesión de la app) ──────────────────────
  on('ui.render', { component: 'Pane', requestId: PANEL_TEMAS }, async ($, e, next) => {
    await situar($)
    if (entorno.modo !== 'app' || e.surface !== 'desktop') return next(e)
    const { Box, Text, Button } = $.ui.resolve(e)
    const lista = await read($, temas)
    const actual = await read($, temaActual)
    return (
      <Box flexDirection="column" paddingX={1} gap={1}>
        <Text color="subtle" wrap="wrap">El tema es de toda la app.</Text>
        <Box flexDirection="column">
          {lista.map(t => (
            <Button key={`tema-${t.id}`} label={t.nombre} variant={actual === t.id ? 'primary' : 'secondary'}
              onPress={() => elegirTema($, t.id)} />
          ))}
          <Button key="tema-ninguno" label="✖ Sin tema" variant={actual === SIN_TEMA ? 'primary' : 'secondary'}
            onPress={() => elegirTema($, SIN_TEMA)} />
        </Box>
      </Box>
    )
  })

  // ── La escena de fondo del tema elegido, si la lleva ───────────────────
  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') return next(e)
    const escena = escenaDe(e.props.scene)
    if (escena === undefined) return next(e)
    const { Svg } = $.ui.resolve(e)
    return <Svg source={escena.svg} alt={escena.alt} isInteractive />
  })

  // ── Clic derecho sobre lo seleccionado en el chat ──────────────────────
  on('ui.render', { component: 'ContextMenu' }, async ($, e, next) => {
    await situar($)
    if (!enApp()) return next(e)
    const texto = (e.props.selection?.text ?? '').replace(/\s+/g, ' ').trim()
    if (texto === '') return next(e)
    const hay = skillsConocidas()
    const filas = MENU.filter(m => hay === null || hay.has(m.skill))
    if (filas.length === 0) return next(e)
    const cita = texto.length > LARGO_CITA ? `${texto.slice(0, LARGO_CITA)}…` : texto
    const { Box, Button, Text } = $.ui.resolve(e)
    return (
      <Box flexDirection="column">
        {filas.map(m => (
          <Button key={`menu-${m.skill}`} onPress={() => pedir($, m.skill, cita)}>
            {m.etiqueta} <Text dimColor>{m.nota}</Text>
          </Button>
        ))}
      </Box>
    )
  })


}
