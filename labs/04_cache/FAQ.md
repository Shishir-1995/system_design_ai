# Frequently asked questions

## What is LRU?

Least recently used. Reading a key moves it to the most recently used end.

## Why both eviction and TTL?

TTL controls freshness; eviction bounds memory.

## Can caching cause a stale read?

Yes; distributed invalidation can race with refills. Use versions or consistency-aware designs.

## How can we reduce stampedes?

Coalesce loads per key, add expiry jitter, and use carefully bounded stale values.
