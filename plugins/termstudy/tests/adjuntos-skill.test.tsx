// Pulsar un botón de skill no se lleva por delante lo adjuntado: se mira en el
// propio cuadro, así que lo ya enviado no vuelve.
import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

import { ENTORNOS, HOME, motor, PANEL } from './comun'

const PDF = `${HOME}/Estudio/Mates/Tema 1.pdf`
const OTRO = `${HOME}/Estudio/Mates/con "comillas".md`

// El cuadro de escribir, y el selector de archivos del 📎 (ts-dialogo).
function cuadro(on: On, elegidos: string[] = []) {
  const caja = { texto: '' }
  on('prompt.read', () => ({ value: { text: caja.texto, cursor: caja.texto.length } }))
  on('prompt.fill', (_, e) => {
    caja.texto = e.mode === 'append' ? caja.texto + e.text : e.text
    return { isFilled: true }
  })
  on('process.run', () => ({ value: { exitCode: 0, stdout: elegidos.map(r => `${r}\n`).join(''), stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }))
  on('ui.toast', () => ({ value: undefined }))
  return caja
}

test('en la terminal, 📎 y después una skill: quedan las dos cosas', async ($, on) => {
  const cwd = `${HOME}/Estudio/Mates`
  motor(on, { cwd, entorno: ENTORNOS.terminal })
  const caja = cuadro(on, [PDF, OTRO])
  await $.session.start({ cwd, surface: 'terminal', isInteractive: true })

  const gestor = await $.ui.mount({ ...PANEL, surface: 'terminal' })
  await gestor.press({ key: 'adjuntar' })
  const adjuntos = `Mira estos archivos:\n- "${PDF}"\n- "${HOME}/Estudio/Mates/con \\"comillas\\".md"\n`
  expect(caja.texto).toBe(adjuntos)

  await gestor.press({ key: 'skill-resumir' })
  expect(caja.texto).toBe(`/resumir ${adjuntos}`)
  // Cambiar de skill tampoco los pierde ni los repite.
  await gestor.press({ key: 'skill-test' })
  expect(caja.texto).toBe(`/test ${adjuntos}`)

  // Enviado el mensaje, el cuadro queda vacío y no se arrastran.
  caja.texto = ''
  await gestor.press({ key: 'skill-resumir' })
  expect(caja.texto).toBe('/resumir ')
  await gestor.unmount()
})

test('en la app, con el archivo que dejó ts-app escrito en el cuadro', async ($, on) => {
  const cwd = `${HOME}/Estudio/Mates`
  motor(on, { cwd, entorno: ENTORNOS.app })
  const caja = cuadro(on)
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  caja.texto = `Mira este archivo: "${PDF}"\nalgo que iba a preguntar`

  const gestor = await $.ui.mount({ ...PANEL, surface: 'desktop' })
  await gestor.press({ key: 'skill-resumir' })
  expect(caja.texto).toBe(`/termstudy-estudio:resumir Mira este archivo: "${PDF}"\n`)
  await gestor.unmount()
})
