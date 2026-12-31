import { loadPyodide } from "./runtime/pyodide.mjs";

let request;
async function getText(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Could not load " + url.pathname + ". Reload the lab to fetch the current release.");
  return response.text();
}
async function init(labId) {
  if (typeof labId !== "string" || !/^\d+_[a-z0-9_]+$/.test(labId))
    throw new Error("Invalid lab ID. Reload the lab to fetch the current release.");
  const site = new URL("../", import.meta.url);
  const base = new URL("labs/" + labId + "/", site);
  const runtime = new URL("./runtime/", import.meta.url);
  // Node-based worker smoke uses a local file URL; Pyodide infers its disk path.
  const py = await loadPyodide(runtime.protocol === "file:" ? {} : {indexURL: runtime.href});
  const paths = [
    ["common/__init__.py", new URL("common/__init__.py", site)],
    ["common/labkit.py", new URL("common/labkit.py", site)],
    ["common/loadsim.py", new URL("common/loadsim.py", site)],
    ["bridge.py", new URL("bridge.py", import.meta.url)],
    ["labs/current/backend.py", new URL("backend.py", base)],
    ["labs/current/frontend/spec.json", new URL("spec.json", base)]
  ];
  py.FS.mkdirTree("/site/common");
  py.FS.mkdirTree("/site/labs/current/frontend");
  await Promise.all(paths.map(async ([path, url]) =>
    py.FS.writeFile("/site/" + path, await getText(url), {encoding: "utf8"})
  ));
  const manifest = JSON.parse(await getText(new URL("manifest.json", base)));
  py.globals.set("lab_class", manifest.class_name);
  py.runPython("import sys\nsys.path.insert(0, '/site')\nfrom bridge import open_lab\nrequest = open_lab('/site/labs/current/backend.py', lab_class)");
  request = py.globals.get("request");
}
let ready;
self.onmessage = async ({data}) => {
  try {
    if (data.type === "init") {
      ready = init(data.labId);
      await ready;
      self.postMessage({id: data.id, ok: true});
      return;
    }
    await ready;
    const result = JSON.parse(request(data.path, JSON.stringify(data.body ?? null)));
    self.postMessage({id: data.id, ...result});
  } catch (err) {
    self.postMessage({id: data.id, ok: false, error: String(err.message || err)});
  }
};
