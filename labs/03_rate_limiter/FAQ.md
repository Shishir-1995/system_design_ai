# Frequently asked questions

## What happens at a window boundary?

Token buckets refill continuously (integer ticks in this model) and avoid fixed-window boundary bursts.

## Is it distributed?

No; the simulation uses a lock. Production needs atomic shared operations or deliberately approximate per-node quotas.

## How do different clients affect each other?

They use independent buckets; global caps may be added upstream.

## Why return Retry-After?

It tells clients when another request may succeed and reduces retry storms.
