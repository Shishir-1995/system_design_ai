"""Tiny dependency-free HTTP harness for the local educational simulations."""
from __future__ import annotations
import json
from copy import deepcopy
from pathlib import Path
from threading import RLock

class LabError(Exception):
    pass

def require(condition, message):
    if not condition:
        raise LabError(message)

def integer(value, name, minimum=0, maximum=1_000_000):
    require(type(value) is int and minimum <= value <= maximum,
            f"{name} must be an integer from {minimum} to {maximum}")
    return value

def string(value, name, maximum=500):
    require(isinstance(value, str) and 0 < len(value.strip()) <= maximum,
            f"{name} must contain 1–{maximum} characters")
    return value.strip()

class Lab:
    def __init__(self):
        self.lock = RLock()
        self.events = []
        self.sequence = 0
        self.reset()

    def emit(self, event, **details):
        self.sequence += 1
        self.events.append({"sequence": self.sequence, "event": event, **details})
        self.events = self.events[-80:]

    def reset(self):
        self.events = []
        self.sequence = 0

    def state(self):
        return {}

    def perform(self, action, data):
        raise NotImplementedError

    def snapshot(self):
        return deepcopy({"state": self.state(), "events": self.events})

def serve(factory, directory, port):
    import argparse
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.parse import urlparse
    parser = argparse.ArgumentParser(description="Run a system design lab")
    parser.add_argument("--port", type=int, default=port)
    args = parser.parse_args()
    directory = Path(directory)
    common = Path(__file__).parent
    lab = factory()
    from common.loadsim import LoadSession
    load = LoadSession(factory.__name__)
    spec = json.loads((directory / "frontend" / "spec.json").read_text())
    actions = {a["id"] for a in spec["actions"]}

    class Handler(BaseHTTPRequestHandler):
        def response(self, status, body, content_type="application/json"):
            if content_type == "application/json":
                body = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            files = {"/": (directory/"frontend"/"index.html", "text/html"),
                     "/assets/style.css": (common/"assets"/"style.css", "text/css"),
                     "/assets/app.js": (common/"assets"/"app.js", "application/javascript"),
                     "/assets/load.js": (common/"assets"/"load.js", "application/javascript"),
                     "/assets/load.css": (common/"assets"/"load.css", "text/css")}
            if path in files:
                file, mime = files[path]
                return self.response(200, file.read_bytes(), mime)
            if path in ("/api/load/spec", "/api/load/state"):
                with lab.lock:
                    return self.response(200, load.dispatch(path))
            if path == "/api/spec":
                return self.response(200, spec)
            if path == "/api/state":
                with lab.lock:
                    return self.response(200, lab.snapshot())
            return self.response(404, {"error": "Not found"})

        def do_POST(self):
            path = urlparse(self.path).path
            if path not in ("/api/action", "/api/reset", "/api/load/run", "/api/load/reset",
                            "/api/load/check", "/api/load/hint", "/api/load/reveal", "/api/load/baseline"):
                return self.response(404, {"error": "Not found"})
            try:
                count = int(self.headers.get("Content-Length", 0))
                if count < 0 or count > 64_000:
                    return self.response(413, {"error": "Input too large"})
                body = json.loads(self.rfile.read(count) or b"{}")
                require(isinstance(body, dict), "Expected JSON object")
                with lab.lock:
                    if path.startswith("/api/load/"):
                        return self.response(200, load.dispatch(path, body))
                    if path == "/api/reset":
                        lab.reset()
                        result = {"reset": True}
                    else:
                        action = body.get("action")
                        require(isinstance(action, str) and action in actions, "Unknown action")
                        payload = body.get("data", {})
                        require(isinstance(payload, dict), "Expected data object")
                        result = lab.perform(action, payload)
                    return self.response(200, {"result": result, **lab.snapshot()})
            except (LabError, ValueError, KeyError, TypeError) as e:
                return self.response(400, {"error": str(e)})

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"{spec['title']} — http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
