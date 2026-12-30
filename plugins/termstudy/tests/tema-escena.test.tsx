// Los temas con dibujo de fondo (escenas.ts): se ponen al elegirlos, se quitan
// al elegir otro y, si la app no los admite, quedan al menos los colores.
import { expect, test } from 'claude-code/testing'
import type { On, ThemeSetArgs } from 'claude-code'

import { CEREZO } from '../hooks/escena-cerezo'
import { ENTORNOS, HOME, motor, TS } from './comun'

const CWD = `${HOME}/Proyectos/web`
const ESCENA = 'termstudy-cerezo-ginkgo'
const PANEL_TEMAS = {
  plugin: 'termstudy', component: 'Pane', requestId: 'temas', surface: 'desktop',
  props: {
    title: 'Tema', isFocused: false, bodyColumns: 30, placement: 'dock', scroll: { offset: 0, bodyRows: 30 }, view: {},
  },
} as const

const paleta = (fondo: string, texto: string, cero: string) => ({
  fondo, texto,
  ansi: [cero, '#b3301f', '#47701f', '#8a5a08', '#b5366c', '#7d459c', '#20706a', texto,
    '#85596b', '#d2452f', '#5c8a2c', '#a8700f', '#d14f88', '#975cb8', '#33877f', texto],
})
const tema = (id: string, escena?: string) => ({
  id, nombre: id, ...(escena === undefined ? {} : { escena }),
  paleta_oscuro: paleta('#22111d', '#fbe8ef', '#392032'),
  paleta_claro: paleta('#fce8ee', '#3a1626', '#f7d7e1'),
})

// La app con estos temas y el elegido en la terminal; devuelve lo que se le
// pide pintar. `rechaza`: lo que esa versión de la app no admite.
function app(on: On, elegido: string, rechaza: (e: ThemeSetArgs) => boolean = () => false) {
  const archivos = new Map([
    [`${TS}/datos/temas.json`, JSON.stringify([tema('liso'), tema('ginkgo', 'cerezo-ginkgo'), tema('raro', 'no-existe')])],
    [`${TS}/datos/tema`, elegido],
  ])
  const puestos: ThemeSetArgs[] = []
  const pedidos: ThemeSetArgs[] = []
  let quitados = 0
  motor(on, { cwd: CWD, entorno: ENTORNOS.app })
  on('fs.exists', (_, e) => ({ value: archivos.has(e.path) }))
  on('fs.read', (_, e) => {
    const texto = archivos.get(e.path)
    return texto === undefined ? { deny: `read ${e.path} failed: ENOENT` } : { value: texto }
  })
  on('theme.set', (_, e) => {
    pedidos.push(e)
    if (rechaza(e)) return { deny: 'theme.set: no admitido' }
    puestos.push(e)
    return { value: { isDrawn: true as const, requestId: 'backdrop' } }
  })
  on('theme.clear', () => {
    quitados++
    return { value: { isDrawn: false as const, reason: 'sin tema' } }
  })
  return { puestos, pedidos, quitados: () => quitados }
}

const EMPEZAR = { cwd: CWD, surface: 'desktop', isInteractive: true } as const

test('un tema con escena pone colores, fondo y tarjetas al empezar', async ($, on) => {
  const { puestos } = app(on, 'ginkgo')
  await $.session.start(EMPEZAR)
  expect(puestos.length).toBe(1)
  expect(puestos[0]?.backdrop?.scene).toBe(ESCENA)
  expect(puestos[0]?.colors).toBeDefined()
  expect(puestos[0]?.style?.AssistantMessage).toBeDefined()
})

test('al elegir otro tema se va el dibujo, y sin tema se quita todo', async ($, on) => {
  const { puestos, quitados } = app(on, 'ginkgo')
  await $.session.start(EMPEZAR)
  // El panel se llena al abrirlo desde el pie, como hace la persona.
  const panel = await $.ui.mount(PANEL_TEMAS)
  await panel.press({ key: 'tema-liso' })
  expect(Object.keys(puestos.at(-1) ?? {})).toEqual(['colors'])
  await panel.press({ key: 'tema-ginkgo' })
  expect(puestos.at(-1)?.backdrop?.scene).toBe(ESCENA)
  expect(quitados()).toBe(0)
  await panel.press({ key: 'tema-ninguno' })
  expect(quitados()).toBe(1)
  await panel.unmount()
})

test('una app que no admite tarjetas se queda con el fondo; sin fondos, con los colores', async ($, on) => {
  const { puestos, pedidos } = app(on, 'ginkgo', e => e.style !== undefined)
  await $.session.start(EMPEZAR)
  expect(pedidos.length).toBe(2)
  expect(Object.keys(puestos[0] ?? {}).sort()).toEqual(['backdrop', 'colors'])
})

test('una app que no admite fondos se queda con los colores', async ($, on) => {
  const { puestos, pedidos } = app(on, 'ginkgo', e => e.backdrop !== undefined)
  await $.session.start(EMPEZAR)
  expect(pedidos.length).toBe(3)
  expect(Object.keys(puestos[0] ?? {})).toEqual(['colors'])
})

test('una escena que esta versión no conoce no deja sin tema', async ($, on) => {
  const { puestos } = app(on, 'raro')
  await $.session.start(EMPEZAR)
  expect(puestos.length).toBe(1)
  expect(Object.keys(puestos[0] ?? {})).toEqual(['colors'])
})

test('dibuja su escena, que pasa el filtro del motor, y no la de otro mod', async ($, on) => {
  app(on, 'ginkgo')
  on('ui.render', { component: 'Backdrop' }, ($, e) => {
    const { Text } = $.ui.resolve(e)
    return <Text>de otro</Text>
  })
  await $.session.start(EMPEZAR)
  const fondo = (scene: string, surface: 'desktop' | 'mobile') => $.ui.mount({
    plugin: 'termstudy', component: 'Backdrop', surface,
    props: { scene, plugin: 'termstudy', glass: { blur: 18, opacity: 0.8 } },
  })
  for (const surface of ['desktop', 'mobile'] as const) {
    const suyo = await fondo(ESCENA, surface)
    expect((await suyo.find({ type: 'Svg' }))?.props.source).toBe(CEREZO)
    await suyo.unmount()
    for (const scene of ['cerezo-ginkgo', 'termstudy-otra', 'laguna']) {
      const ajeno = await fondo(scene, surface)
      expect(await ajeno.find({ type: 'Svg' })).toBeUndefined()
      expect((await ajeno.find({ type: 'Text' }))?.text).toBe('de otro')
      await ajeno.unmount()
    }
  }
})
