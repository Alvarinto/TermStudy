---
name: flashcards
description: Crea flashcards de @PERSONA_ESTUDIOS@ a partir de apuntes, de un tema o de un trozo de texto, para el Repaso y para importar en Anki. Úsala cuando @PERSONA_NOMBRE@ pida tarjetas, flashcards o algo para memorizar.
argument-hint: "[tema o archivo] [nº de tarjetas]"
model: sonnet
effort: medium
---

# Flashcards

@PERSONA_NOMBRE@ quiere flashcards de: **$ARGUMENTS**

## Pasos

1. Lee el material como dice tu CLAUDE.md («Con su material»). Si no ha
   dicho de qué, pregúntaselo.
   - Si lo que te llega es **un trozo de texto entre «»** (lo ha
     seleccionado en la conversación), ese trozo es el material: haz solo
     las que dé de sí, **de 2 a 6**.
2. Si no, **unas 20 tarjetas** (o las que pida). Mejor 12 buenas que 20 de
   relleno. Una buena tarjeta:
   - Lleva **una sola idea**: pregunta concreta y respuesta breve, que se
     pueda decir de memoria. Una lista larga se parte en varias.
   - Se entiende sola, sin tener los apuntes delante, y solo admite una
     respuesta.
   - Pregunta también **por qué**, **en qué se diferencia** y **un
     ejemplo**, no solo definiciones.
   - No es de sí o no, ni lleva la respuesta escondida en la pregunta.

   Dentro del tema pedido, da más sitio a lo que le cuesta, sin reproches ni
   recitar cifras: si viene de un test, a lo que haya fallado en la
   conversación (`ts-progreso` no sabe qué preguntas falló); si ya tiene
   mazos, mira `ts-progreso "<asignatura>"`.
3. Comprueba cada respuesta con el material.
4. Guarda **dos archivos** en `<carpeta>/Flashcards/` (crea la carpeta si
   no existe; no pises archivos existentes):

   **a) `✨ Flashcards - <Tema>.json`** para el Repaso:

   ```json
   {
     "titulo": "<Tema>",
     "asignatura": "<Asignatura>",
     "tarjetas": [
       {"pregunta": "…", "respuesta": "…", "etiquetas": ["tema1"]}
     ]
   }
   ```

   Texto plano: las tarjetas no llevan formato.

   **b) `✨ Flashcards - <Tema>.tsv`** para Anki, con esta cabecera exacta y
   un tabulador real entre columnas:

   ```
   #separator:tab
   #html:false
   #deck:<Asignatura>::<Tema>
   #tags column:3
   Pregunta	Respuesta	etiqueta1 etiqueta2
   ```

   Las etiquetas, sin espacios dentro (usa guiones: `tema-3`). Nada de
   tabuladores ni saltos de línea dentro de las preguntas o respuestas.

5. Cuéntale cómo usarlas:
   - **Repasar**: como diga tu CLAUDE.md en «Dónde lo ve». Funciona mejor
     un rato corto varios días que todas de golpe.
   - **Anki**: Archivo → Importar → elegir el `.tsv`. Ya viene con el
     mazo y las etiquetas puestos.
