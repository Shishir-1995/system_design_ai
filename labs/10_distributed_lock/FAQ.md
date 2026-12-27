# Frequently asked questions

## Why not a simple boolean lock?

A crashed owner may never release it. Expiry allows progress.

## Why fencing tokens?

A paused old owner can resume after a new owner acquires. The resource rejects older epochs.

## Can clocks drift?

Yes; do not rely on unsynchronized client wall clocks. Use authoritative lease timing.

## Is the demo a distributed lock service?

No, it runs under one local lock. The lease and fencing concepts model a production coordinator.
