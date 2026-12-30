// Al terminar el turno se abren en el lector los apuntes nuevos, salvo las
// soluciones de los ejercicios.
import { expect, test } from 'claude-code/testing'

import { ENTORNOS, HOME, motor, TS } from './comun'

test('no abre solo las soluciones, vengan como vengan escritas', async ($, on) => {
  const cwd = `${HOME}/Estudio/Mates`
  motor(on, { cwd, entorno: ENTORNOS.terminal })
  const abiertos: string[] = []
  on('process.run', (_, e) => {
    if (e.argv[0] === `${TS}/bin/ts-leer`) abiertos.push(e.argv.at(-1) ?? '')
    return { value: { exitCode: 0, stdout: '', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  on('tool.call', () => ({ result: 'ok' }) as never)
  on('turn.complete', (_, e) => ({ text: e.answer }))
  await $.session.start({ cwd, surface: 'terminal', isInteractive: true })

  const ejercicios = `${cwd}/✨ Ejercicios - Derivadas.md`
  const otro = `${cwd}/Mis ✨ Soluciones.md`
  for (const file_path of [
    ejercicios,
    otro,
    `${cwd}/✨ Soluciones - Derivadas.md`,
    `${cwd}/✨\uFE0F soluciones - Integrales.md`,
    `${cwd}/✨ Soluciones - Límites.md`.normalize('NFD'),
    'C:\\Users\\ana\\Estudio\\Mates\\✨ Soluciones - Series.md',
  ]) {
    await $.tool.call({ tool: 'Write', file_path, content: 'x' } as never)
  }
  await $.turn.complete({ answer: '', reason: 'answer', isAborted: false, durationMs: 10 } as never)

  expect(abiertos).toEqual([ejercicios, otro])
})
