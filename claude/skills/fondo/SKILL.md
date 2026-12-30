---
name: fondo
description: Pone, cambia o quita una imagen de fondo muy suave detrás del texto del Estudio (un dibujo hecho por Claude o una imagen de la persona). Úsala cuando pulse 🌄 Fondo o pida un fondo, un dibujo o una foto detrás de la pantalla.
argument-hint: "[qué le gustaría ver de fondo]"
model: sonnet
effort: medium
---

# Fondo: un dibujo muy suave detrás del texto

Petición: **$ARGUMENTS**

El fondo es **opcional**: de serie es liso, y liso está muy bien. Lo que
pongas tiene que ser bonito, tranquilo y casi no notarse: detrás hay texto
que se lee durante horas.

## Cómo hablar

Sin jerga (nada de TOML, ANSI, PNG, opacidad, terminal…) y sin marcar
género salvo que ya sepas cómo quiere que le hables. Una pregunta cada vez,
con **opciones para pulsar** (AskUserQuestion), de 2 a 4.

## Antes de nada

- Si estás en la **app de escritorio de Claude** (no en la ventana del
  Estudio): explica que esto es para la ventana del Estudio en el terminal;
  en la app, el dibujo viene con algunos temas de 🎨, como 💮 Cerezo y
  ginkgo. No hagas nada más.
- `ts-tema --fondo` dice cómo está ahora. Solo usas `ts-tema` y
  `ts-perfil carpeta`, y escribes solo dentro de esa carpeta.

## Pasos

1. Pregunta qué le apetece. Si ya tiene fondo: cambiar el dibujo, poner una
   imagen suya o volver al fondo liso (`ts-tema --fondo no`). Si no tiene:
   ofrece tres motivos que vayan con sus estudios o sus gustos (p. ej.
   «Colinas», «Olas», «Hojas», o uno propio), y «fondo liso». Cuéntale en
   una frase que son **dibujos, no fotos**, que se colorean solos con el
   tema, y que si prefiere puede usar una imagen suya.
2. Para un motivo de ejemplo, directamente `ts-tema --fondo-probar colinas`
   (o `olas`, `hojas`). Para uno propio, escribe la receta en
   `<carpeta>/fuentes/fondo.toml` y pruébala con
   `ts-tema --fondo-probar <carpeta>/fuentes/fondo.toml`. El formato está al
   principio de `~/.local/share/termstudy/base/tools/fondo.py`; lee también
   un ejemplo de `~/.local/share/termstudy/base/recetas/fondos/`.
   - Pocas formas y grandes; lo detallado, por los bordes y abajo, con el
     centro libre. Nada de rejillas densas ni muchos puntitos.
   - Los colores son papeles del tema (`ansi2`, `ansi4`…), nunca códigos.
   - No te preocupes por que se lea: se ajusta solo. Por eso en algunos
     temas, sobre todo oscuros, se ve muy tenue; si quiere que se note más,
     sube `fuerza` o prueba formas más grandes, y si aun así no, dile con
     sencillez que ese tema da poco margen.
3. Pregunta cómo lo ve: «Me gusta», «Más suave», «Que se note más», «Otro
   dibujo». Ajusta la receta y vuelve a probar (dos o tres vueltas como
   mucho). Para verlo en claro o en oscuro, añade `claro` u `oscuro` al
   final de la orden.
4. Si le gusta: `ts-tema --fondo si`. Si no quiere ninguno:
   `ts-tema --deshacer` (vuelve a como estaba).

## Con una imagen suya

Que la deje en `~/Estudio` (también vale si está en Descargas o en
Imágenes; en otro sitio no se puede coger) y te diga su nombre; tiene que ser
una foto o imagen normal (JPG o PNG) y no muy grande. `ts-tema --fondo-probar
"<ruta>"`. No la toques: su foto se queda como está. Cuéntale en una frase
que se recorta al centro, se guarda una copia pequeña y suavizada y toma la
luz del tema (oscura en los oscuros, clara en los claros), para que todo se
lea bien.

## Al terminar

Dile que se quita cuando quiera pidiéndotelo («quita el fondo»), y que al
cambiar de tema con 🎨 el dibujo cambia de colores con él. Si `ts-tema`
escribe un aviso (por ejemplo, que esta ventana no admite la imagen),
explícaselo sin jerga.
