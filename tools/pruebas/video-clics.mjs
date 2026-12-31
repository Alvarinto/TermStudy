// Maneja un vídeo montado como lo haría una persona (clics y teclado), en un
// navegador sin ventana. Sin dependencias: Node 22 o posterior y Chromium.
//   node tools/pruebas/video-clics.mjs "<vídeo.html>" [navegador]
import { spawn } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const [video, navegador = 'chromium'] = process.argv.slice(2)
const perfil = mkdtempSync(join(tmpdir(), 'ts-clics-'))
const proceso = spawn(navegador, ['--headless=new', '--remote-debugging-port=0', '--no-first-run', '--disable-gpu',
  '--no-sandbox', '--mute-audio', '--password-store=basic', '--use-mock-keychain', `--user-data-dir=${perfil}`,
  '--window-size=1280,860', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] })
const espera = ms => new Promise(r => setTimeout(r, ms))
let mal = 0
const di = (bien, texto) => { console.log(`${bien ? '✓' : '✗'} ${texto}`); if (!bien) mal = 1 }

try {
  const url = await new Promise((si, no) => {
    let t = ''
    proceso.stderr.on('data', d => { t += d; const m = t.match(/ws:\/\/\S+/); if (m) si(m[0]) })
    setTimeout(() => no(new Error('el navegador no arranca')), 15000)
  })
  const puerto = new URL(url).port
  const pagina = (await (await fetch(`http://127.0.0.1:${puerto}/json`)).json()).find(x => x.type === 'page')
  const ws = new WebSocket(pagina.webSocketDebuggerUrl)
  await new Promise(r => { ws.onopen = r })
  let n = 0
  const pend = new Map(), fallos = []
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data)
    if (m.id) pend.get(m.id)?.(m.result)
    if (m.method === 'Runtime.exceptionThrown') fallos.push(m.params.exceptionDetails.exception?.description ?? 'error')
  }
  const cdp = (method, params = {}) => new Promise(r => { pend.set(++n, r); ws.send(JSON.stringify({ id: n, method, params })) })
  const js = async e => (await cdp('Runtime.evaluate', { expression: e, returnByValue: true })).result?.value
  const clic = async sel => {
    const p = await js(`(()=>{const e=${sel};if(!e||e.hidden)return null;const r=e.getBoundingClientRect();return r.width?[r.x+r.width/2,r.y+r.height/2]:null})()`)
    if (!p) return false
    for (const type of ['mousePressed', 'mouseReleased']) {
      await cdp('Input.dispatchMouseEvent', { type, x: p[0], y: p[1], button: 'left', clickCount: 1 })
    }
    await espera(150)
    return true
  }
  const id = x => `document.getElementById('${x}')`
  const boton = texto => `[...document.querySelectorAll('button')].find(b=>b.offsetParent&&b.textContent.includes('${texto}'))`
  const reloj = () => js(`${id('reloj')}.textContent`)
  const donde = () => js(`${id('donde')}.textContent`)

  await cdp('Runtime.enable')
  await cdp('Page.enable')
  await cdp('Page.navigate', { url: pathToFileURL(resolve(video)).href })
  await espera(1200)
  // Arranca solo (salvo que el sistema pida menos movimiento): si no, con el botón grande.
  if (await js(`!${id('gran-play')}.hidden`)) di(await clic(id('gran-play')), 'el botón grande ▶ se puede pulsar')
  const t0 = await reloj()
  await espera(2300)
  const t1 = await reloj()
  di(t0 !== t1, `avanza (${t0} → ${t1})`)
  await clic(id('play'))
  const p1 = await reloj()
  await espera(1300)
  di(p1 === await reloj(), 'la pausa para de verdad')
  const v0 = await js(`${id('velocidad')}.textContent`)
  await clic(id('velocidad'))
  di(v0 !== await js(`${id('velocidad')}.textContent`), 'cambia la velocidad')
  const c0 = await js('getComputedStyle(document.body).backgroundColor')
  await clic(id('tema'))
  di(c0 !== await js('getComputedStyle(document.body).backgroundColor'), 'cambia entre claro y oscuro')

  const caps = await js(`${id('barra')}.querySelectorAll('button').length`)
  di(caps > 1, `la barra tiene ${caps} capítulos`)
  let preguntas = 0
  for (let c = 0; c < caps; c++) {
    if (c === 0 || !(await donde())) await clic(`${id('barra')}.querySelectorAll('button')[${c}]`)
    // Cerca del final del capítulo, pulsando en el borde derecho de su barra.
    const r = await js(`(()=>{const r=${id('barra')}.querySelectorAll('button')[${c}].getBoundingClientRect();return [r.right-1.5,r.y+r.height/2]})()`)
    for (const type of ['mousePressed', 'mouseReleased']) await cdp('Input.dispatchMouseEvent', { type, x: r[0], y: r[1], button: 'left', clickCount: 1 })
    let listo = false
    for (let i = 0; i < 60 && !listo; i++) {
      await espera(100)
      listo = await js(`!!(${boton('Seguir')}||${boton('Ver otra vez')}||[...document.querySelectorAll('.opcion')].find(b=>b.offsetParent))`)
      if (!listo && i === 8) await clic(id('play'))
    }
    if (!listo) { di(false, `el capítulo ${c + 1} se para al acabar (${await donde()}, ${await reloj()})`); break }
    if (await js(`!![...document.querySelectorAll('.opcion')].find(b=>b.offsetParent)`)) {
      preguntas++
      await clic("[...document.querySelectorAll('.opcion')].find(b=>b.offsetParent)")
      await cdp('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowRight', code: 'ArrowRight' })
      await espera(100)
      const corregida = await js(`!!document.querySelector('.correccion:not([hidden])') && document.querySelectorAll('.opcion.bien').length===1`)
      if (!corregida) di(false, `la pregunta del capítulo ${c + 1} se corrige (y sigue tras →)`)
    }
    if (c < caps - 1 && !(await clic(boton('Seguir')))) { di(false, `«Seguir» del capítulo ${c + 1}: ${await js(`${id('donde')}.textContent+' | '+${id('reloj')}.textContent+' | '+[...document.querySelectorAll('button')].filter(b=>b.offsetParent).map(b=>b.textContent.trim()+(b.disabled?'(no)':'')).join(',')+' | '+JSON.stringify([...document.querySelectorAll('button')].filter(b=>/Seguir/.test(b.textContent)).map(b=>{const r=b.getBoundingClientRect();return [r.x,r.y,r.width]}))`)}`); break }
    if (c === caps - 1) {
      await clic(boton('Seguir')) || await clic(boton('resumen')) || await clic(boton('final'))
      await espera(400)
      const texto = await js('document.body.innerText')
      di(/fin del vídeo/i.test(texto) && /de dónde sale/i.test(texto), `llega al resumen con las fuentes (${preguntas} preguntas contestadas)`)
    }
  }
  await clic(id('play'))
  await espera(200)
  di(await js(`${id('donde')}.textContent.startsWith('Capítulo 1 ') && ${id('final')}.hidden`), 'el botón ▶ desde el resumen vuelve al principio')
  await cdp('Input.dispatchKeyEvent', { type: 'keyDown', key: ' ', code: 'Space' })
  // ── Determinismo: llegar a «t» fotograma a fotograma = saltar a «t» ──
  const igual = await js(`(()=>{
    const capas=['capa-escena','capa-titulo'].map(x=>document.getElementById(x))
    const vaciar=()=>capas.forEach(c=>{c.textContent='';c._mapa=undefined})
    const foto=n=>n.nodeType===3?n.textContent:'<'+n.localName+' '+[...n.attributes].map(a=>a.name+'='+a.value).sort().join(' ')+'>'+[...n.childNodes].map(foto).join('')
    const distintos=[]
    for(let c=0;c<${caps};c++){
      vaciar()
      let t=0
      for(const meta of [0.7,2.1,3.6,5.4,7.6,9.3,11.8,13.7]){
        for(;t<meta;t+=0.1) TSVideo.pintar(c,t)
        TSVideo.pintar(c,meta)
        const seguido=capas.map(foto).join('')
        const guardado=capas.map(x=>[[...x.childNodes],x._mapa])
        vaciar(); TSVideo.pintar(c,meta)
        if(seguido!==capas.map(foto).join('')) distintos.push((c+1)+':'+meta)
        capas.forEach((x,i)=>{x.textContent='';x.append(...guardado[i][0]);x._mapa=guardado[i][1]})
      }
    }
    return distintos.join(' ')||'ninguno'
  })()`)
  di(igual === 'ninguno', `seguir hasta un instante y saltar a él dibujan lo mismo (distintos: ${igual})`)

  // ── Teclado ──
  const tecla = async (key, code, vk, text) => {
    await cdp('Input.dispatchKeyEvent', { type: 'keyDown', key, code, windowsVirtualKeyCode: vk, text })
    await cdp('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode: vk })
    await espera(150)
  }
  const espacio = () => tecla(' ', 'Space', 32, ' ')
  const estado = () => js(`${id('play')}.getAttribute('aria-label')`)
  const direccion = pathToFileURL(resolve(video)).href
  const abrir = async ancla => {
    await cdp('Page.navigate', { url: 'about:blank' })
    await cdp('Page.navigate', { url: `${direccion}#${ancla}` })
    await espera(900)
  }
  await abrir('cap=1')
  await clic(id('play'))
  const antes = await estado()
  await espacio()
  di(antes === 'Reproducir' && await estado() === 'Pausa', 'tras pulsar un mando con el ratón, espacio sigue o pausa')
  await clic(id('velocidad'))
  const v1 = await js(`${id('velocidad')}.textContent`)
  await espacio()
  di(v1 === await js(`${id('velocidad')}.textContent`), 'y no repite el último botón pulsado')
  await js(`${id('velocidad')}.focus()`)
  await espacio()
  const v2 = await js(`${id('velocidad')}.textContent`)
  await tecla('Enter', 'Enter', 13, '\r')
  di(v2 !== v1 && v2 !== await js(`${id('velocidad')}.textContent`), 'con el foco del teclado, espacio y Enter activan el botón')
  let conPregunta = 0   // el primer capítulo que tenga
  for (let c = 1; c <= caps && !conPregunta; c++) {
    await abrir(`cap=${c}&pregunta`)
    if (await js(`!!document.querySelector('.tarjeta .opcion')`)) conPregunta = c
  }
  await espacio()
  if (conPregunta) di(await js(`document.activeElement.classList.contains('tarjeta') && !document.querySelector('.opcion[disabled]')`),
    'al salir la pregunta, espacio no la contesta')

  // ── Índice de capítulos ──
  const fila = i => `document.querySelectorAll('.fila')[${i}]`
  const visible = () => js(`${id('indice')}.getBoundingClientRect().width>0`)
  await abrir('cap=1&t=1')
  di(await visible() && await js(`document.querySelectorAll('.fila').length`) === caps, `el índice está a un lado, con sus ${caps} capítulos`)
  di(await js(`${id('indice')}.getBoundingClientRect().right<=${id('marco')}.getBoundingClientRect().left+1`), 'y no tapa el vídeo')
  await clic(fila(caps - 1))
  const parte = await donde()
  await espera(700)
  di(parte.startsWith(`Capítulo ${caps} `) && await estado() === 'Pausa' && await js(`${fila(caps - 1)}.getAttribute('aria-current')`) === 'step',
    `un clic en el índice va a esa parte y sigue (${parte})`)
  await espacio()
  di(await estado() === 'Reproducir', 'y después, espacio pausa')
  await clic(id('ver-indice'))
  const oculto = !(await visible())
  await clic(id('ver-indice'))
  di(oculto && await visible(), 'el botón ☰ lo esconde y lo vuelve a enseñar')
  if (conPregunta) {
    await abrir(`cap=${conPregunta}&pregunta`)
    await clic("[...document.querySelectorAll('.opcion')].find(b=>b.offsetParent)")
    di(await js(`/✓|✗/.test(${fila(conPregunta - 1)}.textContent)`), 'el índice apunta la respuesta')
    di(await clic(fila(0)) && (await donde()).startsWith('Capítulo 1 ') && await js(`${id('final')}.hidden`), 'con la pregunta abierta, el índice sigue valiendo')
  }

  // ── Ventanas bajas y estrechas ──
  const ventana = (width, height) => cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false })
  for (const [w, h] of [[1093, 500], [910, 420]]) {
    await ventana(w, h)
    await abrir('cap=1&t=9')
    const [mw, mh] = await js(`(()=>{const r=${id('marco')}.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)]})()`)
    di(mh > h * 0.5 && mw > mh, `en una ventana de ${w}×${h} el vídeo se ve (${mw}×${mh})`)
  }
  await ventana(420, 800)
  await abrir('cap=1&t=9')
  const cerrado = !(await visible())
  await clic(id('ver-indice'))
  const abierto = await visible()
  await clic(fila(1))
  di(cerrado && abierto && !(await visible()) && (await donde()).startsWith('Capítulo 2 '), 'en una ventana estrecha, el índice se abre encima y se quita al elegir')
  await abrir('cap=1&t=9')
  const cabe = await js(`(()=>{const s=${id('subtitulo')};s.firstElementChild.textContent='palabra larga y '.repeat(9)
    return s.scrollHeight<=s.clientHeight+1 && s.getBoundingClientRect().bottom<=${id('mandos')}.getBoundingClientRect().top+1})()`)
  di(cabe, 'un subtítulo largo en una ventana estrecha no pisa los mandos')
  await cdp('Emulation.clearDeviceMetricsOverride')

  // ── Fórmulas: marcas repetidas, tres tiempos y paréntesis ──
  await abrir('cap=1&t=0')
  const formula = (pasos, cuerpo) => js(`(()=>{video({titulo:'F',capitulos:[{titulo:'F',duracion:10,
    dibujar:(e,t)=>e.formula('ec',{x:640,y:360,paso:t,pasos:${JSON.stringify(pasos)}})}]})
    const ver=()=>[...document.querySelectorAll('[data-id=ec] > g')].filter(g=>+g.getAttribute('opacity')>0.05)
    const textos=()=>ver().flatMap(g=>[...g.querySelectorAll('text')])
    ${cuerpo}})()`)
  const juntar = await formula(['x#a + x#a = 6', '2x#a = 6', 'x#a + x#a = 6'], `
    const cuantas=[]
    for(const meta of [0,0.2,0.4,1,1.5,2]){for(let t=0;t<meta;t+=0.05)TSVideo.pintar(0,t);TSVideo.pintar(0,meta)
      cuantas.push(textos().filter(x=>x.textContent.includes('x')).length)}
    return cuantas.join(' ')`)
  di(juntar === '2 2 2 1 1 2', `dos trozos con la misma marca se ven, se juntan y se separan (${juntar})`)
  const tiempos = await formula(['x^2 + 6x#b = 7#c', '( x + 3 )^2 = 16#c'], `
    const mal=[]
    for(let t=0;t<=1.001;t+=0.02){TSVideo.pintar(0,t)
      const p=ver().map(g=>g.getAttribute('data-papel'))
      if(p.includes('sale')&&p.includes('entra'))mal.push(t.toFixed(2))}
    return mal.join(' ')||'ninguno'`)
  di(tiempos === 'ninguno', `lo que entra no se ve a la vez que lo que se va (instantes: ${tiempos})`)
  const hueco = await formula(['( x + 3 )^2'], `TSVideo.pintar(0,0)
    const c=textos().map(x=>x.getBoundingClientRect())
    const escala=document.getElementById('lienzo').getScreenCTM().a
    return [Math.round((c[1].left-c[0].right)/escala),Math.round((c[4].left-c[3].right)/escala)].join(' ')`)
  di(hueco.split(' ').every(v => Math.abs(v) <= 4), `sin hueco por dentro de los paréntesis (${hueco})`)

  // ── Voz (de pega): el final de una frase cancelada no cuenta ──
  await cdp('Page.addScriptToEvaluateOnNewDocument', { source: `
    window.frases=[]
    window.SpeechSynthesisUtterance=class{constructor(t){this.text=t}}
    Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{
      getVoices:()=>[{lang:'es-ES',localService:true}],speak:u=>frases.push(u),cancel(){},addEventListener(){}}})` })
  await abrir('cap=1&t=0')
  await clic(id('voz'))
  await clic(id('gran-play'))
  await clic(id('play'))
  await clic(id('play'))
  await js(`frases.slice(0,-1).forEach(u=>u.onend&&u.onend())`)
  // Se para al llegar a la frase siguiente, que en cada vídeo empieza en un segundo distinto.
  let retenido = '', parado = false
  for (let i = 0; i < 10 && !parado; i++) {
    await espera(1300)
    const r = await reloj()
    parado = r === retenido
    retenido = r
  }
  await js(`frases[frases.length-1].onend()`)
  await espera(1300)
  const suelto = await reloj()
  di(parado && suelto !== retenido, `la voz espera a su frase (${retenido} → ${suelto})`)

  di(fallos.length === 0, `sin errores de JavaScript${fallos.length ? `: ${fallos[0]}` : ''}`)
  ws.close()
} catch (e) {
  di(false, String(e.message ?? e))
} finally {
  proceso.kill()
  await espera(300)
  rmSync(perfil, { recursive: true, force: true, maxRetries: 3 })
}
process.exit(mal)
