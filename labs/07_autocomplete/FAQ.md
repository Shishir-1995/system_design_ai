# Frequently asked questions

## Why not SQL LIKE '%prefix%'?

Leading wildcards often defeat indexes; a prefix structure or search index reduces scanning.

## Is a prefix bucket a trie?

Not literally. This demo materializes the mapping; a trie shares prefix paths to save storage.

## How update popular queries?

Stream normalized query counts and rebuild or increment scores, with eventual consistency.

## How do we break score ties?

Use a deterministic secondary order, such as lexical term order.
