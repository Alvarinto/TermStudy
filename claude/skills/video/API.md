# Cómo se escriben las escenas

Un solo archivo `.js` que llama a `video({...})`. El motor pone el reproductor,
el título de cada capítulo, los subtítulos, las preguntas, el resumen y las
fuentes: las escenas solo dibujan.

```js
video({
  titulo: 'El ciclo del agua', asignatura: 'Geología',
  fuentes: ['Apuntes, tema 3', 'https://…'],          // texto, se ven al final
  capitulos: [{
    titulo: 'Sube',                                   // 35 letras como mucho
    duracion: 30,                                     // segundos
    subtitulos: [{ t: 0, texto: 'El sol calienta el mar.' }],
    dibujar(e, t) {                                   // t: segundo del capítulo
      e.circulo('sol', { x: 200, y: 260, r: 70, color: 'segundo', texto: 'Sol' });
      e.flecha('sube', { de: [600, 600], a: [600, 250], progreso: tramo(t, 2, 5) });
    },
    pregunta: { enunciado: '¿…?', opciones: ['A', 'B', 'C'], correcta: 1,   // opcional; desde 0
                explicacion: 'Porque…' },
  }],
});
```

## Reglas

- `dibujar` se llama en cada fotograma y se puede saltar a cualquier instante:
  lo que se ve depende **solo de `t`**. Nada de `Math.random` (usa
  `azar(semilla, i)`, de 0 a 1), temporizadores, animaciones CSS ni variables
  que cambien de una llamada a otra. Lo que no se pide en un fotograma, no sale.
- Sin internet ni nada de fuera (`ts-video montar` lo rechaza), ni en el código
  `location`, `history`, `navigator`, `.click()`, `innerHTML` o `window[…]`.
  Las direcciones, como texto en `fuentes`.
- El primer argumento de cada ayuda es una **clave** fija y distinta.
- Escenario de 1280 × 720. Dibuja entre x 48–1232 e y 130–690 (arriba va el
  título; `sinTitulo: true` en el capítulo lo quita).
- Letra mínima 28 (por defecto 32). Máximo 45 palabras a la vez en el dibujo;
  subtítulos de 140 letras como mucho (dos líneas).
- Texto: `\n` salta de línea, `*cursiva*`, `H_2O`, `x^2`, `C_6H_{12}O_6`;
  `\_` o `\^` para escribir el signo. En `.js`, `'\\_'`.
- Colores, solo por papel: `principal segundo tercero acento ok mal texto
  apagado fondo superficie sobre borde`. Se adaptan a claro y oscuro.

## Movimiento

`tramo(t, inicio, fin, suavizado)` va de 0 a 1 (`suave` de serie, `lineal`,
`entrada`, `salida`, `rebote`). `entre(a, b, p)` interpola números o `[x, y]`.
`mezcla(colorA, colorB, p)` da el color intermedio.

Sirve en cualquier ayuda: `opacidad` (0–1), `atenuar` (0–1, apaga), `resaltar`
(0–1, halo). En casi todas, `progreso` (0–1) las va trazando o mostrando.
`estilo`: `suave` (de serie), `solido`, `borde`, `nada`.

## Formas y texto

```js
e.caja('a', { x, y, w, h, texto, color, estilo, tam, radio })  // x,y: esquina superior izquierda
e.circulo('b', { x, y, r, texto, color, estilo })              // x,y: centro
e.linea('c', { de: [x, y], a: [x, y], color, grosor, progreso, discontinua: true })
e.flecha('d', { de, a, curva: 40, color, progreso, texto: 'ATP' })   // curva ±: a un lado u otro
e.camino('f', { puntos: [[x, y], …], suave: true, cerrado, relleno: 'tercero', progreso })  // o d: 'M…'
e.texto('g', { x, y, texto, ancho: 400, tam, alinear: 'izquierda', color, peso: 700 }) // y: centro del bloque
e.etiqueta('h', { punto: [x, y], x, y, texto, color, progreso })    // rótulo en x,y con guía al punto
e.grupo('i', { x, y, girar, escala, centro: [x, y], opacidad }, (g) => { g.caja(…) })
e.resaltar('j', { x, y, w, h, p: tramo(t, 3, 4) })             // cerco discontinuo sobre una zona
e.camara({ x: 900, y: 400, zoom: 1.5 })   // acerca (mueve todo menos el título; aparta lo de arriba)
```

## Leyes, trámites e historia

```js
e.personaje('ana', { x, y, alto: 220, color, nombre: 'Ana', dice: '¿Y ahora?', verDice: 1,
  gesto: 'contento',   // neutro, contento, preocupado, duda
  brazo: 'señala' })   // abajo, saluda, señala, señala-izq. x,y: los pies
e.documento('ley', { x, y, w: 560, titulo: 'Ley 39/2015', articulo: 'Artículo 30.2',
  cita: 'Texto literal…', marcar: 'trozo de la cita', marca: tramo(t, 4, 6) })  // alto solo; devuelve {w, h}
e.lineaTiempo('l', { x: 90, y: 400, w: 1100, progreso,
  hitos: [{ fecha: '3 marzo', texto: 'Notificación', color }] })   // 5 hitos como mucho; y: la línea
e.decision('d', { y: 250, w: 900, pregunta: '¿Ha pasado un mes?', si: 'Fuera de plazo',
  no: 'Recurre', progreso, elegido: 'no', p: tramo(t, 8, 9) })    // y: arriba; ocupa 342 de alto
```

## Procesos

```js
e.fases('f', { x: 140, y: 130, w: 1000, nombres: ['Luz', 'Calvin'], activa: 0 })  // alto 84
e.particulas('p', { puntos: [[x, y], …], n: 6, texto: 'O_2', r: 32, color,
  velocidad: 110, dispersion: 0, semilla: 1, bucle: true })   // recorren el camino solas (texto corto)
```

## Aparatos

```js
e.pieza('v', { montada: [x, y], despiece: [x, y], p: tramo(t, 5, 8), nombre: 'Válvula',
  forma: 'rect',       // rect (w, h), circulo (r), poligono (puntos), camino (d); centradas en 0,0
  w: 120, h: 60, girar: 90, color, rotulo: [0, -60], verNombre: 1 })  // nombre: aparece al despiezar
e.corte('c', { x, y, w, h, pared: 30, abrir: tramo(t, 2, 3), nombre: 'Cilindro' },
  (g) => { g.circulo(…) })   // carcasa que se abre; lo de dentro, en coordenadas del escenario
```

## Matemáticas

```js
e.formula('ec', { x: 640, y: 360, tam: 64, colores: { 6: 'segundo' },
  pasos: ['2x#a + 6#n = 10', '2x#a = 10 − 6#n', 'x = {4|2}'],   // separa con espacios
  paso: tramo(t, 3, 4) + tramo(t, 6, 7) })   // 0 = primer paso, 1.5 = a medias
// En cada cambio de paso se apaga lo que se va, se desplaza lo que se queda y
// aparece lo que entra. «#a» empareja lo que cambia de sitio o de aspecto (dos
// «x#a» se juntan en «2x#a», y al revés); {arriba|abajo} es una fracción y
// admite espacios: {a + b|2}; para un conjunto «{ x | x > 0 }», da el paso como
// lista de trozos. «( x + 3 )^2» se escribe junto aunque separes.
e.ejes('g', { x: 600, y: 190, w: 520, h: 450, rangoX: [0, 4], rangoY: [0, 14],
  pasoX: 1, pasoY: 2, nombreX: 'x', nombreY: 'y' }, (g) => {      // x,y: esquina del área
  g.funcion('r', (x) => 2 * x + 6, { color, progreso, desde, hasta });
  g.punto('c', { x: 2, y: 10, texto: 'x = 2', rotulo: [60, 36] });   // datos; rótulo en píxeles
  const [px, py] = g.pos(3, 6);                                      // de datos a escenario
});
```

## Comprobar

`ts-video revisar` lista errores (con la línea), textos pisados o cortados y
dónde dejó las capturas. Cada captura es un instante: mira también las
transiciones, que son lo que más falla. Para ver los que quieras:

`ts-video revisar "<vídeo>" --en 2:7.5,2:9,3:pregunta,resumen` (capítulo:segundo;
`--tema oscuro` para el otro tema).
