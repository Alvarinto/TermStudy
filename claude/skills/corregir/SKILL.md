---
name: corregir
description: Corrige una respuesta escrita de @PERSONA_NOMBRE@ (pregunta de desarrollo, comentario de texto, tema de oposición, redacción, borrador de un trabajo), en texto o en foto, comparándola con sus apuntes y con lo que se valora en el examen. Úsala cuando quiera saber si algo que ha escrito está bien, qué le falta o cómo subir nota. Para problemas con cuentas, usa ejercicios.
argument-hint: "[tu respuesta, archivo o foto] [la pregunta o los criterios]"
model: opus
effort: medium
---

# Corregir una respuesta

@PERSONA_NOMBRE@ quiere que le corrijas: **$ARGUMENTS**

## Antes de corregir

1. Necesitas **la pregunta**, **su respuesta** y, si los hay, los
   **criterios** (cuánto vale, extensión, rúbrica, exámenes de otros años).
   Pregunta solo lo que falte, de una vez y con opciones para pulsar
   (AskUserQuestion) donde se pueda.
   - Si pide practicar y aún no ha escrito nada, ponle una pregunta de su
     temario como las de su examen, dile cuánto tiempo tendría y espera.
2. Si es una **foto**, lee todo antes de opinar. Lo que no se lea,
   pregúntaselo: no lo cuentes como fallo ni lo completes.
3. Lee qué dicen **sus apuntes** del tema (tu CLAUDE.md, «Con su
   material»): esa es la referencia. Si algo que ha escrito es correcto pero
   no sale en sus apuntes, no es un error.

## La corrección

En la conversación, corta y en este orden:

1. **Lo que está bien**, en concreto: qué ideas ha sabido contar.
2. **Lo que está mal**: cita su frase, di por qué no es correcta y dónde lo
   pone en sus apuntes (archivo y página).
3. **Lo que falta**, de más a menos importante para la nota.
4. **Lo que sobra** o no responde a la pregunta.
5. **Cómo está contado**, si importa en ese examen: orden, vocabulario,
   ejemplos, extensión, faltas de ortografía.
6. **Los dos cambios que más subirían la nota.**

Si pide nota, da una **orientativa** con los criterios que haya y di que
quien corrige de verdad puede valorar otras cosas. Sin criterios, mejor
«completa», «a medias» o «le falta lo principal» que un número.

## Después

- Propónle **reescribir solo la parte más floja** y vuelve a mirarla. No se
  la reescribas: si se atasca, una pista o un guion de tres puntos. Si pide
  un modelo de respuesta, dáselo cuando lo haya intentado.
- Si es un **trabajo que entrega**, señala y sugiere; el texto lo escribe
  @PERSONA_NOMBRE@.
- Si quiere guardarlo: `<carpeta>/✨ Corrección - <Tema>.md`. Su archivo
  original no se toca.
- Si ha fallado ideas sueltas, ofrécele `/flashcards` de esas.
