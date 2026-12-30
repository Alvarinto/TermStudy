# Prompt para instalar con Claude Code

Abre Claude Code **dentro de esta carpeta** (la del repositorio), en la
sesión del usuario que va a usar el Estudio, y pega lo que hay entre las
líneas:

---

Quiero instalar TermStudy, que está en esta carpeta. Hazlo así:

1. Lee `README.md` y `CLAUDE.md` para entender qué es y qué toca.
2. Comprueba sin cambiar nada: la distribución (`cat /etc/os-release`),
   `uname -m`, el escritorio (`echo $XDG_CURRENT_DESKTOP`), si ya hay una
   instalación (`~/.local/share/termstudy/datos/version`) y qué perfil se
   usará (`--perfil`, `./perfil` o el de ejemplo). Resúmeme lo que has
   encontrado en pocas líneas.
3. No hace falta preparar un perfil: si no hay ninguno, se instala el
   neutro (`perfiles/inicial`) y, al abrir el Estudio, Claude me
   entrevistará (`/mi-estudio`) para hacerlo a mi medida. Si ya hay uno
   (`./perfil` o el de la última instalación), se usa ese.
4. El instalador necesita mi contraseña para los paquetes, así que **no lo
   ejecutes tú**: dime que abra una terminal en esta carpeta y ejecute
   `bash install.sh`, y espera a que te diga que ha terminado.
5. Cuando termine, verifica tú (solo lectura):
   - `~/.local/share/termstudy/bin/claude plugin list` muestra
     `termstudy@termstudy`,
   - existen `~/.local/share/termstudy/bin/{zellij,yazi,mado,starship,ts-estudio,repasar}`,
   - la guía de bienvenida está en `~/Estudio`,
   - `python3 -c "import textual"` funciona.
   Si algo falla, explícame qué y cómo arreglarlo (puedes repetir un paso
   con `bash install.sh --solo <paso>` si no necesita contraseña).
6. Para terminar, dime en 3-4 líneas cómo abrir el Estudio la primera vez
   (iniciar sesión en Claude y, después, la charla para preparar mi
   Estudio, que se puede dejar a medias y retomar con «🪪 Mi Estudio»).

---
