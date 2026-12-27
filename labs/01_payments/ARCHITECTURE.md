# UPI-style payment switch — system architecture

## Problem and core idea

A lost response does not mean money has not moved. Retry with the same immutable transaction ID and reconcile authoritative bank state.

## Logical component view

```mermaid
flowchart LR
    N0["Payment app"]
    N1["PSP / switch"]
    N2["Payer bank"]
    N3["Beneficiary bank"]
    N4["Reconciliation"]
    N0 --> N1 --> N2 --> N3 --> N4
```

The diagram is a conceptual flow, not a deployment manifest. In this lab the components are implemented in one process. The browser sends JSON to the HTTP handler, which executes a state transition with a process-local lock and returns state plus trace.

## Data and request flow

1. The payer begins with ₹1,000 and the beneficiary with zero. A request carries a unique transaction ID and an integer amount in paise.
2. Persist the operation, check sufficient funds and post a balanced debit journal entry. The beneficiary bank independently records credit. Each bank operation is idempotent by (transaction ID, operation).
3. A lost response leaves the transaction pending; reconciliation checks the bank operations, then resumes a missing credit or confirms a committed one. A confirmed credit rejection enters reversal pending and is compensated exactly once.

## Production architecture considerations

- Authenticate customers using an approved bank/PSP authorization flow; never collect or log raw PINs.
- Persist transition records and balanced ledger entries in durable, strongly consistent storage. Use a transactional outbox, compare-and-set transitions and authenticated bank APIs.
- Cross-bank operations are not one ACID transaction. Use a durable saga, bounded status queries, settlement files, exception handling, and regulatory workflows. The simulated debit/credit authority is not real NPCI integration.

## Tradeoffs

Prioritize financial correctness over immediate status availability; expose PENDING rather than falsely declaring failure. Do not use a mere cache or queue as the ledger.

## What to monitor

Debit/credit mismatch count, duplicate-operation suppression, pending age, technical and business declines, p99 end-to-end latency, reconciliation lag.

## Capacity and failure planning

In an interview, establish traffic, peak throughput, payload size, storage retention, latency and durability targets before selecting technologies. Test retries, concurrent requests, dependency timeouts, process restarts, overload and partial failures. Use explicit idempotency and backpressure where applicable. This repository's state is in-memory and resets on restart, so it does not prove multi-node correctness, persistence or production throughput.
