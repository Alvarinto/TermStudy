// El botón de actualizar: solo si hay algo que decir, en la terminal y en la app.
import { expect, test } from 'claude-code/testing'

import { ENTORNOS, HOME, motor, PANEL, registro, TS } from './comun'

const ESTADO = {
  instalada: '0.6.0', canal: 'estable', modo: 'aviso', nueva: null as null | { version: string }, fase: '', version: '',
  mensaje: '',
}

for (const [nombre, surface] of [['terminal', 'terminal'], ['app', 'desktop']] as const) {
  test(`actualizar desde el Gestor (${nombre})`, async ($, on) => {
    const cwd = `${HOME}/Estudio/Mates`
    const { reloj } = motor(on, { cwd, entorno: ENTORNOS[nombre] })
    const estado = { ...ESTADO }
    const pedidas: string[] = []
    on('process.run', (_, e) => {
      let stdout = ''
      if (e.argv[0] === `${TS}/bin/ts-actualizar`) {
        const orden = e.argv.slice(1).join(' ')
        if (orden !== 'estado') pedidas.push(orden)
        if (orden === 'estado') stdout = JSON.stringify(estado)
        if (orden === 'ventanita') Object.assign(estado, { fase: 'bajando', version: '0.6.1' })
        if (orden.startsWith('modo ')) estado.modo = orden.slice(5)
      } else if (e.argv[0] === `${TS}/bin/ts-reiniciar`) pedidas.push('reiniciar')
      return { value: { exitCode: 0, stdout, stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
    })
    await $.session.start({ cwd, surface, isInteractive: true })
    await reloj.advance(1000)
    const ui = await $.ui.mount({ ...PANEL, surface })
    expect(pedidas).toEqual(['mirar'])
    expect(await ui.find({ key: 'actualizar' })).toBeUndefined()

    // Sale una versión: se ve en menos de un minuto.
    estado.nueva = { version: '0.6.1' }
    await reloj.advance(60_000)
    expect(await ui.find({ key: 'actualizar', text: /Actualizar a la 0\.6\.1/ })).toBeDefined()

    await ui.press({ key: 'actualizar' })
    expect(pedidas).toEqual(['mirar', 'ventanita'])
    expect(await ui.find({ type: 'Text', text: /Actualizando/ })).toBeDefined()
    expect(await ui.find({ key: 'actualizar' })).toBeUndefined()

    // Acaba: falta estrenarla (en la app, en las sesiones nuevas).
    Object.assign(estado, { fase: 'hecha', instalada: '0.6.1', nueva: null })
    await reloj.advance(5000)
    if (nombre === 'app') {
      expect(await ui.find({ type: 'Text', text: /sesiones nuevas/ })).toBeDefined()
    } else {
      expect(pedidas).not.toContain('reiniciar')   // nunca por su cuenta
      expect(await ui.find({ key: 'estrenar', text: /Reiniciar ahora/ })).toBeDefined()
      await ui.press({ key: 'estrenar' })
      expect(pedidas.at(-1)).toBe('reiniciar')
    }

    // Una que se cortó.
    estado.fase = 'a-medias'
    await reloj.advance(60_000)
    expect(await ui.find({ key: 'actualizar', text: /Arreglar/ })).toBeDefined()

    if (nombre === 'terminal') {
      await ui.press({ key: 'skills-mas' })
      await ui.press({ key: 'actualizar-sola' })
      expect(pedidas.at(-1)).toBe('modo solo')
      expect(await ui.find({ key: 'actualizar-sola', text: /sí/ })).toBeDefined()
    }
    await ui.unmount()
    expect(registro).toEqual([])
  })
}

test('en Windows todavía no sale nada', async ($, on) => {
  const casa = 'C:/Users/ana'
  const cwd = `${casa}/Estudio`
  const { reloj } = motor(on, {
    cwd, entorno: { OS: 'Windows_NT', USERPROFILE: casa, PATH: 'C:\\Windows', CLAUDE_CODE_ENTRYPOINT: 'claude-desktop' },
  })
  const pedidas: string[] = []
  on('process.run', (_, e) => {
    pedidas.push(e.argv.join(' '))
    return { value: { exitCode: 0, stdout: '', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  await $.session.start({ cwd, surface: 'desktop', isInteractive: true })
  await reloj.advance(61_000)
  const ui = await $.ui.mount({ ...PANEL, surface: 'desktop' })
  expect(await ui.find({ key: 'empezar' })).toBeDefined()
  expect(await ui.find({ key: 'actualizar' })).toBeUndefined()
  await ui.unmount()
  expect(pedidas.filter(p => p.includes('ts-actualizar'))).toEqual([])
})
