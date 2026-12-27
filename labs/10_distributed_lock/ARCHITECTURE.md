# Leases & fencing tokens — system architecture

## Problem and core idea

A lease alone cannot stop a paused client from resuming after expiry. Monotonically increasing fencing tokens let downstream storage reject stale writers.

## Logical component view

```mermaid
flowchart LR
    N0["Worker"]
    N1["Lock service"]
    N2["Lease + epoch"]
    N3["Protected resource"]
    N4["Reject stale token"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Grant a lease with expiry and an ever-increasing fencing token. While live, other owners cannot acquire the same resource.
2. The local resource validates the current lease and remembers the most recent write token.
3. After expiry a new owner gets a larger token; the old owner's stale write or release is rejected.

## Production architecture considerations

- Use a consensus-backed lease service where correctness demands it; persist monotonic fencing epochs across restarts.
- Downstream storage must independently enforce fencing even if it cannot check lease state; a lock service alone does not stop stale writes.
- Resource operations should be atomic, idempotent where possible, and designed around clock uncertainty.

## Tradeoffs

Leases provide availability through expiry but risk zombie writers. Fencing strengthens correctness only if the protected resource implements it.

## What to monitor

Lock acquisition latency, contention, expired leases, stale write rejects, renewal errors, coordinator availability.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
