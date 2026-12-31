# Chat & room pub/sub

Join rooms, publish messages, reconnect and retrieve missed history.

## Run from the repository root

```bash
python labs/06_chat/backend.py
```

Open **http://127.0.0.1:8106** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Users join rooms and are represented as live subscriptions. Sending appends a monotonic room sequence.
2. Client IDs deduplicate resends within (room,user,message ID). The trace shows current recipients, modeling publish/subscribe.
3. On reconnect the client fetches messages after its last sequence; live notifications are simulated, not WebSocket connections.

## Try it

1. Join engineering as alice and bob. Send msg-1 from alice, then disconnect bob.
2. Send msg-2; reconnect bob; fetch history after 1. Resend msg-2 to demonstrate deduplication.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `join` | Subscribe a client to a room. |
| `send` | Append and fan out a deduplicated room message. |
| `disconnect` | Remove one live subscriber. |
| `history` | Read messages after the client's last sequence. |

Example:

```bash
curl -s http://127.0.0.1:8106/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8106/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "join", "data": {"room": "engineering", "user": "alice"}}'
```

## Mock workload and debugging challenge

Change large-room share to vary fanout between 24 and four recipients. Compare expected and observed deliveries, unexpected recipients, missing recipients and service latency.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
