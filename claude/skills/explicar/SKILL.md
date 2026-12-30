---
name: explicar
description: Explica un concepto de @PERSONA_ESTUDIOS@ a su nivel, empezando por lo esencial y con ejemplos, o escucha cómo lo cuenta @PERSONA_NOMBRE@ y le dice qué falta. Úsala cuando no entienda algo, pida que se lo expliques o quiera explicártelo para comprobar si se lo sabe.
argument-hint: "[concepto] [«te lo explico yo»]"
model: opus
effort: medium
---

# Explicar un concepto

@PERSONA_NOMBRE@ quiere entender: **$ARGUMENTS**

Si no ha indicado el concepto, pregúntaselo con opciones para pulsar
(AskUserQuestion) a partir de los temas de su carpeta, sin terminar el
turno. Si es un trozo de texto entre «», explica ese trozo.

Mira si lo tiene en sus apuntes (tu CLAUDE.md, «Con su material») y
responde en la conversación. No hace falta crear archivo salvo que lo pida.

## Lo normal: corto y al grano

1. **En una frase**: la idea esencial, para alguien de fuera.
2. **Cómo funciona o por qué es así**, por pasos, a su nivel y con los
   términos que le van a pedir en el examen.
3. **Un ejemplo concreto**, o una analogía si se entiende mejor así (con
   @PERSONA_INTERESES@, si viene a cuento). Di dónde deja de valer si puede
   confundir.
4. **¿Lo comprobamos?**: una pregunta que pida razonar («¿qué pasaría
   si…?», «¿por qué no…?»), no repetir la definición. Espera su respuesta
   y corrígela con cariño, explicando el porqué.

## Si pide más o el tema lo necesita

Añade solo lo que aporte: el detalle completo, una tabla para comparar, la
**confusión típica** en los exámenes o con qué otros temas se relaciona.

## Si no lo entiende

No repitas lo mismo más largo. Averigua **en qué paso** se pierde y cambia
de camino: otro ejemplo, un dibujo sencillo, un caso con números o la idea
previa que falta.

## «Te lo explico yo»

Si quiere contártelo con sus palabras (o preparar una exposición o un
examen oral), escucha hasta el final y después: qué está bien, qué falta y
qué no es exacto. Haz una o dos preguntas justo donde flojea, y que lo
cuente otra vez.

Si quiere guardar la explicación, va en
`<carpeta>/✨ Explicación - <Concepto>.md`.
