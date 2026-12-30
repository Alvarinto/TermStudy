// «Preguntar a Claude» en la app: cada sesión del Estudio deja su puntero (con
// latido) y la apuntada pone en el cuadro los envíos que ts-app dejó en la cola
// de su asignatura, y los retira.
import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

import { ENTORNOS, HOME, motor, registro, TS } from './comun'

const ID = 'local_0593539b-ed1c-44c7-a85e-1dabf384de62'
const AHORA = Date.UTC(2026, 11, 15, 9)
const MATES = `${HOME}/Estudio/Mates`
const PUNTERO = `${TS}/datos/sesiones/Mates.txt`
const COLA = `${TS}/datos/adjuntar-app/Mates`
const APP = { ...ENTORNOS.app, CLAUDE_CODE_HOST_SESSION_ID: ID }

type Opciones = { lleno?: boolean; noSeRetira?: boolean; alRellenar?: () => void }

// El disco (en memoria) y el cuadro de la app. `alRellenar` corre mientras se
// rellena el cuadro (lo que ts-app dejaría entretanto).
function mundo(on: On, archivos: Map<string, string>, { lleno = true, noSeRetira = false, alRellenar = () => {} }: Opciones = {}) {
  const cuadro: string[] = []
  const avisos: string[] = []
  const escritas: string[] = []
  const dentro = (dir: string) => [...archivos.keys()].filter(r => r.startsWith(`${dir}/`) && !r.slice(dir.length + 1).includes('/'))
  on('fs.exists', (_, e) => ({ value: archivos.has(e.path) || dentro(e.path).length > 0 }))
  on('fs.read', (_, e) => {
    const texto = archivos.get(e.path)
    return texto === undefined ? { deny: `read ${e.path} failed: ENOENT` } : { value: texto }
  })
  on('fs.list', (_, e) => ({
    value: dentro(e.path).map(r => ({ name: r.slice(e.path.length + 1), kind: 'file' as const, size: 1, mtimeMs: 1, isLink: false })),
  }))
  on('fs.write', (_, e) => {
    archivos.set(e.path, e.text)
    escritas.push(e.path)
    return { value: undefined }
  })
  on('fs.rename', (_, e) => {
    const texto = archivos.get(e.from)
    if (texto === undefined) return { deny: `rename ${e.from} failed: ENOENT` }
    archivos.delete(e.from)
    archivos.set(e.to, texto)
    return { value: undefined }
  })
  on('fs.remove', (_, e) => {
    if (noSeRetira) return { deny: `remove ${e.path} failed: EACCES` }
    archivos.delete(e.path)
    return { value: undefined }
  })
  on('prompt.fill', (_, e) => {
    alRellenar()
    if (lleno) cuadro.push(e.text)
    return { isFilled: lleno }
  })
  on('ui.toast', (_, e) => {
    avisos.push(String(e.text))
    return { value: undefined }
  })
  return { cuadro, avisos, escritas }
}

const envio = (ms: number, ...rutas: string[]) => [`${COLA}/${ms}-4242.txt`, rutas.map(r => `${r}\n`).join('')] as const
const empezar = { cwd: MATES, surface: 'desktop', isInteractive: true } as const

test('al empezar deja su puntero, sin escribirlo nunca a medias', async ($, on) => {
  motor(on, { cwd: MATES, entorno: APP })
  const archivos = new Map<string, string>()
  const { escritas } = mundo(on, archivos)
  await $.session.start(empezar)
  expect(archivos.get(PUNTERO)).toBe(`${ID}\t${AHORA}\n`)
  // Se escribe un temporal y se mueve: el puntero no se escribe directamente.
  expect(escritas).not.toContain(PUNTERO)
  expect([...archivos.keys()].filter(r => r.endsWith('.tmp'))).toEqual([])
})

test('recoge los envíos frescos en orden, los retira y descarta los caducados', async ($, on) => {
  const { reloj } = motor(on, { cwd: MATES, entorno: APP })
  const archivos = new Map<string, string>([
    envio(AHORA - 1000, `${MATES}/Ejercicios "2".md`),
    envio(AHORA - 5000, `${MATES}/Tema 1.pdf`, `${MATES}/Tema 2.pdf`),
    envio(AHORA - 11 * 60_000, `${MATES}/viejo.pdf`),
    [`${COLA}/.123-1.txt.tmp`, `${MATES}/a medias.pdf\n`],
  ])
  const { cuadro, avisos } = mundo(on, archivos)
  await $.session.start(empezar)

  await reloj.advance(1000)
  expect(cuadro).toEqual([
    `Mira estos archivos:\n- "${MATES}/Tema 1.pdf"\n- "${MATES}/Tema 2.pdf"\n- "${MATES}/Ejercicios \\"2\\".md"\n`,
  ])
  expect(avisos.some(a => a.includes('Listo en el cuadro'))).toBe(true)
  // Lo puesto y lo caducado, retirado; el temporal de ts-app, intacto.
  expect([...archivos.keys()].filter(r => r.startsWith(COLA))).toEqual([`${COLA}/.123-1.txt.tmp`])

  // Lo que llega después, en el siguiente latido.
  archivos.set(...envio(reloj.now(), `${MATES}/otro.md`))
  await reloj.advance(1000)
  expect(cuadro.at(-1)).toBe(`Mira este archivo: "${MATES}/otro.md"\n`)
  expect(registro).toEqual([])
})

test('lo que ts-app deja mientras se rellena el cuadro, en el siguiente latido', async ($, on) => {
  const { reloj } = motor(on, { cwd: MATES, entorno: APP })
  const archivos = new Map<string, string>([envio(AHORA, `${MATES}/a.md`)])
  const { cuadro } = mundo(on, archivos, {
    alRellenar: () => { if (cuadro.length === 0) archivos.set(...envio(AHORA + 500, `${MATES}/b.md`)) },
  })
  await $.session.start(empezar)
  await reloj.advance(1000)
  expect(cuadro).toEqual([`Mira este archivo: "${MATES}/a.md"\n`])
  expect(archivos.has(`${COLA}/${AHORA + 500}-4242.txt`)).toBe(true)
  await reloj.advance(1000)
  expect(cuadro.at(-1)).toBe(`Mira este archivo: "${MATES}/b.md"\n`)
})

test('si el cuadro no lo admite, lo fresco espera y lo caducado se va', async ($, on) => {
  const { reloj } = motor(on, { cwd: MATES, entorno: APP })
  const archivos = new Map<string, string>([envio(AHORA, `${MATES}/a.md`), envio(AHORA - 20 * 60_000, `${MATES}/b.md`)])
  const { cuadro } = mundo(on, archivos, { lleno: false })
  await $.session.start(empezar)
  await reloj.advance(1000)
  expect(cuadro).toEqual([])
  expect([...archivos.keys()].filter(r => r.startsWith(COLA))).toEqual([`${COLA}/${AHORA}-4242.txt`])
})

test('si un envío puesto no se puede retirar, no se repite', async ($, on) => {
  const { reloj } = motor(on, { cwd: MATES, entorno: APP })
  const archivos = new Map<string, string>([envio(AHORA, `${MATES}/a.md`)])
  const { cuadro } = mundo(on, archivos, { noSeRetira: true })
  await $.session.start(empezar)
  await reloj.advance(3000)
  expect(cuadro).toEqual([`Mira este archivo: "${MATES}/a.md"\n`])
})

test('cada 15 s renueva su latido mientras el puntero es suyo', async ($, on) => {
  const { reloj } = motor(on, { cwd: MATES, entorno: APP })
  const archivos = new Map<string, string>()
  mundo(on, archivos)
  await $.session.start(empezar)
  await reloj.advance(15_000)
  expect(archivos.get(PUNTERO)).toBe(`${ID}\t${AHORA + 15_000}\n`)
  // Otra sesión de Mates empezó después: el puntero es suyo y no se pisa.
  archivos.set(PUNTERO, `local_otra\t${AHORA + 16_000}\n`)
  await reloj.advance(15_000)
  expect(archivos.get(PUNTERO)).toBe(`local_otra\t${AHORA + 16_000}\n`)
})

test('si el puntero es de otra sesión, no toca la cola', async ($, on) => {
  const { reloj } = motor(on, { cwd: MATES, entorno: APP })
  const archivos = new Map<string, string>([envio(AHORA, `${MATES}/a.md`)])
  const { cuadro } = mundo(on, archivos)
  await $.session.start(empezar)
  // Otra sesión de Mates empezó después: ts-app abrirá esa.
  archivos.set(PUNTERO, `local_otra\t${AHORA}\n`)
  await reloj.advance(2000)
  expect(cuadro).toEqual([])
  expect(archivos.has(`${COLA}/${AHORA}-4242.txt`)).toBe(true)
})

test('sin id de sesión de la app no apunta nada ni recoge la cola', async ($, on) => {
  const { reloj } = motor(on, { cwd: MATES, entorno: ENTORNOS.app })
  const archivos = new Map<string, string>([envio(AHORA, `${MATES}/a.md`)])
  const { cuadro } = mundo(on, archivos)
  await $.session.start(empezar)
  await reloj.advance(1000)
  expect(archivos.has(PUNTERO)).toBe(false)
  expect(cuadro).toEqual([])
})

test('en la carpeta Estudio, la cola es la general', async ($, on) => {
  const { reloj } = motor(on, { cwd: `${HOME}/Estudio`, entorno: APP })
  const general = `${TS}/datos/adjuntar-app/_general`
  const archivos = new Map<string, string>([[`${general}/${AHORA}-1.txt`, `${HOME}/Descargas/x.pdf\n`]])
  const { cuadro } = mundo(on, archivos)
  await $.session.start({ ...empezar, cwd: `${HOME}/Estudio` })
  expect(archivos.get(`${TS}/datos/sesiones/_general.txt`)).toBe(`${ID}\t${AHORA}\n`)
  await reloj.advance(1000)
  expect(cuadro).toEqual([`Mira este archivo: "${HOME}/Descargas/x.pdf"\n`])
})

test('fuera de la carpeta Estudio no deja puntero', async ($, on) => {
  const { reloj } = motor(on, { cwd: `${HOME}/Proyectos`, entorno: APP })
  const archivos = new Map<string, string>()
  mundo(on, archivos)
  await $.session.start({ ...empezar, cwd: `${HOME}/Proyectos` })
  await reloj.advance(1000)
  expect([...archivos.keys()].filter(r => r.includes('/sesiones/'))).toEqual([])
})
