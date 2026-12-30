// El tema del Estudio para la app: lee los temas de Ghostty que genera
// TermStudy (fondo, texto y los 16 colores ANSI) y saca de ellos los colores
// de la app con makeColors, en claro y en oscuro.

import type { ThemeColors } from 'claude-code'

import { makeColors } from './make-colors.js'

export type Paleta = { fondo: string; texto: string; ansi: string[] }

export type TemaConstruido =
  | { colores: ThemeColors; problemas: string[] }
  | { colores: undefined; aviso: string }

const HEX = /^#[0-9a-f]{6}$/

function hex(valor: string): string | undefined {
  const v = valor.trim().toLowerCase()
  return HEX.test(v) ? v : undefined
}

// «background = #002b36», «foreground = …» y «palette = 4=#268bd2».
export function leerGhostty(texto: string): Paleta | null {
  let fondo: string | undefined
  let letra: string | undefined
  const ansi: string[] = []
  for (const linea of texto.split('\n')) {
    const m = /^\s*([a-z-]+)\s*=\s*(.+?)\s*$/.exec(linea)
    const clave = m?.[1]
    const valor = m?.[2]
    if (clave === undefined || valor === undefined) continue
    if (clave === 'background') fondo = hex(valor)
    else if (clave === 'foreground') letra = hex(valor)
    else if (clave === 'palette') {
      const p = /^(\d{1,2})=(#[0-9a-fA-F]{6})$/.exec(valor)
      const i = Number(p?.[1])
      const color = p?.[2] ? hex(p[2]) : undefined
      if (color !== undefined && i >= 0 && i < 16) ansi[i] = color
    }
  }
  if (fondo === undefined || letra === undefined) return null
  for (let i = 0; i < 16; i++) if (ansi[i] === undefined) return null
  return { fondo, texto: letra, ansi }
}

function canales(c: string): [number, number, number] {
  return [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)) as [number, number, number]
}

// De a a b: t = 0 es a, t = 1 es b.
export function mezclar(a: string, b: string, t: number): string {
  const x = canales(a)
  const y = canales(b)
  return '#' + x.map((v, i) => Math.round(v + ((y[i] ?? v) - v) * t).toString(16).padStart(2, '0')).join('')
}

function luz(c: string): number {
  const [r, g, b] = canales(c)
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

// Rojo, verde, amarillo, azul y magenta conservan su papel (error, bien,
// aviso, acento y extra), como en la convención ANSI del Estudio.
function papeles(p: Paleta) {
  const [, rojo = '', verde = '', amarillo = '', azul = '', magenta = ''] = p.ansi
  return { accent: azul, danger: rojo, success: verde, warning: amarillo, pro: magenta }
}

// En oscuro las superficies suben hacia el tono de paneles (ansi 0) sin
// alejarse del fondo; en claro, las tarjetas son más claras que la página.
function anclasOscuro(p: Paleta, completo: boolean) {
  const s0 = p.fondo
  const cero = p.ansi[0] ?? s0
  const panel = luz(cero) >= luz(s0) ? cero : mezclar(s0, '#ffffff', 0.08)
  const base = { 'surface-0': s0, 'text-primary': p.texto }
  if (!completo) return base
  return {
    ...base,
    'surface-1': mezclar(s0, panel, 0.35),
    'surface-2': mezclar(s0, panel, 0.7),
    'surface-3': panel,
    'text-secondary': mezclar(p.texto, s0, 0.18),
    'text-muted': mezclar(p.texto, s0, 0.32),
  }
}

function anclasClaro(p: Paleta, completo: boolean) {
  const s0 = p.fondo
  const base = { 'surface-0': s0, 'text-primary': p.texto }
  if (!completo) return base
  const panel = mezclar(s0, '#ffffff', 0.75)
  return {
    ...base,
    'surface-1': mezclar(s0, '#ffffff', 0.45),
    'surface-2': panel,
    'surface-3': panel,
    'text-secondary': mezclar(p.texto, s0, 0.18),
    'text-muted': mezclar(p.texto, s0, 0.32),
  }
}

const NO_PINTA = "Desktop won't paint"

// El texto, acercado al color 15 (el de más contraste de la paleta): algunos
// temas (Solarized) tienen el texto suave y la app no los pintaría.
function realzar(p: Paleta, t: number): Paleta {
  return t === 0 ? p : { ...p, texto: mezclar(p.texto, p.ansi[15] ?? p.texto, t) }
}

// Intentos, de más fiel a menos: todas las anclas con el texto del tema;
// con el texto realzado; solo fondo y texto realzado (el resto lo rellena
// makeColors). Si ninguno pinta, se dice por qué.
const INTENTOS = [
  { completo: true, realce: 0 },
  { completo: true, realce: 0.5 },
  { completo: true, realce: 1 },
  { completo: false, realce: 1 },
] as const

export function construirTema(nombre: string, oscuro: Paleta, claro: Paleta): TemaConstruido {
  let aviso = ''
  for (const { completo, realce } of INTENTOS) {
    try {
      const o = realzar(oscuro, realce)
      const c = realzar(claro, realce)
      const { theme, problems } = makeColors({
        label: nombre,
        dark: { gray: { anchors: anclasOscuro(o, completo) }, roles: papeles(o) },
        light: { gray: { anchors: anclasClaro(c, completo) }, roles: papeles(c) },
      })
      const bloqueo = problems.find(linea => linea.startsWith(NO_PINTA))
      if (bloqueo === undefined) return { colores: theme, problemas: problems }
      aviso = bloqueo
    } catch (error) {
      aviso = String(error)
    }
  }
  return { colores: undefined, aviso }
}
