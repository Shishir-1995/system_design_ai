# Leases & fencing tokens

Demonstrate expired locks, contention and stale-writer protection.

## Run from the repository root

```bash
python labs/10_distributed_lock/backend.py
```

Open **http://127.0.0.1:8110** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Grant a lease with expiry and an ever-increasing fencing token. While live, other owners cannot acquire the same resource.
2. The local resource validates the current lease and remembers the most recent write token.
3. After expiry a new owner gets a larger token; the old owner's stale write or release is rejected.

## Try it

1. Acquire report as worker-a and write with token 1. Advance six seconds.
2. Acquire report as worker-b (token 2), write, then try a write or release as worker-a/token 1. Expect rejection.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `acquire` | Acquire if no live lease exists. |
| `write` | Write with a matching active lease and epoch. |
| `advance` | Simulate a worker pause and lease expiry. |
| `release` | Release only using the current owner and token. |

Example:

```bash
curl -s http://127.0.0.1:8110/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8110/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "acquire", "data": {"key": "report", "owner": "worker-a", "ttl": 5}}'
```

## Mock workload and debugging challenge

Change hot-resource share to increase contention on one key versus 12 independent resources. Healthy modeled holds last 85 ms. Contention is a policy rejection; inspect accepted writes, overlap and lease timing.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
