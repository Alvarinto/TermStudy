// ── TermStudy · actualizaciones en el Gestor (terminal y app) ───────────
// Todo lo hace ts-actualizar: mirar en GitHub (como mucho una vez al día), la
// ventanita con las novedades, instalar fuera de la sesión y reiniciar. Aquí
// solo se enseña cómo va, y solo si hay algo que decir. En Windows todavía no
// se actualiza desde el Estudio: no sale nada.

import { atom, read, update } from 'claude-code'
import type { RenderElement, RenderInput } from 'claude-code'

import type { GestorActualizacion } from '../types'
import { ejecutar, entorno, ESPERA_MAX_MS } from './comun'
import type { Motor } from './comun'

const NADA: GestorActualizacion = { nueva: '', situacion: '', sola: false }
const actualizacion = atom({ plugin: 'termstudy', key: 'actualizacion' } as const, NADA)

const EN_CURSO = ['mirando', 'bajando', 'instalando', 'volviendo', 'esperando']
const ESTADO_CADA_S = 60
const EN_CURSO_CADA_S = 5
const MIRAR_CADA_S = 3600

// La versión con la que empezó esta sesión: si cambia, falta estrenarla.
let alEmpezar = ''

const texto = (x: unknown) => (typeof x === 'string' ? x : '')

export async function leerActualizacion($: Motor) {
  if (entorno.windows) return
  try {
    const r = await ejecutar($, 'ts-actualizar', ['estado'], 10_000)
    if (r.exitCode !== 0) return
    const e = JSON.parse(r.stdout) as Record<string, unknown>
    const instalada = texto(e.instalada)
    const fase = texto(e.fase)
    if (alEmpezar === '') alEmpezar = instalada
    const nueva = typeof e.nueva === 'object' && e.nueva !== null
      ? texto((e.nueva as Record<string, unknown>).version) : ''
    const ahora: GestorActualizacion = {
      nueva,
      situacion: EN_CURSO.includes(fase) ? 'en-curso'
        : fase === 'a-medias' || fase === 'rota' ? 'a-medias'
          : instalada !== alEmpezar ? 'reiniciar' : '',
      sola: e.modo === 'solo',
    }
    const antes = await read($, actualizacion)
    if (JSON.stringify(antes) !== JSON.stringify(ahora)) await update($, actualizacion, () => ahora)
  } catch { /* se verá en la próxima */ }
}

async function mirar($: Motor) {
  if (entorno.windows) return
  await ejecutar($, 'ts-actualizar', ['mirar'], 30_000).catch(() => undefined)
  await leerActualizacion($)
}

// Al empezar y en cada latido (uno por segundo), sin hacer esperar a nadie.
let mirando = false
export function latirActualizacion($: Motor, latidos: number) {
  if (mirando) return
  void (async () => {
    const enCurso = (await read($, actualizacion)).situacion === 'en-curso'
    const tocaMirar = latidos % MIRAR_CADA_S === 0
    if (!tocaMirar && latidos % (enCurso ? EN_CURSO_CADA_S : ESTADO_CADA_S) !== 0) return
    mirando = true
    try {
      await (tocaMirar ? mirar($) : leerActualizacion($))
    } finally {
      mirando = false
    }
  })().catch(error => $.ui.log(`Actualizaciones: ${String(error)}`, { to: 'debug' }))
}

let abierta = false
async function abrirVentanita($: Motor) {
  if (abierta) return
  abierta = true
  try {
    const r = await ejecutar($, 'ts-actualizar', ['ventanita'], ESPERA_MAX_MS)
    if (r.exitCode !== 0) $.ui.toast(r.stderr.trim() || 'No he podido abrir la actualización 😕', { timeoutMs: 10_000 })
  } catch {
    $.ui.toast('No he podido abrir la actualización 😕', { timeoutMs: 5000 })
  } finally {
    abierta = false
  }
  await leerActualizacion($)
}

async function cambiarSola($: Motor) {
  const { sola } = await read($, actualizacion)
  const r = await ejecutar($, 'ts-actualizar', ['modo', sola ? 'aviso' : 'solo']).catch(() => undefined)
  await leerActualizacion($)
  if (r?.exitCode !== 0) {
    $.ui.toast('No he podido cambiarlo 😕', { timeoutMs: 5000 })
    return
  }
  $.ui.toast(sola
    ? '🔄 Te avisaré aquí cuando haya una versión nueva'
    : '🔄 Las versiones nuevas se instalarán solas al abrir el Estudio', { timeoutMs: 6000 })
}

// La fila del Gestor; null si no hay nada que decir.
export async function filaActualizacion($: Motor, e: RenderInput<'Pane'>): Promise<RenderElement | null> {
  const { Text, Button } = $.ui.resolve(e)
  const { nueva, situacion } = await read($, actualizacion)
  if (situacion === 'en-curso') {
    return <Text color="subtle" wrap="wrap">🔄 Actualizando… Puedes seguir estudiando.</Text>
  }
  if (situacion === 'a-medias') {
    return <Button key="actualizar" variant="primary" label="🔧 Arreglar la actualización" onPress={() => abrirVentanita($)} />
  }
  if (situacion === 'reiniciar') {
    return entorno.modo === 'app'
      ? <Text color="success" wrap="wrap">✅ Estudio actualizado: lo verás en las sesiones nuevas.</Text>
      : <Button key="estrenar" variant="primary" label="✅ Actualizado: reiniciar"
        onPress={() => ejecutar($, 'ts-reiniciar').catch(() => undefined)} />
  }
  if (nueva === '') return null
  return <Button key="actualizar" variant="primary" label={`🔄 Actualizar a la ${nueva}`} onPress={() => abrirVentanita($)} />
}

// En «➕ Más» de la terminal: que se instalen solas al abrir.
export async function botonSola($: Motor, e: RenderInput<'Pane'>): Promise<RenderElement | null> {
  if (entorno.windows) return null
  const { Button } = $.ui.resolve(e)
  const { sola } = await read($, actualizacion)
  return <Button key="actualizar-sola" plain label={`🔄 Actualizar solo: ${sola ? 'sí' : 'no'}`} onPress={() => cambiarSola($)} />
}
