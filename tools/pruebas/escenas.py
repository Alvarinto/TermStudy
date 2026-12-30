"""Las escenas de los temas: existen en el mod, están al día y caben en el motor.

  python3 -I tools/pruebas/escenas.py
"""
import importlib.util, re, shutil, subprocess, sys, tempfile, tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
HOOKS = RAIZ / "plugins/termstudy/hooks"
MAXIMO = 131_072      # del motor; la app, además, reescribe el SVG algo más largo
PRUDENTE = 115_000

temas = tomllib.loads((RAIZ / "defectos/temas.toml").read_text(encoding="utf-8"))["tema"]
conocidas = set(re.findall(r"^  \['([a-z0-9-]+)', \{ svg:", (HOOKS / "escenas.ts").read_text(encoding="utf-8"), re.M))
pedidas = {t["escena"] for t in temas if "escena" in t}
assert pedidas and pedidas <= conocidas, f"escenas sin dibujo en escenas.ts: {pedidas - conocidas}"

spec = importlib.util.spec_from_file_location("cerezo", RAIZ / "tools/escena-cerezo.py")
cerezo = importlib.util.module_from_spec(spec); spec.loader.exec_module(cerezo)
assert (HOOKS / "escena-cerezo.ts").read_text(encoding="utf-8") == cerezo.modulo(), \
    "escena-cerezo.ts no es lo que genera tools/escena-cerezo.py: vuelve a ejecutarlo"
assert cerezo.escena() == cerezo.escena(), "el dibujo cambia de una vez a otra"

svg = cerezo.escena()
raiz = ET.fromstring(svg)
assert len(svg) < PRUDENTE < MAXIMO, f"la escena ocupa {len(svg)} caracteres"
assert "`" not in svg and "${" not in svg and "\\" not in svg, "rompería la plantilla de TypeScript"
prohibido = re.search(r"<(image|foreignObject|script|font)|@font-face|@import|url\((?!#)|href=\"(?!#)", svg)
assert not prohibido, f"el motor no admite {prohibido and prohibido[0]}"
ids = {e.get("id") for e in raiz.iter() if e.get("id")}
usos = {e.get("href") for e in raiz.iter() if e.tag.endswith("}use")}
assert usos <= {f"#{i}" for i in ids}, f"<use> sin dibujo: {usos}"

# Un perfil con el nombre mal escrito se monta igual, pero avisa.
with tempfile.TemporaryDirectory() as tmp:
    for escena, avisa in (("cerezo-ginko", True), ("cerezo-ginkgo", False)):
        perfil = Path(tmp, escena)
        shutil.copytree(RAIZ / "perfiles/inicial", perfil)
        toml = (RAIZ / "defectos/temas.toml").read_text(encoding="utf-8")
        (perfil / "temas.toml").write_text(toml.replace('"cerezo-ginkgo"', f'"{escena}"'), encoding="utf-8")
        r = subprocess.run([sys.executable, str(RAIZ / "tools/perfil.py"), "preparar", str(perfil), f"{perfil}-esc"],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0 and ("ninguna escena" in r.stdout + r.stderr) == avisa, r.stdout + r.stderr
print(f"✓ escenas: {', '.join(sorted(pedidas))} ({len(svg)} caracteres)")
