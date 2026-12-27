# Social news feed — system architecture

## Problem and core idea

Separate the social graph and post store from materialized per-user timelines. An ordered cursor is stable as newer posts arrive.

## Logical component view

```mermaid
flowchart LR
    N0["Author"]
    N1["Post service"]
    N2["Social graph"]
    N3["Fanout worker"]
    N4["Timeline store"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Follow/unfollow updates the reader's graph and backfills or removes matching posts.
2. Posting allocates an increasing post ID and materializes it into the author's and each follower's inbox.
3. Reads sort descending by ID; pagination uses a strict less-than cursor, so new posts do not shift older pages.

## Production architecture considerations

- Fanout workers should use outbox events, deduplication by (reader,post) and durable queues. Store timelines with ordered indices.
- For celebrity accounts, use a hybrid of fanout-on-write and fanout-on-read to avoid enormous write amplification.
- Respect privacy and blocks at read time; handle deletions and follow-state changes. Consider ranking, expiration and eventual consistency.

## Tradeoffs

Fanout-on-write gives cheap reads but expensive writes for high-follower accounts. Fanout-on-read saves write work but increases read latency.

## What to monitor

Fanout lag, feed read p99, posts delivered per second, stale entries, queue depth, write amplification.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
