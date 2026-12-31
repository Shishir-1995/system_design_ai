// Execute every generated lab through the actual, pinned WebAssembly Python runtime.
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { loadPyodide } from "pyodide";

const output = new URL("../_site/", import.meta.url);
const {release} = JSON.parse(await readFile(new URL("release.json", output), "utf8"));
assert.match(release, /^[0-9a-f]{64}$/);
const site = new URL("releases/" + release + "/", output);
const runtime = fileURLToPath(new URL("assets/runtime/", site));
const py = await loadPyodide({indexURL: runtime});
py.FS.mkdirTree("/site/common");
py.FS.mkdirTree("/site/labs/current/frontend");
async function mount(path, url) {
  py.FS.writeFile("/site/" + path, await readFile(url, "utf8"), {encoding: "utf8"});
}
await mount("common/__init__.py", new URL("common/__init__.py", site));
await mount("common/labkit.py", new URL("common/labkit.py", site));
await mount("common/loadsim.py", new URL("common/loadsim.py", site));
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
    const workloadSpec = call("/api/load/spec").data;
    const config = {...workloadSpec.defaults, challenge:true};
    const run = call("/api/load/run", config);
    assert.equal(run.ok, true, run.error);
    assert.equal(run.data.result.metrics.offered, config.rate * config.duration);
    assert.equal(run.data.challenge_active, true);
    assert.equal(run.data.revealed, false);
    for (const item of workloadSpec.diagnoses)
      assert.equal(JSON.stringify(run.data).includes(item.label), false);
    assert.equal(call("/api/load/hint", {}).data.hints_used, 1);
    const a = call("/api/load/check", {choice:0}).data.correct;
    const b = call("/api/load/check", {choice:1}).data.correct;
    assert.notEqual(a,b);
    const baseline = call("/api/load/baseline", {}).data;
    assert.equal(baseline.config.challenge, false);
    assert.notDeepEqual([run.data.result.metrics, run.data.result.counters], [baseline.metrics, baseline.counters], dir + " seeded fault must change observations");
    const reveal = call("/api/load/reveal", {}).data;
    assert.equal(reveal.diagnosis, workloadSpec.diagnoses[a ? 0 : 1].label);
    assert.deepEqual(call("/api/load/run", config), run);
    assert.deepEqual(call("/api/state"), initial);
    assert.equal(call("/api/load/reset", {}).data.result, null);
    assert.equal(call("/api/load/reveal", {}).ok, false);
    assert.equal(call("/api/load/run", {...config, rate:121}).ok, false);
    console.log("PASS", dir, action.id, "workload, hidden fault, baseline, seed, reset");
  } finally { invoke.destroy(); }
}
