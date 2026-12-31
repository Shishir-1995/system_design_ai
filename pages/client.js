"use strict";
(() => {
  const script = document.currentScript;
  const worker = new Worker(new URL("worker.mjs", script.src), {type: "module"});
  let next = 0;
  let failed;
  const pending = new Map();
  function fail(message) {
    failed = new Error(message);
    for (const {reject, timer} of pending.values()) {
      clearTimeout(timer); reject(failed);
    }
    pending.clear();
    worker.terminate();
  }
  worker.addEventListener("error", e => fail(e.message || "Browser runtime failed to load."));
  worker.addEventListener("message", ({data}) => {
    const call = pending.get(data.id);
    if (!call) return;
    pending.delete(data.id); clearTimeout(call.timer);
    if (data.ok) call.resolve(data.data);
    else call.reject(new Error(data.error));
  });
  function send(message) {
    if (failed) return Promise.reject(failed);
    return new Promise((resolve, reject) => {
      const id = ++next;
      const timer = setTimeout(() => fail("Simulation timed out. Reload to try again."), 120000);
      pending.set(id, {resolve, reject, timer});
      worker.postMessage({id, ...message});
    });
  }
  const labUrl = new URL("./", location.href).href;
  const ready = send({type: "init", labUrl});
  // Attach immediately so early loading errors do not become unhandled rejections.
  ready.catch(() => {});
  window.pagesRequest = async (path, body) => {
    await ready;
    return send({type: "request", path, body});
  };
})();
