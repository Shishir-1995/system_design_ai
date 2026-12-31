// Browser worker wiring smoke in Node, no browser install needed.
// Only the host APIs (file fetch, postMessage and self) are adapted; the generated
// worker, Python WebAssembly runtime and actual request dispatcher are unmodified.
import assert from "node:assert/strict";
import {readFile, readdir} from "node:fs/promises";
import {Worker, isMainThread, parentPort, workerData} from "node:worker_threads";
import {runInNewContext} from "node:vm";

if (!isMainThread) {
  globalThis.self = globalThis;
  globalThis.postMessage = message => parentPort.postMessage(message);
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async (input, options) => {
    const url = new URL(input.url ?? input);
    if (url.protocol !== "file:") return originalFetch(input, options);
    // Model a returning visitor's populated old URL cache. The new worker
    // must never fetch any of these obsolete, unversioned addresses.
    if (!url.href.startsWith(workerData.releaseUrl))
      throw new Error("Mixed-release asset request: " + url.href);
    try { return new Response(await readFile(url), {status:200}); }
    catch { return new Response("Not found", {status:404}); }
  };
  await import(workerData.workerUrl);
  parentPort.on("message", data => self.onmessage({data}));
} else {
  const output = new URL("../_site/", import.meta.url);
  const {release} = JSON.parse(await readFile(new URL("release.json", output), "utf8"));
  assert.match(release, /^[0-9a-f]{64}$/);
  const site = new URL("releases/" + release + "/", output);
  const dirs = await readdir(new URL("labs/", site));
  assert.equal(dirs.length, 11);
  // Exercise the real client bootstrap with a simulated returning visitor.
  // Legacy cache keys must not be used even though the public page URL is stable.
  const publicSite = new URL("https://example.test/system_design_ai/");
  const publicRelease = new URL("releases/" + release + "/", publicSite);
  const clientUrl = new URL("assets/client.js", publicRelease);
  let initMessage;
  class FakeWorker {
    constructor(url, opts) {
      assert.equal(url.href, new URL("assets/worker.mjs", publicRelease).href);
      assert.equal(opts.type, "module");
    }
    addEventListener(name, cb) { if (name === "message") this.receive = cb; }
    postMessage(msg) {
      if (msg.type === "init") initMessage = msg;
      queueMicrotask(() => this.receive({data:{id:msg.id,ok:true,data:"test response"}}));
    }
  }
  const script = await readFile(new URL("assets/client.js", site), "utf8");
  const window = {};
  runInNewContext(script, {document:{currentScript:{src:clientUrl.href,dataset:{lab:dirs[0]}}},
    window, Worker:FakeWorker, URL, setTimeout, clearTimeout});
  assert.equal(initMessage.labId, dirs[0]);
  assert.equal(await window.pagesRequest("/api/load/spec"), "test response");
  console.log("RELEASE CLIENT PASS", release);
  for (const dir of dirs.sort()) {
    const worker = new Worker(new URL(import.meta.url), {workerData: {
      workerUrl: new URL("assets/worker.mjs", site).href,
      releaseUrl: site.href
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
      const init = await call({type:"init", labId:dir});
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
