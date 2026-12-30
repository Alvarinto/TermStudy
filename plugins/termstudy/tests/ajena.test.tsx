// El Claude Code de terminal de la persona (con ~/.claude, sin el Estudio):
// aunque esté en ~/Estudio, el mod no pone nada; solo deja fuera las skills.
import { expect, test } from 'claude-code/testing'

import { COMPONER, ENTORNOS, HOME, motor, PANEL, PIE, puesto, registro, escrito } from './comun'

test('en otro Claude Code el mod no hace nada', async ($, on) => {
  const cwd = `${HOME}/Estudio/Mates`
  motor(on, { cwd, entorno: ENTORNOS.ajena })
  await $.session.start({ cwd, surface: 'terminal', isInteractive: true })

  const { sections } = await $.prompt.compose(COMPONER)
  expect(sections.map(s => s.id)).toEqual(['lean_body'])
  const permiso = await $.tool.check({ tool: 'Skill', input: { skill: 'termstudy-estudio:resumir' } })
  expect(permiso.decision).toBe('deny')

  for (const surface of ['terminal', 'desktop'] as const) {
    const pie = await $.ui.mount({ ...PIE, surface })
    expect(await pie.find({ key: 'tema' })).toBeUndefined()
    await pie.unmount()
    const panel = await $.ui.mount({ ...PANEL, surface })
    expect(await panel.find({ key: 'empezar' })).toBeUndefined()
    await panel.unmount()
  }

  expect((await $.command.run(escrito('dato'))).text).toBe('el de la persona')
  expect(puesto).toEqual({})
  expect(registro).toEqual([])
})
