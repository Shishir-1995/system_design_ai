# Chat & room pub/sub — system architecture

## Problem and core idea

Real-time delivery is a fast path; durable history and room sequence numbers recover missed messages.

## Logical component view

```mermaid
flowchart LR
    N0["Chat client"]
    N1["Gateway"]
    N2["Room service"]
    N3["Message log"]
    N4["Room subscribers"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. Users join rooms and are represented as live subscriptions. Sending appends a monotonic room sequence.
2. Client IDs deduplicate resends within (room,user,message ID). The trace shows current recipients, modeling publish/subscribe.
3. On reconnect the client fetches messages after its last sequence; live notifications are simulated, not WebSocket connections.

## Production architecture considerations

- Use authenticated WebSocket gateways, a durable message store partitioned by room, and a broker or streaming log for fanout.
- Preserve ordering per room or conversation, not globally. Use client-generated IDs and resume cursors.
- Manage reconnect backoff, slow-consumer backpressure, ACLs, presence expiry, retention and end-to-end encryption where required.

## Tradeoffs

Real-time fanout is low latency but may lose delivery on disconnect. Durable replay restores state. Large rooms need specialized fanout and rate limits.

## What to monitor

Publish-to-delivery latency, active socket count, reconnect rate, history fetch latency, slow consumers, duplicate sends.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
