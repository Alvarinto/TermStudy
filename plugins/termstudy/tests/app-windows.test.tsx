// La app en Windows: rutas con «\», sin distinguir mayúsculas, y el PATH con «;».
import { expect, test } from 'claude-code/testing'

import { COMPONER, motor, puesto, registro } from './comun'

const WINDOWS = {
  OS: 'Windows_NT', USERPROFILE: 'C:\\Users\\Ana', PATH: 'C:\\Windows', CLAUDE_CODE_ENTRYPOINT: 'claude-desktop',
}

test('en Windows reconoce ~/Estudio aunque cambien las mayúsculas', async ($, on) => {
  const cwd = 'c:\\users\\ana\\ESTUDIO\\Historia'
  motor(on, { cwd, entorno: WINDOWS })
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })

  const { sections } = await $.prompt.compose(COMPONER)
  expect(sections.at(-1)?.id).toBe('termstudy:persona')
  expect(puesto.PATH).toBe('C:\\Users\\Ana\\.local\\share\\termstudy\\bin;C:\\Windows;C:\\Users\\Ana\\.local\\share\\termstudy\\opt\\poppler\\bin')
  expect(registro).toEqual([])
})

test('en Windows, otra carpeta del mismo disco no es el Estudio', async ($, on) => {
  const cwd = 'C:\\Users\\Ana\\EstudioViejo'
  motor(on, { cwd, entorno: WINDOWS })
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })

  const { sections } = await $.prompt.compose(COMPONER)
  expect(sections.map(s => s.id)).toEqual(['lean_body'])
  expect(puesto).toEqual({})
})
