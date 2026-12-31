// Execute every generated lab through the actual, pinned WebAssembly Python runtime.
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { loadPyodide } from "pyodide";

const site = new URL("../_site/", import.meta.url);
const runtime = fileURLToPath(new URL("assets/runtime/", site));
const py = await loadPyodide({indexURL: runtime});
py.FS.mkdirTree("/site/common");
py.FS.mkdirTree("/site/labs/current/frontend");
async function mount(path, url) {
  py.FS.writeFile("/site/" + path, await readFile(url, "utf8"), {encoding: "utf8"});
}
await mount("common/__init__.py", new URL("common/__init__.py", site));
await mount("common/labkit.py", new URL("common/labkit.py", site));
await mount("bridge.py", new URL("assets/bridge.py", site));
py.runPython("import sys\nsys.path.insert(0, '/site')\nfrom bridge import open_lab");
const dirs = (await readdir(new URL("labs/", site))).sort();
assert.ok(dirs.length > 0);
for (const dir of dirs) {
  const lab = new URL("labs/" + dir + "/", site);
  await mount("labs/current/backend.py", new URL("backend.py", lab));
  await mount("labs/current/frontend/spec.json", new URL("spec.json", lab));
  const {class_name} = JSON.parse(await readFile(new URL("manifest.json", lab), "utf8"));
  py.globals.set("lab_class", class_name);
  const invoke = py.runPython("open_lab('/site/labs/current/backend.py', lab_class)");
  try {
    const call = (route, body=null) => JSON.parse(invoke(route, JSON.stringify(body)));
    const initial = call("/api/state");
    assert.equal(initial.ok, true);
    const spec = call("/api/spec").data;
    const action = spec.actions[0];
    const data = Object.fromEntries(action.fields.map(f => [f.name, f.default ?? ""]));
    const first = call("/api/action", {action: action.id, data});
    assert.equal(first.ok, true, dir + ": " + first.error);
    assert.ok(first.data.state && Array.isArray(first.data.events));
    assert.equal(call("/api/action", {action:"not-an-action"}).ok, false);
    assert.equal(call("/api/reset", {}).ok, true);
    assert.deepEqual(call("/api/state"), initial);
    console.log("PASS", dir, action.id);
  } finally { invoke.destroy(); }
}
