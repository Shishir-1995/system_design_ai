# Message queue & idempotent consumer — system architecture

## Problem and core idea

A consumer can commit an effect and crash before acknowledging the delivery. At-least-once delivery means processing must be idempotent.

## Logical component view

```mermaid
flowchart LR
    N0["Publisher"]
    N1["Ready queue"]
    N2["Delivery lease"]
    N3["Consumer / dedupe"]
    N4["ACK or DLQ"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Publisher adds a message to ready state. Consumer leases it for ten seconds with a fresh delivery tag.
2. The simulated consumer deduplicates the side effect by stable message ID. ACK removes that specific outstanding delivery.
3. NACK or expiry requeues it; after three attempts, the next return moves it into dead-letter state.

## Production architecture considerations

- With RabbitMQ, use durable queues where required, publisher confirms, manual ACK and a bounded prefetch. RabbitMQ redelivers unacknowledged deliveries when channels close; TTL/lease behavior in this lab is an abstraction.
- Commit side effect plus dedupe key in the same database transaction or use idempotent downstream APIs.
- Use bounded retries with backoff and a DLQ, observability and controlled replay. Delivery tags are channel-scoped in RabbitMQ; do not ACK from another channel.

## Tradeoffs

At-least-once delivery is practical, but duplicates are expected. Exactly-once business effects depend on atomic or idempotent operations, not the broker alone.

## What to monitor

Ready/unacked depth, oldest message age, ack latency, redelivery rate, DLQ depth, dedup suppression.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
