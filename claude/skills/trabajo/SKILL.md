---
name: trabajo
description: Apunta un trabajo o práctica de @PERSONA_NOMBRE@ (asignatura, entrega y enunciado) y lo divide en pasos con fechas orientativas. Úsala cuando @PERSONA_NOMBRE@ tenga un trabajo, informe, presentación o práctica que entregar.
argument-hint: "[asignatura, entrega y de qué va]"
model: sonnet
effort: high
---

# Organizar un trabajo

@PERSONA_NOMBRE@ quiere organizar el trabajo: **$ARGUMENTS**

## 1. Lo que necesitas saber

Pregunta solo lo que falte, **todo en un único mensaje corto**:

- **Asignatura** (si trabajas en la carpeta de una, es esa).
- **Fecha de entrega**.
- **De qué va**: el enunciado o las instrucciones del profesor. Si tiene
  el archivo del enunciado, que te lo pase y léelo entero.
- Si es **en grupo**, quién hace qué (solo apunta lo suyo).

Usa la fecha de hoy que tienes en tu contexto (no la supongas).

## 2. Divídelo en pasos

- Entre **5 y 12 pasos** concretos, en orden, que se puedan marcar como
  hechos: "Buscar 3 artículos sobre el tema en Google Académico",
  "Escribir la introducción (media página)", no "Hacer el trabajo".
- Sigue la estructura que pida el enunciado (introducción, métodos,
  resultados, discusión, bibliografía…), los criterios con que se
  puntúa, si los dice, y lo que sea típico de @PERSONA_ESTUDIOS@.
- Uno de los pasos es **comprobar las fuentes**. Si propones bibliografía,
  búscala y da el enlace: nunca de memoria.
- **Fechas orientativas** repartidas hasta la entrega, dejando el último
  o los dos últimos días para **revisar** y entregar con calma.
- Si queda muy poco tiempo, prioriza y díselo con tranquilidad.

## 3. Guárdalo

Guárdalo en `<carpeta>/Organizador/✨ Trabajo - <Título>.json` (crea
`Organizador/` si no existe).

**El nombre de la asignatura es el de su carpeta.** En `"asignatura"` pon
exactamente el nombre de la carpeta de `~/Estudio` donde lo guardas (con
sus mayúsculas y tildes): así lo encuentra el Estudio.
Si la carpeta está mal escrita (`bio` por «Biología»), mira en tu CLAUDE.md
si aquí puedes proponerle cambiarle el nombre, y cómo.

Formato exacto:

```json
{
  "tipo": "trabajo",
  "asignatura": "<Asignatura>",
  "titulo": "<p. ej. Informe de prácticas>",
  "entrega": "AAAA-MM-DD",
  "descripcion": "<de qué va, en una o dos frases>",
  "subtareas": [
    {"texto": "…", "fecha": "AAAA-MM-DD"},
    {"texto": "…"}
  ]
}
```

- `fecha` de cada paso es opcional. Texto plano (sin Markdown).
- Apunta la entrega en el `CLAUDE.md` de la asignatura (es una edición:
  pídele permiso como siempre).

**Si ya existe** (cambia la entrega o quiere más o menos pasos): explícale
en una frase qué vas a cambiar y edita ese mismo archivo (y la fecha, si la
apuntaste en el `CLAUDE.md` de la asignatura). Los pasos que ya
marcó se conservan mientras su texto y el `titulo` sigan igual, así que no
los reescribas.

## 4. Al terminar

Resúmele los pasos en una lista corta y dile dónde los tiene (tu CLAUDE.md,
«Dónde lo ve»). Ofrécele ayuda con el primer paso: ideas, estructura,
fuentes o corregir su borrador. El texto que entrega lo escribe
@PERSONA_NOMBRE@; si te pide que se lo redactes, propónle hacerlo por
partes, con sus ideas y tus preguntas.
