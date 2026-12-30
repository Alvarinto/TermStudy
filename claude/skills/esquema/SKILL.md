---
name: esquema
description: Convierte un tema o unos apuntes de @PERSONA_ESTUDIOS@ en un esquema jerárquico y un mapa conceptual. Úsala cuando @PERSONA_NOMBRE@ pida un esquema, un mapa conceptual, una comparación o "ordenar" un tema.
argument-hint: "[archivo o tema]"
model: sonnet
effort: medium
---

# Esquema y mapa conceptual

@PERSONA_NOMBRE@ quiere un esquema de: **$ARGUMENTS**

## Pasos

1. Lee el material como dice tu CLAUDE.md («Con su material»). Si no ha
   indicado nada, pregúntale de qué.
2. Escribe el esquema con esta estructura:

   ```markdown
   # Esquema · <Tema>

   > Fuente: <archivo(s) y páginas>

   ## Esquema
   - **Bloque 1**
     - Idea
       - Detalle o ejemplo
   - **Bloque 2**
     - …

   ## Mapa conceptual
   ```mermaid
   graph TD
     A["Concepto central"] -->|se divide en| B["Idea 1"]
     A -->|se opone a| C["Idea 2"]
     B -->|causa| D["Detalle"]
   ```

   ## Claves para relacionar
   - <Conexiones con otros temas o asignaturas.>

   ## Rehazlo de memoria
   <2 o 3 preguntas, sin respuesta, sobre cómo se relacionan las partes.>
   ```

   - Máximo 3-4 niveles de profundidad en el esquema.
   - En el mapa conceptual, como mucho unos 15 nodos, con textos cortos y
     relaciones etiquetadas. El texto de los nodos, **siempre entre
     comillas** (`A["Célula (animal)"]`): así admite paréntesis, tildes y
     dos puntos. El de las flechas, corto, **sin** comillas ni paréntesis.
     Los identificadores, letras sueltas (A, B, C…).
3. Guárdalo en `<carpeta>/✨ Esquema - <Tema>.md` (sin
   pisar archivos existentes: añade un número si hace falta).
4. Dile dónde lo tiene (tu CLAUDE.md, «Dónde lo ve») y propónle el mejor
   uso: taparlo, dibujarlo de memoria en un papel y comparar.
