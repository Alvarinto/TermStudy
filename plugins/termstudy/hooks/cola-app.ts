// ── TermStudy · «Preguntar a Claude» en la app de escritorio ─────────────
// ts-app (menú de aplicaciones, clic derecho de Dolphin y Nautilus) abre en la
// app la sesión de la asignatura: la que apunta datos/sesiones/<cola>.txt
// («<id>\t<ms>»), que deja aquí cada sesión del Estudio al empezar (gana la
// última que empezó en esa carpeta) y renueva cada 15 s mientras sigue
// apuntada; siempre con temporal y rename, para que ts-app nunca lo lea a
// medias. Si ese latido es reciente, ts-app deja los archivos en
// datos/adjuntar-app/<cola>/<ms>-<pid>.txt (un archivo por envío, una ruta por
// línea, que aparece entero de una vez) y solo la sesión apuntada, la que ts-app
// abre, los pone en el cuadro y retira cada envío que entró; si no (la app
// cerrada o la sesión parada), ts-app abre una sesión nueva con el texto ya en
// el cuadro y aquí no llega nada. Un envío de hace más de diez minutos se
// retira sin ponerlo.

import { entorno, LISTO_EN_CUADRO, leerTexto, textoAdjuntos } from './comun'
import type { Motor } from './comun'

export const CADUCA_MS = 10 * 60_000
// El id de la sesión en la app (CLAUDE_CODE_HOST_SESSION_ID), como lo valida ts-app.
const ID_SESION = /^local_[A-Za-z0-9-]{1,64}$/

// El de esta sesión, si se pudo apuntar.
let sesion = ''

const puntero = () => `${entorno.ts}/datos/sesiones/${entorno.nombreCola}.txt`
const cola = () => `${entorno.ts}/datos/adjuntar-app/${entorno.nombreCola}`

// La sesión que apunta el puntero ('' si no hay o no se entiende).
async function apuntada($: Motor): Promise<string> {
  return (await leerTexto($, puntero())).split('\t')[0]?.trim() ?? ''
}

// Con temporal y rename (un solo paso): ts-app nunca lo lee vacío ni a medias.
async function escribirPuntero($: Motor, id: string) {
  const temporal = `${puntero()}.${id}.tmp`
  await $.fs.write(temporal, `${id}\t${await $.clock.now()}\n`)
  await $.fs.rename(temporal, puntero())
}

// Al empezar una sesión del Estudio en la app: ts-app abrirá esta.
export async function apuntarSesion($: Motor) {
  const id = (await $.env.get('CLAUDE_CODE_HOST_SESSION_ID')) ?? ''
  if (!ID_SESION.test(id) || !entorno.nombreCola) return
  try {
    await escribirPuntero($, id)
    sesion = id
  } catch (error) {
    $.ui.log(`Puntero de la sesión: ${String(error)}`, { to: 'debug' })
  }
}

// Cada 15 s: «sigo aquí», si el puntero sigue siendo de esta sesión (si otra
// de la misma asignatura empezó después, el puntero es suyo).
export async function latirSesion($: Motor) {
  if (!sesion || (await apuntada($)) !== sesion) return
  try {
    await escribirPuntero($, sesion)
  } catch (error) {
    $.ui.log(`Latido de la sesión: ${String(error)}`, { to: 'debug' })
  }
}

// «<ms>-<pid>.txt» → su hora; null si no es un envío de ts-app (un temporal…).
function horaDe(nombre: string): number | null {
  const m = /^(\d{1,16})-\d+\.txt$/.exec(nombre)
  return m ? Number(m[1]) : null
}

// Envíos que entraron en el cuadro pero no se pudieron retirar: no se repiten.
const puestos = new Set<string>()

async function retirar($: Motor, ruta: string) {
  try {
    await $.fs.remove(ruta)
  } catch (error) {
    puestos.add(ruta)
    $.ui.log(`No he podido retirar ${ruta}: ${String(error)}`, { to: 'debug' })
  }
}

// En cada latido: lo que ts-app dejó para esta sesión, al cuadro.
export async function recogerColaApp($: Motor) {
  if (!sesion) return
  const carpeta = cola()
  if (!(await $.fs.exists(carpeta))) return
  if ((await apuntada($)) !== sesion) return
  const t = await $.clock.now()
  const envios = (await $.fs.list(carpeta))
    .filter(e => e.kind === 'file')
    .map(e => ({ ruta: `${carpeta}/${e.name}`, hora: horaDe(e.name) }))
    .filter((e): e is { ruta: string; hora: number } => e.hora !== null && !puestos.has(e.ruta))
    .sort((a, b) => a.hora - b.hora)
  const rutas: string[] = []
  const frescos: string[] = []
  for (const e of envios) {
    if (Math.abs(t - e.hora) > CADUCA_MS) {
      await retirar($, e.ruta)
      continue
    }
    const lineas = (await leerTexto($, e.ruta)).split('\n').map(l => l.trim()).filter(Boolean)
    rutas.push(...lineas)
    frescos.push(e.ruta)
  }
  if (!frescos.length) return
  if (rutas.length) {
    const r = await $.prompt.fill({ text: textoAdjuntos(rutas), mode: 'append' })
    if (!r.isFilled) return  // esperan al siguiente latido
    $.ui.toast(LISTO_EN_CUADRO, { timeoutMs: 6000 })
  }
  for (const ruta of frescos) await retirar($, ruta)
}
