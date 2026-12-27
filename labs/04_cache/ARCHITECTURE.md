# LRU + TTL cache-aside — system architecture

## Problem and core idea

The database is authoritative. A bounded cache speeds reads but must manage expiration, eviction and consistency with writes.

## Logical component view

```mermaid
flowchart LR
    N0["Read API"]
    N1["LRU / TTL cache"]
    N2["Database on miss"]
    N3["Populate cache"]
    N4["Response"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Read checks the cached entry and its expiry. A hit updates recency; a miss reads the database and populates cache.
2. When capacity three is exceeded, the least recently used entry is evicted.
3. Writing changes the database and invalidates the cached key. TTL is ten simulated seconds.

## Production architecture considerations

- Use Redis or Memcached with explicit eviction and TTL policies. Use durable storage for primary data.
- Handle stampedes with single-flight locking, randomized expiries or stale-while-revalidate.
- Prevent stale writes/refills with versioned keys, fencing or ordered invalidation events. The local lock only simulates serialization.

## Tradeoffs

Cache-aside improves read latency but may serve stale data. Write-through reduces misses at the cost of write latency and availability coupling.

## What to monitor

Hit ratio, p95 cache/DB latency, eviction rate, memory, cache-fill concurrency, stale-read incidence.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
