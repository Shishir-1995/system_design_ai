# Content-addressed object storage — system architecture

## Problem and core idea

Separate mutable object-name metadata from immutable content-addressed blocks; reference counts and integrity hashes govern lifecycle.

## Logical component view

```mermaid
flowchart LR
    N0["Object API"]
    N1["Chunker / hash"]
    N2["Chunk store"]
    N3["Metadata index"]
    N4["Read / verify"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Encode a small text payload into bytes and split by eight-byte boundaries for visible demonstrations.
2. Hash each chunk with SHA-256 and store only unique chunks. An object record keeps the ordered digest list, length and whole-object integrity hash.
3. On overwrite, acquire references for new chunks before retiring previous references. Delete removes references; unreferenced blocks are reclaimed. Reads reconstruct and verify.

## Production architecture considerations

- Use durable metadata transactions, immutable blob storage, checksums and background garbage collection that protects concurrent uploads/readers.
- Replicate or erasure-code data across failure zones. Use multipart uploads, versioning, ACLs, encryption and signed URLs.
- Do not expose cross-tenant deduplication signals. Use collision/integrity handling and appropriate scope; the lab's tiny in-memory chunks are pedagogical.

## Tradeoffs

Deduplication reduces physical storage but adds hashing, metadata and lifecycle complexity. Fixed-size chunks are simple; content-defined chunks better tolerate insertions.

## What to monitor

Logical/physical byte ratio, put/get p99, checksum failures, garbage collection backlog, durability/replica status.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
