# Frequently asked questions

## Why cursor instead of offset?

New posts can shift offsets and create duplicate/skipped items. A stable descending ID cursor avoids that for older pages.

## What about millions of followers?

Use hybrid fanout; merge high-degree account posts at read time.

## When is the feed consistent?

This lab is synchronous. Production fanout is normally asynchronous and eventually consistent.

## How handle duplicate events?

Unique reader/post keys make repeated deliveries safe.
