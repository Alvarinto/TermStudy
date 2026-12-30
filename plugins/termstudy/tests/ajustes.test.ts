// Lo que settings.read pone en las sesiones de la app dentro de ~/Estudio (el
// evento no se puede lanzar desde un test: se prueba la función).
import { expect, test } from 'claude-code/testing'

import { ajustesDelEstudio } from '../hooks/app'
import { ESTILO } from '../hooks/app-perfil'

test('los ajustes del Estudio pisan solo estilo, idioma y verbos', () => {
  const r = ajustesDelEstudio({ model: 'opus', outputStyle: 'el mío', permissions: { allow: ['Read'] } })
  expect(r.outputStyle).toBe(ESTILO)
  expect(r.model).toBe('opus')
  expect(r.permissions).toEqual({ allow: ['Read'] })
})
