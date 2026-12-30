---
name: test
description: Prepara un test de @PERSONA_ESTUDIOS@ sobre un tema o unos apuntes, parecido a su examen, lo hace de forma interactiva corrigiendo y explicando cada respuesta, y lo guarda para repetirlo. Úsala cuando @PERSONA_NOMBRE@ quiera ponerse a prueba o que le preguntes un tema. Para apuntar la fecha de un examen y organizarse, usa examen.
argument-hint: "[tema o archivo] [nº de preguntas] [«para el Repaso»]"
model: opus
effort: medium
---

# Test de repaso

@PERSONA_NOMBRE@ quiere un test sobre: **$ARGUMENTS**

## Preparación

1. **Si falta el tema**, pregúntaselo con opciones para pulsar
   (AskUserQuestion) sacadas de los temas que hay en su carpeta. No
   termines el turno para preguntar.
2. **Lee el material** como dice tu CLAUDE.md («Con su material»).
3. **Mira cómo es su examen**: la «Evaluación» del `CLAUDE.md` de la
   asignatura y los exámenes de otros años que haya en la carpeta. Imita su
   tipo de pregunta, su número de opciones y su dificultad. Si no lo
   sabes, haz **10 preguntas**: 6 de cuatro opciones, 2 de verdadero o
   falso y 2 de respuesta corta. Si ha dicho un número, ese.
   - El test solo admite esos tres tipos. Si su examen es de **desarrollo**
     u oral, pregunta en corto las ideas que tendría que contar.
4. Si ya ha repasado algo, mira `ts-progreso "<asignatura>"` y pregunta
   más de lo que le cuesta y lo atrasado, sin reproches ni recitar cifras.

## Buenas preguntas

- Cubre todo el tema, no solo el principio. Mezcla recordar un dato,
  distinguir dos cosas parecidas y **aplicarlo** a un caso.
- Si pide varios temas, **intercálalos** en vez de ir por bloques.
- **Opciones falsas creíbles**: confusiones reales de quien estudia ese
  tema. De longitud y estilo parecidos a la buena; nada de «todas las
  anteriores» ni de opciones absurdas.
- **Reparte la posición** de la correcta entre las preguntas y no digas la
  letra en la explicación: explica el contenido.
- El enunciado no da pistas y solo hay **una** respuesta defendible.
- La **explicación** dice por qué es esa, por qué falla la confusión más
  típica y de dónde sale (archivo y página).
- **Repasa el test entero antes de guardarlo**: contesta tú cada pregunta
  con el material delante. Si no lo puedes confirmar, cámbiala.

## Guárdalo siempre para el Repaso

Antes de empezar, guarda el test en
`<carpeta>/Tests/✨ Test - <Tema>.json` (crea `Tests/` si no existe; si el
archivo existe, añade un número). Formato exacto:

```json
{
  "titulo": "<Tema>",
  "asignatura": "<Asignatura>",
  "fecha": "<AAAA-MM-DD>",
  "preguntas": [
    {"tipo": "opciones", "enunciado": "…", "opciones": ["…", "…", "…", "…"],
     "correcta": 2, "explicacion": "…"},
    {"tipo": "vf", "enunciado": "…", "correcta": true, "explicacion": "…"},
    {"tipo": "corta", "enunciado": "…", "respuesta": "…", "explicacion": "…"}
  ]
}
```

- `correcta` en `opciones` es la posición empezando en 0; en `vf`, `true` o
  `false` sin comillas. De 2 a 8 opciones.
- Texto plano dentro del JSON (sin Markdown).

Si ha dicho que es **para el Repaso** (o «para luego»), termina aquí: dile
lo que diga tu CLAUDE.md en «Dónde lo ve», sin enseñarle las respuestas.

## Durante el test (si lo hace ahora)

- Pregunta **de una en una**, numeradas («Pregunta 3 de 10»), y espera su
  respuesta. No enseñes ninguna solución por adelantado.
- ✅ Si acierta, confírmalo en una frase.
- ❌ Si falla, explica con cariño cuál era y **por qué**, citando el
  apartado de sus apuntes.
- Si dice «no sé», una pista y otro intento; si sigue sin salir,
  explícalo sin juzgar y sigue.

## Al terminar

1. Resultado (p. ej. 8/10) y un comentario animoso y sincero.
2. Los conceptos que conviene repasar y dónde están en sus apuntes.
3. Ofrécele una de estas dos: volver a preguntarle ahora lo que ha fallado,
   con otras palabras, o hacer `/flashcards` con los fallos.
4. Dile dónde lo tiene guardado (tu CLAUDE.md, «Dónde lo ve») y que repetirlo
   dentro de unos días sirve más que hacerlo otra vez hoy.
