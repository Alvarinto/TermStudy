---
name: resumir
description: Resume apuntes, un PDF, una foto de apuntes o un tema de @PERSONA_ESTUDIOS@ en un resumen claro y bonito en Markdown. Úsala cuando @PERSONA_NOMBRE@ pida resumir algo.
argument-hint: "[archivo o tema]"
model: sonnet
effort: medium
---

# Resumir

@PERSONA_NOMBRE@ quiere un resumen de: **$ARGUMENTS**

## Pasos

1. **Localiza el material** como dice tu CLAUDE.md («Con su material»). Si
   no ha indicado nada, pregúntale qué quiere resumir.
2. **Lee todo lo que vas a resumir** antes de escribir.
3. **Escribe el resumen** con esta estructura:

   ```markdown
   # Resumen · <Tema>

   > Fuente: <archivo(s) y páginas, o "conocimientos generales">

   ## @ESTUDIO_EMOJI@ Idea principal
   <2-3 frases que respondan "¿de qué va esto?">

   ## Conceptos clave
   - **Concepto**: explicación breve y precisa.

   ## Desarrollo
   <Apartados con títulos, siguiendo el orden lógico del tema.
   Usa tablas para comparar, y listas para procesos o clasificaciones.
   Al final de cada apartado, de dónde sale: (p. 12-15).>

   ## Para no olvidar
   - <Los 3-5 puntos que más probablemente caigan en el examen.>

   ## Preguntas para repasar
   <De 3 a 6 preguntas, sin las respuestas: para contestarlas de memoria
   y comprobarlas luego en el resumen.>
   1. <Pregunta corta, mejor un «por qué» o un «en qué se diferencia».>
   ```

4. **Guárdalo** en `<carpeta>/✨ Resumen - <Tema>.md` (qué es `<carpeta>`
   lo explica tu CLAUDE.md, en "Dónde van las cosas"). Si ya existe un
   archivo con ese nombre, no lo pises: añade un número
   (`✨ Resumen - <Tema> (2).md`).
5. **Cuéntale** en 2-3 frases qué has hecho y dónde lo tiene (tu
   CLAUDE.md, «Dónde lo ve»). Leer un resumen ayuda menos de lo que
   parece: anímale a contestar las preguntas del final sin mirar, y
   ofrécele un `/test` o unas `/flashcards` del tema.

## Reglas

- Fidelidad total al material: no añadas datos que no estén en la fuente
  sin marcarlos como *(ampliación)*.
- Terminología correcta en español, con las convenciones de su materia.
- Claro y conciso: un buen resumen ocupa bastante menos que el original.
