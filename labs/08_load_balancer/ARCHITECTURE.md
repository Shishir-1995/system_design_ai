# Layer-7 load balancer — system architecture

## Problem and core idea

Routing is policy-driven: distribute work fairly while excluding failed upstreams.

## Logical component view

```mermaid
flowchart LR
    N0["Client requests"]
    N1["Load balancer"]
    N2["Health / selection"]
    N3["API instances"]
    N4["Response"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. The three simulated servers have weights 1, 2 and 1.
2. Round-robin distributes across healthy nodes; weighted least connections selects the smallest active/weight value.
3. Mark unhealthy to exclude a node from new traffic. Requests represent outstanding connections until manually completed.

## Production architecture considerations

- Use active/passive health checks, connection pooling, timeouts, TLS termination and observability.
- Use least-response-time, rendezvous hashing or weighted policies as needed; avoid retrying non-idempotent requests without safeguards.
- Drain connections during deployments; use multiple load-balancer instances and regional failover.

## Tradeoffs

Round-robin is simple but unaware of varying request cost. Least connections adapts to outstanding load but has bookkeeping and race costs.

## What to monitor

Per-node requests/active connections, upstream errors, p99 latency, 503 rate, health transitions.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
