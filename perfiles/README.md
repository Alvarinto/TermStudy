# Perfiles de TermStudy

Un **perfil** es lo que hace que el Estudio sea de alguien: su nombre, lo que
estudia, cómo le habla Claude, sus colores, su Rincón, su icono… La base
(el resto del repositorio) no sabe nada de nadie.

## Lo normal: que lo prepare Claude (`/mi-estudio`)

1. `bash install.sh` sin perfil instala `perfiles/inicial` (neutro) y deja
   `datos/perfil-pendiente`.
2. Al abrir el Estudio, 🏡 General arranca **`/mi-estudio`**
   (`ts-claude`): una entrevista con opciones para pulsar que apunta todo
   en `~/.local/share/termstudy/perfil/encargo.md`. Ahí mismo se diseñan
   los temas (`ts-perfil muestrario` en el navegador y `ts-tema --probar`
   en la propia ventana), se eligen los emojis (validados con
   `ts-perfil emoji`), se oye el sonido (`ts-perfil sonido`) y se crean
   las carpetas de las asignaturas.
3. **`/construir-estudio`** (skill con `context: fork` y Opus) lee el
   encargo y escribe el perfil completo en esa carpeta: `perfil.toml`,
   `persona.md`, su estilo, frases de espera, datos curiosos, guía, ayuda
   del Rincón, tres iconos en `fuentes/` (`ts-perfil icono`), su Rincón
   (a partir de `recetas/` o desde cero, probado con `ts-perfil probar`),
   skills propias… Los programas, solo de los repositorios oficiales
   (`ts-sistema`, contraseña en una ventanita con `ts-contrasena`) y pip
   con versión exacta (en `opt/python`, que usa `ts-python`).
4. `ts-perfil instalar` (con la copia de la base de `$TS/base`; al pasar
   del perfil inicial se **estrena**: tema, modelo y esfuerzo del perfil
   nuevo) y `ts-perfil reiniciar`. Al volver, `/tour`.

El botón **🪪 Mi Estudio** («➕ Más») vuelve a `/mi-estudio` para cambiar
cualquier cosa; antes de reconstruir, `ts-perfil copia` guarda el perfil
anterior en `copias/`.

```
perfiles/<nombre>/          (o perfil/ si trabajas en un fork)
  perfil.toml               obligatorio: solo lo que cambia
  temas.toml                opcional: sus temas (si no, defectos/temas.toml)
  quitar.txt                opcional: rutas de la base que no quiere
  claude/persona.md         con quién habla Claude y cómo
  claude/settings.json      se FUSIONA con el de la base (sus listas mandan)
  claude/output-styles/…    su estilo (el nombre va en [claude] estilo)
  claude/skills/<skill>/…   skills nuevas o que sustituyen a las de la base
  config/zellij/rincon.kdl  lo que hay en la pestaña 🌿 Rincón
  config/fish/functions/bienvenida.fish   el saludo de la terminal
  share/datos.txt           datos curiosos del panel y del Rincón
  assets/icono/<icono>-<lado>.png         su icono (32 … 512)
  estudio/guia.md           su guía de bienvenida
  bin/…                     programas propios (p. ej. para su Rincón)
  config/fastfetch/logo.txt el logo del saludo de la terminal (16 columnas, ANSI)
  fuentes/                  no se instala: dibujos de icono (tools/icono.py)
  encargo.md                no se instala: lo que pidió la persona (/mi-estudio)
```

Cualquier archivo del perfil con la **misma ruta** que uno de la base lo
sustituye; uno nuevo se añade. Todo lo de las capas (`assets bin claude config
desktop envolturas estudio instalar lib plugins share`) puede usar los marcadores
`@SECCION_CLAVE@` de `defectos/perfil.toml` e incluir otros archivos con
`@INCLUIR:ruta@`.

La capa `instalar/` es opcional y solo vive en el escenario (no se copia a la
instalación): `instalar/migrar.sh` puede definir `perfil_migrar`, que el
instalador llama en su paso de migración para pasar a TermStudy una
instalación anterior hecha a mano. Dentro puede usar `paso`, `ok`, `aviso`,
`fallo`, `ts_real` y las variables `SRC`, `TS`, `DATOS`, `BACKUP`, `BIN`.
Debe copiar sin borrar y retirar lo viejo a `$BACKUP`.

> **Seguridad:** un perfil con capa `instalar/` ejecuta código durante la
> instalación, igual que un script. Instala solo perfiles de quien te fíes y
> revísalos antes.

## Probar un perfil

```bash
python3 tools/perfil.py comprobar perfiles/<nombre>     # valida y dice qué sustituye
HOME=/tmp/prueba TS_DESCARGAS=/tmp/descargas \
  bash install.sh --prueba --perfil perfiles/<nombre>   # instalación de prueba
```

## Para que las actualizaciones de la base no te rompan

- Prefiere los **puntos de extensión** (perfil.toml, persona.md,
  rincon.kdl, datos.txt, skills nuevas) a sustituir archivos de la base.
- Si sustituyes (o quitas) uno, **séllalo**: `python3 tools/perfil.py
  sellar <perfil>` apunta en `<perfil>/base.lock` la versión de la base que
  sustituiste. Después, `comprobar` avisa si una actualización de la base
  cambia alguno de esos archivos: revisa si tu versión necesita el cambio y
  vuelve a sellar.
- Las claves nuevas de `defectos/perfil.toml` siempre llegan con valor por
  defecto, así que un perfil antiguo sigue funcionando.

## Perfiles de aquí

- `inicial/` — el neutro que se instala si no hay otro: el Estudio arranca
  `/mi-estudio` para preparar el de la persona. Se reconoce por su nombre
  («inicial»): no lo cambies.
- `ejemplo/` — el de partida para un perfil nuevo hecho a mano.

Los perfiles de personas concretas no van aquí: van en un repositorio
privado aparte (p. ej. `TermStudy-perfiles/`) y se instalan con
`--perfil <ruta>`.
