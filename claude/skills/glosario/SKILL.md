---
name: glosario
description: Crea o amplía el glosario de términos de una asignatura de @PERSONA_ESTUDIOS@ a partir de sus apuntes. Úsala cuando @PERSONA_NOMBRE@ pida un glosario, vocabulario o definiciones de un tema.
argument-hint: "[asignatura o archivo]"
model: sonnet
effort: low
---

# Glosario

@PERSONA_NOMBRE@ quiere un glosario de: **$ARGUMENTS**

## Pasos

1. Lee el material como dice tu CLAUDE.md («Con su material»), o pregunta
   de qué asignatura o tema, si no lo ha dicho. Si es **un trozo de texto
   entre «»**, añade solo los términos importantes de ese trozo.
2. Extrae los términos importantes y escribe una tabla ordenada
   alfabéticamente:

   ```markdown
   # Glosario · <Asignatura>

   | Término | Definición | Ejemplo / nota |
   |---|---|---|
   | **<Término>** | <Definición precisa en una o dos frases>. | <Un ejemplo o con qué se relaciona>. |
   ```

   - Definiciones precisas y breves (una o dos frases).
   - Si el origen de la palabra ayuda a recordarla (griego o latín),
     añádelo en la nota: *democracia*, del griego «gobierno del pueblo».
   - Si se confunde con otro término, di en qué se diferencian.
3. El glosario de cada asignatura vive en
   `<carpeta>/✨ Glosario.md`.
   - Si **no existe**, créalo.
   - Si **ya existe**, explícale qué términos nuevos vas a añadir y pídele
     permiso antes de modificarlo. Mantén el orden alfabético y no
     dupliques términos.
4. Dile cuántos términos has añadido y dónde lo tiene (tu CLAUDE.md,
   «Dónde lo ve»).
