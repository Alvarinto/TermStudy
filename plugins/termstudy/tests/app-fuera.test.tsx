// La app de escritorio en una sesión fuera de ~/Estudio: solo el tema; ni el
// Gestor, ni la persona, ni las skills del Estudio, y lo de la persona, suyo.
import { expect, test } from 'claude-code/testing'

import { COMPONER, ENTORNOS, HOME, motor, PIE, puesto, registro, skill, escrito } from './comun'

const ESTUDIO = 'termstudy-estudio'

test('fuera de ~/Estudio no toca el prompt ni deja usar las skills del Estudio', async ($, on) => {
  const cwd = `${HOME}/Proyectos/web`
  // Como si termstudy-estudio se hubiera colado (la segunda capa), con una skill
  // de la persona que se llama como una del Estudio.
  const comandos = [skill('test', ESTUDIO), skill('resumir', ESTUDIO), skill('test')]
  motor(on, { cwd, entorno: ENTORNOS.app, comandos })
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })

  const { sections } = await $.prompt.compose(COMPONER)
  expect(sections.map(s => s.id)).toEqual(['lean_body'])

  const decision = async (nombre: string) =>
    (await $.tool.check({ tool: 'Skill', input: { skill: nombre } })).decision
  expect(await decision('termstudy-estudio:resumir')).toBe('deny')
  expect(await decision('resumir')).toBe('deny')
  expect(await decision('test')).toBe('allow')
  expect(await decision('mi-skill')).toBe('allow')

  // Sus comandos no salen en el menú de /.
  const menu = await $.command.describe({
    command: `${ESTUDIO}:resumir`, description: 'resumir', isHidden: false, immediate: false,
    provider: { plugin: ESTUDIO, tier: 'user' },
  })
  expect(menu.isHidden).toBe(true)

  // /dato y /gestor de la persona siguen siendo suyos.
  expect((await $.command.run(escrito('dato'))).text).toBe('el de la persona')
  expect((await $.command.run(escrito('gestor'))).text).toBe('el de la persona')

  // El tema es de toda la app: 🎨 junto al modelo también aquí; el Gestor, no.
  const pie = await $.ui.mount({ ...PIE, surface: 'desktop' })
  expect(await pie.find({ key: 'tema' })).toBeDefined()
  expect(await pie.find({ key: 'abrir-gestor' })).toBeUndefined()
  await pie.unmount()

  expect(puesto).toEqual({})
  expect(registro).toEqual([])
})
