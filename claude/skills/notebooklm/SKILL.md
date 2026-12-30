---
name: notebooklm
description: Prepara un paquete de fuentes y de instrucciones para usar en NotebookLM (podcasts, vídeos, mapas mentales, guías de estudio) y lo abre en el navegador. Úsala cuando @PERSONA_NOMBRE@ mencione NotebookLM o quiera un podcast o una presentación de un tema.
argument-hint: "[tema o archivos]"
model: sonnet
effort: low
---

# Preparar material para NotebookLM

@PERSONA_NOMBRE@ quiere usar NotebookLM con: **$ARGUMENTS**

NotebookLM es una web de Google; no tienes acceso directo a ella. Tu
trabajo es dejarle **todo preparado** para que solo tenga que arrastrar y
pegar.

## Pasos

1. Pregúntale (si no lo ha dicho) qué tema y qué quiere crear:
   🎧 podcast (resumen de audio), 🎬 vídeo, 🧠 mapa mental, 📋 guía de
   estudio, ❓ cuestionario o 🃏 tarjetas.
2. Busca el material (tu CLAUDE.md, «Con su material»). Crea la carpeta
   `<carpeta>/✨ NotebookLM - <Tema>/` y prepara dentro:
   - **`Fuentes - <Tema>.md`**: el contenido de sus apuntes del tema bien
     ordenado y limpio en un único documento (con títulos claros). Si hay
     PDFs, no los copies: indica en la lista de abajo cuáles subir.
   - **`Instrucciones.md`** con:
     - La lista exacta de archivos que debe subir como fuentes.
     - Las instrucciones para personalizar lo que quiere crear, listas
       para copiar y pegar en el cuadro de NotebookLM. Por ejemplo, para
       un podcast: "Explica el tema como dos estudiantes de @PERSONA_ESTUDIOS@
       repasando para el examen. Céntrate en <puntos clave>. Usa
       ejemplos de @PERSONA_INTERESES@ cuando sea posible. En español de España."
     - 3-5 preguntas interesantes para hacerle al chat de NotebookLM.
3. Explícale en una frase qué vas a abrir y pídele permiso para:
   - abrir la carpeta: `ts-abrir "<carpeta>"`
   - abrir NotebookLM: `ts-abrir https://notebooklm.google.com`
4. Dile los pasos en NotebookLM, con el ratón:
   1. "Crear nuevo" cuaderno.
   2. Arrastra los archivos de la carpeta que se ha abierto.
   3. En el panel de la derecha (Studio), elige lo que quieres crear,
      haz clic en el lápiz ✏️ para personalizar y pega las instrucciones
      de `Instrucciones.md`.
