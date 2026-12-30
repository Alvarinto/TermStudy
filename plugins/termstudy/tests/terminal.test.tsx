// El Estudio de terminal: igual que antes (botones de modelo y esfuerzo) y sin
// nada de la app (ni persona ni tema por el mod).
import { expect, test } from 'claude-code/testing'

import { COMPONER, ENTORNOS, HOME, motor, PANEL, PIE, puesto, registro } from './comun'

test('en la terminal el Gestor es el de siempre y no toca el prompt', async ($, on) => {
  const cwd = `${HOME}/Estudio`
  motor(on, { cwd, entorno: ENTORNOS.terminal })
  await $.session.start({ cwd, surface: 'terminal', isInteractive: true })

  const { sections } = await $.prompt.compose(COMPONER)
  expect(sections.map(s => s.id)).toEqual(['lean_body'])
  const permiso = await $.tool.check({ tool: 'Skill', input: { skill: 'termstudy-estudio:resumir' } })
  expect(permiso.decision).toBe('allow')

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANEL, surface })
    expect(await ui.find({ key: 'modelo-haiku' })).toBeDefined()
    expect(await ui.find({ key: 'esfuerzo-medium' })).toBeDefined()
    expect(await ui.find({ key: 'adjuntar' })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /selector de la app/ })).toBeUndefined()
    await ui.unmount()
  }

  // El pie es el de Claude Code: el tema lo lleva el Estudio de terminal.
  const pie = await $.ui.mount({ ...PIE, surface: 'terminal' })
  expect(await pie.find({ key: 'tema' })).toBeUndefined()
  await pie.unmount()

  expect(puesto).toEqual({})
  expect(registro).toEqual([])
})
