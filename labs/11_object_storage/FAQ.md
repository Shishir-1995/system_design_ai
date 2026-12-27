# Frequently asked questions

## What is content-addressed storage?

A content hash acts as an immutable block identifier; equal bytes share the same storage key.

## Why store an ordered hash list?

The same chunk can appear multiple times and order matters to reconstruct the original object.

## What happens on overwrite?

Point metadata to the new blocks and release old references after commit.

## How achieve durability?

Replicate or erasure-code, validate checksums, monitor repair and keep durable metadata. None is implemented in this local lab.
