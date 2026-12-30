# 🐚 Terminal

En la pestaña 🐌 **Terminal** hablas con el ordenador **escribiendo**: tú le
escribes una orden (un **comando**), pulsas **Enter** y te contesta. El
programa que te entiende se llama **fish** 🐟. No muerde: aquí se aprende
probando.

Cada día, al abrirla, te saluda con un **💡 Comando del día** para que
aprendas uno nuevo sin esfuerzo.

## Los comandos del Estudio

| Escribe | Y pasa esto |
|---|---|
| `ayuda` | Abre esta ayuda |
| `ayuda pdf` | La ayuda, directa en una pestaña (`ayuda claude`, `ayuda repaso`…) |
| `repasar` | El repaso de flashcards y tests, aquí mismo |
| `bienvenida` | El saludo del principio, otra vez |
| `tema` | Cambiar los colores del Estudio |

## Comandos básicos

Prueba con tus propias carpetas:

| Escribe | Y pasa esto |
|---|---|
| `pwd` | Te dice en qué carpeta estás |
| `ls` | Lista lo que hay en la carpeta |
| `cd Historia` | Entra en la carpeta Historia |
| `cd ..` | Sube a la carpeta de arriba |
| `cd ~` | Vuelve a tu carpeta personal |
| `mkdir Prácticas` | Crea una carpeta nueva llamada Prácticas |
| `cp notas.txt copia.txt` | Hace una copia de un archivo |
| `mv notas.txt Historia/` | Mueve un archivo a otra carpeta (o le cambia el nombre) |
| `cat notas.txt` | Enseña lo que pone un archivo de texto |
| `less notas.txt` | Lee un archivo largo con calma (**q** para salir) |
| `fd mitosis` | Busca archivos con «mitosis» en el nombre |
| `rg mitosis` | Busca «mitosis» dentro de tus apuntes |
| `gio trash notas.txt` | Manda un archivo a la Papelera |
| `ls --help` | La ayuda de cualquier comando (aquí, la de `ls`) |

> **Nombres con espacios**: escríbelos entre comillas,
> `cd "Historia del arte"`. O escribe el principio y pulsa **Tab**: fish lo
> completa y lo escribe bien por ti.

> 🚨 **Nunca uses `rm`** para borrar: borra **para siempre**, sin pasar por
> la Papelera. Usa `gio trash`, que se puede recuperar.
>
> Ojo también con `cp` y `mv`: si ya hay un archivo con ese nombre, lo
> **sustituyen** sin avisar. Añade `-i` y te preguntarán antes:
> `cp -i notas.txt copia.txt`.

## Atajos de teclado

| Teclas | Qué hacen |
|---|---|
| **Tab** | Completar lo que estás escribiendo. Si hay varias opciones, sale un menú |
| **→** | Aceptar entera la sugerencia en gris |
| **Alt + →** | Aceptar solo una palabra de la sugerencia |
| **↑ / ↓** | Lo que escribiste antes. Si ya has escrito algo, solo salen las órdenes que lo llevan |
| **Ctrl + R** | Buscar en todo lo que has escrito antes |
| **Ctrl + C** | Cancelar: deja a medias lo que estaba haciendo |
| **Ctrl + L** | Limpiar la pantalla |
| **Ctrl + Shift + V** | Pegar |

> Las **letras grises** que aparecen solas mientras escribes son una
> sugerencia: fish recuerda lo que escribiste otras veces. Si te sirve,
> pulsa **→**.

## Si algo va raro

- **Un comando no termina y no te deja escribir** → **Ctrl + C**.
- **Estás dentro de algo que no sabes cerrar** (como `less` o una ayuda
  larga) → pulsa **q**.
- **Te dice que no conoce la orden** (a veces en inglés: *Unknown
  command*) → mira si está bien escrita: las mayúsculas y las tildes
  cuentan.
- **Te dice que no existe el archivo o la carpeta** → escribe `ls` para
  ver cómo se llama exactamente, o usa **Tab** para que lo complete.
- **La pantalla está llena de cosas** → **Ctrl + L**.
- **Te pide `sudo` o la contraseña** → para y pregunta a
  @TEXTOS_INFORMATICO@ 💛 (mira 💻 Sistema).
