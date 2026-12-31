# LRU + TTL cache-aside

Observe cache hits, misses, eviction and invalidation.

## Run from the repository root

```bash
python labs/04_cache/backend.py
```

Open **http://127.0.0.1:8104** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Read checks the cached entry and its expiry. A hit updates recency; a miss reads the database and populates cache.
2. When capacity three is exceeded, the least recently used entry is evicted.
3. Writing changes the database and invalidates the cached key. TTL is ten simulated seconds.

## Try it

1. Read a twice; see database then cache. Read b, c, d to evict a.
2. Write a, read again, advance eleven seconds and read again to observe expiry.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `read` | Load from cache or the backing dataset. |
| `write` | Update the source of truth and invalidate its cache entry. |
| `advance` | Move simulated time forward to expire cached values. |

Example:

```bash
curl -s http://127.0.0.1:8104/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8104/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "read", "data": {"key": "a"}}'
```

## Mock workload and debugging challenge

Change hot-read share to compare locality with cold-key churn. The workload uses a ten-entry LRU with a modeled five-second TTL. Inspect cache hits, origin reads, and returned-key correctness.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
