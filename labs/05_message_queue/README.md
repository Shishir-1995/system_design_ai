# Message queue & idempotent consumer

Publish, deliver, ACK, redeliver and dead-letter messages.

## Run from the repository root

```bash
python labs/05_message_queue/backend.py
```

Open **http://127.0.0.1:8105** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Publisher adds a message to ready state. Consumer leases it for ten seconds with a fresh delivery tag.
2. The simulated consumer deduplicates the side effect by stable message ID. ACK removes that specific outstanding delivery.
3. NACK or expiry requeues it; after three attempts, the next return moves it into dead-letter state.

## Try it

1. Publish one message, consume it and do not ACK. Advance time then consume again; observe the same ID and new tag but a single consumer effect.
2. ACK the current tag. Reset, then repeat NACK three times to see dead-letter behavior.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `publish` | Create a unique message. |
| `consume` | Commit a mock side effect but leave delivery unacknowledged. |
| `ack` | Remove an outstanding delivery. |
| `nack` | Requeue until the attempt limit is reached. |
| `advance` | Advance logical clock and redeliver expired messages. |

Example:

```bash
curl -s http://127.0.0.1:8105/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8105/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "publish", "data": {"payload": "generate report"}}'
```

## Mock workload and debugging challenge

Change retry share to vary repeated deliveries. Inspect published messages, delivery attempts, committed effects and dead letters; redelivery should not repeat the business operation.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
