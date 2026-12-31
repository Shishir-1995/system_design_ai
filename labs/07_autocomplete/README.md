# Search autocomplete

Build an incremental prefix index and rank suggestions by popularity.

## Run from the repository root

```bash
python labs/07_autocomplete/backend.py
```

Open **http://127.0.0.1:8107** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Each normalized term is indexed under all its nonempty prefixes.
2. A query reads only terms in the prefix bucket and sorts by descending score, then lexically for stable ties.
3. Recording adds popularity and makes a new term discoverable immediately.

## Try it

1. Suggest 'sys'; record 'system design ai' with +10 and suggest again to see rank change.
2. Record an entirely new phrase, then query its prefix.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `suggest` | Return highest-score terms beginning with a prefix. |
| `record` | Increment a term's score and update its prefix index. |

Example:

```bash
curl -s http://127.0.0.1:8107/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8107/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "suggest", "data": {"prefix": "sys", "limit": 5}}'
```

## Mock workload and debugging challenge

Change popular-prefix share to mix precomputed top-K requests and index lookups. Inspect candidates examined, ranking correctness and response latency.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
