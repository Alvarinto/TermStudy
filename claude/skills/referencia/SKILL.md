---
name: referencia
description: Guarda una fuente de confianza (una web, un PDF, un capítulo) en las referencias de la asignatura, con un extracto, para que Claude la consulte y la cite al responder. Úsala cuando @PERSONA_NOMBRE@ pase un enlace o una fuente que quiere usar para comprobar respuestas, o cuando corrija a Claude con una fuente.
argument-hint: "<url o archivo> [para qué sirve]"
model: sonnet
effort: medium
---

# Guardar una referencia

@PERSONA_NOMBRE@ quiere guardar como referencia: **$ARGUMENTS**

Las referencias son fuentes que @PERSONA_NOMBRE@ considera fiables para su
asignatura: sirven para **comprobar** respuestas, no para sustituir sus
apuntes. Van en texto, en su carpeta, para que las pueda leer y editar.

## Dónde

- `<carpeta>/Referencias/Referencias.md`: el índice (una ficha por
  referencia). `<carpeta>` es la de la asignatura de esta conversación; en
  General, `~/Estudio/Referencias/`.
- `<carpeta>/Referencias/<Nombre corto>.md`: un **extracto** de cada una.

## Pasos

1. Si es una web, ábrela (WebFetch). Si es un archivo, léelo. Si no se
   puede abrir, díselo y guarda solo la ficha con lo que sepas.
2. Escribe el **extracto**: lo esencial de la fuente para esta asignatura,
   con sus palabras exactas cuando sean definiciones o datos (entre
   comillas), títulos de los apartados y, si es larga, solo las partes que
   vienen a cuento. Arriba: título, autor o web, URL y fecha de consulta.
   Así se puede comprobar aunque la web cambie o desaparezca.
3. Añade la **ficha** al final del índice (créalo si no existe, con el
   título `# Referencias · <Asignatura>`):

   ```markdown
   ## <Título>
   - **Enlace**: <URL o ruta del archivo>
   - **Para qué**: <lo que ha dicho @PERSONA_NOMBRE@, o tu resumen en una frase>
   - **Extracto**: [<Nombre corto>.md](<Nombre corto>.md)
   - **Añadida**: <AAAA-MM-DD> · por <@PERSONA_NOMBRE@ o Claude>
   ```
4. **Solo la primera vez** en esta asignatura: explícale que vas a apuntar
   en el `CLAUDE.md` de la asignatura que tiene referencias y, cuando diga
   que sí, añade este apartado. Si aún no tiene `CLAUDE.md`, créalo con el
   título, este apartado y una línea «Faltan los datos de la asignatura:
   ofrécele /nueva-asignatura». En General (`~/Estudio`), sáltate este paso.

   ```markdown
   ## Referencias
   Esta asignatura tiene fuentes de confianza en `Referencias/`. Antes de
   responder una duda de contenido, mira si alguna trata el tema
   (`Referencias/Referencias.md` y sus extractos). Si la usas, cítala
   («según <Título>»). Si lo que ibas a decir no coincide con una
   referencia, dilo y explica la diferencia.
   ```
5. Dile en una frase qué has guardado y dónde.

No crees carpetas `Referencias/` vacías ni insistas en guardar referencias:
si nunca las usa, todo sigue igual.
