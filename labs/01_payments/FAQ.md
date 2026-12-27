# Frequently asked questions

## What if the debit succeeded but its response was lost?

Reconcile the original transaction ID against the bank's authoritative state. Resume only the missing idempotent operation.

## Why store paise as integers?

Integer minor units avoid floating-point rounding errors; production also validates the currency and decimal scale.

## What if beneficiary credit was rejected?

Only after authoritative rejection, compensate the debit as a separate journal operation, not a deletion.

## Is this actual NPCI code?

No. This is a synthetic, in-memory teaching model. NPCI specifications, security controls and certification are not implemented.
