# URL shortener — system architecture

## Problem and core idea

Separate short-code creation from the read-heavy redirect path; the mapping is a tiny but important source of truth.

## Logical component view

```mermaid
flowchart LR
    N0["Client"]
    N1["Create / resolve API"]
    N2["ID generator"]
    N3["URL store"]
    N4["Cache"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Allocate a unique numeric ID and encode it using 62 URL-safe characters.
2. Store code → destination + expiry; resolve returns a 302 decision when a valid mapping exists and increments clicks.
3. Use a virtual clock to test expiration. This demo returns the destination instead of actually navigating to arbitrary links.

## Production architecture considerations

- Shard mappings by code and use a globally unique ID allocator or collision-checked random IDs; never rely on a per-process counter across instances.
- Cache hot mappings with TTL and invalidate on deletion/edit. Store click events asynchronously, apart from the redirect path.
- Validate URLs, apply abuse prevention and handle phishing/malware reports; restrict private or internal links if implementing server-side fetches.

## Tradeoffs

Sequential IDs are compact but enumerable; collision-resistant random codes need conflict checks. 302 supports changing destinations; 301 may be cached longer.

## What to monitor

Redirect p99, cache-hit ratio, create collisions, not-found/expiry rate, click-event lag.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
