# Frequently asked questions

## Why base62 instead of hashing?

A numeric unique ID has a straightforward short encoding; hashing needs collision handling.

## What happens on high traffic?

Use distributed caches and read replicas or shards, with asynchronous analytics.

## Should redirects be 301 or 302?

Use 302 if the destination can change; 301 can be cached permanently by clients.

## How do links expire?

Check expiry during reads; background cleanup may remove expired rows later.
