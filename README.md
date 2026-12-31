# System Design AI

A hands-on system-design learning repository. Each lab contains executable backend code, a browser demo, architecture diagrams, step-by-step explanation and interview FAQs. Start with the UPI-inspired payment switch, then experiment with the building blocks used by distributed services.

## Contents

| # | Lab | What it demonstrates | Local port |
| --- | --- | --- | --- |
| 01 | [UPI-style payment switch](labs/01_payments/) | Orchestrate a synthetic debit and credit across independent bank ledgers. | 8101 |
| 02 | [URL shortener](labs/02_url_shortener/) | Generate compact identifiers, resolve redirects and expire links. | 8102 |
| 03 | [Token-bucket rate limiter](labs/03_rate_limiter/) | Enforce a burst and sustained request rate per client. | 8103 |
| 04 | [LRU + TTL cache-aside](labs/04_cache/) | Observe cache hits, misses, eviction and invalidation. | 8104 |
| 05 | [Message queue & idempotent consumer](labs/05_message_queue/) | Publish, deliver, ACK, redeliver and dead-letter messages. | 8105 |
| 06 | [Chat & room pub/sub](labs/06_chat/) | Join rooms, publish messages, reconnect and retrieve missed history. | 8106 |
| 07 | [Search autocomplete](labs/07_autocomplete/) | Build an incremental prefix index and rank suggestions by popularity. | 8107 |
| 08 | [Layer-7 load balancer](labs/08_load_balancer/) | Route requests across healthy upstreams using two scheduling policies. | 8108 |
| 09 | [Social news feed](labs/09_news_feed/) | Fan out new posts to followers and paginate with stable cursors. | 8109 |
| 10 | [Leases & fencing tokens](labs/10_distributed_lock/) | Demonstrate expired locks, contention and stale-writer protection. | 8110 |
| 11 | [Content-addressed object storage](labs/11_object_storage/) | Chunk objects, deduplicate blocks and verify reads using hashes. | 8111 |

## Quick start

Install Python 3.10 or newer. No external packages, accounts, API tokens or containers are required.

```bash
git clone https://github.com/Shishir-1995/system_design_ai.git
cd system_design_ai
python labs/01_payments/backend.py
```

Open [http://127.0.0.1:8101](http://127.0.0.1:8101). Other labs use their own port, and may be run simultaneously. Override the port using `--port 9000`. Each browser frontend exercises the **real local HTTP backend**, shows the JSON response, current state and operation trace, and supports resetting the simulation.

## Repository layout

```text
common/                 # dependency-free HTTP runtime and shared UI
labs/
  01_payments/
    backend.py          # domain implementation
    frontend/
      index.html        # runnable browser demo
      spec.json         # controls, fields, and component flow
    README.md           # how it works, commands and experiments
    ARCHITECTURE.md     # logical diagram, production design and tradeoffs
    FAQ.md              # interview questions and answers
  ...                   # ten more independently runnable examples
tests/                  # domain invariants and HTTP smoke tests
```

## Verify

```bash
python -m unittest discover -s tests -v
```

## How to use this for an interview

For each system: define functional/nonfunctional requirements; run a normal path; trigger a failure; explain the authoritative state and idempotency boundary; compare tradeoffs; then propose a production deployment, scaling strategy, and metrics. The local models deliberately expose internal state rather than hide it behind infrastructure.

## Important limitations

These are educational examples, not production services. Data is synthetic and held in memory. The process-local lock permits deterministic experiments but does not itself demonstrate multi-node consensus, durable ACID behavior, security or real distributed performance. The payment module is **UPI-inspired**, not NPCI source code or a financial integration. The chat lab simulates pub/sub via HTTP, not actual WebSockets; the queue lab models at-least-once delivery with logical leases, not a full RabbitMQ broker. Refer to each architecture file for deployment considerations.

## References

- [NPCI UPI overview and FAQ](https://www.npci.org.in/what-we-do/upi/faqs)
- [NPCI UPI ecosystem roles](https://www.npci.org.in/what-we-do/upi/upi-ecosystem-statistics)
- [NPCI settlement process](https://www.npci.org.in/uploads/UPI_Settlement_Process_256f73e1df.pdf)
- [RabbitMQ consumer acknowledgements and publisher confirms](https://www.rabbitmq.com/docs/confirms)
- [HTTP Semantics, RFC 9110](https://www.rfc-editor.org/rfc/rfc9110)
- [Redis eviction policies](https://redis.io/docs/latest/develop/reference/eviction/)

## Browser-only GitHub Pages build

The optional [Pages deployment](pages/README.md) prepares a unified catalog and all eleven interactive labs for static hosting. The existing Python domain logic runs in the browser via self-hosted Pyodide, while the local HTTP servers continue to work. Publication is disabled until explicitly approved.
