// Browser worker wiring smoke in Node, no browser install needed.
// Only the host APIs (file fetch, postMessage and self) are adapted; the generated
// worker, Python WebAssembly runtime and actual request dispatcher are unmodified.
import assert from "node:assert/strict";
import {readFile, readdir} from "node:fs/promises";
import {Worker, isMainThread, parentPort, workerData} from "node:worker_threads";

if (!isMainThread) {
  globalThis.self = globalThis;
  globalThis.postMessage = message => parentPort.postMessage(message);
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async (input, options) => {
    const url = new URL(input.url ?? input);
    if (url.protocol !== "file:") return originalFetch(input, options);
    try { return new Response(await readFile(url), {status:200}); }
    catch { return new Response("Not found", {status:404}); }
  };
  await import(workerData.workerUrl);
  parentPort.on("message", data => self.onmessage({data}));
} else {
  const site = new URL("../_site/", import.meta.url);
  const dirs = await readdir(new URL("labs/", site));
  assert.equal(dirs.length, 11);
  for (const dir of dirs.sort()) {
    const worker = new Worker(new URL(import.meta.url), {workerData: {
      workerUrl: new URL("assets/worker.mjs", site).href
    }});
    let next = 0;
    function call(data) {
      return new Promise((resolve, reject) => {
        const id = ++next;
        const timer = setTimeout(() => done(new Error("Worker timed out")), 30000);
        function receive(msg) {if (msg.id === id) done(null, msg);}
        function done(err, msg) {
          clearTimeout(timer);
          worker.off("message", receive); worker.off("error", done);
          err ? reject(err) : resolve(msg);
        }
        worker.on("message", receive); worker.on("error", done);
        worker.postMessage({id, ...data});
      });
    }
    try {
      const init = await call({type:"init", labUrl:new URL("labs/"+dir+"/",site).href});
      assert.equal(init.ok,true,init.error);
      const request = (path,body) => call({type:"request",path,body});
      const spec = await request("/api/load/spec");
      assert.equal(spec.ok,true,spec.error);
      const cfg = {...spec.data.defaults,challenge:true};
      const run = await request("/api/load/run",cfg);
      assert.equal(run.ok,true,run.error);
      assert.equal(run.data.result.metrics.offered,cfg.rate*cfg.duration);
      assert.equal((await request("/api/load/hint",{})).data.hints_used,1);
      assert.equal((await request("/api/load/reveal",{})).ok,true);
      assert.deepEqual((await request("/api/load/run",cfg)).data,run.data);
      assert.equal((await request("/api/load/reset",{})).data.result,null);
      console.log("WORKER PASS",dir);
    } finally { await worker.terminate(); }
  }
}
