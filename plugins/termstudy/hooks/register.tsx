// ── TermStudy · Gestor, mod de Claude Code ─────────────────────────────
// Un mismo mod para las dos superficies del Estudio:
// - terminal (terminal.tsx): panel con reloj, pomodoro (compartido entre
//   pestañas), botones de skills, conversación, modelo y esfuerzo; franja con
//   un dato curioso; indicador ⏳/✅ en la pestaña; los apuntes que crea
//   Claude se abren solos en el lector; «Preguntar a Claude»; campanita; ❓
//   ayuda, 🎨 temas y 🔧 Botones; próximo examen si se eligió al instalar.
// - app de escritorio de Claude (app.tsx): en todas sus sesiones, el tema y
//   🎨 junto al modelo; en las de ~/Estudio, Gestor (y su botón junto al
//   modelo), franja con el dato y el pomodoro, clic derecho, skills y estilo
//   del Estudio y su persona.
// Lo común (entorno, pomodoro, reloj, botones…) está en comun.ts. La protección
// de los apuntes de la app (permisos, copias, nada entre sesiones) está en
// proteccion.ts.

import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import {
  appEmpezada, arrancarApp, enApp, franjaApp, gestorApp, ponerTemaGuardado, registrarApp, terminarTurnoApp,
} from './app'
import {
  abrirPanel, entorno, otroDato, PANEL, resituar, situar, TITULO,
} from './comun'
import { DATOS } from './datos'
import { registrarProteccion } from './proteccion'
import { empezarTerminal, franjaTerminal, gestorTerminal, registrarTerminal, terminarTurnoTerminal } from './terminal'

// Estado del panel ($.state) que usa este archivo.
const dato = atom({ plugin: 'termstudy', key: 'dato' } as const, 0)
const panelAbierto = atom({ plugin: 'termstudy', key: 'panelAbierto' } as const, false)

export const register: Register = on => {
  // Los hooks que tienen las dos superficies, repartidos según el modo. En la
  // app, fuera de ~/Estudio, solo el tema; en otro Claude Code, nada.
  on('session.start', async ($, e, next) => {
    const r = await next(e)
    await situar($)
    if (entorno.modo === 'terminal') await empezarTerminal($)
    else if (entorno.modo === 'app') {
      // El tema es de toda la app: se pone en cualquier sesión suya.
      await ponerTemaGuardado($)
      await arrancarApp($)
    }
    return r
  })

  // Cambio de carpeta: un `cd` del shell solo mueve la carpeta actual; si
  // cambia la raíz (un /cd), se decide de nuevo.
  on('classic.CwdChanged', async ($, e, next) => {
    const r = await next(e)
    await resituar($, e.new_cwd)
    if (entorno.modo === 'app') await arrancarApp($)
    return r
  })

  on('turn.complete', async ($, e, next) => {
    const r = await next(e)
    await situar($)
    if (entorno.modo === 'terminal') terminarTurnoTerminal($, e)
    else if (enApp()) terminarTurnoApp($, e)
    return r
  })

  // Antes de dibujar, el entorno: si no, un dibujo previo a session.start no
  // leería el estado y no se volvería a pintar.
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    await situar($)
    // Un proceso de repuesto de la app que ya tiene su carpeta.
    if (entorno.modo === 'app' && !appEmpezada() && enApp()) {
      void arrancarApp($).catch(error => $.ui.log(`Arranque: ${String(error)}`, { to: 'debug' }))
    }
    const franja = entorno.modo === 'terminal' ? await franjaTerminal($, e) : enApp() ? await franjaApp($, e) : null
    return franja ?? next(e)
  })

  on('ui.render', { component: 'Pane', requestId: PANEL }, async ($, e, next) => {
    await situar($)
    if (entorno.modo === 'terminal') return gestorTerminal($, e)
    return enApp() ? gestorApp($, e) : next(e)
  })

  // /gestor y /dato los registra cada superficie en su session.start; en otra
  // sesión, un comando de la persona con ese nombre sigue siendo suyo.
  on('command.run', { command: 'gestor' }, async ($, e, next) => {
    await situar($)
    if (entorno.modo !== 'terminal' && !enApp()) return next(e)
    await abrirPanel($)
    return { text: 'Gestor abierto @ESTUDIO_EMOJI@' }
  })

  on('command.run', { command: 'dato' }, async ($, e, next) => {
    await situar($)
    if (entorno.modo !== 'terminal' && !enApp()) return next(e)
    await otroDato($)
    const i = await read($, dato)
    return { text: DATOS[i % DATOS.length] }
  })

  // Si se cierra el panel, la franja enseña el botón para volver a abrirlo.
  on('ui.close', async ($, e, next) => {
    const r = await next(e)
    if (e.id === PANEL) {
      await situar($)
      await update($, panelAbierto, () => false)
      if (e.origin.kind === 'person' && (entorno.modo === 'terminal' || enApp())) {
        const donde = entorno.modo === 'terminal' ? 'encima de donde escribes' : 'junto al modelo, abajo a la derecha'
        $.ui.toast(`@ESTUDIO_EMOJI@ Para volver a abrir el Gestor, pulsa el botón «${TITULO}» ${donde}`, { timeoutMs: 8000 })
      }
    }
    return r
  })

  registrarTerminal(on)
  registrarApp(on)
  registrarProteccion(on)
}
