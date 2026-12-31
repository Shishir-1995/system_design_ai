# URL shortener

Generate compact identifiers, resolve redirects and expire links.

## Run from the repository root

```bash
python labs/02_url_shortener/backend.py
```

Open **http://127.0.0.1:8102** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Allocate a unique numeric ID and encode it using 62 URL-safe characters.
2. Store code → destination + expiry; resolve returns a 302 decision when a valid mapping exists and increments clicks.
3. Use a virtual clock to test expiration. This demo returns the destination instead of actually navigating to arbitrary links.

## Try it

1. Create a link; the first code is g8. Resolve g8 twice and inspect hits.
2. Advance the clock by 31 seconds and resolve again; expect 404.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `create` | Generate a base62 code; TTL zero means no expiry. |
| `resolve` | Return the HTTP redirect decision and count a click. |
| `advance` | Simulate time passing without waiting. |

Example:

```bash
curl -s http://127.0.0.1:8102/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8102/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "create", "data": {"url": "https://example.com/articles/system-design", "ttl": 30}}'
```

## Mock workload and debugging challenge

Change redirect share to shift the mix between existing-link reads and new mappings. Inspect redirect latency, backing-store lookups, links created and mapping conflicts.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
