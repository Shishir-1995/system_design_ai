# Content-addressed object storage

Chunk objects, deduplicate blocks and verify reads using hashes.

## Run from the repository root

```bash
python labs/11_object_storage/backend.py
```

Open **http://127.0.0.1:8111** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Encode a small text payload into bytes and split by eight-byte boundaries for visible demonstrations.
2. Hash each chunk with SHA-256 and store only unique chunks. An object record keeps the ordered digest list, length and whole-object integrity hash.
3. On overwrite, acquire references for new chunks before retiring previous references. Delete removes references; unreferenced blocks are reclaimed. Reads reconstruct and verify.

## Try it

1. Put a.txt with ABCDEFGHABCDEFGH; expect two logical blocks but one physical block. Store b.txt with ABCDEFGH.
2. Delete a.txt; b.txt remains readable. Delete b.txt; unique chunks becomes zero.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `put` | Chunk text payload and store unique blocks. |
| `get` | Reassemble and verify its content hash. |
| `delete` | Remove metadata and unreferenced chunks. |

Example:

```bash
curl -s http://127.0.0.1:8111/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8111/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "put", "data": {"key": "a.txt", "text": "ABCDEFGHABCDEFGH"}}'
```

## Mock workload and debugging challenge

Change repeated-content share to mix objects with shared versus unique chunks. Each modeled object has four chunks. Inspect physical writes, reuse and integrity failures; the workload injects a small synthetic corruption rate so validation can be observed.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
