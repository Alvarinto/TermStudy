/* Motor de los vídeos de TermStudy. Sin dependencias ni conexión.
   Cada fotograma es función solo del capítulo y del segundo «t»: las escenas
   describen lo que se ve y el motor lo pinta. La referencia está en API.md. */
'use strict';
(function () {
  const ANCHO = 1280, ALTO = 720, LETRA_MIN = 28;
  const SVG = 'http://www.w3.org/2000/svg';
  const FUENTE = 'system-ui, "Segoe UI", "Noto Sans", Cantarell, Ubuntu, Arial, sans-serif';
  const ROLES = ['principal', 'segundo', 'tercero', 'acento', 'ok', 'mal', 'texto', 'fondo',
    'apagado', 'superficie', 'sobre', 'borde'];

  const errores = [];
  const avisos = new Set();
  let datos = null;

  // ── Errores, con la línea del archivo de escenas ─────────────────────
  const primeraLinea = () => {
    const m = document.querySelector('meta[name="ts-linea-escenas"]');
    return m ? Number(m.content) || 0 : 0;
  };
  function enEscenas(linea) {
    const n = linea - primeraLinea() + 1;
    return primeraLinea() && n > 0 ? ' (línea ' + n + ' de las escenas)' : '';
  }
  function apuntarError(texto) {
    if (errores.length < 30 && !errores.includes(texto)) errores.push(texto);
  }
  function describir(err) {
    // La primera línea de la pila que caiga en las escenas (las de arriba
    // pueden ser del motor, que es quien avisa de que falta un dato).
    const lineas = [...String((err && err.stack) || '').matchAll(/:(\d+):\d+\)?\s*$/gm)];
    const suya = lineas.map((m) => enEscenas(Number(m[1]))).find(Boolean);
    return String((err && err.message) || err) + (suya || '');
  }
  window.addEventListener('error', (ev) => apuntarError(ev.message + enEscenas(ev.lineno)));

  // ── Transiciones y utilidades (también para las escenas) ─────────────
  const limitar = (v, a, b) => Math.min(b, Math.max(a, v));
  const SUAVIZADOS = {
    lineal: (p) => p,
    suave: (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2),
    entrada: (p) => p * p * p,
    salida: (p) => 1 - Math.pow(1 - p, 3),
    rebote: (p) => 1 + 2.7 * Math.pow(p - 1, 3) + 1.7 * Math.pow(p - 1, 2),
  };
  function tramo(t, inicio, fin, suavizado) {
    const p = fin > inicio ? limitar((t - inicio) / (fin - inicio), 0, 1) : (t >= fin ? 1 : 0);
    return (SUAVIZADOS[suavizado] || SUAVIZADOS.suave)(p);
  }
  function entre(a, b, p) {
    if (Array.isArray(a)) return a.map((v, i) => entre(v, b[i], p));
    return a + (b - a) * p;
  }
  function color(nombre) {
    if (nombre === undefined || nombre === null) return 'var(--texto)';
    if (ROLES.includes(nombre)) return 'var(--' + nombre + ')';
    if (/^color-mix\(|^var\(/.test(nombre)) return nombre;
    avisos.add('color desconocido «' + nombre + '» (usa: ' + ROLES.join(', ') + ')');
    return 'var(--texto)';
  }
  function mezcla(a, b, p) {
    return 'color-mix(in srgb, ' + color(b) + ' ' + (limitar(p, 0, 1) * 100).toFixed(1) + '%, ' + color(a) + ')';
  }
  const velo = (c, pct) => 'color-mix(in srgb, ' + color(c) + ' ' + pct + '%, var(--superficie))';
  function azar(semilla, i) {
    let x = (Math.imul((semilla | 0) + 1, 374761393) + Math.imul((i | 0) + 1, 668265263)) | 0;
    x = Math.imul(x ^ (x >>> 13), 1274126177);
    return ((x ^ (x >>> 16)) >>> 0) / 4294967296;
  }
  const n2 = (v) => {
    if (!Number.isFinite(v)) {
      avisos.add('hay una posición o un tamaño que no es un número');
      return 0;
    }
    return Math.round(v * 100) / 100;
  };

  // ── Texto: marcas, medida y ajuste de línea ──────────────────────────
  // *cursiva*, H_2O, x^2, x_{10}, e^{-x}; «\» delante quita la marca.
  function trocear(texto) {
    const s = String(texto === undefined || texto === null ? '' : texto);
    const runs = [];
    let actual = '', cursiva = false;
    const cerrar = () => { if (actual) runs.push({ t: actual, n: 0, i: cursiva }); actual = ''; };
    for (let k = 0; k < s.length; k++) {
      const ch = s[k], resto = s.slice(k + 1);
      if (ch === '\\' && /^[_^*\\]/.test(resto)) { actual += s[++k]; continue; }
      if (ch === '*') {
        if (cursiva) { cerrar(); cursiva = false; continue; }
        if (/^[^\s*][^*]*\*/.test(resto)) { cerrar(); cursiva = true; continue; }
      }
      if ((ch === '_' || ch === '^') && k > 0 && !/\s/.test(s[k - 1])) {
        const m = /^\{([^{}]*)\}/.exec(resto) || /^([+\-−]?\d+[+\-−]?|[+\-−]|[A-Za-z](?![A-Za-zÀ-ÿ]))/.exec(resto);
        if (m) {
          cerrar();
          runs.push({ t: m[1], n: ch === '^' ? 1 : -1, i: cursiva });
          k += m[0].length;
          continue;
        }
      }
      actual += ch;
    }
    cerrar();
    return runs;
  }
  const plano = (texto) => trocear(texto).map((r) => r.t).join('');

  const pincel = document.createElement('canvas').getContext('2d');
  const medidas = new Map();
  function medir(t, tam, peso, cursiva) {
    const clave = tam + '|' + peso + '|' + (cursiva ? 1 : 0) + '|' + t;
    let w = medidas.get(clave);
    if (w === undefined) {
      pincel.font = (cursiva ? 'italic ' : '') + peso + ' ' + tam + 'px ' + FUENTE;
      w = pincel.measureText(t).width;
      if (medidas.size > 5000) medidas.clear();
      medidas.set(clave, w);
    }
    return w;
  }
  const anchoRun = (r, tam, peso) => medir(r.t, r.n ? tam * 0.66 : tam, peso, r.i);

  // Reparte el texto en líneas que quepan en «ancho».
  function componer(texto, tam, peso, ancho) {
    const lineas = [];
    let maximo = 0, sobra = false;
    for (const parrafo of String(texto === undefined || texto === null ? '' : texto).split('\n')) {
      const palabras = [];
      let palabra = [];
      for (const r of trocear(parrafo)) {
        const partes = r.n ? [r.t] : r.t.split(/( )/);
        for (const p of partes) {
          if (!r.n && p === ' ') { if (palabra.length) palabras.push(palabra); palabra = []; } else if (p) palabra.push({ t: p, n: r.n, i: r.i });
        }
      }
      if (palabra.length) palabras.push(palabra);
      let linea = [], w = 0;
      const espacio = medir(' ', tam, peso, false);
      const cerrar = () => { lineas.push({ runs: linea, w }); maximo = Math.max(maximo, w); linea = []; w = 0; };
      for (const p of palabras) {
        const wp = p.reduce((a, r) => a + anchoRun(r, tam, peso), 0);
        if (linea.length && ancho && w + espacio + wp > ancho) cerrar();
        if (ancho && wp > ancho) sobra = true;
        if (linea.length) { linea.push({ t: ' ', n: 0, i: false }); w += espacio; }
        linea.push(...p);
        w += wp;
      }
      cerrar();
    }
    return { lineas, w: maximo, alto: lineas.length * tam * 1.28, tam, peso, sobra };
  }

  // ── Nodos ────────────────────────────────────────────────────────────
  const nodo = (tag, k, a, c) => ({ tag, k, a: a || {}, c });

  function lineasSvg(k, comp, x, y, alinear, relleno) {
    const ancla = alinear === 'izquierda' ? 'start' : alinear === 'derecha' ? 'end' : 'middle';
    const alto = comp.tam * 1.28;
    const arriba = y - comp.alto / 2;
    return nodo('g', k, { 'data-texto': '1' }, comp.lineas.map((l, i) => {
      let nivel = 0;
      const trozos = l.runs.map((r, j) => {
        const destino = r.n > 0 ? -0.42 * comp.tam : r.n < 0 ? 0.18 * comp.tam : 0;
        const a = { dy: n2(destino - nivel) };
        nivel = destino;
        if (r.n) a['font-size'] = n2(comp.tam * 0.66);
        if (r.i) a['font-style'] = 'italic';
        const t = nodo('tspan', 'r' + j, a);
        t.s = r.t;
        return t;
      });
      return nodo('text', 'l' + i, {
        x: n2(x), y: n2(arriba + alto * i + alto / 2 + comp.tam * 0.35), 'text-anchor': ancla,
        'font-size': comp.tam, 'font-weight': comp.peso, style: 'fill:' + relleno + ';white-space:pre',
      }, trozos);
    }));
  }

  function letra(tam, porDefecto) {
    const t = tam || porDefecto;
    if (t < LETRA_MIN) {
      avisos.add('letra de ' + t + ' subida a ' + LETRA_MIN + ' (es el mínimo)');
      return LETRA_MIN;
    }
    return t;
  }

  // Texto centrado en una caja: si no cabe, baja hasta la letra mínima.
  function encajar(texto, o, w, h, peso) {
    let tam = letra(o.tam, 32);
    let comp = componer(texto, tam, peso, w);
    while ((comp.alto > h || comp.sobra) && tam > LETRA_MIN) {
      tam = Math.max(LETRA_MIN, tam - 2);
      comp = componer(texto, tam, peso, w);
    }
    if (comp.alto > h + 6 || comp.sobra) avisos.add('no cabe en su forma: «' + plano(texto).slice(0, 50) + '»');
    return comp;
  }

  function aspecto(o, porDefecto) {
    const c = o.color || 'principal';
    const estilo = o.estilo || porDefecto || 'suave';
    const grosor = o.grosor || 3;
    if (estilo === 'solido') return { fondo: 'fill:' + color(c), tinta: 'var(--sobre)' };
    if (estilo === 'borde') return { fondo: 'fill:var(--superficie);stroke:' + color(c) + ';stroke-width:' + grosor, tinta: 'var(--texto)' };
    if (estilo === 'nada') return { fondo: 'fill:none', tinta: 'var(--texto)' };
    return { fondo: 'fill:' + velo(c, 16) + ';stroke:' + color(c) + ';stroke-width:' + grosor, tinta: 'var(--texto)' };
  }

  // ── Trazados ─────────────────────────────────────────────────────────
  // Puntos de una línea quebrada, o suave si pasa por ellos con curvas.
  function muestrear(puntos, suave, cerrado) {
    let p = puntos.map((q) => [q[0], q[1]]);
    if (cerrado && p.length) p.push(p[0]);
    if (!suave || p.length < 3) return p;
    const n = p.length, fuera = [p[0]];
    const en = (i) => (cerrado ? p[((i % (n - 1)) + (n - 1)) % (n - 1)] : p[limitar(i, 0, n - 1)]);
    for (let i = 0; i < n - 1; i++) {
      const a = en(i - 1), b = en(i), c = en(i + 1), d = en(i + 2);
      for (let s = 1; s <= 24; s++) {
        const u = s / 24, u2 = u * u, u3 = u2 * u;
        fuera.push([0, 1].map((k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u2 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u3)));
      }
    }
    return fuera;
  }
  const largo = (p) => p.reduce((a, q, i) => a + (i ? Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0), 0);
  // El trozo inicial (fracción f) de una línea, y su último punto y ángulo.
  function recortar(p, f) {
    const meta = largo(p) * limitar(f, 0, 1);
    const fuera = [p[0]];
    let hecho = 0, angulo = 0;
    for (let i = 1; i < p.length; i++) {
      const dx = p[i][0] - p[i - 1][0], dy = p[i][1] - p[i - 1][1], l = Math.hypot(dx, dy);
      if (!l) continue;
      angulo = Math.atan2(dy, dx);
      if (hecho + l >= meta) {
        const u = (meta - hecho) / l;
        fuera.push([p[i - 1][0] + dx * u, p[i - 1][1] + dy * u]);
        break;
      }
      hecho += l;
      fuera.push(p[i]);
    }
    return { puntos: fuera, fin: fuera[fuera.length - 1], angulo };
  }
  // Lo que una pieza compuesta pasa a su grupo (sin posición: ya va dentro).
  const comun = (o) => ({ opacidad: o.opacidad, atenuar: o.atenuar, resaltar: o.resaltar });
  const trazo = (p) => p.map((q, i) => (i ? 'L' : 'M') + n2(q[0]) + ' ' + n2(q[1])).join('');
  const estiloTrazo = (c, grosor, extra) => 'fill:none;stroke:' + color(c) + ';stroke-width:' + grosor +
    ';stroke-linecap:round;stroke-linejoin:round' + (extra || '');

  // ── Lienzo: lo que las escenas reciben como «e» ──────────────────────
  class Lienzo {
    constructor(ctx) {
      this.ctx = ctx;
      this.nodos = [];
      this.claves = new Set();
      this.t = ctx.t;
      this.duracion = ctx.duracion;
      this.ancho = ANCHO;
      this.alto = ALTO;
    }

    tramo(t, a, b, s) { return tramo(t, a, b, s); }
    entre(a, b, p) { return entre(a, b, p); }
    mezcla(a, b, p) { return mezcla(a, b, p); }
    azar(s, i) { return azar(s, i); }

    // Añade un grupo con clave estable, con opacidad, atenuado y resaltado.
    _meter(id, o, hijos) {
      const op = limitar(o.opacidad === undefined ? 1 : o.opacidad, 0, 1) * (1 - 0.72 * limitar(o.atenuar || 0, 0, 1));
      let k = String(id);
      if (this.claves.has(k)) {
        avisos.add('clave repetida «' + k + '»: cada pieza necesita la suya');
        while (this.claves.has(k)) k += '+';
      }
      this.claves.add(k);
      if (!(op > 0.004)) return;
      const a = { 'data-id': k };
      if (op < 0.999) a.opacity = n2(op);
      if (o.movil) a['data-movil'] = '1';
      if (o.resaltar > 0) a.style = 'filter:drop-shadow(0 0 ' + n2(14 * limitar(o.resaltar, 0, 1)) + 'px ' + color('acento') + ')';
      this.nodos.push(nodo('g', k, a, hijos.filter(Boolean)));
    }

    _dentro(fn) {
      const g = new Lienzo(this.ctx);
      if (fn) fn(g);
      return g;
    }

    caja(id, o) {
      const w = o.w || 260, h = o.h || 110, as = aspecto(o);
      const hijos = [nodo('rect', 'f', { x: n2(o.x), y: n2(o.y), width: n2(w), height: n2(h), rx: o.radio === undefined ? 18 : o.radio, style: as.fondo })];
      if (o.texto !== undefined) {
        const comp = encajar(o.texto, o, w - 32, h - 8, o.peso || 600);
        hijos.push(lineasSvg('t', comp, o.x + w / 2, o.y + h / 2, 'centro', as.tinta));
      }
      this._meter(id, o, hijos);
    }

    circulo(id, o) {
      const r = o.r || 60, as = aspecto(o);
      const hijos = [nodo('circle', 'f', { cx: n2(o.x), cy: n2(o.y), r: n2(r), style: as.fondo })];
      if (o.texto !== undefined) {
        const comp = encajar(o.texto, o, r * 1.7, r * 1.7, o.peso || 600);
        hijos.push(lineasSvg('t', comp, o.x, o.y, 'centro', as.tinta));
      }
      this._meter(id, o, hijos);
    }

    linea(id, o) {
      this.camino(id, Object.assign({}, o, { puntos: [o.de, o.a], grosor: o.grosor || 4, color: o.color || 'apagado' }));
    }

    camino(id, o) {
      const c = o.color || 'principal', grosor = o.grosor || 4;
      const f = o.progreso === undefined ? 1 : limitar(o.progreso, 0, 1);
      if (f <= 0) return this._meter(id, o, []);
      const extra = (o.discontinua && f >= 1 ? ';stroke-dasharray:14 12' : '');
      let estilo = estiloTrazo(c, grosor, extra);
      if (o.relleno) estilo = estilo.replace('fill:none', 'fill:' + velo(o.relleno, 24));
      let a;
      if (o.d) {
        a = { d: o.d, style: estilo };
        // Solo al trazarlo: con pathLength=1, la línea discontinua saldría entera.
        if (f < 1) { a.pathLength = 1; a['stroke-dasharray'] = n2(f) + ' 2'; }
      } else {
        const p = muestrear(o.puntos, o.suave, o.cerrado);
        a = { d: trazo(f < 1 ? recortar(p, f).puntos : p) + (o.cerrado && f >= 1 ? 'Z' : ''), style: estilo };
      }
      this._meter(id, o, [nodo('path', 'p', a)]);
    }

    flecha(id, o) {
      const c = o.color || 'texto', grosor = o.grosor || 5;
      const f = o.progreso === undefined ? 1 : limitar(o.progreso, 0, 1);
      if (f <= 0) return this._meter(id, o, []);
      const [x1, y1] = o.de, [x2, y2] = o.a;
      const d = Math.hypot(x2 - x1, y2 - y1) || 1;
      const nx = (y2 - y1) / d, ny = -(x2 - x1) / d, curva = o.curva || 0;
      const cx = (x1 + x2) / 2 + nx * curva * 2, cy = (y1 + y2) / 2 + ny * curva * 2;
      const p = [];
      for (let i = 0; i <= 48; i++) {
        const u = i / 48, v = 1 - u;
        p.push([v * v * x1 + 2 * v * u * cx + u * u * x2, v * v * y1 + 2 * v * u * cy + u * u * y2]);
      }
      const total = largo(p), punta = grosor * 3.6;
      const r = recortar(p, f);
      const [tx, ty] = r.fin;
      const vastago = recortar(p, Math.max(0, f - (punta * 0.8) / total)).puntos;
      const ala = (s) => n2(tx - punta * Math.cos(r.angulo) + s * punta * 0.62 * Math.sin(r.angulo)) + ' ' +
        n2(ty - punta * Math.sin(r.angulo) - s * punta * 0.62 * Math.cos(r.angulo));
      const hijos = [
        f * total > punta * 0.8 ? nodo('path', 'p', { d: trazo(vastago), style: estiloTrazo(c, grosor) }) : null,
        nodo('path', 'h', { d: 'M' + n2(tx) + ' ' + n2(ty) + 'L' + ala(1) + 'L' + ala(-1) + 'Z', style: 'fill:' + color(c) }),
      ];
      if (o.texto !== undefined) {
        const comp = componer(o.texto, letra(o.tam, 28), 600, o.ancho || 280);
        const mx = 0.25 * x1 + 0.5 * cx + 0.25 * x2, my = 0.25 * y1 + 0.5 * cy + 0.25 * y2;
        const lado = curva < 0 ? -1 : 1;
        const sep = 16 + Math.abs(nx) * comp.w / 2 + Math.abs(ny) * comp.alto / 2;
        const t = lineasSvg('t', comp, mx + nx * sep * lado, my + ny * sep * lado, 'centro', color(c));
        t.a.opacity = n2(tramo(f, 0.6, 1));
        hijos.push(t);
      }
      this._meter(id, o, hijos);
    }

    texto(id, o) {
      const tam = letra(o.tam, 32);
      const comp = componer(o.texto, tam, o.peso || 500, o.ancho || 0);
      this._meter(id, o, [lineasSvg('t', comp, o.x, o.y, o.alinear || 'centro', color(o.color || 'texto'))]);
      return { w: comp.w, h: comp.alto };
    }

    etiqueta(id, o) {
      const c = o.color || 'principal';
      const comp = componer(o.texto, letra(o.tam, 28), 600, o.ancho || 300);
      const w = comp.w + 32, h = comp.alto + 16;
      const f = o.progreso === undefined ? 1 : limitar(o.progreso, 0, 1);
      const [px, py] = o.punto;
      const dx = px - o.x, dy = py - o.y;
      const corte = Math.min(1, (w / 2) / Math.abs(dx || 1e-9), (h / 2) / Math.abs(dy || 1e-9));
      const ini = [o.x + dx * corte, o.y + dy * corte];
      const fin = entre(ini, [px, py], tramo(f, 0, 0.7));
      const texto = lineasSvg('t', comp, o.x, o.y, 'centro', 'var(--texto)');
      this._meter(id, Object.assign({}, o, { opacidad: (o.opacidad === undefined ? 1 : o.opacidad) * tramo(f, 0, 0.3) }), [
        nodo('path', 'l', { d: trazo([ini, fin]), style: estiloTrazo(c, 3) }),
        nodo('circle', 'p', { cx: n2(fin[0]), cy: n2(fin[1]), r: 6, style: 'fill:' + color(c) }),
        nodo('rect', 'f', { x: n2(o.x - w / 2), y: n2(o.y - h / 2), width: n2(w), height: n2(h), rx: 12, style: aspecto({ color: c }).fondo }),
        texto,
      ]);
    }

    grupo(id, o, fn) {
      const g = this._dentro(fn);
      const [cx, cy] = o.centro || [0, 0];
      const t = 'translate(' + n2((o.x || 0) + cx) + ' ' + n2((o.y || 0) + cy) + ') rotate(' + n2(o.girar || 0) +
        ') scale(' + n2(o.escala === undefined ? 1 : o.escala) + ') translate(' + n2(-cx) + ' ' + n2(-cy) + ')';
      this._meter(id, o, [nodo('g', 'm', { transform: t }, g.nodos)]);
    }

    // Halo discontinuo que rodea una zona para llamar la atención.
    resaltar(id, o) {
      const p = o.p === undefined ? 1 : limitar(o.p, 0, 1);
      const m = (1 - p) * 30;
      this._meter(id, Object.assign({}, o, { opacidad: p, resaltar: 0 }), [nodo('rect', 'f', {
        x: n2(o.x - m), y: n2(o.y - m), width: n2(o.w + 2 * m), height: n2(o.h + 2 * m), rx: 22,
        style: 'fill:none;stroke:' + color(o.color || 'acento') + ';stroke-width:6;stroke-dasharray:18 10',
      })]);
    }

    camara(o) {
      this.ctx.camara = { x: o.x === undefined ? ANCHO / 2 : o.x, y: o.y === undefined ? ALTO / 2 : o.y, zoom: o.zoom || 1 };
    }

    // ── Historias, leyes y trámites ────────────────────────────────────
    personaje(id, o) {
      const c = o.color || 'principal', s = (o.alto || 220) / 220;
      const gesto = o.gesto || 'neutro', brazo = o.brazo || 'abajo';
      const linea = (k, d, g) => nodo('path', k, { d, style: estiloTrazo(c, g || 13) });
      const boca = { contento: 'M-13 -163Q0 -150 13 -163', preocupado: 'M-13 -155Q0 -168 13 -155', duda: 'M-12 -157L12 -163', neutro: 'M-11 -159L11 -159' };
      const brazos = {
        izq: brazo === 'señala-izq' ? 'M-30 -122L-74 -130L-112 -136' : 'M-30 -122L-50 -90L-52 -58',
        der: brazo === 'señala' ? 'M30 -122L74 -130L112 -136' : brazo === 'saluda' ? 'M30 -122L62 -130L70 -178' : 'M30 -122L50 -90L52 -58',
      };
      const cuerpo = nodo('g', 'c', { transform: 'translate(' + n2(o.x) + ' ' + n2(o.y) + ') scale(' + n2(s) + ')' }, [
        linea('p1', 'M-15 -60L-18 -6'), linea('p2', 'M15 -60L18 -6'),
        linea('b1', brazos.izq, 11), linea('b2', brazos.der, 11),
        nodo('path', 't', { d: 'M-34 -56V-108Q-34 -138 0 -138Q34 -138 34 -108V-56Q34 -48 26 -48H-26Q-34 -48 -34 -56Z', style: 'fill:' + color(c) }),
        nodo('circle', 'k', { cx: 0, cy: -172, r: 32, style: 'fill:var(--superficie);stroke:' + color(c) + ';stroke-width:6' }),
        nodo('circle', 'o1', { cx: -11, cy: -178, r: 4, style: 'fill:var(--texto)' }),
        nodo('circle', 'o2', { cx: 11, cy: -178, r: 4, style: 'fill:var(--texto)' }),
        nodo('path', 'm', { d: boca[gesto] || boca.neutro, style: estiloTrazo('texto', 4) }),
      ]);
      const hijos = [cuerpo];
      if (o.nombre) hijos.push(lineasSvg('n', componer(o.nombre, 28, 700, 0), o.x, o.y + 26, 'centro', 'var(--texto)'));
      if (o.dice) {
        const comp = componer(o.dice, letra(o.tam, 28), 500, o.anchoDice || 320);
        const w = comp.w + 40, h = comp.alto + 24;
        const bx = limitar(o.x, w / 2 + 16, ANCHO - w / 2 - 16);
        const abajo = o.y - 220 * s - 4;
        const cola = limitar(o.x, bx - w / 2 + 30, bx + w / 2 - 30);
        hijos.push(nodo('g', 'd', { opacity: n2(o.verDice === undefined ? 1 : limitar(o.verDice, 0, 1)) }, [
          nodo('rect', 'f', { x: n2(bx - w / 2), y: n2(abajo - h - 16), width: n2(w), height: n2(h), rx: 18, style: aspecto({ color: c, estilo: 'borde' }).fondo }),
          nodo('path', 'c', { d: 'M' + n2(cola - 14) + ' ' + n2(abajo - 18) + 'L' + n2(o.x) + ' ' + n2(abajo + 2) + 'L' + n2(cola + 14) + ' ' + n2(abajo - 18), style: 'fill:var(--superficie);stroke:' + color(c) + ';stroke-width:3' }),
          lineasSvg('t', comp, bx, abajo - 16 - h / 2, 'centro', 'var(--texto)'),
        ]));
      }
      this._meter(id, o, hijos);
    }

    documento(id, o) {
      const c = o.color || 'principal', w = o.w || 560, m = 36;
      const cita = componer(o.cita, letra(o.tam, 30), 400, w - 2 * m);
      const art = o.articulo ? componer(o.articulo, 34, 700, w - 2 * m) : null;
      const tit = o.titulo ? componer(o.titulo, 28, 600, w - 2 * m - 30) : null;
      const alto = 28 + (tit ? tit.alto + 10 : 0) + (art ? art.alto + 10 : 0) + cita.alto + 28;
      const h = o.h || alto;
      if (alto > h + 4) avisos.add('la cita no cabe en el documento «' + id + '»');
      const x = o.x, y = o.y, d = 34;
      const hijos = [
        nodo('path', 'f', { d: 'M' + n2(x) + ' ' + n2(y) + 'H' + n2(x + w - d) + 'L' + n2(x + w) + ' ' + n2(y + d) + 'V' + n2(y + h) + 'H' + n2(x) + 'Z', style: 'fill:var(--superficie);stroke:var(--borde);stroke-width:3;filter:drop-shadow(0 6px 14px rgba(0,0,0,.14))' }),
        nodo('path', 'd', { d: 'M' + n2(x + w - d) + ' ' + n2(y) + 'V' + n2(y + d) + 'H' + n2(x + w) + 'Z', style: 'fill:var(--borde)' }),
        nodo('rect', 'b', { x: n2(x), y: n2(y), width: 9, height: n2(h), style: 'fill:' + color(c) }),
      ];
      let cy = y + 28;
      if (tit) { hijos.push(lineasSvg('t', tit, x + m, cy + tit.alto / 2, 'izquierda', 'var(--apagado)')); cy += tit.alto + 10; }
      if (art) { hijos.push(lineasSvg('a', art, x + m, cy + art.alto / 2, 'izquierda', color(c))); cy += art.alto + 10; }
      const marca = o.marca === undefined ? 0 : limitar(o.marca, 0, 1);
      if (o.marcar && marca > 0) {
        const textos = cita.lineas.map((l) => l.runs.map((r) => r.t).join(''));
        const desde = textos.join(' ').indexOf(plano(o.marcar));
        if (desde < 0) avisos.add('«marcar» no aparece en la cita: «' + plano(o.marcar).slice(0, 40) + '»');
        const hasta = desde + plano(o.marcar).length;
        const visto = desde + (hasta - desde) * marca;
        let base = 0;
        textos.forEach((s, i) => {
          const a = Math.max(desde, base) - base, b = Math.min(visto, base + s.length) - base;
          if (desde >= 0 && b > a) {
            const x0 = medir(s.slice(0, Math.round(a)), cita.tam, 400), x1 = medir(s.slice(0, Math.round(b)), cita.tam, 400);
            hijos.push(nodo('rect', 'm' + i, { x: n2(x + m + x0 - 4), y: n2(cy + i * cita.tam * 1.28 + 2), width: n2(x1 - x0 + 8), height: n2(cita.tam * 1.2), rx: 6, style: 'fill:' + velo('segundo', 34) }));
          }
          base += s.length + 1;
        });
      }
      hijos.push(lineasSvg('c', cita, x + m, cy + cita.alto / 2, 'izquierda', 'var(--texto)'));
      this._meter(id, o, hijos);
      return { w, h };
    }

    lineaTiempo(id, o) {
      const hitos = o.hitos || [], n = hitos.length || 1;
      const x = o.x, y = o.y, w = o.w || 1100, paso = w / n;
      const f = o.progreso === undefined ? 1 : limitar(o.progreso, 0, 1);
      const hijos = [
        nodo('path', 'b', { d: trazo([[x, y], [x + w, y]]), style: estiloTrazo('borde', 8) }),
        nodo('path', 'a', { d: trazo([[x, y], [x + w * f, y]]), style: estiloTrazo(o.color || 'principal', 8, f > 0 ? '' : ';opacity:0') }),
      ];
      hitos.forEach((h, i) => {
        const hx = x + (i + 0.5) * paso;
        const ver = tramo(f, ((i + 0.5) / n) - 0.06, (i + 0.5) / n + 0.02);
        if (ver <= 0) return;
        const c = h.color || o.color || 'principal', arriba = i % 2 === 0;
        const ancho = Math.min(340, (n > 1 ? 2 : 1) * paso - 28);
        const fecha = componer(h.fecha, 34, 800, ancho);
        const texto = componer(h.texto, 28, 500, ancho);
        const yf = arriba ? y - 26 - fecha.alto / 2 : y + 26 + fecha.alto / 2;
        const yt = arriba ? yf - fecha.alto / 2 - texto.alto / 2 : yf + fecha.alto / 2 + texto.alto / 2;
        hijos.push(nodo('g', 'h' + i, { opacity: n2(ver) }, [
          nodo('circle', 'p', { cx: n2(hx), cy: n2(y), r: n2(8 + 8 * ver), style: 'fill:var(--superficie);stroke:' + color(c) + ';stroke-width:7' }),
          lineasSvg('f', fecha, hx, yf, 'centro', color(c)),
          lineasSvg('t', texto, hx, yt, 'centro', 'var(--texto)'),
        ]));
      });
      this._meter(id, o, hijos);
    }

    decision(id, o) {
      const x = o.x === undefined ? ANCHO / 2 : o.x, y = o.y, w = o.w || 1000;
      const f = o.progreso === undefined ? 1 : limitar(o.progreso, 0, 1);
      const wq = Math.min(720, w), hq = 116, wr = w / 2 - 30, hr = o.hr || 110, yr = y + hq + 116;
      this.grupo(id, comun(o), (g) => {
        g.caja('q', { x: x - wq / 2, y, w: wq, h: hq, texto: o.pregunta, color: 'acento', opacidad: tramo(f, 0, 0.25), tam: 34 });
        [['si', -1, '✓ Sí', o.si, 'principal'], ['no', 1, '✗ No', o.no, 'segundo']].forEach(([cual, lado, rotulo, texto, c]) => {
          const cx = x + lado * (w / 4 + 15);
          const apagado = o.elegido && o.elegido !== cual;
          const atenuar = apagado ? (o.p === undefined ? 1 : o.p) : 0;
          g.flecha('f' + cual, { de: [x + lado * wq / 4, y + hq + 6], a: [cx, yr - 8], color: c, progreso: tramo(f, 0.25, 0.65), atenuar });
          const sx = (x + lado * wq / 4 + cx) / 2 - 55, sy = y + hq + 30;
          // Fondo opaco: que la flecha no se transparente al atenuar el rótulo.
          g.caja('b' + cual, { x: sx, y: sy, w: 110, h: 52, radio: 26, color: 'fondo', estilo: 'solido', opacidad: tramo(f, 0.4, 0.65) });
          g.caja('s' + cual, { x: sx, y: sy, w: 110, h: 52, radio: 26, texto: rotulo, color: c, estilo: 'solido', tam: 28, opacidad: tramo(f, 0.4, 0.65), atenuar });
          g.caja('r' + cual, { x: cx - wr / 2, y: yr, w: wr, h: hr, texto, color: c, opacidad: tramo(f, 0.65, 1), atenuar, resaltar: o.elegido === cual ? (o.p === undefined ? 1 : o.p) : 0 });
        });
      });
    }

    // ── Procesos ───────────────────────────────────────────────────────
    fases(id, o) {
      const nombres = o.nombres || [], n = nombres.length || 1;
      const x = o.x, y = o.y, w = o.w || 1100, h = o.h || 84, hueco = 30, wc = (w - hueco * (n - 1)) / n;
      const activa = o.activa === undefined ? 0 : o.activa;
      this.grupo(id, comun(o), (g) => {
        nombres.forEach((nombre, i) => {
          const xi = x + i * (wc + hueco);
          const estado = Math.floor(activa) === i ? 'solido' : i < activa ? 'suave' : 'borde';
          g.caja('c' + i, { x: xi, y, w: wc, h, texto: nombre, estilo: estado, color: estado === 'borde' ? 'apagado' : (o.color || 'principal'), tam: 30 });
          if (i < n - 1) g.camino('s' + i, { puntos: [[xi + wc + 9, y + h / 2 - 11], [xi + wc + 21, y + h / 2], [xi + wc + 9, y + h / 2 + 11]], color: 'apagado' });
        });
      });
    }

    particulas(id, o) {
      const p = muestrear(o.puntos, o.suave !== false, o.cerrado);
      const L = largo(p) || 1, n = o.n || 8, semilla = o.semilla || 1;
      const r = o.texto ? Math.max(o.r || 28, 26) : (o.r || 11);
      const vel = o.velocidad === undefined ? 110 : o.velocidad;
      const t = o.t === undefined ? this.t : o.t;
      const bucle = o.bucle !== false, sep = o.separacion || 1 / n;
      const hijos = [];
      for (let i = 0; i < n; i++) {
        let f = bucle ? (((t * vel) / L + i / n) % 1 + 1) % 1 : (t * vel) / L - i * sep;
        if (!bucle && f <= 0) continue;
        f = Math.min(f, 1);
        const q = recortar(p, f);
        const d = (o.dispersion || 0) * (azar(semilla, i) * 2 - 1);
        const px = q.fin[0] - d * Math.sin(q.angulo), py = q.fin[1] + d * Math.cos(q.angulo);
        const borde = bucle ? Math.min(1, f / 0.06, (1 - f) / 0.06) : Math.min(1, f / 0.06);
        hijos.push(nodo('g', 'p' + i, { opacity: n2(borde) }, [
          nodo('circle', 'c', { cx: n2(px), cy: n2(py), r, style: 'fill:' + color(o.color || 'tercero') + ';stroke:var(--superficie);stroke-width:3' }),
          o.texto ? lineasSvg('t', componer(o.texto, 28, 700, 0), px, py, 'centro', 'var(--sobre)') : null,
        ].filter(Boolean)));
      }
      this._meter(id, Object.assign({}, o, { movil: true }), hijos);
    }

    // ── Aparatos ───────────────────────────────────────────────────────
    pieza(id, o) {
      const p = limitar(o.p || 0, 0, 1);
      const [x, y] = entre(o.montada, o.despiece || o.montada, p);
      const c = o.color || 'principal', as = aspecto(o);
      const forma = o.forma || 'rect', w = o.w || 140, h = o.h || 90, r = o.r || 50;
      let figura;
      if (forma === 'circulo') figura = nodo('circle', 'f', { r, style: as.fondo });
      else if (forma === 'poligono') figura = nodo('path', 'f', { d: trazo(o.puntos) + 'Z', style: as.fondo });
      else if (forma === 'camino') figura = nodo('path', 'f', { d: o.d, style: as.fondo });
      else figura = nodo('rect', 'f', { x: n2(-w / 2), y: n2(-h / 2), width: w, height: h, rx: o.radio === undefined ? 10 : o.radio, style: as.fondo });
      const hijos = [nodo('g', 'g', { transform: 'translate(' + n2(x) + ' ' + n2(y) + ') rotate(' + n2((o.girar || 0) * p) + ')' }, [figura])];
      const ver = o.verNombre === undefined ? tramo(p, 0.6, 1) : limitar(o.verNombre, 0, 1);
      if (o.nombre && ver > 0) {
        const comp = componer(o.nombre, letra(o.tam, 28), 600, o.anchoNombre || 260);
        const [dx, dy] = o.rotulo || [0, (forma === 'circulo' ? r : h / 2) + 40];
        const tx = x + dx, ty = y + dy;
        const corte = Math.min(1, (comp.w / 2 + 12) / Math.abs(dx || 1e-9), (comp.alto / 2 + 6) / Math.abs(dy || 1e-9));
        const borde = forma === 'circulo' ? r : Math.min((w / 2) / Math.abs(dx / Math.hypot(dx, dy) || 1e-9), (h / 2) / Math.abs(dy / Math.hypot(dx, dy) || 1e-9));
        const lejos = Math.hypot(dx, dy) * (1 - corte), u = borde / (Math.hypot(dx, dy) || 1);
        hijos.push(nodo('g', 'n', { opacity: n2(ver) }, [
          lejos > borde + 6 ? nodo('path', 'l', { d: trazo([[x + dx * u, y + dy * u], [tx - dx * corte, ty - dy * corte]]), style: estiloTrazo(c, 3) }) : null,
          lineasSvg('t', comp, tx, ty, 'centro', 'var(--texto)'),
        ].filter(Boolean)));
      }
      this._meter(id, o, hijos);
    }

    // Un aparato cortado: la tapa se va con «abrir» y deja ver las paredes
    // rayadas y lo que dibuje la función por dentro.
    corte(id, o, fn) {
      const abrir = limitar(o.abrir === undefined ? 1 : o.abrir, 0, 1);
      const x = o.x, y = o.y, w = o.w, h = o.h, m = o.pared || 30, c = o.color || 'apagado';
      const radio = o.radio === undefined ? 26 : o.radio;
      let rayas = '';
      for (const [rx, ry, rw, rh] of [[x, y + radio / 2, m, h - radio], [x + w - m, y + radio / 2, m, h - radio], [x + radio, y, w - 2 * radio, m], [x + radio, y + h - m, w - 2 * radio, m]]) {
        for (let k = 8; k < rw + rh; k += 16) {
          const a = [rx + Math.min(k, rw), ry + Math.max(0, k - rw)], b = [rx + Math.max(0, k - rh), ry + Math.min(k, rh)];
          rayas += trazo([a, b]);
        }
      }
      const dentro = this._dentro(fn);
      const hijos = [
        nodo('rect', 'e', { x: n2(x), y: n2(y), width: n2(w), height: n2(h), rx: radio, style: 'fill:' + velo(c, 24) + ';stroke:' + color(c) + ';stroke-width:4' }),
        nodo('path', 'r', { d: rayas, style: estiloTrazo(c, 2.5) }),
        nodo('rect', 'i', { x: n2(x + m), y: n2(y + m), width: n2(w - 2 * m), height: n2(h - 2 * m), rx: Math.max(4, radio - m / 2), style: 'fill:var(--superficie);stroke:' + color(c) + ';stroke-width:3' }),
        nodo('g', 'd', abrir < 0.5 ? { 'data-tapado': '1' } : {}, dentro.nodos),
      ];
      if (abrir < 1) {
        const tapa = [nodo('rect', 'f', { x: n2(x), y: n2(y), width: n2(w), height: n2(h), rx: radio, style: 'fill:' + velo(c, 45) + ';stroke:' + color(c) + ';stroke-width:4' })];
        if (o.nombre) tapa.push(lineasSvg('t', componer(o.nombre, 36, 700, w - 40), x + w / 2, y + h / 2, 'centro', 'var(--texto)'));
        hijos.push(nodo('g', 't', { opacity: n2(1 - abrir) }, tapa));
      }
      this._meter(id, o, hijos);
    }

    // ── Matemáticas ────────────────────────────────────────────────────
    ejes(id, o, fn) {
      const x = o.x, y = o.y, w = o.w || 700, h = o.h || 460;
      const [x0, x1] = o.rangoX || [-5, 5], [y0, y1] = o.rangoY || [-5, 5];
      const pos = (vx, vy) => [x + ((vx - x0) / (x1 - x0)) * w, y + h - ((vy - y0) / (y1 - y0)) * h];
      const redondo = (r) => { const b = Math.pow(10, Math.floor(Math.log10(r / 5))); const q = r / 5 / b; return (q > 5 ? 10 : q > 2 ? 5 : q > 1 ? 2 : 1) * b; };
      const px = o.pasoX || redondo(x1 - x0), py = o.pasoY || redondo(y1 - y0);
      const cifra = (v) => String(Math.round(v * 1000) / 1000).replace('.', ',').replace('-', '−');
      const ox = limitar(0, x0, x1), oy = limitar(0, y0, y1);
      const [ejeX, ejeY] = pos(ox, oy);
      let rejilla = '';
      const rotulos = [];
      for (let k = Math.ceil(x0 / px); k * px <= x1 + 1e-9; k++) {
        const v = k * px, q = pos(v, y0)[0];
        rejilla += trazo([[q, y], [q, y + h]]);
        if (Math.abs(v - ox) > 1e-9) rotulos.push(lineasSvg('x' + k, componer(cifra(v), 28, 500, 0), q, ejeY + 24, 'centro', 'var(--apagado)'));
      }
      for (let k = Math.ceil(y0 / py); k * py <= y1 + 1e-9; k++) {
        const v = k * py, q = pos(x0, v)[1];
        rejilla += trazo([[x, q], [x + w, q]]);
        if (Math.abs(v - oy) > 1e-9) rotulos.push(lineasSvg('y' + k, componer(cifra(v), 28, 500, 0), ejeX - 12, q, 'derecha', 'var(--apagado)'));
      }
      this.grupo(id, comun(o), (g) => {
        g.nodos.push(nodo('path', '_rejilla', { d: rejilla, style: estiloTrazo('borde', 2) }));
        g.flecha('_ejex', { de: [x, ejeY], a: [x + w + 22, ejeY], grosor: 3 });
        g.flecha('_ejey', { de: [ejeX, y + h], a: [ejeX, y - 22], grosor: 3 });
        g.nodos.push(nodo('g', '_cifras', {}, rotulos));
        if (o.nombreX) g.texto('_nx', { x: x + w + 34, y: ejeY, texto: o.nombreX, alinear: 'izquierda', peso: 700 });
        if (o.nombreY) g.texto('_ny', { x: ejeX, y: y - 44, texto: o.nombreY, peso: 700 });
        g.pos = pos;
        g.funcion = (fid, f, op) => {
          const s = op || {};
          const a = s.desde === undefined ? x0 : s.desde, b = s.hasta === undefined ? x1 : s.hasta;
          const hasta = a + (b - a) * (s.progreso === undefined ? 1 : limitar(s.progreso, 0, 1));
          let d = '', fuera = true;
          for (let i = 0; i <= 400; i++) {
            const vx = a + ((b - a) * i) / 400;
            if (vx > hasta + 1e-9) break;
            const vy = f(vx);
            if (!Number.isFinite(vy) || vy < y0 || vy > y1) { fuera = true; continue; }
            const q = pos(vx, vy);
            d += (fuera ? 'M' : 'L') + n2(q[0]) + ' ' + n2(q[1]);
            fuera = false;
          }
          g._meter(fid, s, d ? [nodo('path', 'p', { d, style: estiloTrazo(s.color || 'principal', s.grosor || 6) })] : []);
        };
        g.punto = (pid, op) => {
          const [qx, qy] = pos(op.x, op.y);
          const hijos = [nodo('circle', 'p', { cx: n2(qx), cy: n2(qy), r: 10, style: 'fill:' + color(op.color || 'segundo') + ';stroke:var(--superficie);stroke-width:4' })];
          if (op.texto !== undefined) {
            const comp = componer(op.texto, letra(op.tam, 28), 700, 0);
            const [dx, dy] = op.rotulo || [20 + comp.w / 2, -28];
            hijos.push(nodo('rect', 'f', { x: n2(qx + dx - comp.w / 2 - 8), y: n2(qy + dy - comp.alto / 2), width: n2(comp.w + 16), height: n2(comp.alto), rx: 8, style: 'fill:var(--superficie);opacity:.92' }));
            hijos.push(lineasSvg('t', comp, qx + dx, qy + dy, 'centro', color(op.color || 'segundo')));
          }
          g._meter(pid, op, hijos);
        };
        if (fn) fn(g);
      });
    }

    // Una fórmula que pasa de un paso al siguiente moviendo lo que se repite.
    formula(id, o) {
      const tam = letra(o.tam, 60), pasos = o.pasos || [], colores = o.colores || {};
      const paso = limitar(o.paso || 0, 0, pasos.length - 1);
      const i = Math.min(Math.floor(paso), pasos.length - 1), p = paso - i;
      // Tres tiempos, para que nunca se lea una igualdad falsa: se apaga lo que
      // se va, se desplaza lo que se queda y al final aparece lo que entra.
      const seVa = 1 - tramo(p, 0, 0.3), mueve = tramo(p, 0.3, 0.7);
      const cambia = 1 - tramo(p, 0.7, 0.78), entra = tramo(p, 0.78, 1);
      const disponer = (linea) => {
        const veces = {};
        // Los trozos van separados por espacios, salvo dentro de {arriba|abajo}.
        const partes = Array.isArray(linea) ? linea : String(linea).match(/\{(?:[^{}|]|\{[^{}]*\})*\|(?:[^{}|]|\{[^{}]*\})*\}(?:#[^\s{}|#]*)?|\S+/g) || [];
        const trozos = partes.map((s) => {
          const [, ver, marca] = /^([\s\S]*?)(?:#([^#{}|]*))?$/.exec(String(s));
          // Cada trozo necesita una clave propia, también si repite la marca.
          const base = marca ? '#' + marca : String(s);
          veces[base] = (veces[base] || 0) + 1;
          const frac = /^\{(.+)\|(.+)\}$/.exec(ver);
          const comps = frac ? [componer(frac[1].trim(), tam, 600, 0), componer(frac[2].trim(), tam, 600, 0)] : [componer(ver, tam, 600, 0)];
          return { clave: base + '·' + veces[base], marca, ver, comps, w: Math.max(...comps.map((c) => c.w)) + (frac ? 16 : 0) };
        });
        // Sin hueco por dentro de los paréntesis.
        trozos.forEach((k, j) => { k.antes = j && !/^[)\]]/.test(k.ver) && !/[([]$/.test(trozos[j - 1].ver) ? tam * 0.34 : 0; });
        let q = o.x - trozos.reduce((a, k) => a + k.antes + k.w, 0) / 2;
        for (const k of trozos) { q += k.antes; k.x = q + k.w / 2; q += k.w; }
        return trozos;
      };
      const de = disponer(pasos[i] || ''), a = p > 0 ? disponer(pasos[i + 1]) : de;
      const dibujar = (k, x, y, op, n, papel) => {
        const c = color(colores[k.ver] || o.color || 'texto');
        const hijos = k.comps.length === 2
          ? [lineasSvg('n', k.comps[0], x, y - tam * 0.7, 'centro', c),
            nodo('path', 'r', { d: trazo([[x - k.w / 2, y], [x + k.w / 2, y]]), style: estiloTrazo(colores[k.ver] || o.color || 'texto', 4) }),
            lineasSvg('d', k.comps[1], x, y + tam * 0.72, 'centro', c)]
          : [lineasSvg('t', k.comps[0], x, y, 'centro', c)];
        return nodo('g', n, papel ? { opacity: n2(op), 'data-papel': papel } : { opacity: n2(op) }, hijos);
      };
      const hijos = [];
      const altura = (desde, hasta) => o.y - (Math.abs(hasta - desde) > tam * 1.5 ? Math.sin(Math.PI * mueve) * tam * 0.9 : 0);
      const gemelo = (lista, k) => k.marca !== undefined && lista.find((q) => q.marca === k.marca);
      de.forEach((k) => {
        const j = a.find((q) => q.clave === k.clave);
        const junto = j || gemelo(a, k);
        if (!junto) { hijos.push(dibujar(k, k.x, o.y, seVa, 's' + k.clave, 'sale')); return; }
        const x = entre(k.x, junto.x, mueve), y = altura(k.x, junto.x);
        // Al juntarse con otro de su marca, se desvanece sobre él; si cambia
        // de aspecto, el viejo se apaga al llegar y después sale el nuevo.
        if (!j) hijos.push(dibujar(k, x, y, 1 - tramo(p, 0.5, 0.7), 's' + k.clave));
        else if (j.ver === k.ver) hijos.push(dibujar(k, x, y, 1, 'k' + k.clave));
        else hijos.push(dibujar(k, x, y, cambia, 'k' + k.clave, 'sale'), dibujar(j, j.x, o.y, entra, 'j' + k.clave, 'entra'));
      });
      a.forEach((k) => {
        if (de.some((q) => q.clave === k.clave)) return;
        // Un trozo que se reparte sale del que tenía su marca.
        const origen = gemelo(de, k);
        const x = origen ? entre(origen.x, k.x, entra) : k.x;
        hijos.push(dibujar(k, x, o.y, entra, 'k' + k.clave, 'entra'));
      });
      this._meter(id, Object.assign({}, o, { movil: true }), hijos);
    }
  }

  // Si a una ayuda le falta un dato imprescindible, se dice cuál y de quién.
  const IMPRESCINDIBLE = {
    caja: 'x y', circulo: 'x y', linea: 'de a', flecha: 'de a', camino: '', texto: 'x y texto',
    etiqueta: 'punto x y texto', grupo: '', resaltar: 'x y w h', personaje: 'x y', documento: 'x y cita',
    lineaTiempo: 'y hitos', decision: 'y pregunta si no', fases: 'x y nombres', particulas: 'puntos',
    pieza: 'montada', corte: 'x y w h', ejes: 'x y', formula: 'x y pasos',
  };
  for (const [ayuda, campos] of Object.entries(IMPRESCINDIBLE)) {
    const hacer = Lienzo.prototype[ayuda];
    Lienzo.prototype[ayuda] = function (id, o, fn) {
      const quien = ayuda + ' «' + id + '»: ';
      if (!o || typeof o !== 'object') throw new Error(quien + 'faltan los datos');
      // «texto: null» es no enseñar nada todavía, no un olvido.
      if (o.texto === null) o = { ...o, texto: '' };
      const falta = campos.split(' ').filter(Boolean).find((k) => o[k] === undefined || o[k] === null);
      if (falta) throw new Error(quien + 'falta «' + falta + '»');
      if (ayuda === 'camino' && !o.d && !o.puntos) throw new Error(quien + 'falta «puntos» o «d»');
      return hacer.call(this, id, o, fn);
    };
  }

  // ── Pintar ───────────────────────────────────────────────────────────
  // Actualiza el SVG reutilizando los nodos que conservan su clave.
  function pintar(padre, nodos) {
    const antes = padre._mapa || new Map();
    const ahora = new Map();
    let cursor = padre.firstChild;
    for (const v of nodos) {
      // Dos nodos con la misma clave no pueden compartir elemento.
      let clave = v.k;
      while (ahora.has(clave)) clave += '+';
      let el = antes.get(clave);
      if (!el || el.localName !== v.tag) { el = document.createElementNS(SVG, v.tag); el._a = {}; }
      for (const k in el._a) if (!(k in v.a)) el.removeAttribute(k);
      for (const k in v.a) if (el._a[k] !== v.a[k]) el.setAttribute(k, v.a[k]);
      el._a = v.a;
      if (v.c) pintar(el, v.c);
      else if (v.s !== undefined && el.textContent !== v.s) el.textContent = v.s;
      if (el === cursor) cursor = cursor.nextSibling;
      else padre.insertBefore(el, cursor);
      ahora.set(clave, el);
    }
    while (cursor) { const sig = cursor.nextSibling; padre.removeChild(cursor); cursor = sig; }
    padre._mapa = ahora;
  }

  const $ = (id) => document.getElementById(id);

  function fotograma(cap, t) {
    const ctx = { t, duracion: cap.duracion, camara: null };
    const e = new Lienzo(ctx);
    cap.dibujar(e, t);
    const cam = ctx.camara;
    const escena = $('capa-escena');
    if (cam && Math.abs(cam.zoom - 1) + Math.abs(cam.x - ANCHO / 2) + Math.abs(cam.y - ALTO / 2) > 0.001) {
      escena.setAttribute('transform', 'translate(' + ANCHO / 2 + ' ' + ALTO / 2 + ') scale(' + n2(cam.zoom) + ') translate(' + n2(-cam.x) + ' ' + n2(-cam.y) + ')');
      escena.setAttribute('data-camara', '1');
    } else {
      escena.removeAttribute('transform');
      escena.removeAttribute('data-camara');
    }
    pintar(escena, e.nodos);

    const titulo = new Lienzo(ctx);
    if (!cap.sinTitulo) {
      if (escena.hasAttribute('data-camara')) titulo.nodos.push(nodo('rect', '_banda', { x: 0, y: 0, width: ANCHO, height: 112, style: 'fill:var(--fondo);opacity:.93' }));
      const entra = tramo(t, 0, 0.6, 'salida');
      const comp = componer(cap.titulo, 44, 800, 1180);
      titulo.grupo('_t', { x: -24 * (1 - entra), opacidad: entra }, (g) => {
        g.nodos.push(lineasSvg('_tt', comp, 56, 58, 'izquierda', 'var(--texto)'));
        g.nodos.push(nodo('rect', '_raya', { x: 56, y: 92, width: n2(90 * entra), height: 7, rx: 3.5, style: 'fill:var(--principal)' }));
      });
    }
    pintar($('capa-titulo'), titulo.nodos);
  }

  // ── Comprobaciones para «ts-video revisar» ───────────────────────────
  function informe() {
    const svg = $('lienzo');
    const base = svg.getScreenCTM().inverse();
    const conCamara = $('capa-escena').hasAttribute('data-camara');
    const textos = [];
    let palabras = 0;
    for (const el of svg.querySelectorAll('text')) {
      let op = 1, dueno = null, tapado = false;
      for (let p = el; p && p !== svg; p = p.parentNode) {
        if (p.hasAttribute('opacity')) op *= Number(p.getAttribute('opacity'));
        if (p.hasAttribute('data-tapado')) tapado = true;
        if (p.hasAttribute('data-id')) dueno = p;
      }
      const s = el.textContent.trim();
      if (op < 0.35 || tapado || !s) continue;
      const b = el.getBBox(), m = base.multiply(el.getScreenCTM());
      const esquinas = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]]
        .map(([px, py]) => new DOMPoint(px, py).matrixTransform(m));
      const xs = esquinas.map((q) => q.x), ys = esquinas.map((q) => q.y);
      const caja = { x: Math.min(...xs), y: Math.min(...ys), x2: Math.max(...xs), y2: Math.max(...ys) };
      const escala = Math.hypot(m.a, m.b);
      // Las cifras de los ejes y los símbolos sueltos no cuentan como lectura.
      palabras += s.split(/\s+/).filter((x) => /[A-Za-zÀ-ÿ]{2,}/.test(x)).length;
      textos.push({ s, caja, dueno, bloque: el.parentNode, escala, tam: Number(el.getAttribute('font-size')) * escala });
    }
    const fuera = [], pisados = [], pequenos = [];
    // Cajas y círculos cortados por el borde (con la cámara acercada es normal).
    if (!conCamara) {
      for (const el of svg.querySelectorAll('rect, circle')) {
        let op = 1, pieza = null, movil = false;
        for (let p = el; p && p !== svg; p = p.parentNode) {
          if (p.hasAttribute('opacity')) op *= Number(p.getAttribute('opacity'));
          if (p.hasAttribute('data-movil')) movil = true;
          if (p.hasAttribute('data-id') && !pieza) pieza = p.getAttribute('data-id');
        }
        if (op < 0.2 || movil || !pieza) continue;
        const r = el.getBoundingClientRect(), m = base;
        const a = new DOMPoint(r.left, r.top).matrixTransform(m), b = new DOMPoint(r.right, r.bottom).matrixTransform(m);
        const forma = 'la forma de «' + pieza + '»';
        if ((a.x < -4 || a.y < -4 || b.x > ANCHO + 4 || b.y > ALTO + 4) && !fuera.includes(forma)) fuera.push(forma);
      }
    }
    for (const a of textos) {
      const c = a.caja;
      const margen = (c.y2 - c.y) * 0.12;
      if (!conCamara && (c.x < -2 || c.x2 > ANCHO + 2 || c.y + margen < -2 || c.y2 - margen > ALTO + 2)) fuera.push(a.s);
      if (a.tam < LETRA_MIN - 1) pequenos.push(a.s);
    }
    for (let i = 0; i < textos.length; i++) {
      for (let j = i + 1; j < textos.length; j++) {
        const a = textos[i], b = textos[j];
        if (a.bloque === b.bloque) continue;
        // Los trozos de una misma fórmula o las partículas se cruzan al moverse.
        if (a.dueno === b.dueno && a.dueno && a.dueno.hasAttribute('data-movil')) continue;
        const h = (k) => (k.caja.y2 - k.caja.y) * 0.17;
        const ancho = Math.min(a.caja.x2, b.caja.x2) - Math.max(a.caja.x, b.caja.x) - 3;
        const alto = Math.min(a.caja.y2 - h(a), b.caja.y2 - h(b)) - Math.max(a.caja.y + h(a), b.caja.y + h(b));
        if (ancho > 0 && alto > 1) pisados.push([a.s, b.s]);
      }
    }
    return { errores: errores.slice(), avisos: [...avisos], fuera, pisados, pequenos, palabras };
  }

  function volcar(objeto) {
    let pre = $('ts-informe');
    if (!pre) {
      pre = document.createElement('pre');
      pre.id = 'ts-informe';
      pre.hidden = true;
      document.body.appendChild(pre);
    }
    pre.textContent = JSON.stringify(objeto);
  }

  // Texto con marcas en HTML (subtítulos, preguntas): siempre como texto.
  function rico(el, texto) {
    el.textContent = '';
    for (const r of trocear(texto)) {
      let n = document.createTextNode(r.t);
      for (const tag of [r.n > 0 ? 'sup' : r.n < 0 ? 'sub' : null, r.i ? 'em' : null]) {
        if (!tag) continue;
        const caja = document.createElement(tag);
        caja.appendChild(n);
        n = caja;
      }
      el.appendChild(n);
    }
    return el;
  }
  function crear(tag, clase, texto) {
    const el = document.createElement(tag);
    if (clase) el.className = clase;
    if (texto !== undefined) rico(el, texto);
    if (tag === 'button') el.type = 'button';
    return el;
  }

  // ── Reproductor ──────────────────────────────────────────────────────
  function reproductor(params) {
    const caps = datos.capitulos;
    const foto = params.has('foto');
    const VELOCIDADES = [0.75, 1, 1.25, 1.5];
    let cap = 0, t = 0, jugando = false, fin = null, velocidad = 1;
    let marco = null, antes = 0, subtituloActual = null, roto = false;
    const respuestas = caps.map(() => null);
    let voz = null, hablar = false, hablando = false, frase = null, espera = 0;

    $('titulo').textContent = datos.titulo || document.title;
    document.title = datos.titulo || document.title;
    $('asignatura').textContent = datos.asignatura || '';

    const tramos = caps.map((c, i) => {
      const b = crear('button', 'tramo');
      b.style.flex = c.duracion + ' 1 0';
      b.title = (i + 1) + '. ' + plano(c.titulo);
      b.setAttribute('aria-label', 'Capítulo ' + (i + 1) + ': ' + plano(c.titulo));
      const via = document.createElement('i'), lleno = document.createElement('b');
      via.appendChild(lleno);
      b.appendChild(via);
      b.addEventListener('click', (ev) => {
        const r = b.getBoundingClientRect();
        const f = ev.detail ? limitar((ev.clientX - r.left) / r.width, 0, 1) : 0;
        ir(i, f < 0.08 ? 0 : f * c.duracion);
      });
      $('barra').appendChild(b);
      return lleno;
    });

    // ── Índice: a un lado si cabe; si no, se abre encima ──
    const vistos = caps.map(() => false);
    const estrecha = window.matchMedia('(max-width: 899px), (max-height: 520px)');
    const filas = caps.map((c, i) => {
      const li = document.createElement('li'), b = crear('button', 'fila');
      const estado = crear('span', 'estado');
      const texto = crear('span', 'texto'), rotulo = crear('span', 'rotulo');
      rotulo.append(crear('span', 'numero', String(i + 1)), crear('span', '', c.titulo || ''));
      texto.appendChild(rotulo);
      b.append(texto, estado);
      b.addEventListener('click', () => {
        if (estrecha.matches) indice(false);
        ir(i, 0, true);
      });
      li.appendChild(b);
      $('lista').appendChild(li);
      return { b, estado };
    });
    let filaActual = -1;
    function indice(si) {
      $('reproductor').classList.toggle('con-indice', si);
      $('ver-indice').setAttribute('aria-expanded', String(si));
      if (si && filas[cap]) filas[cap].b.scrollIntoView({ block: 'nearest' });
    }
    // Lo que se dice de cada capítulo: su respuesta, si está visto o cuánto dura.
    function pintarIndice() {
      filas.forEach(({ b, estado }, i) => {
        const r = respuestas[i];
        const [texto, dicho, clase] = r === true ? ['✓', 'respuesta acertada', 'bien']
          : r === false ? ['✗', 'respuesta fallada', 'fallo']
            : vistos[i] ? ['✓', 'visto', ''] : [reloj(caps[i].duracion), 'dura ' + reloj(caps[i].duracion), ''];
        estado.textContent = texto;
        estado.className = 'estado ' + clase;
        b.setAttribute('aria-label', 'Capítulo ' + (i + 1) + ': ' + plano(caps[i].titulo) + ', ' + dicho);
        if (i === cap) b.setAttribute('aria-current', 'step');
        else b.removeAttribute('aria-current');
      });
      if (filaActual !== cap && $('reproductor').classList.contains('con-indice')) filas[cap].b.scrollIntoView({ block: 'nearest' });
      filaActual = cap;
    }

    const reloj = (s) => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
    const total = caps.reduce((a, c) => a + c.duracion, 0);

    function callar() {
      hablando = false;
      frase = null;
      if (voz) window.speechSynthesis.cancel();
    }
    function leer(texto) {
      callar();
      if (!hablar || !voz || !texto) return;
      const u = new SpeechSynthesisUtterance(plano(texto));
      u.voice = voz;
      u.lang = voz.lang;
      u.rate = velocidad;
      hablando = true;
      espera = 0;
      frase = u;
      // El final de una frase cancelada llega tarde: solo cuenta el de la actual.
      u.onend = u.onerror = () => { if (u === frase) hablando = false; };
      window.speechSynthesis.speak(u);
    }

    function subtituloEn(c, s) {
      let actual = '';
      for (const l of c.subtitulos || []) if (l.t <= s + 1e-6) actual = l.texto;
      return actual;
    }

    function dibujar() {
      const c = caps[cap];
      try {
        fotograma(c, t);
        roto = false;
      } catch (err) {
        roto = true;
        // Sin el segundo: el mismo fallo no se repite en cada captura.
        apuntarError('capítulo ' + (cap + 1) + ': ' + describir(err));
        pintar($('capa-escena'), []);
        pintar($('capa-titulo'), []);
      }
      $('averia').hidden = !roto || fin !== null;
      const sub = subtituloEn(c, t);
      if (sub !== subtituloActual) {
        subtituloActual = sub;
        const span = document.createElement('span');
        if (sub) rico(span, sub);
        $('subtitulo').replaceChildren(span);
        if (jugando) leer(sub);
      }
      tramos.forEach((b, i) => {
        b.style.width = (i < cap ? 100 : i > cap ? 0 : (t / c.duracion) * 100) + '%';
        const boton = b.parentNode.parentNode;
        if (i === cap) boton.setAttribute('aria-current', 'step');
        else boton.removeAttribute('aria-current');
      });
      $('reloj').textContent = reloj(caps.slice(0, cap).reduce((a, x) => a + x.duracion, 0) + t) + ' / ' + reloj(total);
      $('donde').textContent = 'Capítulo ' + (cap + 1) + ' de ' + caps.length;
    }

    function poner(si) {
      jugando = si;
      $('play').textContent = si ? '⏸' : '▶';
      $('play').setAttribute('aria-label', si ? 'Pausa' : 'Reproducir');
      if (si) $('gran-play').hidden = true;
      if (si && marco === null) { antes = performance.now(); marco = requestAnimationFrame(latido); }
      if (!si && marco !== null) { cancelAnimationFrame(marco); marco = null; }
      if (!si) callar();
    }

    // El reloj solo decide qué «t» toca; el dibujo depende solo de «t».
    function latido(ahora) {
      marco = null;
      if (!jugando) return;
      const dt = limitar((ahora - antes) / 1000, 0, 0.1) * velocidad;
      antes = ahora;
      const c = caps[cap];
      let nuevo = Math.min(t + dt, c.duracion);
      // Con la voz, no pasa al subtítulo siguiente hasta que acaba de leer.
      if (hablando && espera < 20 && (nuevo >= c.duracion || subtituloEn(c, nuevo) !== subtituloActual)) {
        espera += dt;
        nuevo = t;
      }
      t = nuevo;
      dibujar();
      if (t >= c.duracion) acabar();
      else if (jugando) marco = requestAnimationFrame(latido);
    }

    function ir(i, s, seguir) {
      const antesJugaba = jugando || seguir === true;
      poner(false);
      fin = null;
      $('final').hidden = true;
      cap = limitar(i, 0, caps.length - 1);
      t = limitar(s, 0, caps[cap].duracion);
      subtituloActual = null;
      dibujar();
      pintarIndice();
      if (antesJugaba && t < caps[cap].duracion) { poner(true); leer(subtituloActual); }
    }

    function alternar() {
      if (fin !== null) return;
      if (!jugando && t >= caps[cap].duracion) { acabar(); return; }
      poner(!jugando);
      if (jugando) leer(subtituloActual);
    }

    function acciones(caja) {
      const zona = crear('div', 'acciones');
      const otra = crear('button', 'boton', '↺ Ver otra vez');
      otra.addEventListener('click', () => ir(cap, 0, true));
      const sigue = crear('button', 'boton principal', cap < caps.length - 1 ? 'Seguir ▶' : 'Ver el resumen ▶');
      sigue.addEventListener('click', () => (cap < caps.length - 1 ? ir(cap + 1, 0, true) : resumen()));
      zona.append(otra, sigue);
      caja.appendChild(zona);
      return sigue;
    }

    function acabar() {
      poner(false);
      fin = 'capitulo';
      vistos[cap] = true;
      pintarIndice();
      const caja = $('final'), p = caps[cap].pregunta;
      caja.textContent = '';
      caja.hidden = false;
      $('averia').hidden = true;
      if (!p) {
        caja.className = 'sencillo';
        $('marco').appendChild(caja);
        acciones(caja).focus();
        return;
      }
      caja.className = 'cartel';
      // Fuera de la escena: así puede ocupar la ventana.
      $('reproductor').appendChild(caja);
      const tarjeta = crear('div', 'tarjeta');
      tarjeta.appendChild(crear('p', 'antetitulo', 'Comprueba lo que has visto'));
      tarjeta.appendChild(crear('h2', '', p.enunciado));
      const lista = crear('div', 'opciones');
      const botones = (p.opciones || []).map((texto, i) => {
        const b = crear('button', 'opcion');
        b.append(crear('span', 'letra', 'ABCDEF'[i] || '·'), crear('span', '', texto));
        b.addEventListener('click', () => corregir(i));
        lista.appendChild(b);
        return b;
      });
      tarjeta.appendChild(lista);
      const veredicto = crear('p', 'correccion');
      veredicto.setAttribute('aria-live', 'polite');
      veredicto.hidden = true;
      tarjeta.appendChild(veredicto);
      caja.appendChild(tarjeta);
      const corregir = (i) => {
        if (botones[0].disabled) return;
        const bien = i === p.correcta;
        if (respuestas[cap] === null) respuestas[cap] = bien;
        pintarIndice();
        botones.forEach((b, j) => {
          b.disabled = true;
          if (j === p.correcta) { b.classList.add('bien'); b.firstChild.textContent = '✓'; }
          if (j === i && !bien) { b.classList.add('fallo'); b.firstChild.textContent = '✗'; }
        });
        veredicto.hidden = false;
        veredicto.classList.add(bien ? 'bien' : 'fallo');
        veredicto.append(crear('strong', '', bien ? '¡Eso es!' : 'No era esa.'), crear('span', '', p.explicacion || ''));
        const sigue = acciones(tarjeta);
        sigue.focus();
        sigue.scrollIntoView({ block: 'nearest' });
      };
      if (params.has('respuesta')) corregir(Number(params.get('respuesta')) || 0);
      // El foco va a la tarjeta, no a una respuesta: un espacio para pausar
      // justo al acabar no debe contestarla.
      else if (!foto) { tarjeta.tabIndex = -1; tarjeta.focus(); }
    }

    function resumen() {
      poner(false);
      fin = 'resumen';
      const caja = $('final');
      caja.textContent = '';
      caja.hidden = false;
      caja.className = 'cartel';
      $('reproductor').appendChild(caja);
      $('averia').hidden = true;
      const tarjeta = crear('div', 'tarjeta');
      tarjeta.appendChild(crear('p', 'antetitulo', 'Fin del vídeo'));
      tarjeta.appendChild(crear('h2', '', datos.titulo || ''));
      const conPregunta = caps.filter((c) => c.pregunta).length;
      if (conPregunta) {
        const bien = respuestas.filter((r) => r === true).length;
        tarjeta.appendChild(crear('p', 'marcador', 'Has acertado ' + bien + ' de ' + conPregunta));
      }
      if ((datos.fuentes || []).length) {
        tarjeta.appendChild(crear('strong', '', 'De dónde sale'));
        const lista = crear('ul', 'fuentes');
        for (const f of datos.fuentes) {
          // Las fuentes van tal cual, sin marcas (las direcciones llevan «_»).
          const li = document.createElement('li');
          li.textContent = f;
          lista.appendChild(li);
        }
        tarjeta.appendChild(lista);
      }
      const zona = crear('div', 'acciones');
      const otra = crear('button', 'boton principal', '↺ Ver desde el principio');
      otra.addEventListener('click', () => { respuestas.fill(null); vistos.fill(false); ir(0, 0, true); });
      zona.appendChild(otra);
      tarjeta.appendChild(zona);
      caja.appendChild(tarjeta);
      if (!foto) otra.focus();
    }

    function saltar(s) {
      if (fin === 'resumen') {
        if (s < 0) ir(caps.length - 1, Math.max(0, caps[caps.length - 1].duracion + s));
        return;
      }
      if (fin === 'capitulo' && s > 0) return;
      if (s < 0 && t + s < 0 && t < 1 && cap > 0) ir(cap - 1, Math.max(0, caps[cap - 1].duracion + s));
      else if (s > 0 && t + s >= caps[cap].duracion) { ir(cap, caps[cap].duracion); if (fin === null) acabar(); }
      else ir(cap, t + s);
    }

    $('play').addEventListener('click', () => (
      fin === 'resumen' ? (respuestas.fill(null), vistos.fill(false), ir(0, 0, true)) : fin ? ir(cap, 0, true) : alternar()
    ));
    $('gran-play').addEventListener('click', alternar);
    $('lienzo').addEventListener('click', alternar);
    $('ver-indice').addEventListener('click', () => indice(!$('reproductor').classList.contains('con-indice')));
    estrecha.addEventListener('change', () => indice(!estrecha.matches));
    $('averia-seguir').addEventListener('click', () => (cap < caps.length - 1 ? ir(cap + 1, 0, true) : resumen()));
    $('velocidad').addEventListener('click', () => {
      velocidad = VELOCIDADES[(VELOCIDADES.indexOf(velocidad) + 1) % VELOCIDADES.length];
      $('velocidad').textContent = String(velocidad).replace('.', ',') + '×';
      if (jugando) leer(subtituloActual);
    });
    $('tema').addEventListener('click', () => {
      const oscuro = document.documentElement.dataset.tema
        ? document.documentElement.dataset.tema === 'oscuro'
        : window.matchMedia('(prefers-color-scheme: dark)').matches;
      document.documentElement.dataset.tema = oscuro ? 'claro' : 'oscuro';
    });
    $('pantalla').addEventListener('click', () => {
      if (document.fullscreenElement) document.exitFullscreen();
      else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
    });
    // Un clic de ratón no deja el foco en el botón: así el espacio sigue siendo
    // pausa. Con el tabulador, Enter y espacio lo activan como siempre.
    document.addEventListener('click', (ev) => {
      const boton = ev.detail > 0 && ev.target.closest('button');
      if (boton && (boton.closest('#mandos, #indice') || boton.id === 'gran-play')) boton.blur();
    });
    document.addEventListener('keydown', (ev) => {
      if (ev.ctrlKey || ev.altKey || ev.metaKey) return;
      const enBoton = ev.target.closest && ev.target.closest('button');
      if (ev.key === ' ' && !enBoton) { ev.preventDefault(); alternar(); }
      if (ev.key === 'ArrowLeft') { ev.preventDefault(); saltar(-5); }
      if (ev.key === 'ArrowRight') { ev.preventDefault(); saltar(5); }
      if (ev.key === 'f') $('pantalla').click();
      if (ev.key === 'Escape' && estrecha.matches) indice(false);
    });

    // Voz en español instalada en el equipo (las de internet no valen: el
    // vídeo no se conecta a ningún sitio).
    if (!foto && 'speechSynthesis' in window) {
      const buscar = () => {
        const es = window.speechSynthesis.getVoices().filter((v) => v.localService && /^es\b/i.test(v.lang));
        voz = es.find((v) => /es[-_]ES/i.test(v.lang)) || es[0] || null;
        $('voz').hidden = !voz;
      };
      window.speechSynthesis.addEventListener('voiceschanged', buscar);
      buscar();
      $('voz').addEventListener('click', () => {
        hablar = !hablar;
        $('voz').setAttribute('aria-pressed', String(hablar));
        if (hablar && jugando) leer(subtituloActual);
        else callar();
      });
      window.addEventListener('pagehide', callar);
    }

    if (!foto) indice(!estrecha.matches);
    const inicio = limitar((Number(params.get('cap')) || 1) - 1, 0, caps.length - 1);
    ir(inicio, Number(params.get('t')) || 0);
    if (params.has('pregunta')) { ir(inicio, caps[inicio].duracion); acabar(); }
    if (params.has('resumen')) resumen();

    if (foto) {
      volcar(Object.assign(informe(), {
        capitulos: caps.map((c) => ({ titulo: plano(c.titulo), duracion: c.duracion, subtitulos: (c.subtitulos || []).map((s) => plano(s.texto).length) })),
      }));
    } else if (!params.has('pregunta') && !params.has('resumen')) {
      const quieto = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (quieto || params.has('t')) $('gran-play').hidden = false;
      else poner(true);
    }
  }

  function problemas() {
    if (!datos) return 'no se ha llamado a video({...})';
    if (!Array.isArray(datos.capitulos) || !datos.capitulos.length) return 'faltan los capítulos';
    for (let i = 0; i < datos.capitulos.length; i++) {
      const c = datos.capitulos[i], n = 'capítulo ' + (i + 1) + ': ';
      if (!c || typeof c.dibujar !== 'function') return n + 'falta dibujar(e, t)';
      if (!(c.duracion > 0)) return n + 'falta la duración en segundos';
      const p = c.pregunta;
      if (p && !(Array.isArray(p.opciones) && p.opciones.length > 1 && p.opciones[p.correcta] !== undefined)) return n + 'la pregunta necesita opciones y «correcta» (número de la buena, desde 0)';
    }
    return '';
  }

  function arrancar() {
    const params = new URLSearchParams(location.hash.slice(1));
    if (params.has('foto')) document.documentElement.classList.add('foto');
    if (/^(claro|oscuro)$/.test(params.get('tema') || '')) document.documentElement.dataset.tema = params.get('tema');
    // Cambiar el «#…» de la dirección vuelve a cargar en ese punto.
    window.addEventListener('hashchange', () => location.reload());
    let mal = problemas();
    if (!mal) {
      try {
        reproductor(params);
        return;
      } catch (err) {
        mal = describir(err);
      }
    }
    apuntarError(mal);
    $('averia').hidden = false;
    $('averia').firstElementChild.textContent = 'Este vídeo no se ha podido preparar. Pídele a Claude que lo rehaga.';
    $('averia-seguir').hidden = true;
    volcar({ errores, avisos: [...avisos], fuera: [], pisados: [], pequenos: [], palabras: 0, capitulos: [] });
  }

  window.video = (d) => { datos = d; };
  window.tramo = tramo;
  window.entre = entre;
  window.mezcla = mezcla;
  window.azar = azar;
  // «pintar» dibuja un instante suelto (lo usan las pruebas).
  window.TSVideo = { arrancar, informe, errores, pintar: (i, t) => fotograma(datos.capitulos[i], t) };
})();
