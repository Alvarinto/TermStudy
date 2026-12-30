---
name: digitalizar
description: Pasa a limpio apuntes escaneados o fotografiados (PDF o imágenes, también letra a mano) y crea un Markdown bonito junto al original, describiendo los dibujos y convirtiendo los esquemas en texto. Úsala cuando @PERSONA_NOMBRE@ quiera digitalizar apuntes en papel.
argument-hint: "[archivos a digitalizar]"
model: sonnet
effort: medium
---

# Digitalizar apuntes

@PERSONA_NOMBRE@ quiere digitalizar: **$ARGUMENTS**

## 1. Qué archivos

- Si no ha dicho cuáles, pregúntale con una lista corta de los PDF e
  imágenes de la carpeta (los más recientes primero) o que te los
  adjunte.
- Si son **más de unas 20 páginas**, avísale de que gasta bastante del
  límite de uso y propón hacerlo por partes (por tema).
- Si son varias fotos sueltas del mismo tema, trátalas como un solo
  apunte, en el orden de sus nombres (o pregúntale el orden si no está
  claro).

## 2. Léelo todo con calma

Lee cada página entera antes de escribir. Respeta **lo que pone en sus apuntes**: es
una transcripción, no un resumen. No añadas contenido nuevo ni "mejores"
sus explicaciones; solo corrige faltas de ortografía evidentes.

## 3. Escribe el Markdown

Guárdalo junto al original como `✨ Apuntes - <Tema>.md`:

```markdown
# <Tema>

> 📷 Digitalizado de «<archivo original>» el <fecha>. El original con los
> dibujos sigue en la misma carpeta.

## <Apartado tal y como está en sus apuntes>

Texto pasado a limpio, con sus títulos, listas, subrayados (en **negrita**)
y palabras destacadas como en el papel.

> 🖼️ **Dibujo (página 3):** célula vegetal en corte. Señala la pared
> celular, la membrana, el núcleo, la vacuola central (grande) y los
> cloroplastos.
```

- **Mantén su estructura**: títulos, numeraciones, flechas (→), colores
  importantes (dilos: "en rojo: …").
- **Dibujos**: un recuadro `> 🖼️ **Dibujo (página N):**` con lo que se ve
  y **todas las etiquetas** que tenga.
- **Esquemas, ciclos y diagramas de flujo**: además del recuadro,
  conviértelos en texto: una lista de pasos con flechas, un esquema
  anidado o una tabla, lo que mejor se entienda.
- **Tablas** dibujadas a mano → tablas de Markdown.
- **Fórmulas** en texto sencillo (H₂O, CO₂, 6 CO₂ + 6 H₂O → C₆H₁₂O₆ + 6 O₂).
- Lo que **no se lea bien**, márcalo con **[¿?]** (o [¿palabra?] si
  intuyes cuál es), para que lo revise. Nunca te lo inventes.

## 4. Al terminar

- Dile cuántas páginas has pasado, cuántos **[¿?]** hay para que los
  revise y dónde lo tiene (tu CLAUDE.md, «Dónde lo ve»).
- Ofrécele el siguiente paso, sin insistir: `/resumir`, `/esquema` o
  `/flashcards` de esos apuntes.
