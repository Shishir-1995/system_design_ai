# Search autocomplete — system architecture

## Problem and core idea

Prefix indexes make suggestions fast without scanning every term; ranking uses a deterministic tie-break.

## Logical component view

```mermaid
flowchart LR
    N0["Search box"]
    N1["Suggestion API"]
    N2["Prefix index"]
    N3["Rank top K"]
    N4["Results"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Each normalized term is indexed under all its nonempty prefixes.
2. A query reads only terms in the prefix bucket and sorts by descending score, then lexically for stable ties.
3. Recording adds popularity and makes a new term discoverable immediately.

## Production architecture considerations

- Use trie/FST, edge n-gram or dedicated search engine index. Materialize top-K lists for popular prefixes.
- Collect popularity signals asynchronously; batch index refreshes and use caching for repeated prefixes.
- Apply normalization, query abuse prevention, privacy filtering and optional recency/locale ranking.

## Tradeoffs

Precomputed top-K makes lookup cheaper but increases index update cost and memory. Full candidate sorting is simpler but slower for popular prefixes.

## What to monitor

Suggestion p99, prefix cache hit rate, index lag, memory, query/suggestion click-through and relevance.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
