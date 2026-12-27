# Frequently asked questions

## What if a consumer dies before ACK?

The broker can redeliver the message. The new consumer uses the same stable ID to avoid repeating the effect.

## Why delivery tag and message ID?

The tag identifies the current delivery; the message ID identifies the underlying operation.

## When should ACK happen?

After a successful durable side effect, not before it.

## Why use a DLQ?

Stop poison messages from consuming all worker capacity and enable operator investigation.
