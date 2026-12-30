"""Copy only the pinned Pyodide core distribution into the generated site."""
from pathlib import Path
from shutil import copyfile

root = Path(__file__).resolve().parents[1]
src = root / "pages/node_modules/pyodide"
dst = root / "_site/assets/runtime"
dst.mkdir(parents=True, exist_ok=True)
for name in ("pyodide.mjs", "pyodide.mjs.map", "pyodide.asm.js", "pyodide.asm.wasm",
             "python_stdlib.zip", "pyodide-lock.json", "package.json"):
    copyfile(src / name, dst / name)
(dst / "NOTICE.txt").write_text(
    "Pyodide 0.27.7 (MPL-2.0); source and license: https://github.com/pyodide/pyodide/tree/0.27.7\n"
    "Includes CPython and other third-party components; see upstream source and notices.\n",
    encoding="utf-8",
)
