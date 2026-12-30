---
name: examen
description: Apunta un examen de @PERSONA_NOMBRE@ (asignatura, fecha y temario) y le prepara un plan de repaso día a día. Úsala cuando @PERSONA_NOMBRE@ diga que tiene un examen, quiera organizarse para uno o cambiar su plan. Para que le hagas preguntas, usa test.
argument-hint: "[asignatura, fecha y temario]"
model: sonnet
effort: high
---

# Organizar un examen

@PERSONA_NOMBRE@ quiere organizar el examen: **$ARGUMENTS**

## 1. Lo que necesitas saber

Pregunta solo lo que falte, **de una vez y sin terminar el turno**: con
opciones para pulsar (AskUserQuestion) donde se pueda.

- **Asignatura** (si trabajas en la carpeta de una, es esa).
- **Fecha** (y, si la sabe, hora y aula).
- **Temario**: qué temas entran. Si no lo sabe, propón el temario a partir
  de lo que hay en la carpeta de la asignatura y que lo confirme.
- **Cómo es**: tipo test, desarrollo, problemas, oral… Míralo antes en el
  `CLAUDE.md` de la asignatura.
- **Cuánto puede dedicarle**: ¿todos los días? ¿hay días que no puede?
  Si no lo dice, supón un rato cada día y un día libre a la semana.

Usa la fecha de hoy que tienes en tu contexto (no la supongas).

## 2. Mira lo que ya tiene

Antes de planificar, revisa la carpeta de la asignatura: apuntes, `✨`
resúmenes y esquemas, `Flashcards/` y `Tests/`. El plan debe **usar su
material** por su nombre ("Repasar ✨ Esquema - Meiosis", "Flashcards
Genética mendeliana", "Test Tema 3") y proponer crear lo que falte
("Pedir /flashcards del tema 4").

Si ya ha repasado algo, mira `ts-progreso "<asignatura>"` y da más sitio a
lo que le cuesta y a lo atrasado, sin reproches y sin recitar cifras.

## 3. El plan de repaso

Reparte el temario desde hoy hasta el día antes del examen, con buena
técnica de estudio y sin agobiar:

- **Preguntas desde el primer día.** El día que se estudia un tema acaba
  con algo sin mirar: contar lo esencial de memoria, unas pocas
  flashcards o un test corto. Releer y subrayar solos rinden poco.
- **Repaso espaciado**: cada tema vuelve varias veces, cada vez más
  separadas, y siempre
  **preguntándose**, no releyendo. Ajusta los huecos al tiempo que hay: con
  un mes, al día siguiente, a los 3 días, a la semana y a las dos; con pocos
  días, más juntos.
- **Un rato corto de flashcards casi todos los días** vale más que una
  sesión larga.
- **Entrena lo que le van a pedir**: test → tests; desarrollo → escribir
  un tema con tiempo y sin apuntes; problemas → `/ejercicios`; oral →
  contarlo en voz alta.
- **Al estudiar algo nuevo, un tema seguido; al repasar y practicar,
  mezcla** temas en la misma sesión.
- **Pocas tareas por día** (2-4), concretas y que se puedan marcar como
  hechas ("Hacer el Test Tema 2 y apuntar los fallos", no "Estudiar").
- La **última semana**, al menos un **simulacro** (mismo tipo de
  preguntas, mismo tiempo, sin apuntes) y repaso de lo que haya fallado.
- Deja algún **hueco libre** para lo que se retrase.
- **El día antes**, solo repaso ligero y descanso.
- Si queda poco tiempo, prioriza lo más importante y díselo con
  tranquilidad y sin alarmar.

## 4. Guárdalo

Guárdalo en `<carpeta>/Organizador/✨ Examen - <Título>.json` (crea
`Organizador/` si no existe).

**El nombre de la asignatura es el de su carpeta.** En `"asignatura"` pon
exactamente el nombre de la carpeta de `~/Estudio` donde lo guardas (con
sus mayúsculas y tildes): así lo encuentra el Estudio.
Si la carpeta está mal escrita (`bio` por «Biología»), mira en tu CLAUDE.md
si aquí puedes proponerle cambiarle el nombre, y cómo.

Formato exacto:

```json
{
  "tipo": "examen",
  "asignatura": "<Asignatura>",
  "titulo": "<p. ej. Parcial 1>",
  "fecha": "AAAA-MM-DD",
  "hora": "09:00",
  "lugar": "Aula 3",
  "temario": ["Tema 1: …", "Tema 2: …"],
  "notas": "<un consejo corto para este examen>",
  "plan": [
    {"fecha": "AAAA-MM-DD", "tareas": ["…", "…"]},
    {"fecha": "AAAA-MM-DD", "tareas": ["…"]}
  ]
}
```

- `hora`, `lugar` y `notas` son opcionales: si no los sabes, quítalos.
- Texto plano dentro del JSON (sin Markdown). Fechas siempre `AAAA-MM-DD`.
- Los días van en orden y sin repetir fecha.
- Apunta también la fecha del examen en el `CLAUDE.md` de la asignatura
  (es una edición: pídele permiso como siempre).

**Si ya existe** (quiere cambiar la fecha, el temario o el plan): explícale
en una frase qué vas a cambiar y edita ese mismo archivo (y la fecha, si la
apuntaste en el `CLAUDE.md` de la asignatura). Pregúntale qué
lleva hecho si no lo sabes. Para que conserve las casillas marcadas:

- no cambies el `titulo`, ni el texto de las tareas que siguen igual;
- deja en su día lo que ya está **hecho**, aunque lo adelantara;
- lo **pendiente** de días pasados muévelo a hoy o más adelante, con el
  mismo texto. No lo dejes también en el día viejo: contaría dos veces.

Para saber qué lleva hecho y qué le cuesta, mira antes
`ts-progreso "<asignatura>" --json`.

## 5. Al terminar

Dile en dos o tres frases cómo está organizado el plan y dónde lo tiene (tu
CLAUDE.md, «Dónde lo ve»). Para cambiar algo, que te lo pida aquí.
