"""In-browser adapter to the existing lab classes (no HTTP or persistent state)."""
import json
import runpy
from pathlib import Path

def open_lab(path, class_name):
    from common.labkit import LabError, require
    from common.loadsim import LoadSession
    path = Path(path)
    spec = json.loads((path.parent / "frontend" / "spec.json").read_text())
    lab = runpy.run_path(str(path))[class_name]()
    actions = {action["id"] for action in spec["actions"]}
    load = LoadSession(class_name)

    def request(route, body_json="null"):
        try:
            body = json.loads(body_json)
            if route.startswith("/api/load/"):
                result = load.dispatch(route, body)
            elif route == "/api/spec":
                result = spec
            elif route == "/api/state":
                result = lab.snapshot()
            elif route == "/api/reset":
                lab.reset()
                result = {"result": {"reset": True}, **lab.snapshot()}
            elif route == "/api/action":
                require(isinstance(body, dict), "Expected JSON object")
                action = body.get("action")
                require(isinstance(action, str) and action in actions, "Unknown action")
                data = body.get("data", {})
                require(isinstance(data, dict), "Expected data object")
                result = {"result": lab.perform(action, data), **lab.snapshot()}
            else:
                raise LabError("Unknown simulation route")
            return json.dumps({"ok": True, "data": result}, ensure_ascii=False)
        except (LabError, ValueError, KeyError, TypeError) as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)
    return request
