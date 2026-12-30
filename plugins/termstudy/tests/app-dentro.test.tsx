// La app de escritorio en una sesión dentro de ~/Estudio: el Estudio entero.
import { expect, test } from 'claude-code/testing'

import { COMPONER, ENTORNOS, FRANJA, HOME, motor, PANEL, PIE, puesto, registro, TS, escrito } from './comun'

test('en ~/Estudio pone la persona, el PATH y el Gestor de la app', async ($, on) => {
  const cwd = `${HOME}/Estudio/Mates`
  motor(on, { cwd, entorno: ENTORNOS.app })
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })

  const { sections } = await $.prompt.compose(COMPONER)
  expect(sections.at(-1)?.id).toBe('termstudy:persona')
  expect(sections[0]?.id).toBe('lean_body')

  const permiso = await $.tool.check({ tool: 'Skill', input: { skill: 'termstudy-estudio:resumir' } })
  expect(permiso.decision).toBe('allow')

  for (const surface of ['desktop', 'terminal'] as const) {
    const ui = await $.ui.mount({ ...PANEL, surface })
    expect(await ui.find({ type: 'Text', text: /selector de la app/ })).toBeDefined()
    expect(await ui.find({ key: 'modelo-haiku' })).toBeUndefined()
    expect(await ui.find({ key: 'adjuntar' })).toBeUndefined()
    expect(await ui.find({ key: 'empezar' })).toBeDefined()
    await ui.unmount()
  }

  // Junto al modelo: el botón del Gestor y 🎨.
  const pie = await $.ui.mount({ ...PIE, surface: 'desktop' })
  expect(await pie.find({ key: 'tema' })).toBeDefined()
  expect(await pie.find({ key: 'abrir-gestor' })).toBeDefined()
  await pie.unmount()

  // Al empezar el pomodoro, el tiempo sale en la franja, encima del cuadro.
  const gestor = await $.ui.mount({ ...PANEL, surface: 'desktop' })
  await gestor.press({ key: 'empezar' })
  await gestor.unmount()
  const franja = await $.ui.mount({ ...FRANJA, surface: 'desktop' })
  expect(await franja.find({ type: 'Text', text: /🍅 25:00/ })).toBeDefined()
  await franja.unmount()

  // /dato es del Gestor aquí.
  const dato = await $.command.run(escrito('dato'))
  expect(dato.text).not.toBe('el de la persona')

  expect(puesto.PATH).toBe(`${TS}/bin:/usr/bin`)
  expect(registro).toEqual([])
})

test('sin PATH conocido no deja la sesión solo con los programas del Estudio', async ($, on) => {
  const cwd = `${HOME}/Estudio`
  motor(on, { cwd, entorno: { HOME, CLAUDE_CODE_ENTRYPOINT: 'claude-desktop' } })
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })

  expect(puesto.PATH).toBeUndefined()
  expect(registro).toEqual([])
})
