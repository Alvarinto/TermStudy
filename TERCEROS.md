# Software de terceros

TermStudy tiene licencia [MIT](LICENSE). Esa licencia no cubre lo de esta
página, tampoco `make-colors.js` y `make-colors.d.ts`, que son de Anthropic y van en
este repositorio.

TermStudy se apoya en estos programas. Ninguno se modifica. Los binarios
que descarga el instalador vienen de sus publicaciones oficiales, con
versión fija y sha256 comprobado; los demás se instalan con el gestor de
paquetes de la distribución (en Windows, que no lo tiene, también se
descargan fijados: ver las filas «solo Windows»).

| Programa | Para qué | Licencia | Cómo llega |
|---|---|---|---|
| [Zellij](https://github.com/zellij-org/zellij) | Pestañas y paneles | MIT | Descarga fija |
| [zjstatus](https://github.com/dj95/zjstatus) | Barra inferior de Zellij | MIT | Descarga fija |
| [yazi](https://github.com/sxyazi/yazi) | Explorador de archivos | MIT | Descarga fija |
| [mado](https://github.com/hidekingerz/mado) | Lector de Markdown | Apache-2.0 | Descarga fija |
| [Starship](https://github.com/starship/starship) | Prompt | ISC | Descarga fija |
| [fd](https://github.com/sharkdp/fd) y [ripgrep](https://github.com/BurntSushi/ripgrep) | Buscar archivos y texto en 📚 Apuntes | MIT o Apache-2.0 (fd); MIT o Unlicense (ripgrep) | Paquete del sistema (Linux); descarga fija (Windows) |
| [Poppler](https://poppler.freedesktop.org) (`pdftoppm`, `pdfinfo`) | Que Claude lea solo las páginas que hacen falta de un PDF (opcional) | **GPL-2.0 o GPL-3.0**; el binario de Windows, GPL-3.0 (ver abajo) | Paquete del sistema (Linux); descarga fija (Windows) |
| [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts) (BlexMono, Symbols) | Fuentes | OFL-1.1 (IBM Plex) y MIT | Descarga fija |
| [Noto Emoji](https://github.com/google/fonts/tree/main/ofl/notoemoji) | Emojis sin color (solo Windows) | OFL-1.1 | Descarga fija |
| [tdf](https://github.com/itsjunetime/tdf) | PDF dentro del terminal | **AGPL-3.0** | Binario compilado sin cambios desde el commit fijado `de00504` por el workflow `.github/workflows/tdf.yml`, que lo publica con su fuente completa (dependencias vendorizadas) en una release propia `tdf-<versión>`; `install.sh` lo descarga con la suma fijada |
| [Ghostty](https://github.com/ghostty-org/ghostty) | Terminal | MIT | Paquete del sistema |
| [Rio](https://github.com/raphamorim/rio) | Terminal (opcional en Linux; la de Windows) | MIT | Paquete del sistema (Linux); descarga fija de la versión portable (Windows) |
| [Python](https://www.python.org) ([python-build-standalone](https://github.com/astral-sh/python-build-standalone)) | Programas del Estudio (solo Windows) | PSF-2.0 (CPython); MPL-2.0 (la compilación) | Descarga fija |
| [Rich](https://github.com/Textualize/rich), [Send2Trash](https://github.com/arsenetar/send2trash), [windows-curses](https://github.com/zephyrproject-rtos/windows-curses) y dependencias de Textual | Módulos de Python (solo Windows) | MIT, BSD-3-Clause, PSF-2.0… | pip con versiones y hashes fijados (`plataformas/windows/requisitos.txt`) |
| [Textual](https://github.com/Textualize/textual) | Repaso, ayuda y temas | MIT | Paquete del sistema (en Windows, pip fijado) |
| [fish](https://github.com/fish-shell/fish-shell) | Shell de los paneles | GPL-2.0 | Paquete del sistema |
| [fastfetch](https://github.com/fastfetch-cli/fastfetch) | Bienvenida | MIT | Paquete del sistema |
| [glow](https://github.com/charmbracelet/glow) | Estilo de Markdown | MIT | Paquete del sistema |
| [cbonsai](https://gitlab.com/jallbrit/cbonsai) | Bonsái (solo algunos perfiles) | GPL-3.0 | Paquete del sistema |
| [Claude Code](https://claude.com/claude-code) | Claude | Términos de Anthropic | Instalador oficial (no se redistribuye) |
| `make-colors.js` (skill `plugin-authoring` de Claude Code) | Colores del tema del Estudio en la app de escritorio (`plugins/termstudy/hooks/make-colors.*`) | De Anthropic; la skill indica copiarlo sin cambios en los mods | Copiado tal cual de Claude Code 2.1.345 |

## tdf y la AGPL

La AGPL afecta a **tdf**, no a TermStudy: TermStudy solo lo ejecuta como un
programa aparte. Al redistribuir el binario de tdf hay que ofrecer su código
fuente exacto (va junto a él) y su licencia; si algún día se modificara tdf,
esos cambios también serían AGPL.

## Poppler y la GPL (Windows)

TermStudy solo ejecuta `pdftoppm` y `pdfinfo` como programas aparte, y no
redistribuye Poppler: el instalador de Windows lo descarga de su publicación.

- Versión: Poppler 26.09.0 (paquete `v26.09.0-0` de poppler-windows), con
  poppler-data 0.4.12.
- Binarios:
  <https://github.com/oschwartz10612/poppler-windows/releases/tag/v26.09.0-0>
  (empaqueta, sin compilarlos él, los de
  [conda-forge](https://github.com/conda-forge/poppler-feedstock), con sus
  DLL: ICU, FreeType, libcurl, OpenSSL, zlib y otras, cada una con su
  licencia, y el runtime de Visual C++ de Microsoft).
- Código fuente: <https://poppler.freedesktop.org/poppler-26.09.0.tar.xz> y
  <https://poppler.freedesktop.org/poppler-data-0.4.12.tar.gz>.
- Licencia: GPL-2.0 o GPL-3.0; este binario, GPL-3.0, porque enlaza con
  OpenSSL 3 (Apache-2.0). Las de poppler-data quedan en
  `opt/poppler/share/poppler/COPYING*`.
- No se debe volver a publicar ese zip desde este proyecto: obligaría a ofrecer
  también todo su código fuente.

> Antes de publicar: revisar que cada licencia de esta tabla sigue siendo
> la que indica su repositorio.
