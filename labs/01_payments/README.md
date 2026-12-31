# UPI-style payment switch

Orchestrate a synthetic debit and credit across independent bank ledgers.

## Run from the repository root

```bash
python labs/01_payments/backend.py
```

Open **http://127.0.0.1:8101** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. The payer begins with ₹1,000 and the beneficiary with zero. A request carries a unique transaction ID and an integer amount in paise.
2. Persist the operation, check sufficient funds and post a balanced debit journal entry. The beneficiary bank independently records credit. Each bank operation is idempotent by (transaction ID, operation).
3. A lost response leaves the transaction pending; reconciliation checks the bank operations, then resumes a missing credit or confirms a committed one. A confirmed credit rejection enters reversal pending and is compensated exactly once.

## Try it

1. Pay txn-001 for 50000 paise with lose_credit_reply.
2. Repeat exactly the same request. Observe a duplicate event and unchanged balances.
3. Reconcile txn-001; status changes to SUCCESS without a second credit. Reset and use reject_credit to see REVERSAL_PENDING → REVERSED.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `pay` | Submit a simulated payment with an explicit failure mode. |
| `reconcile` | Resolve an uncertain result or compensate a confirmed credit rejection. |
| `status` | Read the known state without moving money. |

Example:

```bash
curl -s http://127.0.0.1:8101/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8101/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "pay", "data": {"txn_id": "txn-001", "amount": 50000, "scenario": "normal"}}'
```

## Mock workload and debugging challenge

Change retry share to vary repeated transaction IDs. Compare unique debits, credit postings, replayed responses and extra postings. A replay should return the original outcome without another ledger operation.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
