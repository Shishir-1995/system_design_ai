# Frequently asked questions

## What if all nodes are unhealthy?

Return 503 rather than route to a failed upstream.

## When is weighted least-connections useful?

When servers have different capacities or requests have varying durations.

## What is sticky routing?

A policy that sends related requests to the same node; useful only when the application requires it.

## What about an unhealthy node's active connections?

Production should manage draining, cancellation and retries explicitly; the lab only stops new dispatches.
