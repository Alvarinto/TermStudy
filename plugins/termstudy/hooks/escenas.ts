// Las escenas de fondo de los temas en la app: un tema de temas.toml con
// `escena = "<nombre>"` lleva, además de sus colores, uno de estos dibujos.
// En la terminal ese tema es solo su paleta.

import type { ThemeSetArgs, ThemeStyle } from 'claude-code'

import { CEREZO } from './escena-cerezo'

type Escena = { svg: string; alt: string }

const ESCENAS = new Map<string, Escena>([
  ['cerezo-ginkgo', { svg: CEREZO, alt: 'Un cerezo en flor y hojas de ginkgo que caen' }],
])

// Con el nombre del plugin delante: el fondo de otro mod no se toca.
const PREFIJO = 'termstudy-'

export const hayEscena = (nombre: string) => ESCENAS.has(nombre)

/** La escena que pide un dibujo de Backdrop, si es de las del Estudio. */
export function escenaDe(scene: string): Escena | undefined {
  return scene.startsWith(PREFIJO) ? ESCENAS.get(scene.slice(PREFIJO.length)) : undefined
}

export const fondoDe = (nombre: string): ThemeSetArgs['backdrop'] =>
  ({ scene: `${PREFIJO}${nombre}`, glass: { blur: 18, opacity: 0.8 } })

// Sobre una escena, los mensajes van en tarjetas opacas: el dibujo nunca queda
// debajo de las letras. Los colores son los del tema, en claro y en oscuro.
export const TARJETAS: ThemeStyle = {
  UserMessage: { backgroundColor: 'surface-2', color: 'text-primary', radius: [18, 18, 4, 18], paddingX: 16, paddingY: 10 },
  AssistantMessage: { backgroundColor: 'surface-1', color: 'text-primary', radius: [4, 18, 18, 18], paddingX: 18, paddingY: 12 },
  ToolUse: { backgroundColor: 'surface-1', radius: 10, paddingX: 10, paddingY: 4 },
}
