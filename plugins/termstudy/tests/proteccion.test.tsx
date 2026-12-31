// La protección de los apuntes en la app (tool.check, tool.run y tool.offer).
import { expect, test } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'
import type { On } from 'claude-code'

import { ENTORNOS, HOME, motor, TS } from './comun'

const ESTUDIO = `${HOME}/Estudio`
const WINDOWS = {
  OS: 'Windows_NT', USERPROFILE: 'C:\\Users\\Ana', PATH: 'C:\\Windows', CLAUDE_CODE_ENTRYPOINT: 'claude-desktop',
}
const PAPELERA = 'Para borrar usa ts-papelera <archivo>: va a la Papelera y se puede recuperar.'

type Mundo = {
  /** Archivos que existen (y sus carpetas). */
  archivos?: string[]
  /** Enlaces: ruta → adónde llevan (exista o no). */
  enlaces?: Record<string, string>
  /** Si la copia falla. */
  copiaFalla?: boolean
  /** Si siempre hay ya una copia con ese nombre. */
  copiasLlenas?: boolean
  /** Rutas que no existen la primera vez que se miran y sí después (alguien las crea entre medias). */
  aparecen?: string[]
  /** Enlaces que no existen la primera vez que se miran y sí después (alguien los crea entre medias). */
  enlacesTarde?: Record<string, string>
  /** Cómo devuelve el motor las rutas reales (Windows: con «\»). */
  reales?: (ruta: string) => string
  /** Sin distinguir mayúsculas, como Windows. */
  insensible?: boolean
}

type Copias = { from: string; to: string }[] & { alEjecutar: number[] }

// Un disco de mentira bajo el mod, con el contrato de la API: stat sigue los
// enlaces y los «..» en el orden del sistema y rechaza ` failed: ENOENT` si falta
// (también un enlace roto); list no sigue los enlaces y los marca con isLink.
function disco(on: On, mundo: Mundo = {}) {
  const { archivos = [], enlaces = {}, copiaFalla = false, copiasLlenas = false, aparecen = [],
    enlacesTarde = {}, reales = r => r, insensible = false } = mundo
  const copias = Object.assign([], { alEjecutar: [] }) as unknown as Copias
  const clave = (ruta: string) => (insensible ? ruta.toLowerCase() : ruta)
  // El motor del test corre en Linux: una ruta «C:/…» le llega como relativa, con la carpeta delante.
  const llega = (ruta: string) => (insensible ? ruta.replace(/^.*?(?=[A-Za-z]:\/)/, '') : ruta)
  // Todo lo que existe (los archivos, sus carpetas y la raíz), con su grafía de verdad.
  const existe = new Map<string, string>([[clave('/'), '/'], [clave('C:/'), 'C:/']])
  for (const a of archivos) {
    const partes = a.split('/')
    for (let i = 1; i <= partes.length; i++) {
      const ruta = partes.slice(0, i).join('/')
      if (ruta !== '') existe.set(clave(ruta), ruta)
    }
  }
  const consultas = new Map<string, number>()
  // Los enlaces tardíos que ya existen (desde que alguien los pide por segunda vez).
  const activos = new Set<string>()
  const hay = (ruta: string, antes: number) => {
    if (aparecen.includes(ruta) && antes >= 1) return ruta
    return existe.get(clave(ruta))
  }
  const hijo = (cur: string, seg: string) => (cur === '/' || cur.endsWith(':/') ? cur + seg : `${cur}/${seg}`)
  const padreDe = (cur: string) => {
    const i = cur.lastIndexOf('/')
    if (i <= 0) return '/'
    const p = cur.slice(0, i)
    return /^[A-Za-z]:$/.test(p) ? `${p}/` : p
  }
  // Lo que haría el sistema con la ruta: enlaces y «..» en orden. undefined si falta algo.
  const seguir = (pedida: string): string | undefined => {
    const ruta = llega(pedida)
    const antes = consultas.get(ruta) ?? 0
    consultas.set(ruta, antes + 1)
    const unidad = /^[A-Za-z]:\//.test(ruta)
    let cur = unidad ? ruta.slice(0, 3) : '/'
    for (const seg of ruta.slice(unidad ? 3 : 1).split('/')) {
      if (seg === '' || seg === '.') continue
      if (seg === '..') {
        cur = padreDe(cur)
        continue
      }
      cur = hijo(cur, seg)
      const tarde = antes >= 1 ? enlacesTarde[cur] : undefined
      if (tarde !== undefined) activos.add(cur)
      cur = enlaces[cur] ?? tarde ?? cur
      if (hay(cur, antes) === undefined) return undefined
    }
    return hay(cur, antes)
  }
  on('fs.stat', (_, e) => {
    const real = seguir(e.path)
    if (real === undefined) return { deny: `stat ${e.path} failed: ENOENT` }
    return {
      value: {
        kind: archivos.includes(real) || aparecen.includes(real) ? 'file' as const : 'dir' as const,
        size: 1, mtimeMs: 1, isLink: false,
        ...(e.resolve ? { realPath: reales(real) } : {}),
      },
    }
  })
  on('fs.list', (_, e) => {
    const dir = seguir(e.path)
    if (dir === undefined) return { deny: `list ${e.path} failed: ENOENT` }
    const entradas = [...existe.values()].filter(r => r !== '/' && r !== 'C:/' && clave(padreDe(r)) === clave(dir))
      .map(r => ({ name: r.slice(r.lastIndexOf('/') + 1), kind: archivos.includes(r) ? 'file' as const : 'dir' as const,
        size: 1, mtimeMs: 1, isLink: false }))
    for (const enlace of [...Object.keys(enlaces), ...activos]) {
      if (clave(padreDe(enlace)) === clave(dir)) {
        entradas.push({ name: enlace.slice(enlace.lastIndexOf('/') + 1), kind: 'other' as never, size: 0, mtimeMs: 0, isLink: true })
      }
    }
    return { value: entradas }
  })
  on('fs.exists', (_, e) => ({ value: copiasLlenas || copias.some(c => c.to === e.path) }))
  on('fs.copy', (_, e) => {
    if (copiaFalla) return { deny: 'copy failed: ENOSPC' }
    copias.push({ from: e.from, to: e.to })
    return { value: undefined }
  })
  on('tool.run', () => {
    copias.alEjecutar.push(copias.length)
    return { result: 'hecho' }
  })
  on('tool.call', () => ({ result: 'hecho' }))
  on('tool.offer', () => ({ isOffered: true }))
  return copias
}

const comprobar = ($: Engine, tool: string, input: unknown) =>
  $.tool.check({ tool, input } as never)

const APP = { cwd: `${ESTUDIO}/Mates`, entorno: ENTORNOS.app }

const ESCRITURAS = [
  ['archivo nuevo en el Estudio', `${ESTUDIO}/Mates/Tema 1.md`, [`${ESTUDIO}/Mates/Otro.md`], 'allow', /Archivo nuevo/],
  ['borrador de un vídeo', `${ESTUDIO}/Mates/Vídeos/.escenas/Límites.js`, [`${ESTUDIO}/Mates/Vídeos/.escenas/Límites.js`], 'allow', /borrador de un vídeo/],
  ['otro archivo en Vídeos', `${ESTUDIO}/Mates/Vídeos/notas.js`, [`${ESTUDIO}/Mates/Vídeos/notas.js`], 'ask', /MODIFICAR/],
  ['archivo que ya existe', `${ESTUDIO}/Mates/Tema 1.md`, [`${ESTUDIO}/Mates/Tema 1.md`], 'ask', /MODIFICAR «Mates\/Tema 1.md».*\.copias/s],
  ['fuera del Estudio', `${HOME}/Documentos/x.md`, [], 'ask', /FUERA de tu carpeta Estudio.*Documentos\/x\.md/s],
  ['el perfil', `${TS}/perfil/persona.md`, [], 'allow', /Preparando tu perfil.*persona\.md/],
  ['«..» que se sale', `${ESTUDIO}/Mates/../../x.md`, [`${ESTUDIO}/Mates/a.md`], 'ask', /FUERA.*ana\/x\.md/s],
  ['«..» que se queda', `${ESTUDIO}/Mates/../Otra/x.md`, [`${ESTUDIO}/Mates/a.md`], 'allow', /Archivo nuevo en tu Estudio: Otra\/x\.md/],
  ['«..» tras una carpeta que no existe', `${ESTUDIO}/Nueva/../x.md`, [`${ESTUDIO}/Mates/a.md`], 'ask', /no se puede comprobar/],
  ['una carpeta que no existe', `${ESTUDIO}/Nueva/Sub/x.md`, [], 'allow', /Archivo nuevo/],
  ['CLAUDE.md nuevo', `${ESTUDIO}/Mates/CLAUDE.md`, [], 'allow', /Archivo nuevo/],
  ['CLAUDE.md en la raíz del Estudio', `${ESTUDIO}/CLAUDE.md`, [], 'ask', /🔒/],
  ['CLAUDE.md a dos niveles', `${ESTUDIO}/Mates/Tema/CLAUDE.md`, [], 'ask', /🔒/],
  ['CLAUDE.local.md', `${ESTUDIO}/Mates/CLAUDE.local.md`, [], 'ask', /🔒/],
  ['tareas del editor', `${ESTUDIO}/Mates/.vscode/tasks.json`, [], 'ask', /🔒/],
  ['.idea', `${ESTUDIO}/.idea/workspace.xml`, [], 'ask', /🔒/],
  ['.gitmodules', `${ESTUDIO}/.gitmodules`, [], 'ask', /🔒/],
  ['.envrc', `${ESTUDIO}/Mates/.envrc`, [], 'ask', /🔒/],
  ['CLAUDE.md del perfil', `${TS}/perfil/CLAUDE.md`, [], 'allow', /Preparando tu perfil/],
] as const

for (const [nombre, ruta, existen, decision, motivo] of ESCRITURAS) {
  test(`escribir: ${nombre}`, async ($, on) => {
    motor(on, APP)
    disco(on, { archivos: [...existen] })
    const r = await comprobar($, 'Write', { file_path: ruta, content: 'x' })
    expect(r.decision).toBe(decision)
    expect(r.reason).toMatch(motivo)
  })
}

test('escribir: una ruta relativa se pregunta, y Edit o NotebookEdit de uno nuevo también', async ($, on) => {
  motor(on, APP)
  disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`] })
  for (const ruta of ['nuevo.md', 'a.md', '../../fuera.md', './a.md']) {
    const r = await comprobar($, 'Write', { file_path: ruta, content: 'x' })
    expect(r.decision, ruta).toBe('ask')
    expect(r.reason).toMatch(/ruta relativa/)
  }
  expect((await comprobar($, 'Write', { file_path: '~/Estudio/Mates/b.md', content: 'x' })).decision).toBe('allow')
  expect((await comprobar($, 'Edit', { file_path: `${ESTUDIO}/Mates/nuevo.md`, old_string: 'a', new_string: 'b' })).decision).toBe('ask')
  expect((await comprobar($, 'NotebookEdit', { notebook_path: `${ESTUDIO}/Mates/a.md`, new_source: 'b' })).decision).toBe('ask')
  expect((await comprobar($, 'MultiEdit', { file_path: `${ESTUDIO}/Mates/a.md`, edits: [] })).decision).toBe('ask')
})

test('escribir: .claude, .git y .mcp.json no se escriben sin preguntar, ni siendo nuevos', async ($, on) => {
  motor(on, APP)
  disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`] })
  for (const ruta of [`${ESTUDIO}/Mates/.claude/settings.local.json`, `${ESTUDIO}/.claude/hooks/x.sh`,
    `${ESTUDIO}/Mates/.mcp.json`, `${ESTUDIO}/.git/hooks/pre-commit`, `${ESTUDIO}/Mates/.CLAUDE/x.json`,
    `${TS}/perfil/.claude/settings.json`]) {
    const r = await comprobar($, 'Write', { file_path: ruta, content: 'x' })
    expect(r.decision, ruta).toBe('ask')
    expect(r.reason).toMatch(/🔒/)
  }
})

test('escribir: un enlace que sale del Estudio, aunque el archivo sea nuevo, pregunta', async ($, on) => {
  motor(on, APP)
  disco(on, {
    archivos: [`${HOME}/Secretos/clave.txt`, `${ESTUDIO}/Mates/hoja.md`, `${ESTUDIO}/Mates/Tema/a.md`],
    enlaces: {
      [`${ESTUDIO}/Mates/atajo`]: `${HOME}/Secretos`,
      [`${ESTUDIO}/Mates/atajo-dentro`]: `${ESTUDIO}/Mates/Tema`,
    },
  })
  const viaCarpeta = await comprobar($, 'Write', { file_path: `${ESTUDIO}/Mates/atajo/nuevo.txt`, content: 'x' })
  expect(viaCarpeta.decision).toBe('ask')
  expect(viaCarpeta.reason).toMatch(/FUERA.*Secretos\/nuevo\.txt/s)
  expect((await comprobar($, 'Write', { file_path: `${ESTUDIO}/Mates/atajo/clave.txt`, content: 'x' })).reason).toMatch(/FUERA/)
  // Un enlace dentro del Estudio que apunta a otro sitio del Estudio sigue contando como suyo.
  const dentro = await comprobar($, 'Write', { file_path: `${ESTUDIO}/Mates/atajo-dentro/nuevo.md`, content: 'x' })
  expect(dentro.decision).toBe('allow')
  expect(dentro.reason).toMatch(/Archivo nuevo en tu Estudio: Mates\/Tema\/nuevo\.md/)
  expect((await comprobar($, 'Write', { file_path: `${ESTUDIO}/Mates/atajo-dentro/a.md`, content: 'x' })).reason).toMatch(/MODIFICAR «Mates\/Tema\/a\.md»/)
})

test('escribir: «atajo/..» es la carpeta de encima de adonde lleva el enlace, no la del enlace', async ($, on) => {
  motor(on, APP)
  disco(on, {
    archivos: [`${HOME}/Secretos/clave.txt`, `${ESTUDIO}/Mates/hoja.md`],
    enlaces: { [`${ESTUDIO}/Mates/atajo`]: `${HOME}/Secretos` },
  })
  const r = await comprobar($, 'Write', { file_path: `${ESTUDIO}/Mates/atajo/../clave.txt`, content: 'x' })
  expect(r.decision).toBe('ask')
  expect(r.reason).toMatch(/FUERA.*ana\/clave\.txt/s)
  // La misma ruta, hacia dentro, sí es del Estudio.
  const dentro = await comprobar($, 'Write', { file_path: `${ESTUDIO}/Mates/../Mates/nuevo.md`, content: 'x' })
  expect(dentro.decision).toBe('allow')
})

test('escribir: un enlace roto no se da por nuevo, ni cuelga nada de él', async ($, on) => {
  motor(on, APP)
  disco(on, {
    archivos: [`${ESTUDIO}/Mates/hoja.md`],
    enlaces: { [`${ESTUDIO}/Mates/roto`]: `${HOME}/Nada/aun.md`, [`${ESTUDIO}/Mates/carpeta-rota`]: `${HOME}/Nada` },
  })
  for (const ruta of [`${ESTUDIO}/Mates/roto`, `${ESTUDIO}/Mates/carpeta-rota/sub/x.md`]) {
    const r = await comprobar($, 'Write', { file_path: ruta, content: 'x' })
    expect(r.decision, ruta).toBe('ask')
    expect(r.reason).toMatch(/no se puede comprobar/)
    expect(r.reason).not.toMatch(/FUERA/)
  }
})

test('escribir: ~/Estudio como enlace', async ($, on) => {
  motor(on, APP)
  disco(on, { archivos: ['/datos/Estudio/Mates/a.md', `${HOME}/.keep`], enlaces: { [ESTUDIO]: '/datos/Estudio' } })
  const nuevo = await comprobar($, 'Write', { file_path: `${ESTUDIO}/Mates/nuevo.md`, content: 'x' })
  expect(nuevo.decision, nuevo.reason).toBe('allow')
  const existe = await comprobar($, 'Write', { file_path: `${ESTUDIO}/Mates/a.md`, content: 'x' })
  expect(existe.decision, existe.reason).toBe('ask')
  const otra = await comprobar($, 'Write', { file_path: '/datos/otra.md', content: 'x' })
  expect(otra.decision, otra.reason).toBe('ask')
})

test('escribir: rutas de Windows, sin mayúsculas y con «\\»', async ($, on) => {
  motor(on, { cwd: 'c:\\users\\ana\\ESTUDIO\\Historia', entorno: WINDOWS })
  disco(on, {
    archivos: ['C:/Users/Ana/Estudio/Historia/Tema.md'],
    reales: r => r.replace(/\//g, '\\').replace(/^C:/, '\\\\?\\C:'),
    insensible: true,
  })
  const nuevo = await comprobar($, 'Write', { file_path: 'C:\\USERS\\ana\\Estudio\\Historia\\Nuevo.md', content: 'x' })
  expect(nuevo.decision, nuevo.reason).toBe('allow')
  const existe = await comprobar($, 'Write', { file_path: 'c:\\users\\ANA\\estudio\\historia\\tema.md', content: 'x' })
  expect(existe.decision).toBe('ask')
  expect(existe.reason).toMatch(/MODIFICAR «Historia\/Tema\.md»/)
  const fuera = await comprobar($, 'Write', { file_path: 'D:\\Otra\\x.md', content: 'x' })
  expect(fuera.decision).toBe('ask')
  expect(fuera.reason).toMatch(/no se puede comprobar|FUERA/)
  expect((await comprobar($, 'Write', { file_path: 'C:\\Users\\Ana\\EstudioViejo\\x.md', content: 'x' })).decision).toBe('ask')
  expect((await comprobar($, 'Write', { file_path: 'C:x.md', content: 'x' })).decision).toBe('ask')
  expect((await comprobar($, 'Write', { file_path: 'Tema.md', content: 'x' })).reason).toMatch(/ruta relativa/)
  const perfil = await comprobar($, 'Write', { file_path: 'C:\\Users\\Ana\\.local\\share\\termstudy\\perfil\\a.md', content: 'x' })
  expect(perfil.decision, perfil.reason).toBe('allow')
})

test('copia: se guarda antes de escribir y con el nombre de la terminal', async ($, on) => {
  motor(on, APP)
  const copias = disco(on, { archivos: [`${ESTUDIO}/Mates/Tema 1.md`, `${ESTUDIO}/Mates/.env`, `${ESTUDIO}/.copias/x/Viejo.md`] })

  const hecho = await $.tool.run({ tool: 'Edit', file_path: `${ESTUDIO}/Mates/Tema 1.md`, old_string: 'a', new_string: 'b' } as never)
  expect(hecho.result).toBe('hecho')
  expect(copias).toHaveLength(1)
  expect(copias[0]?.from).toBe(`${ESTUDIO}/Mates/Tema 1.md`)
  expect(copias[0]?.to).toMatch(/Estudio\/\.copias\/2026-12-15\/Mates\/Tema 1 \(\d\d\.\d\d\.\d\d\)\.md$/)
  // Y la copia estaba hecha ANTES de que corriera la herramienta.
  expect(copias.alEjecutar).toEqual([1])

  // Dos cambios en el mismo segundo no pisan la primera copia.
  await $.tool.run({ tool: 'Edit', file_path: `${ESTUDIO}/Mates/Tema 1.md`, old_string: 'b', new_string: 'c' } as never)
  expect(copias).toHaveLength(2)
  expect(copias[1]?.to).toMatch(/\(\d\d\.\d\d\.\d\d\) 2\.md$/)

  await $.tool.run({ tool: 'Write', file_path: `${ESTUDIO}/Mates/.env`, content: 'x' } as never)
  expect(copias[2]?.to).toMatch(/Mates\/\.env \(\d\d\.\d\d\.\d\d\)$/)

  // Ni lo nuevo, ni lo de .copias, ni lo de fuera del Estudio.
  await $.tool.run({ tool: 'Write', file_path: `${ESTUDIO}/Mates/nuevo.md`, content: 'x' } as never)
  await $.tool.run({ tool: 'Write', file_path: `${ESTUDIO}/.copias/x/Viejo.md`, content: 'x' } as never)
  await $.tool.run({ tool: 'Write', file_path: `${HOME}/fuera.md`, content: 'x' } as never)
  expect(copias).toHaveLength(3)
  expect(copias.alEjecutar).toEqual([1, 2, 3, 3, 3, 3])
})

test('copia: dos a la vez no se pisan', async ($, on) => {
  motor(on, APP)
  const copias = disco(on, { archivos: [`${ESTUDIO}/Mates/Tema 1.md`] })
  const edicion = { tool: 'Edit', file_path: `${ESTUDIO}/Mates/Tema 1.md`, old_string: 'a', new_string: 'b' } as never
  await Promise.all([$.tool.run(edicion), $.tool.run(edicion), $.tool.run(edicion)])
  expect(copias).toHaveLength(3)
  expect(new Set(copias.map(c => c.to)).size).toBe(3)
})

test('copia: si falla, no se toca el archivo', async ($, on) => {
  motor(on, APP)
  const copias = disco(on, { archivos: [`${ESTUDIO}/Mates/Tema 1.md`], copiaFalla: true })
  const r = await $.tool.run({ tool: 'Write', file_path: `${ESTUDIO}/Mates/Tema 1.md`, content: 'x' } as never)
  expect(r.deny).toBe('No se pudo guardar la copia de seguridad en Estudio/.copias; el archivo no se ha tocado.')
  expect(r.result).toBeUndefined()
  expect(copias).toEqual([])
  expect(copias.alEjecutar).toEqual([])
})

test('copia: con 100 copias del mismo segundo se niega en vez de pisar', async ($, on) => {
  motor(on, APP)
  const copias = disco(on, { archivos: [`${ESTUDIO}/Mates/Tema 1.md`], copiasLlenas: true })
  const r = await $.tool.run({ tool: 'Write', file_path: `${ESTUDIO}/Mates/Tema 1.md`, content: 'x' } as never)
  expect(r.deny).toMatch(/No se pudo guardar la copia/)
  expect(copias).toEqual([])
})

test('carrera: si el archivo «nuevo» aparece entre el permiso y la escritura, se vuelve a preguntar', async ($, on) => {
  motor(on, APP)
  const nuevo = `${ESTUDIO}/Mates/nuevo.md`
  const copias = disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`], aparecen: [nuevo] })
  const r = await $.tool.call({ tool: 'Write', file_path: nuevo, content: 'x' } as never)
  expect(r.result).not.toBe('hecho')
  expect(String(r.text ?? r.deny ?? r.result)).toMatch(/apareció mientras tanto/)
  expect(copias.alEjecutar).toEqual([])
})

const ORDENES = [
  ['rm', 'rm -r Mates', 'deny'],
  ['rm con ruta', '/bin/rm x', 'deny'],
  ['rm con barra', '\\rm x', 'deny'],
  ['rm entre comillas', '"rm" x', 'deny'],
  ['sudo', 'sudo pacman -S x', 'deny'],
  ['pkexec', 'pkexec rm x', 'deny'],
  ['run0', 'run0 ls', 'deny'],
  ['encadenado tras ts-perfil', 'ts-perfil montar; rm x', 'deny'],
  ['tras &&', 'ls && rm x', 'deny'],
  ['tras tubería', 'ls | xargs rm', 'deny'],
  ['xargs con opciones', 'ls | xargs -I {} rm {}', 'deny'],
  ['find -exec', 'find . -name "*.tmp" -exec rm {} \\;', 'deny'],
  ['find -exec con +', 'find . -name "*.tmp" -exec rm {} +', 'deny'],
  ['find -delete', 'find . -name "*.tmp" -delete', 'deny'],
  ['git clean', 'git clean -fd', 'deny'],
  ['git -C clean', 'git -C Mates clean -fd', 'deny'],
  ['rsync --delete', 'rsync -a --delete a/ b/', 'deny'],
  ['env', 'env FOO=1 rm x', 'deny'],
  ['asignación delante', 'TMPDIR=/tmp rm x', 'deny'],
  ['timeout', 'timeout 5 rm x', 'deny'],
  ['nice', 'nice -n 10 rm x', 'deny'],
  ['env con opciones', 'env -i A=b rm x', 'deny'],
  ['stdbuf', 'stdbuf -oL rm x', 'deny'],
  ['bash -c', 'bash -c \'rm x\'', 'deny'],
  ['bash -c con código que empieza por guion', 'bash -c \'-; rm x\'', 'deny'],
  ['paréntesis escapado dentro de $()', 'echo "$(echo \\); rm x)"', 'deny'],
  ['ts-perfil instalar y luego borrar', 'ts-perfil instalar; rm x', 'deny'],
  ['sh -c con comillas dobles', 'sh -c "ls; rm x"', 'deny'],
  ['xargs sh -c', 'ls | xargs sh -c \'rm "$@"\' _', 'deny'],
  ['su -c', 'su -c \'rm x\'', 'deny'],
  ['eval', 'eval rm x', 'deny'],
  ['eval con comillas', 'eval \'rm x\'', 'deny'],
  ['subcomando', 'echo $(rm x)', 'deny'],
  ['subcomando entre comillas', 'echo "ya: $(rm x)"', 'deny'],
  ['acentos graves', 'echo `rm x`', 'deny'],
  ['acentos graves entre comillas', 'echo "`rm x`"', 'deny'],
  ['llaves', '{ rm x; }', 'deny'],
  ['salto de línea', 'ls\nunlink x', 'deny'],
  ['ts-perfil probar', 'ts-perfil probar rm x', 'deny'],
  ['ts-perfil probar con otra orden', 'ts-perfil probar python3 x.py', 'next'],
  ['ts-perfil con subcomando', 'ts-perfil poner a=$(ls)', 'next'],
  ['ts-perfil', 'ts-perfil montar', 'allow'],
  ['ts-perfil con argumentos', 'ts-perfil poner estudio.nombre=Mis_apuntes', 'allow'],
  ['ts-tema con argumentos', 'ts-tema --probar a.toml sol claro', 'allow'],
  ['ts-sistema', 'ts-sistema estado', 'allow'],
  ['ts-perfil con comillas', 'ts-perfil poner "textos.dato=Nota (del tema 1)"', 'next'],
  ['ts-perfil con variable', 'ts-perfil montar $X', 'next'],
  ['ts-perfil encadenado', 'ts-perfil montar && ls', 'next'],
  ['un programa parecido', 'ts-perfiles x', 'next'],
  ['ts-actualizar estado', 'ts-actualizar estado', 'allow'],
  ['ts-actualizar mirar', 'ts-actualizar mirar --ahora', 'allow'],
  ['ts-progreso', 'ts-progreso', 'allow'],
  ['ts-progreso con asignatura entrecomillada', 'ts-progreso "Biología celular" --json', 'allow'],
  ['ts-progreso encadenado', 'ts-progreso; ls', 'next'],
  ['ts-progreso con tubería', 'ts-progreso | head', 'next'],
  ['ts-progreso con y', 'ts-progreso && ls', 'next'],
  ['ts-progreso con expansión', 'ts-progreso $(ls)', 'next'],
  ['ts-progreso con redirección', 'ts-progreso > x', 'ask'],
  ['ts-progreso y luego borrar', 'ts-progreso; rm x', 'deny'],
  ['ts-video montar', 'ts-video montar "/home/ana/Estudio/Mates/Vídeos/.escenas/Tema 1.js" "/home/ana/Estudio/Mates/Vídeos/✨ Vídeo - Tema 1.html" --rehacer', 'allow'],
  ['ts-video revisar', 'ts-video revisar "/home/ana/Estudio/Mates/Vídeos/✨ Vídeo - Tema 1.html" --en 1:pregunta,resumen', 'allow'],
  ['ts-video con subcomando entrecomillado', 'ts-video "montar" a.js b.html', 'next'],
  ['ts-video con otra cosa', 'ts-video loquesea x', 'next'],
  ['ts-video con redirección', 'ts-video revisar a.html > x', 'ask'],
  ['ts-video y luego borrar', 'ts-video revisar a.html; rm x', 'deny'],
  ['ts-video encadenado', 'ts-video revisar a.html; ls', 'next'],
  ['command -v', 'command -v rm', 'next'],
  ['git commit con palabras de borrar', 'git commit -m "time to drop rm alias"', 'next'],
  ['xargs grep con frase', 'ls | xargs grep -l "Resumen del tema"', 'next'],
  ['find -exec grep', 'find . -name "*.md" -exec grep -l "Historia del arte" {} +', 'next'],
  ['rm dentro de un texto', 'echo "no uses rm; ni sudo"', 'next'],
  ['grep de rm', 'grep -rn \'; rm\' .', 'next'],
  ['otra cosa', 'ls -la', 'next'],
  ['sin escribir', 'ls > /dev/null 2>&1', 'next'],
  ['stderr a /dev/null', 'ls 2>/dev/null', 'next'],
  ['sed sin -i', 'sed -n \'s/a/b/p\' x', 'next'],
  ['git de solo lectura', 'git status', 'next'],
  ['git commit', 'git commit -m "x"', 'next'],
  ['redirección', 'echo hola > Mates/a.md', 'ask'],
  ['redirección doble', 'cat x >> y', 'ask'],
  ['sed -i', 'sed -i \'s/a/b/\' x', 'ask'],
  ['perl -pi', 'perl -pi -e \'s/a/b/\' x', 'ask'],
  ['mv', 'mv a b', 'ask'],
  ['cp', 'cp a b', 'ask'],
  ['tee', 'ls | tee x', 'ask'],
  ['truncate', 'truncate -s 0 x', 'ask'],
  ['dd', 'dd if=a of=b', 'ask'],
  ['rsync', 'rsync -a a/ b/', 'ask'],
  ['git checkout', 'git checkout -- x', 'ask'],
  ['git restore', 'git restore x', 'ask'],
  ['git reset', 'git reset --hard', 'ask'],
  ['git stash', 'git stash', 'ask'],
  ['ts-perfil con redirección', 'ts-perfil montar > x', 'ask'],
  // «probar» ejecuta lo que se le pase: ni escapes, ni comodines, ni comillas lo esconden.
  ['ts-perfil con la barra delante de probar', 'ts-perfil \\probar python3 x.py', 'next'],
  ['ts-perfil con la barra y chmod', 'ts-perfil \\probar chmod 000 Mates/Tema1.md', 'next'],
  ['ts-perfil con la barra en medio de probar', 'ts-perfil prob\\ar python3 x.py', 'next'],
  ['ts-perfil probar con comodín ?', 'ts-perfil prob?r rm -rf x', 'deny'],
  ['ts-perfil probar con comodín []', 'ts-perfil pro[b]ar rm -rf x', 'deny'],
  ['ts-perfil con subcomando dinámico', 'ts-perfil $X rm x', 'deny'],
  ['ts-perfil con nombre entrecomillado', 'ts-perfil poner "persona.nombre=Lucía"', 'allow'],
  ['ts-perfil con acento', 'ts-perfil poner persona.nombre=Lucía', 'allow'],
  ['ts-perfil con emoji', 'ts-perfil emoji Mates 🧮', 'allow'],
  ['ts-sistema estado con paquete', 'ts-sistema estado fd', 'allow'],
  ['ts-perfil con subcomando que no se conoce', 'ts-perfil otra x', 'next'],
  ['ts-tema con subcomando raro', 'ts-tema a.b x', 'next'],
  // Nombres de orden que el shell expande.
  ['ruta entrecomillada con variable', '"$HOME/bin/ts-algo" x', 'next'],
  ['sustitución como argumento', 'cd "$(dirname x)"', 'next'],
  ['comillas ANSI-C', 'IFS=$\'\\n\'; ls', 'next'],
  ['tee a /dev/null', 'ls | tee /dev/null', 'next'],
  ['test con corchete suelto', '[ -f x ] && ls', 'next'],
  ['nombre de orden con variable', 'x=rm; $x a', 'ask'],
  ['nombre de orden con sustitución', '$(echo rm) a', 'ask'],
  ['nombre de orden con acentos graves', '`echo rm` a', 'ask'],
  ['nombre de orden con comodín', 'r?m x', 'ask'],
  ['nombre de orden con llaves', '{r,}m x', 'ask'],
  ['variable delante de rm', '$HOME/bin/rm x', 'deny'],
  // Heredoc: el cuerpo no son órdenes (salvo sus sustituciones sin comillas).
  ['heredoc con texto', 'cat <<EOF\nrm es borrar\nEOF', 'next'],
  ['heredoc con comillas', 'cat <<\'EOF\'\n> cita\nEOF', 'next'],
  ['heredoc literal con sustitución', 'cat <<\'EOF\'\n$(rm x)\nEOF', 'next'],
  ['heredoc de python', 'python3 - <<\'EOF\'\nimport os\nprint(1)\nEOF', 'next'],
  ['heredoc con sustitución', 'cat <<EOF\n$(rm x)\nEOF', 'deny'],
  ['heredoc con redirección', 'cat <<EOF > a.md\nhola\nEOF', 'ask'],
  ['orden tras un heredoc', 'cat <<EOF\nhola\nEOF\nrm x', 'deny'],
  ['find con muchos -exec', `find . ${'-exec ls {} \\; '.repeat(30)}`, 'next'],
  // Intérpretes según el que se invoca.
  ['pwsh desde Bash', 'pwsh -c "Remove-Item x"', 'deny'],
  ['powershell con opciones', 'powershell -ExecutionPolicy Bypass -Command "Remove-Item x"', 'deny'],
  ['pwsh -EncodedCommand', 'pwsh -EncodedCommand AAAA', 'ask'],
  ['bash --norc -c', 'bash --norc -c \'rm x\'', 'deny'],
  ['bash -o errexit -c', 'bash -o errexit -c \'rm x\'', 'deny'],
  ['su con usuario', 'su root -c \'rm x\'', 'deny'],
  ['cierre con comilla dentro de $()', 'echo "$(echo \')\'; rm x)"', 'deny'],
  ['comillas ANSI-C con comilla escapada', 'echo $\'a\\\'b\'; rm x', 'deny'],
  ['comillas ANSI-C con hexadecimal', '$\'\\x72m\' x', 'deny'],
  ['env -S', 'env -S "rm x"', 'deny'],
  ['env --split-string', 'env --split-string="rm x"', 'deny'],
  ['watch', 'watch -n1 rm x', 'deny'],
  ['coproc', 'coproc rm x', 'deny'],
  ['watch sin borrar', 'watch -n1 date', 'ask'],
  ['timeout con --signal', 'timeout --signal KILL 5 rm x', 'deny'],
  ['timeout con -k', 'timeout -k 5 10 rm x', 'deny'],
] as const

for (const [nombre, command, esperado] of ORDENES) {
  test(`órdenes (Bash): ${nombre}`, async ($, on) => {
    motor(on, APP)
    disco(on)
    const r = await comprobar($, 'Bash', { command })
    if (esperado === 'next') {
      expect(r.decision).toBe('allow')
      expect(r.reason).toBeUndefined()
    } else {
      expect(r.decision, r.reason).toBe(esperado)
      if (esperado === 'deny') expect(r.reason).toBe(PAPELERA)
      if (esperado === 'ask') expect(r.reason).toMatch(/puede cambiar tus apuntes sin copia/)
    }
  })
}

test('órdenes (Monitor): se vigilan igual, pero sin el allow de ts-*', async ($, on) => {
  motor(on, APP)
  disco(on)
  expect((await comprobar($, 'Monitor', { command: 'rm x' })).decision).toBe('deny')
  expect((await comprobar($, 'Monitor', { command: 'tail -f x > y' })).decision).toBe('ask')
  expect((await comprobar($, 'Monitor', { command: 'ts-perfil montar' })).reason).toBeUndefined()
  expect((await comprobar($, 'Monitor', { command: 'tail -f x' })).reason).toBeUndefined()
})

const POWERSHELL = [
  ['Remove-Item', 'Remove-Item x', 'deny'],
  ['en minúsculas', 'remove-item -Recurse x', 'deny'],
  ['en mayúsculas', 'REMOVE-ITEM x', 'deny'],
  ['alias', 'rm x', 'deny'],
  ['ri', 'ri x', 'deny'],
  ['del', 'del x', 'deny'],
  ['rmdir', 'rmdir x', 'deny'],
  ['rd', 'rd x', 'deny'],
  ['erase', 'erase x', 'deny'],
  ['sudo', 'sudo x', 'deny'],
  ['en una tubería', 'Get-ChildItem | Remove-Item', 'deny'],
  ['tras ;', 'ls; Remove-Item x', 'deny'],
  ['con &', '& Remove-Item x', 'deny'],
  ['tras &&', 'ls && Remove-Item x', 'deny'],
  ['con módulo', 'Microsoft.PowerShell.Management\\Remove-Item x', 'deny'],
  ['con acento grave', 'Remove`-Item x', 'deny'],
  ['en un bloque', 'ls | ForEach-Object { Remove-Item $_ }', 'deny'],
  ['tras ts-perfil', 'ts-perfil montar; del x', 'deny'],
  ['asignado a $null', '$null = Remove-Item x', 'deny'],
  ['asignado sin espacios', '$null=Remove-Item x', 'deny'],
  ['iex', 'iex "Remove-Item x"', 'deny'],
  ['Invoke-Expression', 'Invoke-Expression \'Remove-Item x\'', 'deny'],
  ['powershell -Command', 'powershell -NoProfile -Command "Remove-Item x"', 'deny'],
  ['cmd /c', 'cmd /c del x', 'deny'],
  ['File.Delete', '[IO.File]::Delete(\'x\')', 'deny'],
  ['Directory.Delete', '[System.IO.Directory]::Delete(\'x\', $true)', 'deny'],
  ['Delete()', '(Get-Item x).Delete()', 'deny'],
  ['entre paréntesis', 'ts-perfil (iex "Remove-Item x")', 'deny'],
  ['ts-perfil probar', 'ts-perfil probar rm x', 'deny'],
  ['Set-Content entre paréntesis', 'ts-perfil (Set-Content a b)', 'ask'],
  ['Move-Item en @()', 'ts-tema @(Move-Item a b)', 'ask'],
  ['Set-Content', 'Set-Content a b', 'ask'],
  ['sc', 'sc a b', 'ask'],
  ['Add-Content', 'Add-Content a b', 'ask'],
  ['ac', 'ac a b', 'ask'],
  ['Out-File', 'Get-Date | Out-File a', 'ask'],
  ['Move-Item', 'Move-Item a b', 'ask'],
  ['mi', 'mi a b', 'ask'],
  ['Copy-Item', 'Copy-Item a b', 'ask'],
  ['cpi', 'cpi a b', 'ask'],
  ['Rename-Item', 'Rename-Item a b', 'ask'],
  ['rni', 'rni a b', 'ask'],
  ['Clear-Content', 'Clear-Content a', 'ask'],
  ['clc', 'clc a', 'ask'],
  ['New-Item', 'New-Item x -ItemType File', 'ask'],
  ['ni', 'ni x', 'ask'],
  ['Tee-Object', 'ls | Tee-Object a', 'ask'],
  ['move', 'move a b', 'ask'],
  ['copy', 'copy a b', 'ask'],
  ['ren', 'ren a b', 'ask'],
  ['redirección', 'ls > x.txt', 'ask'],
  ['File.WriteAllText', '[IO.File]::WriteAllText(\'x\', \'y\')', 'ask'],
  ['a $null', 'ls 2>$null', 'next'],
  ['ts-perfil con variable', 'ts-perfil montar $x', 'next'],
  ['ts-perfil con tubería', 'ts-perfil montar | Out-Null', 'next'],
  ['ts-perfil con comillas', 'ts-perfil poner "textos.dato=Nota (del tema 1)"', 'next'],
  ['ts-perfil probar otra cosa', 'ts-perfil probar python x.py', 'next'],
  ['ts-perfil', 'ts-perfil montar', 'allow'],
  ['ts-progreso', 'ts-progreso "Historia"', 'allow'],
  ['ts-progreso con tubería', 'ts-progreso | Out-Null', 'next'],
  ['commit con paréntesis', 'git commit -m "Apuntes (del tema 3)"', 'next'],
  ['Select-String con frase', 'Select-String -Pattern "time del examen"', 'next'],
  ['otra cosa', 'Get-ChildItem', 'next'],
  ['powershell con opciones', 'powershell -ExecutionPolicy Bypass -Command "Remove-Item x"', 'deny'],
  ['bash -c desde PowerShell', 'bash -c "unlink x"', 'deny'],
  ['cierre con comilla dentro de $()', 'Write-Output "$(Write-Output \')\'; Remove-Item x)"', 'deny'],
  ['método Delete partido por un acento grave', '[IO.File]::De`lete(\'x\')', 'deny'],
  ['Delete() partido por un acento grave', '(Get-Item x).De`lete()', 'deny'],
  ['método Delete entre comillas', '[IO.File]::\'Delete\'(\'x\')', 'deny'],
  ['iex con comillas tipográficas', 'iex “Remove-Item x”', 'deny'],
  ['ts-perfil probar con comillas tipográficas', 'ts-perfil “probar” rm x', 'deny'],
  ['operador de llamada con cadena', '& "Remove-Item" x', 'deny'],
  ['operador de llamada tras una asignación', '$null = & "Remove-Item" x', 'deny'],
  ['operador de llamada con variable tras una asignación', '$null = & $x', 'ask'],
  ['powershell -Command con código que empieza por guion', 'powershell -Command "-(Remove-Item x)"', 'deny'],
  ['paréntesis con acento grave dentro de $()', 'Write-Output "$(Write-Output `); Remove-Item x)"', 'deny'],
  ['cmd con ^', 'cmd /c "de^l x"', 'deny'],
  ['ts-perfil con comillas tipográficas', 'ts-perfil ‘probar’ python C:\\x.py', 'next'],
  ['ts-perfil con ^', 'ts-perfil prob^ar python x.py', 'next'],
  ['variable suelta', '$PSVersionTable', 'next'],
  ['variable de entorno', '$env:PATH', 'next'],
  ['método estático', '[math]::Round(2.5)', 'next'],
  ['operador de llamada con variable', '& $x', 'ask'],
  ['operador de llamada con paréntesis', '& (Get-Command rm)', 'ask'],
  ['Start-Process de un intérprete', 'Start-Process powershell -ArgumentList \'-c\',\'x\'', 'ask'],
  ['Start-Process de un programa', 'Start-Process notepad', 'next'],
  ['pwsh -EncodedCommand', 'pwsh -EncodedCommand AAAA', 'ask'],
  ['ts-perfil con emoji y ruta de Windows', 'ts-perfil emoji C:\\Users\\Ana\\Estudio\\Historia 🏛️', 'allow'],
  ['ts-tema con ruta de Windows', 'ts-tema --probar C:\\Users\\Ana\\temas.toml sol claro', 'allow'],
  ['ts-video en Windows', 'ts-video montar "C:\\Users\\Ana\\Estudio\\Historia\\Vídeos\\.escenas\\Tema 1.js" "C:\\Users\\Ana\\Estudio\\Historia\\Vídeos\\✨ Vídeo - Tema 1.html" --rehacer', 'allow'],
  ['ts-video en Windows y luego borrar', 'ts-video revisar a.html; Remove-Item x', 'deny'],
] as const

for (const [nombre, command, esperado] of POWERSHELL) {
  test(`órdenes (PowerShell): ${nombre}`, async ($, on) => {
    motor(on, { cwd: 'C:\\Users\\Ana\\Estudio\\Historia', entorno: WINDOWS })
    disco(on)
    const r = await comprobar($, 'PowerShell', { command })
    if (esperado === 'next') {
      expect(r.decision).toBe('allow')
      expect(r.reason).toBeUndefined()
    } else if (esperado === 'allow') {
      expect(r.decision).toBe('allow')
      expect(r.reason).toMatch(/Estudio/)
    } else {
      expect(r.decision, r.reason).toBe(esperado)
    }
  })
}

test('órdenes: en Windows el Bash de Git también conoce del y erase', async ($, on) => {
  motor(on, { cwd: 'C:\\Users\\Ana\\Estudio\\Historia', entorno: WINDOWS })
  disco(on)
  expect((await comprobar($, 'Bash', { command: 'del x' })).decision).toBe('deny')
  expect((await comprobar($, 'Bash', { command: 'git commit -m "Apuntes (del tema 3)"' })).reason).toBeUndefined()
})

test('lo de debajo manda: un deny de la persona o del motor no se levanta con un allow ni un ask', async ($, on) => {
  const razon = 'regla de la persona'
  motor(on, { ...APP, verificar: () => ({ decision: 'deny', reason: razon }) })
  disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`] })
  for (const [tool, input] of [
    ['Write', { file_path: `${ESTUDIO}/Mates/nuevo.md`, content: 'x' }],
    ['Write', { file_path: `${TS}/perfil/a.md`, content: 'x' }],
    ['Write', { file_path: `${ESTUDIO}/Mates/a.md`, content: 'x' }],
    ['Bash', { command: 'ts-perfil montar' }],
    ['Bash', { command: 'echo a > b' }],
    ['Monitor', { command: 'ls > b' }],
    ['Read', { file_path: `${ESTUDIO}/Mates/a.md` }],
    ['WebFetch', { url: 'https://example.org', prompt: 'x' }],
    ['WebSearch', { query: 'x' }],
  ] as const) {
    const r = await comprobar($, tool, input)
    expect(r, tool).toEqual({ decision: 'deny', reason: razon })
  }
})

type AskDeDebajo = { decision: 'ask'; rule?: string; hook?: string }

for (const [nombre, origen] of [
  ['una regla', { decision: 'ask', rule: 'Write(~/Estudio/**)' }],
  ['un hook', { decision: 'ask', hook: 'PreToolUse' }],
] as [string, AskDeDebajo][]) {
  test(`lo de debajo manda: un ask de ${nombre} no se convierte en allow`, async ($, on) => {
    motor(on, { ...APP, verificar: () => origen })
    disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`] })
    for (const [tool, input] of [
      ['Write', { file_path: `${ESTUDIO}/Mates/nuevo.md`, content: 'x' }],
      ['Read', { file_path: `${ESTUDIO}/Mates/a.md` }],
      ['Bash', { command: 'ts-perfil montar' }],
      ['WebSearch', { query: 'x' }],
    ] as const) {
      const r = await comprobar($, tool, input)
      expect(r.decision, tool).toBe('ask')
      expect(r.rule, tool).toBe(origen.rule)
      expect(r.hook, tool).toBe(origen.hook)
      expect(r.reason, tool).toBeUndefined()
    }
  })
}

test('ts-perfil instalar y ts-sistema instalar o pip piden permiso y lo explican', async ($, on) => {
  motor(on, APP)
  disco(on)
  const perfil = await comprobar($, 'Bash', { command: 'ts-perfil instalar' })
  expect(perfil.decision, perfil.reason).toBe('ask')
  expect(perfil.reason).toMatch(/^📦 Claude quiere instalar lo que habéis preparado para tu Estudio/)
  const pip = await comprobar($, 'Bash', { command: 'ts-sistema pip x==1' })
  expect(pip.decision, pip.reason).toBe('ask')
  expect(pip.reason).toMatch(/^📦 Claude quiere instalar programas en tu equipo: «pip x==1»\./)
  const instalar = await comprobar($, 'Bash', { command: 'ts-sistema instalar fd' })
  expect(instalar.decision, instalar.reason).toBe('ask')
  expect(instalar.reason).toMatch(/^📦 Claude quiere instalar programas en tu equipo: «instalar fd»\./)
})

test('el aviso 📦 de instalar sale aunque haya comillas, versiones, corchetes o encadenamientos', async ($, on) => {
  motor(on, APP)
  disco(on)
  for (const command of [
    'ts-sistema pip "requests>=2.0"',
    'ts-sistema pip "pkg[extra]"',
    'ts-perfil instalar && ts-perfil comprobar',
    'ts-perfil "instalar"',
  ]) {
    const r = await comprobar($, 'Bash', { command })
    expect(r.decision, command).toBe('ask')
    expect(r.reason, command).toMatch(/^📦/)
  }
})

test('Claude no cambia la versión del Estudio sin que lo acepte la persona', async ($, on) => {
  motor(on, APP)
  disco(on)
  for (const command of [
    'ts-actualizar instalar',
    'ts-actualizar volver --aqui',
    'ts-actualizar "instalar"',
    'ts-actualizar estado && ts-actualizar instalar --reiniciar',
    'ts-actualizar $X',
    'ts-actualizar modo solo',
    'ts-actualizar al-abrir',
    '/home/ana/.local/share/termstudy/bin/ts-actualizar instalar',
  ]) {
    const r = await comprobar($, 'Bash', { command })
    expect(r.decision, command).toBe('ask')
    expect(r.reason, command).toMatch(/^🔄 Claude quiere cambiar la versión/)
  }
})

test('el aviso 📦 de instalar sale también en PowerShell', async ($, on) => {
  motor(on, { cwd: 'C:\\Users\\Ana\\Estudio\\Historia', entorno: WINDOWS })
  disco(on)
  const r = await comprobar($, 'PowerShell', { command: 'ts-perfil "instalar"' })
  expect(r.decision, r.reason).toBe('ask')
  expect(r.reason).toMatch(/^📦/)
})

test('si lo de debajo falla, dentro del Estudio se niega', async ($, on) => {
  motor(on, { ...APP, verificar: () => { throw new Error('se cayó') } })
  disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`] })
  for (const [tool, input] of [
    ['Write', { file_path: `${ESTUDIO}/Mates/nuevo.md`, content: 'x' }],
    ['Bash', { command: 'ls' }],
    ['Read', { file_path: `${ESTUDIO}/Mates/a.md` }],
  ] as const) {
    const r = await comprobar($, tool, input)
    expect(r, tool).toEqual({
      decision: 'deny',
      reason: 'TermStudy: no se ha podido comprobar si esto toca tus apuntes.',
    })
  }
})

test('carrera: si lo «nuevo» pasa a ser un enlace roto entre el permiso y la escritura, se vuelve a preguntar', async ($, on) => {
  motor(on, APP)
  const nuevo = `${ESTUDIO}/Mates/luego.md`
  const copias = disco(on, {
    archivos: [`${ESTUDIO}/Mates/a.md`],
    enlacesTarde: { [nuevo]: `${HOME}/Nada/aun.md` },
  })
  const r = await $.tool.call({ tool: 'Write', file_path: nuevo, content: 'x' } as never)
  expect(r.result).not.toBe('hecho')
  expect(String(r.text ?? r.deny ?? r.result)).toMatch(/apareció mientras tanto/)
  expect(copias.alEjecutar).toEqual([])
})

test('leer y web', async ($, on) => {
  motor(on, APP)
  disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`, `${TS}/base/x.md`] })
  const libre = (r: { decision: string; reason?: string }) => r.decision === 'allow' && r.reason !== undefined
  expect(libre(await comprobar($, 'WebFetch', { url: 'https://example.org', prompt: 'x' }))).toBe(true)
  expect(libre(await comprobar($, 'WebSearch', { query: 'x' }))).toBe(true)
  expect(libre(await comprobar($, 'Read', { file_path: `${TS}/base/x.md` }))).toBe(true)
  expect(libre(await comprobar($, 'Read', { file_path: 'a.md' }))).toBe(true)
  expect(libre(await comprobar($, 'Read', { file_path: `${TS}/perfil/encargo.md` }))).toBe(true)
  expect(libre(await comprobar($, 'Read', { file_path: `${TS}/cache/x.log` }))).toBe(true)
  expect(libre(await comprobar($, 'Grep', { pattern: 'x' }))).toBe(true)
  expect(libre(await comprobar($, 'Grep', { pattern: 'x', path: `${ESTUDIO}/Otra`, glob: '*.md' }))).toBe(true)
  expect(libre(await comprobar($, 'Glob', { pattern: '**/*.md' }))).toBe(true)
  // Lo demás sigue el camino de siempre.
  expect(libre(await comprobar($, 'Read', { file_path: `${HOME}/.ssh/id_rsa` }))).toBe(false)
  expect(libre(await comprobar($, 'Read', { file_path: `${ESTUDIO}/../.ssh/id_rsa` }))).toBe(false)
  expect(libre(await comprobar($, 'Read', { file_path: `${TS}/datos/panel.json` }))).toBe(false)
  expect(libre(await comprobar($, 'Grep', { pattern: 'x', path: HOME }))).toBe(false)
  expect(libre(await comprobar($, 'Glob', { pattern: '../../**', path: ESTUDIO }))).toBe(false)
  expect(libre(await comprobar($, 'Glob', { pattern: '/etc/*', path: ESTUDIO }))).toBe(false)
  expect(libre(await comprobar($, 'Grep', { pattern: 'x', path: ESTUDIO, glob: '../../.ssh/*' }))).toBe(false)
  expect(libre(await comprobar($, 'Grep', { pattern: 'x', path: ESTUDIO, glob: '/etc/*' }))).toBe(false)
})

const ENTRE_SESIONES = ['SendMessage', 'SendFile', 'SendToProject', 'RemoteTrigger', 'ListAgents',
  'mcp__ccd_session_mgmt__archive_session', 'mcp__ccd_session_mgmt__set_session_permission_mode',
  'mcp__ccd_session__start_session', 'mcp__ccd_session__hand_off_to_session', 'mcp__ccd_session__move_to_cloud',
  'mcp__ccd_window__open_session_in']
const LIBRES = ['mcp__ccd_sidebar__move_sessions', 'mcp__Gmail__send_message', 'mcp__ccd_session__otra', 'Agent']
const PROVEEDOR = { plugin: 'engine', tier: 'core' } as const

test('entre sesiones: negado y sin ofrecer en el Estudio, subagentes incluidos', async ($, on) => {
  motor(on, APP)
  disco(on)
  for (const tool of ENTRE_SESIONES) {
    const r = await comprobar($, tool, {})
    expect(r.decision, tool).toBe('deny')
    expect(r.reason).toMatch(/cada asignatura es su propia conversación/)
    for (const agentId of [undefined, 'sub-1']) {
      const oferta = await $.tool.offer({ tool, provider: PROVEEDOR, for: 'list', ...(agentId ? { agentId } : {}) } as never)
      expect(oferta.isOffered, `${tool} ${agentId}`).toBe(false)
      expect(oferta.breakPromptCache).toBe(true)
    }
  }
  for (const tool of LIBRES) {
    expect((await comprobar($, tool, {})).decision, tool).toBe('allow')
    expect((await $.tool.offer({ tool, provider: PROVEEDOR, for: 'list' } as never)).isOffered, tool).toBe(true)
  }
})

test('entre sesiones: también desde un subagente', async ($, on) => {
  motor(on, APP)
  disco(on)
  for (const tool of ['mcp__ccd_session__start_session', 'SendFile']) {
    const r = await $.tool.call({ tool, agentId: 'sub-1' } as never)
    expect(r.isError).toBe(true)
    expect(r.text).toMatch(/denied by plugin termstudy.*cada asignatura es su propia conversación/)
  }
})

test('subagente: sin persona a quien preguntar, un archivo que existe se queda sin tocar; el perfil, no', async ($, on) => {
  motor(on, APP)
  const copias = disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`] })
  const existente = await $.tool.call({
    tool: 'Edit', file_path: `${ESTUDIO}/Mates/a.md`, old_string: 'a', new_string: 'b', agentId: 'sub-1',
  } as never)
  expect(existente.isError).toBe(true)
  expect(existente.result).not.toBe('hecho')
  const fuera = await $.tool.call({ tool: 'Write', file_path: `${HOME}/fuera.md`, content: 'x', agentId: 'sub-1' } as never)
  expect(fuera.isError).toBe(true)
  expect(copias.alEjecutar).toEqual([])
  const perfil = await $.tool.call({ tool: 'Write', file_path: `${TS}/perfil/a.md`, content: 'x', agentId: 'sub-1' } as never)
  expect(perfil.isError).not.toBe(true)
  expect(perfil.result).toBe('hecho')
})

const HERRAMIENTAS = [
  ['Write', { file_path: `${HOME}/fuera.md`, content: 'x' }],
  ['Write', { file_path: `${ESTUDIO}/Mates/a.md`, content: 'x' }],
  ['Write', { file_path: 'a.md', content: 'x' }],
  ['Bash', { command: 'rm x' }],
  ['Bash', { command: 'bash -c \'rm x\'' }],
  ['Bash', { command: 'echo a > b' }],
  ['Bash', { command: 'ts-perfil montar' }],
  ['Monitor', { command: 'rm x' }],
  ['PowerShell', { command: 'Remove-Item x' }],
  ['Read', { file_path: `${ESTUDIO}/Mates/a.md` }],
  ['WebFetch', { url: 'https://example.org', prompt: 'x' }],
  ['SendMessage', {}],
  ['SendFile', {}],
  ['mcp__ccd_session__start_session', {}],
] as const

for (const [nombre, cwd, entorno] of [
  ['una app fuera de ~/Estudio', `${HOME}/Otra`, ENTORNOS.app],
  ['otro Claude Code', `${ESTUDIO}/Mates`, ENTORNOS.ajena],
  ['el Estudio de terminal', `${ESTUDIO}/Mates`, ENTORNOS.terminal],
] as const) {
  test(`${nombre}: todo pasa a lo de siempre`, async ($, on) => {
    motor(on, { cwd, entorno })
    const copias = disco(on, { archivos: [`${ESTUDIO}/Mates/a.md`] })
    for (const [tool, input] of HERRAMIENTAS) {
      const r = await comprobar($, tool, input)
      expect(r, tool).toEqual({ decision: 'allow' })
    }
    const oferta = await $.tool.offer({ tool: 'SendMessage', provider: PROVEEDOR, for: 'list' } as never)
    expect(oferta.isOffered).not.toBe(false)
    expect((await $.tool.run({ tool: 'Write', file_path: `${ESTUDIO}/Mates/a.md`, content: 'x' } as never)).result).toBe('hecho')
    expect(copias).toEqual([])
  })
}
