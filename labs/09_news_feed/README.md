# Social news feed

Fan out new posts to followers and paginate with stable cursors.

## Run from the repository root

```bash
python labs/09_news_feed/backend.py
```

Open **http://127.0.0.1:8109** to see the interactive frontend. Python 3.10+ and standard library only. The JSON result, internal state and event trace update after each action.

## How it works

1. Follow/unfollow updates the reader's graph and backfills or removes matching posts.
2. Posting allocates an increasing post ID and materializes it into the author's and each follower's inbox.
3. Reads sort descending by ID; pagination uses a strict less-than cursor, so new posts do not shift older pages.

## Try it

1. Alice follows Bob. Bob publishes three posts. Read Alice's feed with page size two.
2. Use next_cursor for page two, publish another post and demonstrate older pagination remains stable. Unfollow Bob.

## API

All labs expose `GET /api/spec`, `GET /api/state`, `POST /api/reset` and `POST /api/action` (envelope: `{"action": "<id>", "data": { ... }}`). The action definitions and their fields appear in [frontend/spec.json](frontend/spec.json). Invalid input returns HTTP 400; a simulated domain response may carry a separate modeled status.

| Action | Purpose |
| --- | --- |
| `follow` | Create a follow relationship and backfill earlier posts. |
| `post` | Insert the post into followers' precomputed inboxes. |
| `feed` | Use cursor 0 for the first page; then use next_cursor. |
| `unfollow` | Remove the author's posts from this reader's timeline. |

Example:

```bash
curl -s http://127.0.0.1:8109/api/state
```

Read [Architecture](ARCHITECTURE.md) and [FAQ](FAQ.md). From the root, run `python -m unittest discover -s tests -v` for automated tests.

**Scope:** This is a local educational model, not a production service.

### Example action

```bash
curl -s -X POST http://127.0.0.1:8109/api/action \
  -H 'Content-Type: application/json' \
  -d '{"action": "follow", "data": {"user": "alice", "author": "bob"}}'
```

## Mock workload and debugging challenge

Change large-author share to compare fanout to 40 versus four followers. Inspect expected/actual feed inserts, duplicates and post-response latency.

Configure modeled arrival rate, duration, worker count, workload mix and seed in the Mock load section. Run a healthy baseline or enable a seeded hidden challenge; compare observations, request hints, check a diagnosis, or reveal the cause. Use the same seed and configuration to reproduce; choose New random seed to vary traffic and possibly the fault. Workload reset is independent of manual experiments. Results are synthetic illustrations, not performance benchmarks.
