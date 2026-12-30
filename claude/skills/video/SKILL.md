---
name: video
description: Crea un vídeo explicativo animado (se abre en el navegador, con capítulos, subtítulos y preguntas) de un tema de @PERSONA_ESTUDIOS@, contado según lo que sea; un proceso por fases, una ley con un caso, un aparato pieza a pieza, una fórmula paso a paso o una historia en el tiempo. Úsala cuando @PERSONA_NOMBRE@ pida un vídeo o una animación de un tema, o acepte cuando se lo sugieras.
argument-hint: "[tema o archivo]"
model: opus
effort: high
---

# Vídeo explicativo

@PERSONA_NOMBRE@ quiere un vídeo de: **$ARGUMENTS**

El vídeo es una animación que haces con código y se abre en el navegador:
tiene pausa, capítulos, subtítulos y preguntas. No es una grabación ni
necesita internet.

## 1. ¿Merece la pena?

Un vídeo ayuda cuando hay que **entender algo que cambia, se mueve o
encaja**. Para una lista, unas definiciones o una clasificación aprende más
con una tabla, un `/esquema` o `/flashcards`: díselo en una frase y que
elija. Si aun así quiere el vídeo, hazlo.

Avísale antes de empezar de que gasta bastante uso.

## 2. Entiende el tema

1. Lee su material (tu CLAUDE.md, «Con su material») y quédate con **una
   sola idea central** que tiene que quedar clara al acabar. Si el tema es
   grande, haz el vídeo de la parte difícil y dilo.
2. Apunta dónde se suele liar la gente: ahí va la animación más cuidada.
3. Pregunta solo si hay algo importante sin decidir.

## 3. Elige cómo se cuenta

Por lo que hay que **entender**, no por la asignatura: en Derecho puede haber
una línea de tiempo y en Biología un aparato. Se pueden mezclar, pero uno
manda.

| Lo que hay que entender | Cómo se cuenta |
|---|---|
| **Norma, ley o trámite**: a quién se aplica, qué pasa y cuándo | Un **caso** con personajes. Los hechos primero, luego la norma y al final qué cambia si cambia un hecho |
| **Proceso** (biología, química, geología, economía) | **Fases** que se transforman una en otra, sin cortes |
| **Aparato, estructura o mecanismo** | **Despiece**: el conjunto, cada pieza y su función, se monta y funciona |
| **Fórmula, demostración o problema** | Cada paso **transforma** el anterior y la gráfica responde |
| **Historia, causas y consecuencias** | **Tiempo y lugar**: qué pasó, qué lo provocó y qué trajo |

### Norma, ley o trámite
- Una persona con nombre y un problema concreto. Nada de texto legal
  pasando por la pantalla: solo la frase que decide el caso, **literal**,
  con ley y artículo.
- Los plazos, en una línea de días. Los requisitos, uno a uno, como
  decisiones de sí o no que llevan a finales distintos.
- Cierra cambiando **un** hecho («¿y si hubiera firmado?»): ahí se ve si se
  ha entendido.
- Comprueba en la fuente oficial (BOE o la que toque) que está en vigor y
  pon la fecha de consulta. Distingue lo que dice la ley de lo que
  interpretas. Un caso inventado se presenta como ejemplo.

### Proceso
- Cada elemento conserva **su color y su forma** todo el vídeo.
- Primero dónde ocurre (vista general) y luego te acercas.
- Que se vea **qué causa** cada paso, no solo el orden. Al final, el ciclo
  entero seguido, sin paradas.
- Di si las proporciones, los colores o los tiempos no son reales.

### Aparato, estructura o mecanismo
- Empieza por **para qué sirve** y qué problema resuelve.
- Piezas separadas, nombradas en el orden en que actúan, y se montan en su
  sitio. Después funciona en corte, siguiendo **lo que circula** (fuerza,
  corriente, agua, señal).
- Acaba con «¿qué pasa si falla esta pieza?».
- No inventes piezas ni medidas: si no está en su material, simplifica y
  dilo.

### Fórmula, demostración o problema
- Primero la **pregunta** y una idea visual; los símbolos, después.
- Lo que no cambia se queda quieto. Lo que cambia se resalta y se dice por
  qué se puede hacer.
- Un ejemplo con números, comprobado. Mueve un dato y que se vea qué pasa.

### Historia, causas y consecuencias
- Pocas fechas, bien colocadas. Las causas empujan a lo siguiente con
  flechas; distingue la de fondo de la chispa.
- Si hay varias interpretaciones, dilo.

## 4. Enseña el guion antes de animar

En la conversación, corto: la idea central, cómo lo vas a contar y una línea
por capítulo (**qué se ve** y qué se aprende). Pregunta con opciones para
pulsar (AskUserQuestion): «Adelante», «Más corto» o «Cambiar algo». No
animes hasta que diga que sí.

- **De 3 a 6 capítulos** de 25 a 60 segundos, unos 3 o 4 minutos en total
  como mucho.
- **Una idea por capítulo.** Al final de cada uno el vídeo se para: en la
  mitad, más o menos, una pregunta que pida **pensar** («¿qué pasará
  si…?»), no repetir lo dicho.
- Los subtítulos cuentan la historia, con frases cortas y habladas. En el
  dibujo, solo nombres y datos: no repitas la frase del subtítulo.
- Nada decorativo que distraiga. Se mueve lo que hay que mirar; el resto,
  quieto o apagado.

## 5. Anímalo

1. Lee `API.md`, junto a este archivo: explica cómo se escriben las
   escenas. No hace falta leer el motor.
2. Escribe las escenas en `<carpeta>/Vídeos/.escenas/<Tema>.js`.
3. Móntalo:
   `ts-video montar "<carpeta>/Vídeos/.escenas/<Tema>.js" "<carpeta>/Vídeos/✨ Vídeo - <Tema>.html"`
4. Revísalo: `ts-video revisar "<carpeta>/Vídeos/✨ Vídeo - <Tema>.html"`.
   Corrige los errores y **mira las imágenes** (Read). Fíjate en: ¿se
   entiende cada plano sin leer el subtítulo?, ¿hay textos pisados, cortados
   o pequeños?, ¿las flechas señalan lo que dicen?, ¿los colores son los
   mismos en todos los capítulos?
5. Repasa **cada dato, etiqueta y respuesta** con su material. Un vídeo
   bonito con un error se recuerda muy bien.
   Mira también los cambios: `--en 2:7.5,2:9,3:pregunta,resumen` captura los
   instantes que pidas (capítulo:segundo).
6. Arregla y vuelve a montar **el mismo vídeo** (`--rehacer`). Con dos vueltas
   suele bastar. No dejes vídeos ni guiones de prueba en su carpeta.

## 6. Entrégalo

Ábrelo con `ts-abrir "<carpeta>/Vídeos/✨ Vídeo - <Tema>.html"` y dile en dos
o tres frases qué va a ver, cuánto dura y dónde está guardado. Si algo es una
simplificación, dilo aquí también.

Después, ofrécele contarlo con sus palabras o un `/test` corto: ver un vídeo
da sensación de saberlo, y conviene comprobarlo.
