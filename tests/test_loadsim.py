import ast
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
from common.labkit import LabError
from common.loadsim import LoadSession, PROFILES, MAX_QUEUE, MAX_REQUESTS, MAX_WAIT_MS, TRACE_LIMIT, public_spec, simulate, validate
from pages.bridge import open_lab
from pages.build import release_id, release_inputs

ROOT = Path(__file__).resolve().parents[1]
# Each assertion is a domain-specific observed symptom, not just a label difference.
FAULT_EFFECTS = {
    "PaymentLab": (("Extra postings", ">", "counter"), ("p95_ms", ">", "metric")),
    "ShortenerLab": (("Storage lookups", ">", "counter"), ("Mapping conflicts", ">", "counter")),
    "RateLimiterLab": (("Allowed requests", "<", "counter"), ("Buckets", "<", "counter")),
    "CacheLab": (("Cache hits", "<", "counter"), ("Incorrect values", ">", "counter")),
    "QueueLab": (("Dead letters", ">", "counter"), ("Extra side effects", ">", "counter")),
    "ChatLab": (("Unexpected recipients", ">", "counter"), ("Missing recipients", ">", "counter")),
    "AutocompleteLab": (("Candidates examined", ">", "counter"), ("Incorrect rankings", ">", "counter")),
    "LoadBalancerLab": (("Upstream B", "<", "counter"), ("Failed upstream responses", ">", "counter")),
    "FeedLab": (("p95_ms", ">", "metric"), ("Duplicate inserts", ">", "counter")),
    "LockLab": (("Contended", ">", "counter"), ("Overlapping writers", ">", "counter")),
    "ObjectStorageLab": (("Chunk writes", ">", "counter"), ("Corrupted reads returned", ">", "counter")),
}

def classes():
    for p in sorted((ROOT/"labs").glob("*/backend.py")):
        cls = next(n.name for n in ast.parse(p.read_text()).body if isinstance(n, ast.ClassDef)
                   and any(isinstance(b, ast.Name) and b.id == "Lab" for b in n.bases))
        yield p, cls

class SimulationTests(unittest.TestCase):
    def test_all_labs_have_profiles(self):
        self.assertEqual(set(PROFILES), {cls for _, cls in classes()})
        self.assertEqual(len(PROFILES), 11)

    def test_each_fault_changes_domain_behavior(self):
        for lab, effects in FAULT_EFFECTS.items():
            cfg = public_spec(lab)["defaults"]
            clean = simulate(lab, cfg)
            for fault, (key, comparison, group) in zip(PROFILES[lab][4], effects):
                with self.subTest(lab=lab, fault=fault[0]):
                    faulty = simulate(lab, cfg, fault[0])
                    category = "counters" if group == "counter" else "metrics"
                    a, b = faulty[category][key], clean[category][key]
                    (self.assertGreater if comparison == ">" else self.assertLess)(a, b)
                    self.assertNotEqual(faulty, clean)
                    self.assertEqual(faulty, simulate(lab, cfg, fault[0]))

    def test_all_load_bounds_and_outcome_accounting(self):
        for lab in PROFILES:
            cfg = {**public_spec(lab)["defaults"], "rate": 120, "duration": 20, "workers": 1}
            for fault in [None, *(f[0] for f in PROFILES[lab][4])]:
                with self.subTest(lab=lab, fault=fault):
                    r = simulate(lab, cfg, fault)
                    m = r["metrics"]
                    self.assertEqual(m["offered"], MAX_REQUESTS)
                    self.assertEqual(m["offered"], m["succeeded"]+m["errors"]+m["policy_rejected"]+m["queue_dropped"])
                    self.assertLessEqual(m["peak_queue"], MAX_QUEUE)
                    self.assertLessEqual(m["max_wait_ms"], MAX_WAIT_MS)
                    self.assertLessEqual(len(r["trace"]), TRACE_LIMIT)
                    self.assertEqual(sum(w["offered"] for w in r["windows"]), m["offered"])
                    for status, total in (("success","succeeded"),("error","errors"),("rejected","policy_rejected"),("dropped","queue_dropped")):
                        self.assertEqual(sum(w[status] for w in r["windows"]), m[total])
                    self.assertTrue(m["p50_ms"] <= m["p95_ms"])
                    self.assertLessEqual(m["successful_per_second"], cfg["rate"])
                    self.assertGreaterEqual(m["drain_ms"], 0)

    def test_capacity_and_mix_change_observations(self):
        cfg = {**public_spec("CacheLab")["defaults"], "rate": 120, "duration": 10, "mix": 0, "workers": 1}
        slow = simulate("CacheLab", cfg)
        faster = simulate("CacheLab", {**cfg, "workers": 8})
        hot = simulate("CacheLab", {**cfg, "mix": 100})
        self.assertGreater(slow["metrics"]["queue_dropped"], faster["metrics"]["queue_dropped"])
        self.assertGreater(hot["counters"]["Cache hits"], slow["counters"]["Cache hits"])
        self.assertGreater(slow["metrics"]["peak_queue"], 0)

    def test_invalid_parameters_rejected_without_replacing_result(self):
        session = LoadSession("CacheLab")
        cfg = public_spec("CacheLab")["defaults"]
        before = session.dispatch("/api/load/run", cfg)
        for invalid in ({"rate": 0}, {"rate": 121}, {"duration": 21}, {"workers": 0}, {"workers": 9},
                        {"mix": -1}, {"mix": 101}, {"seed": -1}, {"seed": 2**32}, {"seed": True},
                        {"rate": 2.5}, {"challenge": "true"}, {"rate": None}):
            with self.subTest(invalid=invalid), self.assertRaises(LabError):
                session.dispatch("/api/load/run", {**cfg, **invalid})
            self.assertEqual(session.state(), before)

    def test_challenge_lifecycle_every_lab_and_both_random_faults(self):
        for lab in PROFILES:
            session = LoadSession(lab)
            cfg = {**public_spec(lab)["defaults"], "challenge": True}
            seen = set()
            with self.subTest(lab=lab):
                for seed in range(12):
                    conf = {**cfg, "seed": seed}
                    run = session.dispatch("/api/load/run", conf)
                    self.assertTrue(run["challenge_active"])
                    self.assertFalse(run["revealed"])
                    self.assertEqual(run["hints_used"], 0)
                    encoded = json.dumps(run)
                    for fault in PROFILES[lab][4]:
                        self.assertNotIn(fault[1], encoded)
                        self.assertNotIn(fault[4], encoded)
                    hints = [session.dispatch("/api/load/hint", {}) for _ in range(2)]
                    self.assertEqual([h["hints_used"] for h in hints], [1, 2])
                    self.assertNotEqual(hints[0]["hint"], hints[1]["hint"])
                    self.assertEqual(session.dispatch("/api/load/hint", {}), hints[1])
                    first_guess = session.dispatch("/api/load/check", {"choice": 0})
                    other_guess = session.dispatch("/api/load/check", {"choice": 1})
                    self.assertEqual(set(first_guess), {"correct"})
                    self.assertNotEqual(first_guess, other_guess)
                    self.assertFalse(session.state()["revealed"])
                    choice = 0 if first_guess["correct"] else 1
                    seen.add(choice)
                    baseline = session.dispatch("/api/load/baseline", {})
                    self.assertFalse(baseline["config"]["challenge"])
                    self.assertEqual(baseline, simulate(lab, {**conf, "challenge": False}))
                    self.assertEqual(session.state()["result"], run["result"])
                    reveal = session.dispatch("/api/load/reveal", {})
                    self.assertEqual(reveal["diagnosis"], PROFILES[lab][4][choice][1])
                    self.assertTrue(session.state()["revealed"])
                    self.assertEqual(session.dispatch("/api/load/run", conf), run)
                    if len(seen) == 2: break
                self.assertEqual(seen, {0, 1})
                self.assertEqual(session.dispatch("/api/load/reset", {}),
                                 {"result": None, "challenge_active": False, "hints_used": 0, "revealed": False})
                for action in ("hint", "check", "reveal", "baseline"):
                    with self.assertRaises(LabError): session.dispatch("/api/load/"+action, {"choice": 0})

    def test_bridge_independence_for_every_lab(self):
        for path, cls in classes():
            with self.subTest(lab=cls):
                a, b = open_lab(path, cls), open_lab(path, cls)
                def call(route, payload=None):
                    response = json.loads(a(route, json.dumps(payload)))
                    self.assertTrue(response["ok"], response)
                    return response["data"]
                manual = call("/api/state")
                cfg = {**call("/api/load/spec")["defaults"], "challenge": True}
                call("/api/load/run", cfg)
                self.assertEqual(call("/api/state"), manual)
                self.assertIsNone(json.loads(b("/api/load/state"))["data"]["result"])
                call("/api/reset", {})
                self.assertIsNotNone(call("/api/load/state")["result"])
                call("/api/load/reset", {})
                self.assertEqual(call("/api/state"), manual)

class PagesBuildTests(unittest.TestCase):
    def test_release_address_changes_when_source_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / "bridge.py", root / "load.js"
            a.write_text("old bridge")
            b.write_text("old UI")
            old = release_id([a, b], root)
            self.assertEqual(old, release_id([b, a], root))
            a.write_text("new bridge")
            new = release_id([a, b], root)
            self.assertNotEqual(old, new)
            b.write_text("new UI")
            self.assertNotEqual(new, release_id([a, b], root))

    def test_generated_assets_and_relative_urls(self):
        # Test the allowlisted generated output on a fresh build.
        subprocess.run([sys.executable, "pages/build.py"], cwd=ROOT, check=True, capture_output=True)
        out = ROOT/"_site"
        release = json.loads((out/"release.json").read_text())["release"]
        labs = sorted(p for p in (ROOT/"labs").iterdir() if (p/"frontend/spec.json").is_file())
        self.assertRegex(release, r"^[0-9a-f]{64}$")
        self.assertEqual(release, release_id(release_inputs(labs)))
        bundle = out/"releases"/release
        self.assertTrue((bundle/"common/loadsim.py").is_file())
        self.assertTrue((bundle/"assets/load.js").is_file())
        self.assertTrue((bundle/"assets/load.css").is_file())
        self.assertFalse((out/"assets").exists())
        self.assertFalse((out/"common").exists())
        self.assertEqual(len(list((out/"labs").glob("*/index.html"))), 11)
        for p in (out/"labs").glob("*/index.html"):
            page = p.read_text()
            self.assertIn('id="load-lab"', page)
            self.assertIn(f'src="../../releases/{release}/assets/load.js"', page)
            self.assertIn(f'href="../../releases/{release}/assets/load.css"', page)
            self.assertIn(f'data-lab="{p.parent.name}"', page)
            self.assertIn('id="actions"', page)
            self.assertIn('id="state"', page)
            self.assertTrue((p.parent/"guide.html").is_file())
            for name in ("backend.py", "manifest.json", "spec.json"):
                self.assertTrue((bundle/"labs"/p.parent.name/name).is_file())
                self.assertFalse((p.parent/name).exists())
        # Every published HTML (including docs) points to exactly the same
        # release using relative URLs, not the legacy cache keys.
        class AssetLinks(HTMLParser):
            def __init__(self):
                super().__init__()
                self.urls = []
            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == "script" and "src" in attrs:
                    self.urls.append(attrs["src"])
                if tag == "link" and attrs.get("rel") == "stylesheet":
                    self.urls.append(attrs["href"])
        for path in out.rglob("*.html"):
            parser = AssetLinks()
            parser.feed(path.read_text())
            base = "https://example.test/system_design_ai/" + path.relative_to(out).as_posix()
            self.assertGreaterEqual(len(parser.urls), 2)
            for value in parser.urls:
                url = urljoin(base, value)
                self.assertTrue(url.startswith(f"https://example.test/system_design_ai/releases/{release}/assets/"), url)
                self.assertTrue((out/url.split("/system_design_ai/", 1)[1]).is_file(), url)
        self.assertNotIn("PAGES_PUBLICATION_APPROVED", (out/"index.html").read_text())

if __name__ == "__main__":
    unittest.main()
