// Un proceso «de repuesto» de la app: arranca en una carpeta temporal
// (~/.claude/spares/…) y recibe la de la sesión al reclamarlo. El Gestor no da
// nada por decidido hasta entonces y arranca cuando la sesión resulta ser del
// Estudio.
import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

import { COMPONER, ENTORNOS, FRANJA, HOME, motor, PANEL, PIE, puesto, TS } from './comun'

const ID = 'local_c85ae0b7-03be-47e2-a1f8-5a99c561946f'
const APP = { ...ENTORNOS.app, CLAUDE_CODE_HOST_SESSION_ID: ID }
const REPUESTO = `${HOME}/.claude/spares/spare-R2XcAx`
const MATES = `${HOME}/Estudio/Mates`
const PUNTERO = `${TS}/datos/sesiones/Mates.txt`

// Un disco en memoria (solo lo que toca el arranque del Gestor) y el aviso de
// cambio de carpeta, que el motor da por hecho.
function disco(on: On) {
  const archivos = new Map<string, string>()
  on('classic.CwdChanged', () => ({}))
  on('fs.exists', (_, e) => ({ value: archivos.has(e.path) }))
  on('fs.read', (_, e) => {
    const texto = archivos.get(e.path)
    return texto === undefined ? { deny: `read ${e.path} failed: ENOENT` } : { value: texto }
  })
  on('fs.write', (_, e) => {
    archivos.set(e.path, e.text)
    return { value: undefined }
  })
  on('fs.rename', (_, e) => {
    const texto = archivos.get(e.from)
    if (texto === undefined) return { deny: `rename ${e.from} failed: ENOENT` }
    archivos.delete(e.from)
    archivos.set(e.to, texto)
    return { value: undefined }
  })
  return archivos
}

test('en el repuesto no arranca nada; al recibir una carpeta del Estudio, sí', async ($, on) => {
  let cwd = REPUESTO
  motor(on, { cwd: () => cwd, raiz: () => cwd, entorno: APP })
  const archivos = disco(on)
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  expect(puesto.PATH).toBeUndefined()
  expect(archivos.has(PUNTERO)).toBe(false)

  cwd = MATES
  await $.classic.CwdChanged({ old_cwd: REPUESTO, new_cwd: MATES })
  expect(puesto.PATH).toBe(`${TS}/bin:/usr/bin`)
  expect(archivos.get(PUNTERO)?.startsWith(`${ID}\t`)).toBe(true)
  const { sections } = await $.prompt.compose(COMPONER)
  expect(sections.at(-1)?.id).toBe('termstudy:persona')
  const permiso = await $.tool.check({ tool: 'Skill', input: { skill: 'termstudy-estudio:resumir' } })
  expect(permiso.decision).toBe('allow')
})

test('si no llega el cambio de carpeta, arranca al dibujar la franja', async ($, on) => {
  let cwd = REPUESTO
  const { reloj } = motor(on, { cwd: () => cwd, raiz: () => cwd, entorno: APP })
  const archivos = disco(on)
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  cwd = `${HOME}/Estudio`

  const franja = await $.ui.mount({ ...FRANJA, surface: 'desktop' })
  await franja.unmount()
  await reloj.settle()
  expect(puesto.PATH).toBe(`${TS}/bin:/usr/bin`)
  expect(archivos.get(`${TS}/datos/sesiones/_general.txt`)?.startsWith(`${ID}\t`)).toBe(true)
})

test('si tampoco hay dibujo, arranca con el primer mensaje', async ($, on) => {
  let cwd = REPUESTO
  motor(on, { cwd: () => cwd, raiz: () => cwd, entorno: APP })
  const archivos = disco(on)
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  cwd = MATES
  await $.prompt.compose(COMPONER)
  expect(puesto.PATH).toBe(`${TS}/bin:/usr/bin`)
  expect(archivos.get(PUNTERO)?.startsWith(`${ID}\t`)).toBe(true)
})

test('un repuesto que resulta ser de fuera del Estudio se queda fuera', async ($, on) => {
  let cwd = REPUESTO
  motor(on, { cwd: () => cwd, raiz: () => cwd, entorno: APP })
  disco(on)
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  cwd = `${HOME}/Documentos`
  await $.classic.CwdChanged({ old_cwd: REPUESTO, new_cwd: cwd })

  expect(puesto.PATH).toBeUndefined()
  const { sections } = await $.prompt.compose(COMPONER)
  expect(sections.some(s => s.id === 'termstudy:persona')).toBe(false)
  const permiso = await $.tool.check({ tool: 'Skill', input: { skill: 'termstudy-estudio:resumir' } })
  expect(permiso.decision).toBe('deny')
})

// ── La raíz manda: un `cd` del shell no cambia de asignatura ni de cola ──

test('en la app, un cd del shell no cambia la cola ni el puntero', async ($, on) => {
  let cwd = `${HOME}/Estudio`
  const { reloj } = motor(on, { cwd: () => cwd, raiz: `${HOME}/Estudio`, entorno: APP })
  const archivos = disco(on)
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  cwd = MATES
  await $.classic.CwdChanged({ old_cwd: `${HOME}/Estudio`, new_cwd: MATES })
  await reloj.advance(15_000)
  expect(archivos.get(`${TS}/datos/sesiones/_general.txt`)).toBe(`${ID}\t${reloj.now()}\n`)
  expect(archivos.has(PUNTERO)).toBe(false)
})

test('en la app, una sesión de fuera no entra en el Estudio con un cd', async ($, on) => {
  let cwd = `${HOME}/Documentos`
  motor(on, { cwd: () => cwd, raiz: `${HOME}/Documentos`, entorno: APP })
  const archivos = disco(on)
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  cwd = MATES
  await $.classic.CwdChanged({ old_cwd: `${HOME}/Documentos`, new_cwd: MATES })
  expect(puesto.PATH).toBeUndefined()
  expect(archivos.has(PUNTERO)).toBe(false)
})

test('en la terminal, un cd en General no la convierte en una asignatura', async ($, on) => {
  let cwd = `${HOME}/Estudio`
  motor(on, { cwd: () => cwd, raiz: `${HOME}/Estudio`, entorno: ENTORNOS.terminal })
  disco(on)
  await $.session.start({ cwd, surface: 'terminal', isInteractive: true })
  cwd = MATES
  await $.classic.CwdChanged({ old_cwd: `${HOME}/Estudio`, new_cwd: MATES })
  const ui = await $.ui.mount({ ...PANEL, surface: 'terminal' })
  expect(await ui.find({ key: 'quitar-asignatura' })).toBeUndefined()
  await ui.unmount()
})

test('lo dibujado durante el repuesto se repinta al llegar la carpeta', async ($, on) => {
  let raiz = REPUESTO
  motor(on, { cwd: () => raiz, raiz: () => raiz, entorno: APP })
  disco(on)
  await $.session.start({ cwd: raiz, surface: 'desktop', isInteractive: true })
  const pie = await $.ui.mount({ ...PIE, surface: 'desktop' })
  expect(await pie.find({ key: 'abrir-gestor' })).toBeUndefined()
  raiz = MATES
  await $.classic.CwdChanged({ old_cwd: REPUESTO, new_cwd: MATES })
  expect(await pie.find({ key: 'abrir-gestor' })).toBeDefined()
  await pie.unmount()
})

// ── Fuera del Estudio, sus skills no se usan ni se ven ──

const SKILL = {
  skill: 'resumir', text: 'Resume esto', frontmatter: {}, source: 'plugin', pluginName: 'termstudy-estudio',
} as const
const LISTA = {
  type: 'skill_listing', origin: { kind: 'engine' },
  text: '- termstudy-estudio:resumir: Resume apuntes\n- commit: Hace un commit',
} as const

test('fuera del Estudio, la skill escrita entera es solo un aviso y no sale en la lista', async ($, on) => {
  let raiz = REPUESTO
  motor(on, { cwd: () => raiz, raiz: () => raiz, entorno: APP })
  disco(on)
  on('skill.prompt', (_, e) => ({ text: e.text }))
  on('prompt.attachment', (_, e) => ({ text: e.text }))
  await $.session.start({ cwd: raiz, surface: 'desktop', isInteractive: true })
  raiz = `${HOME}/Documentos`
  await $.classic.CwdChanged({ old_cwd: REPUESTO, new_cwd: raiz })

  expect((await $.skill.prompt(SKILL)).text).toMatch(/solo se usa en las sesiones de la carpeta Estudio/)
  expect((await $.prompt.attachment(LISTA)).text).toBe('- commit: Hace un commit')
})

test('dentro del Estudio, la skill y la lista no cambian', async ($, on) => {
  motor(on, { cwd: MATES, entorno: APP })
  disco(on)
  on('skill.prompt', (_, e) => ({ text: e.text }))
  on('prompt.attachment', (_, e) => ({ text: e.text }))
  await $.session.start({ cwd: MATES, surface: 'desktop', isInteractive: true })

  expect((await $.skill.prompt(SKILL)).text).toBe('Resume esto')
  expect((await $.prompt.attachment(LISTA)).text).toBe(LISTA.text)
})
