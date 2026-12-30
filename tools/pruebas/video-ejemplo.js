/* Vídeo de ejemplo: usa todas las piezas del motor de /video. Lo monta y lo
   revisa tools/pruebas/video.py. No pretende ser una lección: es un muestrario. */
video({
  titulo: 'Muestrario de vídeos del Estudio',
  asignatura: 'Ejemplo',
  fuentes: [
    'Ley 39/2015, del Procedimiento Administrativo Común, artículos 30.2 y 124.1. https://www.boe.es/buscar/act.php?id=BOE-A-2015-10565',
    'El resto son ejemplos inventados para probar el motor.',
  ],
  capitulos: [
    {
      titulo: 'Cómo se cuentan los días',
      duracion: 12,
      subtitulos: [
        { t: 0, texto: 'Ana tiene un plazo de diez días para responder.' },
        { t: 3.5, texto: '¿Cuentan los sábados? Hay que mirar la ley.' },
        { t: 7, texto: 'Si no dice otra cosa, los días son *hábiles*.' },
      ],
      dibujar(e, t) {
        e.personaje('ana', {
          x: 230, y: 610, alto: 250, nombre: 'Ana', gesto: t < 7 ? 'duda' : 'contento',
          brazo: t < 7 ? 'abajo' : 'señala', dice: t < 7 ? '¿Cuentan los sábados?' : '¡Ni sábados ni domingos!',
          verDice: tramo(t, 0.5, 1.2) * (t < 7 ? 1 : tramo(t, 7, 7.6)), opacidad: tramo(t, 0, 0.6),
        });
        e.documento('ley', {
          x: 500, y: 150 + 40 * (1 - tramo(t, 2.5, 3.4)), w: 720, opacidad: tramo(t, 2.5, 3.4),
          titulo: 'Ley 39/2015', articulo: 'Artículo 30.2',
          cita: '[…] cuando los plazos se señalen por días, se entiende que éstos son hábiles, excluyéndose del cómputo los sábados, los domingos y los declarados festivos.',
          marcar: 'se entiende que éstos son hábiles', marca: tramo(t, 7, 9, 'lineal'),
        });
      },
      pregunta: {
        enunciado: 'Un plazo de diez días empieza un viernes. ¿Cuenta el sábado siguiente?',
        opciones: ['Sí, siempre', 'No, salvo que una norma diga otra cosa', 'Solo si es por la mañana'],
        correcta: 1,
        explicacion: 'El artículo 30.2 excluye sábados, domingos y festivos cuando no se fija otro cómputo.',
      },
    },
    {
      titulo: 'Recurrir a tiempo',
      duracion: 14,
      subtitulos: [
        { t: 0, texto: 'Primero llega la resolución y empieza a correr el plazo.' },
        { t: 4, texto: 'El recurso de reposición tiene un plazo de un mes.' },
        { t: 8, texto: 'La pregunta es sencilla: ¿sigue abierto el plazo?' },
      ],
      dibujar(e, t) {
        const sube = tramo(t, 6.8, 8);
        e.grupo('tiempo', { y: entre(130, 0, sube) }, (g) => {
          g.lineaTiempo('plazos', {
            x: 90, y: 260, w: 1100, progreso: tramo(t, 0.4, 6, 'lineal'),
            hitos: [
              { fecha: '3 marzo', texto: 'Llega la resolución' },
              { fecha: '4 marzo', texto: 'Empieza el plazo' },
              { fecha: '3 abril', texto: 'Termina el mes', color: 'segundo' },
              { fecha: 'Después', texto: 'Ya no cabe reposición', color: 'mal' },
            ],
          });
        });
        if (t > 7.6) {
          e.decision('abierto', {
            y: 368, w: 860, pregunta: '¿Ha pasado más de un mes?',
            si: 'Ya no se puede', no: 'Presenta el recurso', progreso: tramo(t, 7.8, 11, 'lineal'),
            elegido: t > 11.5 ? 'no' : null, p: tramo(t, 11.5, 12.3),
          });
        }
      },
    },
    {
      titulo: 'La fotosíntesis, por fases',
      duracion: 14,
      subtitulos: [
        { t: 0, texto: 'En el cloroplasto ocurren dos fases encadenadas.' },
        { t: 4, texto: 'La fase luminosa rompe el agua y libera oxígeno.' },
        { t: 9, texto: 'El ciclo de Calvin fija el CO_2 en azúcares.' },
      ],
      dibujar(e, t) {
        const segunda = t >= 9;
        // Acercamiento a lo que se está contando; las fases se apartan mientras.
        const cerca = tramo(t, 9.5, 11) - tramo(t, 12.5, 14);
        e.fases('fases', { x: 140, y: 130, w: 1000, h: 70, nombres: ['Fase luminosa', 'Ciclo de Calvin'], activa: segunda ? 1 : 0, opacidad: 1 - cerca });
        e.camara({ x: entre(640, 670, cerca), y: entre(360, 390, cerca), zoom: 1 + 0.1 * cerca });
        e.circulo('sol', { x: 130, y: 320, r: 62, color: 'segundo', texto: 'Luz', atenuar: segunda ? 1 : 0 });
        e.caja('tilacoide', { x: 320, y: 350, w: 280, h: 150, texto: 'Tilacoide\n*membrana*', color: 'tercero', resaltar: segunda ? 0 : tramo(t, 0.5, 1.2) });
        e.circulo('calvin', { x: 900, y: 425, r: 120, color: 'principal', texto: 'Ciclo de Calvin', estilo: 'borde', resaltar: tramo(t, 9, 9.8) });
        e.flecha('luz', { de: [195, 340], a: [315, 390], curva: 25, color: 'segundo', progreso: tramo(t, 1, 2) });
        e.flecha('energia', { de: [605, 392], a: [782, 392], curva: 40, texto: 'ATP y NADPH', color: 'acento', progreso: tramo(t, 5, 6.5) });
        e.camino('agua', { puntos: [[200, 610], [330, 600], [430, 510]], suave: true, color: 'principal', progreso: tramo(t, 3.5, 4.8), opacidad: 1 - tramo(t, 8.6, 9.2) });
        e.particulas('gotas', { puntos: [[200, 610], [330, 600], [430, 510]], n: 3, texto: 'H_2O', r: 34, color: 'principal', velocidad: 70, opacidad: tramo(t, 4.5, 5.2) * (1 - tramo(t, 8.6, 9)) });
        e.particulas('o2', { puntos: [[470, 345], [520, 250], [680, 240]], n: 3, texto: 'O_2', r: 32, color: 'ok', velocidad: 70, opacidad: tramo(t, 6, 6.8) * (1 - tramo(t, 8.6, 9)) });
        e.particulas('co2', { puntos: [[1180, 220], [1110, 290], [1000, 340]], n: 2, texto: 'CO_2', r: 37, color: 'segundo', velocidad: 60, opacidad: tramo(t, 9.3, 10) });
        e.etiqueta('azucar', { punto: [900, 548], x: 660, y: 622, texto: 'Sale glucosa: C_6H_{12}O_6', ancho: 420, color: 'ok', progreso: tramo(t, 10.5, 12) });
      },
      pregunta: {
        enunciado: '¿De dónde sale el O_2 que libera la planta?',
        opciones: ['Del CO_2', 'Del agua', 'De la glucosa'],
        correcta: 1,
        explicacion: 'La fase luminosa rompe moléculas de H_2O y el oxígeno queda libre.',
      },
    },
    {
      titulo: 'Dentro de una bomba de aire',
      duracion: 14,
      subtitulos: [
        { t: 0, texto: 'Por fuera es solo un tubo con un mango.' },
        { t: 3, texto: 'Al cortarlo se ven el émbolo y la válvula.' },
        { t: 7, texto: 'Si lo despiezamos, cada parte tiene su trabajo.' },
        { t: 11, texto: 'La válvula deja salir el aire, pero no volver.' },
      ],
      dibujar(e, t) {
        const p = tramo(t, 7, 9.5);
        const baja = tramo(t, 3.5, 6.5);
        e.corte('cuerpo', { x: 170, y: 270, w: 620, h: 220, abrir: tramo(t, 2.5, 3.5), nombre: 'Cilindro', color: 'apagado' }, (g) => {
          g.particulas('aire', { puntos: [[entre(330, 520, baja), 380], [760, 380]], n: 9, r: 10, dispersion: 55, color: 'principal', velocidad: 50, opacidad: 1 - p });
        });
        const x = entre(300, 490, baja);
        e.pieza('vastago', { montada: [x - 140, 380], despiece: [200, 590], p, w: 250, h: 30, color: 'apagado', nombre: 'Vástago', rotulo: [0, -54] });
        e.pieza('embolo', { montada: [x, 380], despiece: [500, 590], p, w: 36, h: 156, color: 'segundo', estilo: 'solido', girar: 90, nombre: 'Émbolo', rotulo: [0, -54] });
        e.pieza('valvula', { montada: [790, 380], despiece: [930, 390], p, forma: 'poligono', puntos: [[-30, -34], [34, 0], [-30, 34]], h: 68, w: 64, color: 'acento', estilo: 'solido', nombre: 'Válvula', rotulo: [60, 104], verNombre: tramo(t, 3.8, 4.5) });
        e.pieza('boquilla', { forma: 'circulo', r: 34, montada: [850, 380], despiece: [1090, 390], p, color: 'tercero', nombre: 'Boquilla', rotulo: [0, -86] });
        e.linea('suelo', { de: [90, 670], a: [1190, 670], color: 'borde', opacidad: p });
        e.resaltar('ojo', { x: 872, y: 344, w: 116, h: 92, p: tramo(t, 11, 12) });
      },
    },
    {
      titulo: 'Despejar la x, y verlo dibujado',
      duracion: 16,
      subtitulos: [
        { t: 0, texto: 'Queremos saber cuánto vale x.' },
        { t: 3, texto: 'El 6 pasa al otro lado restando.' },
        { t: 7, texto: 'Después, el 2 pasa dividiendo.' },
        { t: 11, texto: 'En la gráfica es el punto donde se cruzan las dos rectas.' },
      ],
      dibujar(e, t) {
        const ver = tramo(t, 10.5, 11.5);
        e.formula('ec', {
          x: entre(640, 250, ver), y: entre(380, 300, ver), tam: 64,
          pasos: ['x#a + x#a + 6#n = 10', '2x#a + 6#n = 10','2x#a = 10 − 6#n', '2x#a = 4', 'x = {4|2}#b', 'x = 2#c'],
          colores: { 6: 'segundo', 4: 'tercero' },
          paso: tramo(t, 1.5, 2.6) + tramo(t, 3, 4.2)+ tramo(t, 5, 5.8) + tramo(t, 7, 8.2) + tramo(t, 9, 9.8),
        });
        e.texto('nota', { x: entre(640, 250, ver), y: 520, texto: 'Lo que haces a un lado,\nlo haces también al otro', ancho: 440, color: 'apagado', opacidad: tramo(t, 1, 2) });
        e.ejes('graf', { x: 600, y: 190, w: 520, h: 450, rangoX: [0, 4], rangoY: [0, 14], pasoX: 1, pasoY: 2, nombreX: 'x', nombreY: 'y', opacidad: ver }, (g) => {
          g.funcion('recta', (x) => 2 * x + 6, { progreso: tramo(t, 11.3, 13) });
          g.funcion('diez', () => 10, { color: 'segundo', progreso: tramo(t, 11.3, 13) });
          g.punto('corte', { x: 2, y: 10, color: 'acento', texto: 'x = 2', rotulo: [58, 38], opacidad: tramo(t, 13, 14) });
          const [px, py] = g.pos(3, 6);
          g.texto('ley1', { x: px, y: py - 22, texto: 'y = 2x + 6', color: 'principal', peso: 700, opacidad: tramo(t, 12, 13) });
          g.texto('ley2', { x: px, y: py + 22, texto: 'y = 10', color: 'segundo', peso: 700, opacidad: tramo(t, 12, 13) });
        });
      },
      pregunta: {
        enunciado: 'Si 3x + 3 = 12, ¿cuánto vale x?',
        opciones: ['x = 3', 'x = 5', 'x = 4'],
        correcta: 0,
        explicacion: 'Primero 3x = 12 − 3 = 9 y después x = 9 / 3 = 3.',
      },
    },
  ],
});
