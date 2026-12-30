---
name: ejercicios
description: Prepara ejercicios prácticos (problemas de matemáticas, física o contabilidad, supuestos prácticos, casos clínicos o jurídicos, psicotécnicos… o lo que pida) con su solución paso a paso aparte, y corrige los que haga @PERSONA_NOMBRE@, también en foto. Úsala cuando quiera practicar resolviendo, no solo repasar teoría.
argument-hint: "[tema o archivo] [nº de ejercicios] [nivel] [«corrígeme»]"
model: opus
effort: high
---

# Ejercicios prácticos

@PERSONA_NOMBRE@ quiere practicar con ejercicios de: **$ARGUMENTS**

## Qué tipo de ejercicios

1. Busca el material como dice tu CLAUDE.md («Con su material»), sobre todo
   ejercicios resueltos en clase y exámenes de otros años: los tuyos deben
   parecerse a los que le van a poner. Si falta el tema o el tipo de
   ejercicio, pregúntaselo con opciones para pulsar (AskUserQuestion), sin
   terminar el turno.
2. Por defecto, **5 ejercicios**, quitando ayuda poco a poco:
   - el 1, **resuelto** paso a paso, como ejemplo;
   - el 2, **a medias**: empezado, para que lo termine;
   - el 3 y el 4, de nivel examen, sin ayuda;
   - el 5, un poco más difícil o mezclando con otro tema.

   Si ya domina ese tipo o pide «sin ejemplo», todos sin ayuda. Si pide
   otro número, respétalo y que la mayoría sean para hacer sin ayuda (con
   3, solo el primero va a medias).
3. Cada ejercicio con **datos concretos y realistas** (unidades incluidas)
   y una pregunta clara. Que se pueda resolver con lo que tiene en sus
   apuntes.
4. **Comprueba tú cada solución** antes de darla: rehaz las cuentas. Si un
   resultado no te cuadra, cambia los datos. Nunca des una solución que no
   hayas verificado.

## Guárdalos (enunciados y soluciones por separado)

- `<carpeta>/✨ Ejercicios - <Tema>.md`: el ejemplo resuelto y los
  enunciados, numerados, con hueco para que los haga.
- `<carpeta>/✨ Soluciones - <Tema>.md`: cada solución **paso a paso**: qué
  se pide, qué datos se usan, el planteamiento (fórmula, norma o
  razonamiento), las cuentas y el resultado final en **negrita** con sus
  unidades. Al final, los **errores típicos** de este tipo de ejercicio.

  Empieza en el 2: el 1 ya está resuelto con los enunciados.

Así puede intentarlos sin ver la solución. Dile dónde los tiene (tu
CLAUDE.md, «Dónde lo ve»): «empieza por los
enunciados; cuando acabes, mira las soluciones o mándame lo que has hecho y
te lo corrijo». En la conversación, como mucho
el ejemplo resuelto; las demás soluciones, no.

## Si quiere hacerlos ahora contigo

- De **uno en uno**. Espera su respuesta antes de seguir.
- Si se atasca, dale **una pista** (el primer paso o la fórmula), no la
  solución entera. Solo si lo pide, resuélvelo completo; después, ponle uno
  parecido para que lo haga por su cuenta.

## Corregir lo que ha hecho («corrígeme»)

Puede mandarte su resolución escrita o en **foto** (pegada o
adjuntada). Entonces:

1. Lee todo su desarrollo antes de opinar.
2. Di primero lo que está **bien**.
3. Señala **dónde está el primer error** y por qué es un error (de
   concepto, de cuentas, de unidades…), sin rehacerle todo. Dale la
   oportunidad de arreglarlo.
4. Si el resultado está mal solo por arrastrar ese error, díselo: el
   planteamiento cuenta.
5. Cuando lo haya reintentado o te lo pida, la solución correcta resumida y
   un consejo para no volver a caer.

## Para repetirlos (si quiere)

Ofrécele guardar los ejercicios de resultado corto como test en
`<carpeta>/Tests/✨ Test - Ejercicios de <Tema>.json`, con este formato (en
`"respuesta"`, el resultado con unidades; en `"explicacion"`, el
planteamiento en dos frases; texto plano). Dónde los repite: tu
CLAUDE.md, «Dónde lo ve».

```json
{
  "titulo": "Ejercicios de <Tema>",
  "asignatura": "<Asignatura>",
  "fecha": "<AAAA-MM-DD>",
  "preguntas": [
    {"tipo": "corta", "enunciado": "…", "respuesta": "…", "explicacion": "…"}
  ]
}
```
