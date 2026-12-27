# Frequently asked questions

## Do we need WebSockets?

For production live two-way communication, often yes; this demo inspects fanout with HTTP calls.

## How to guarantee order?

Assign monotonic IDs at a room's authoritative partition and replay after the last acknowledged sequence.

## How does reconnect work?

Client joins the room again and fetches history after the sequence it last saw.

## How to handle resends?

Use a stable client message ID scoped to conversation and sender.
