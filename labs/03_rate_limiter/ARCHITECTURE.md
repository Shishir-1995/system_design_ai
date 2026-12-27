# Token-bucket rate limiter — system architecture

## Problem and core idea

Refill tokens with elapsed time, atomically consume one token per allowed request, and return HTTP 429 when exhausted.

## Logical component view

```mermaid
flowchart LR
    N0["Client APIs"]
    N1["Rate limiter"]
    N2["Per-key bucket"]
    N3["Allowed / 429"]
    N4["Service"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Each key starts with a five-token bucket. Requests consume one token; no token returns 429.
2. A virtual clock replenishes two tokens per second up to capacity.
3. A separate key has independent quota. The local harness locks state while modifying it.

## Production architecture considerations

- Use an atomic Redis Lua script or equivalent per-key storage for refill and decrement; cap time anomalies.
- Choose fail-open versus fail-closed by endpoint risk and availability requirements.
- Use separate policies for tenant, route and principal; apply local limits to protect Redis and avoid hot-key bottlenecks.

## Tradeoffs

Token buckets allow bounded bursts unlike fixed windows. Central quotas are more consistent but introduce latency and a dependency; local quotas trade exactness for availability.

## What to monitor

Allowed/blocked TPS, 429 rate, limiter latency, backend errors, hot keys and unfairness.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
