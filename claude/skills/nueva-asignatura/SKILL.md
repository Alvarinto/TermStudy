---
name: nueva-asignatura
description: Prepara la memoria (CLAUDE.md) de una asignatura entrevistando a @PERSONA_NOMBRE@ con calma. Úsala al estrenar una asignatura o cuando la carpeta de la asignatura en la que trabajas no tiene CLAUDE.md.
argument-hint: "[nombre de la asignatura]"
model: sonnet
effort: low
---

# Nueva asignatura

Asignatura: **$ARGUMENTS** (si está vacío, es la carpeta en la que
trabajas; si estás en `~/Estudio`, pregúntale cuál). Si su carpeta aún no
existe, mira en tu CLAUDE.md cómo se crea una asignatura.

Vas a crear `~/Estudio/<Asignatura>/CLAUDE.md`: la memoria de la
asignatura, que leerás al empezar cada conversación.

## Pasos

1. Saluda en una frase y explícale que le vas a hacer unas preguntas
   rápidas para conocer la asignatura, y que puede saltarse las que no sepa.
2. Pregunta **de una en una**, esperando cada respuesta. Donde haya
   opciones claras (curso, evaluación, cómo le gusta estudiar), dale
   opciones para pulsar (AskUserQuestion):
   1. Curso y cuatrimestre.
   2. Profesor o profesora.
   3. Fechas de exámenes o entregas (si las sabe).
   4. Cómo se evalúa (examen tipo test, desarrollo, problemas, oral,
      prácticas…) y qué cuenta más.
   5. Temario: que te lo cuente, o que te diga si lo tiene en un PDF o en
      la guía docente dentro de la carpeta (léelo tú).
   6. Cómo le gusta estudiarla (resúmenes, esquemas, tests…) y qué le
      cuesta más.
3. Escribe `CLAUDE.md` en la carpeta de la asignatura (es un archivo nuevo:
   si ya existiera, enséñale qué cambiarías y pide permiso):

   ```markdown
   # <Asignatura>

   > Memoria de la asignatura: Claude la lee al empezar cada conversación.
   > Puedes pedirle que la actualice cuando quieras.

   ## Datos
   - **Curso:** …
   - **Profesor/a:** …
   - **Evaluación:** …

   ## Fechas importantes
   - …

   ## Temario
   1. …

   ## Cómo prefiere estudiarla
   - …

   ## Notas para Claude
   - Lo que vayas aprendiendo de cómo le va (temas que le cuestan, etc.).
   ```

4. Termina en 2-3 frases: qué has guardado, que a partir de ahora lo
   tendrás en cuenta en esta asignatura, y una sugerencia para empezar.
   - Si ha dicho la fecha de un **examen** o una **entrega**, ofrécele
     prepararla con `/examen` o `/trabajo`: así tendrá un plan, no solo la
     fecha.
   - Si no, por ejemplo un `/esquema` del primer tema.
