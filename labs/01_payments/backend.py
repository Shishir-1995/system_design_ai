"""UPI-inspired educational bank-to-bank payment simulation (no real payment integration)."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, require, integer, string

class PaymentLab(Lab):
    def reset(self):
        super().reset()
        self.balances = {"payer": 100_000, "merchant": 0}
        self.transactions = {}
        self.bank_operations = set()
        self.journal = []

    def _post_once(self, txn, kind, debit_account, credit_account):
        key = (txn["id"], kind)
        if key in self.bank_operations:
            return
        self.bank_operations.add(key)
        amount = txn["amount"]
        self.journal.append({"id": txn["id"], "operation": kind,
                             "debit": debit_account, "credit": credit_account, "amount_paise": amount})
        if kind == "debit":
            self.balances["payer"] -= amount
        elif kind == "credit":
            self.balances["merchant"] += amount
        else:
            self.balances["payer"] += amount
        self.emit("BANK_POSTED", transaction=txn["id"], operation=kind, amount=amount)

    def _credit(self, t):
        if t["scenario"] == "reject_credit":
            t["status"] = "REVERSAL_PENDING"
            self.emit("CREDIT_REJECTED", transaction=t["id"])
            return
        self._post_once(t, "credit", "SBI.interbank_receivable", "SBI.merchant_deposit")
        t["status"] = "PENDING" if t["scenario"] == "lose_credit_reply" else "SUCCESS"
        self.emit("CREDIT_REPLY_LOST" if t["status"] == "PENDING" else "SUCCESS", transaction=t["id"])

    def perform(self, action, data):
        tid = string(data.get("txn_id"), "txn_id", 64)
        if action == "pay":
            amount = integer(data.get("amount"), "amount (paise)", 1, 100_000_000)
            scenario = data.get("scenario", "normal")
            require(scenario in {"normal", "lose_credit_reply", "lose_debit_reply", "reject_credit"}, "Unknown scenario")
            if tid in self.transactions:
                t = self.transactions[tid]
                require(t["amount"] == amount and t["scenario"] == scenario, "Idempotency conflict: use a new ID for a different request")
                self.emit("DUPLICATE_REQUEST", transaction=tid)
                return dict(t)
            t = self.transactions[tid] = {"id": tid, "amount": amount, "scenario": scenario, "status": "INITIATED"}
            if self.balances["payer"] < amount:
                t["status"] = "FAILED"
                self.emit("INSUFFICIENT_FUNDS", transaction=tid)
                return dict(t)
            self._post_once(t, "debit", "HDFC.payer_deposit", "HDFC.interbank_payable")
            if scenario == "lose_debit_reply":
                t["status"] = "PENDING"
                self.emit("DEBIT_REPLY_LOST", transaction=tid)
            else:
                self._credit(t)
            return dict(t)
        require(tid in self.transactions, "Unknown transaction")
        t = self.transactions[tid]
        if action == "reconcile":
            if (tid, "credit") in self.bank_operations:
                t["status"] = "SUCCESS"
            elif t["status"] == "REVERSAL_PENDING":
                self._post_once(t, "reversal", "HDFC.interbank_payable", "HDFC.payer_deposit")
                t["status"] = "REVERSED"
            elif t["status"] == "PENDING" and (tid, "debit") in self.bank_operations:
                # authoritative simulation status confirms debit; resume missing credit once
                self._credit(t)
            self.emit("RECONCILED", transaction=tid, status=t["status"])
        return dict(t)

    def state(self):
        return {"balances_paise": self.balances, "transactions": self.transactions,
                "journal": self.journal, "bank_post_count": len(self.bank_operations)}
if __name__ == "__main__":
    serve(PaymentLab, Path(__file__).parent, 8101)
