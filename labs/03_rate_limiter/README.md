# Token-bucket rate limiter

Enforce a burst and sustained request rate per client.

## Run from the repository root

```bash
python labs/03_rate_limiter/backend.py
```

Open **http://127.0.0.1:8103** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Each key starts with a five-token bucket. Requests consume one token; no token returns 429.
2. A virtual clock replenishes two tokens per second up to capacity.
3. A separate key has independent quota. The local harness locks state while modifying it.

## Try it

1. Send seven requests for alice; expect five allowed and two rejected.
2. Try bob with seven requests; independent quota. Advance two seconds and send four for alice.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `request` | Batch requests at the current simulated instant. |
| `advance` | Refill all buckets by two tokens per second, up to five. |

Example:

```bash
curl -s http://127.0.0.1:8103/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8103/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "request", "data": {"key": "alice", "count": 7}}'
```

## Mock workload and debugging challenge

Change hot-client share to concentrate traffic on one key versus ten other clients. Each modeled bucket begins with eight tokens and refills eight per second. HTTP 429 is a normal policy rejection, not a service error.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
