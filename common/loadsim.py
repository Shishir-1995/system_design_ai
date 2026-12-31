"""Bounded, deterministic educational workload models, not measured benchmarks.

Each admitted arrival is evaluated in arrival order; service is scheduled on a
finite pool of modeled workers. Lab-local counters represent synthetic effects,
not calls to production infrastructure or to the manual experiment instance.
"""
from collections import Counter, OrderedDict
from heapq import heappush, heappop, heapify
from math import ceil
from random import Random
from .labkit import LabError, integer, require

PROFILES = {
    "PaymentLab": ("Retry share", 45, "Repeated transaction IDs among payment requests.",
        ("Unique debits", "Credit postings", "Replayed responses", "Extra postings"),
        [
            ("replay", "Idempotency guard missing", "Compare unique transaction IDs with ledger postings.", "Repeated IDs should not create another side effect.", "Retries are posted again instead of returning the original outcome."),
            ("credit", "Slow beneficiary gateway", "Look at latency and unsuccessful responses together.", "Compare the payer and beneficiary stages in the trace.", "A delayed beneficiary stage increases service time and leaves some payments pending."),
        ]),
    "ShortenerLab": ("Redirect share", 75, "Remaining requests create short links; reads use existing links.",
        ("Links created", "Redirects", "Storage lookups", "Mapping conflicts"),
        [
            ("bypass", "Redirect cache bypassed", "Compare storage lookups with redirect requests.", "Repeated redirects should have a fast path.", "Every redirect reads the backing store, increasing service time."),
            ("collision", "Short-code allocation collision", "Compare creates with unique mappings.", "A new short code must not overwrite an existing mapping.", "Some create requests reuse occupied identifiers and fail mapping validation."),
        ]),
    "RateLimiterLab": ("Hot client share", 65, "Remaining arrivals are spread across 10 independent clients.",
        ("Allowed requests", "HTTP 429", "Buckets", "Tokens consumed"),
        [
            ("refill", "Token refill stopped", "Look at acceptance after the initial burst.", "Clients should regain capacity as modeled time passes.", "Buckets are initialized but stop replenishing tokens."),
            ("global", "Client key omitted from bucket", "Compare the number of buckets to the client mix.", "Independent clients should not compete for one allowance.", "All clients accidentally share one token bucket."),
        ]),
    "CacheLab": ("Hot read share", 70, "Other reads use a rotating set of cold keys; LRU holds 10 entries.",
        ("Cache hits", "Cache misses", "Origin reads", "Incorrect values"),
        [
            ("ttl", "Entries expire immediately", "Observe hit rate when hot keys are repeatedly requested.", "A recent read should be reusable within the configured TTL.", "The effective TTL is zero, forcing every read to the origin."),
            ("alias", "Cache keys alias", "Inspect the requested and returned key in the trace.", "Different cold keys must not share a cached value.", "Several distinct keys share one cache slot, so some reads return another key's value."),
        ]),
    "QueueLab": ("Retry share", 45, "Messages can be delivered again; successful processing should be idempotent.",
        ("Messages", "Deliveries", "Side effects", "Dead letters", "Extra side effects"),
        [
            ("ack", "Consumer acknowledgements lost", "Compare deliveries to newly published messages.", "Repeated delivery without progress can exhaust the retry budget.", "Some messages lose acknowledgement repeatedly and enter the dead-letter queue."),
            ("dedup", "Consumer deduplication disabled", "Compare deliveries with committed side effects.", "Redelivery should not repeat the business operation.", "Repeated deliveries commit the same side effect more than once."),
        ]),
    "ChatLab": ("Large room share", 55, "Large rooms have 24 recipients; small rooms have 4.",
        ("Messages", "Expected recipients", "Delivered recipients", "Unexpected recipients", "Missing recipients"),
        [
            ("broadcast", "Room routing filter missing", "Compare expected recipients with delivery counts.", "Recipients outside the selected room should not see the message.", "Some messages are broadcast to an extra room."),
            ("gap", "Reconnect history gap", "Look for delivery counts below expected fanout.", "Room sequence numbers should allow missed events to be recovered.", "Some recipients miss events and history recovery fails."),
        ]),
    "AutocompleteLab": ("Popular prefix share", 70, "Popular prefixes use a precomputed top-K list; others query the index.",
        ("Popular queries", "Index lookups", "Candidates examined", "Incorrect rankings"),
        [
            ("scan", "Prefix index bypassed", "Inspect how many candidates each query examines.", "Prefix lookup should avoid scanning the full dictionary.", "Every query scans the entire modeled dictionary, increasing latency."),
            ("rank", "Popularity ranking stale", "Compare ranked results for frequently queried prefixes.", "A prefix can match multiple terms; order matters.", "Some popular queries return an outdated top-K ordering."),
        ]),
    "LoadBalancerLab": ("Long request share", 40, "Short and long requests are dispatched across three modeled upstreams.",
        ("Upstream A", "Upstream B", "Upstream C", "Failed upstream responses"),
        [
            ("sticky", "Routing stuck on one upstream", "Compare traffic counts for all three upstreams.", "A balanced policy should distribute work across healthy nodes.", "The selection cursor stops advancing; every request routes to A."),
            ("health", "Health check ignored", "Compare failures by upstream in the trace.", "An unhealthy upstream should be removed from rotation.", "B is unhealthy, but the routing policy still sends it requests."),
        ]),
    "FeedLab": ("Large-author share", 45, "Large authors have 40 followers; small authors have 4.",
        ("Posts", "Expected feed inserts", "Actual feed inserts", "Duplicate inserts"),
        [
            ("sync", "Synchronous fanout on request path", "Compare large and small author latency.", "The response does not need to wait for every materialized feed.", "All follower writes run synchronously before the post response."),
            ("duplicate", "Fanout retry not idempotent", "Compare expected with actual feed inserts.", "A post ID should appear once in each follower's feed.", "A retry repeats some follower inserts, producing duplicate feed items."),
        ]),
    "LockLab": ("Hot resource share", 65, "Other requests use 12 separate resource keys.",
        ("Acquired", "Contended", "Overlapping writers", "Protected writes"),
        [
            ("lease", "Lease duration too long", "Compare contention over time and across resource keys.", "A lease should expire promptly after its intended hold time.", "Leases remain active long after the modeled critical section."),
            ("fence", "Lease/fencing validation bypassed", "Inspect write acceptance while another owner holds the resource.", "A stale or overlapping owner must not commit a protected write.", "Contending writers are allowed to commit without valid ownership."),
        ]),
    "ObjectStorageLab": ("Repeated content share", 65, "Objects contain four chunks; repeated content uses shared chunks.",
        ("Objects", "Logical chunks", "Chunk writes", "Reused chunks", "Integrity failures", "Corrupted reads returned"),
        [
            ("dedup", "Content deduplication bypassed", "Compare logical chunks and physical writes.", "Identical chunks should share a content-addressed block.", "Every chunk is written physically, even when its hash already exists."),
            ("checksum", "Integrity validation skipped", "Look for corrupted content being returned as a successful read.", "A corrupted chunk should never be reported as valid.", "Injected bit errors are not rejected because integrity validation is bypassed."),
        ]),
}

MAX_REQUESTS = 2400
MAX_WAIT_MS = 500
MAX_QUEUE = 64
TRACE_LIMIT = 36

def public_spec(lab):
    label, default, description, counters, faults = PROFILES[lab]
    return {"mix_label": label, "mix_default": default, "mix_description": description,
            "diagnoses": [{"id": i, "label": f[1]} for i, f in enumerate(faults)],
            "limits": {"rate": 120, "duration": 20, "workers": 8, "requests": MAX_REQUESTS},
            "defaults": {"rate": 40, "duration": 10, "workers": 3, "mix": default, "seed": 42, "challenge": False},
            "counters": list(counters)}

def validate(config):
    require(isinstance(config, dict), "Expected workload settings")
    result = {k: integer(config.get(k), k, lo, hi) for k, lo, hi in
              (("rate", 1, 120), ("duration", 1, 20), ("workers", 1, 8),
               ("mix", 0, 100), ("seed", 0, 2**32-1))}
    require(result["rate"] * result["duration"] <= MAX_REQUESTS, "Too many modeled requests")
    require(type(config.get("challenge")) is bool, "Challenge must be true or false")
    result["challenge"] = config["challenge"]
    return result

class Workload:
    def __init__(self, lab, fault, mix):
        self.lab, self.fault, self.mix = lab, fault, mix / 100
        self.counts = Counter({name: 0 for name in PROFILES[lab][3]})
        self.cache = OrderedDict()
        self.keys = {}
        self.known = set()
        self.upstream = [0.0, 0.0, 0.0]
        self.cursor = 0

    def operation(self, i, time, draws):
        u, v, w, jitter = draws
        hot = u < self.mix
        f, c = self.fault, self.counts
        status, detail = "success", {}
        # Latency values are illustrative service demand, not measured timings.
        if self.lab == "PaymentLab":
            replay = hot and i > 0 and bool(self.known)
            txn = min(self.known) if replay else i
            if replay and f != "replay":
                c["Replayed responses"] += 1
                service, op = 5, "Payment retry"
                status = self.keys[txn]
                detail = {"transaction": txn, "debits": 0, "credits": 0, "cached_outcome": status}
            else:
                self.known.add(txn)
                c["Unique debits"] += int(not replay)
                c["Credit postings"] += 1
                c["Extra postings"] += int(replay)
                service, op = 35, "Debit / credit"
                if replay: status = "error"
                if f == "credit":
                    service += 140
                    if v < .25: status = "error"; c["Credit postings"] -= 1
                if not replay: self.keys[txn] = status
                detail = {"transaction": txn, "debits": 1, "credits": int(not (f == "credit" and v < .25))}
        elif self.lab == "ShortenerLab":
            if hot:
                c["Redirects"] += 1
                lookup = f == "bypass" or v < .12
                c["Storage lookups"] += int(lookup)
                service, op = (24 if lookup else 3), "Resolve link"
                detail = {"lookup": "storage" if lookup else "cache", "http": 302}
            else:
                conflict = f == "collision" and v < .35
                c["Mapping conflicts"] += int(conflict)
                c["Links created"] += int(not conflict)
                status = "error" if conflict else "success"
                service, op = 20, "Create link"
                detail = {"mapping": "conflict" if conflict else "created"}
        elif self.lab == "RateLimiterLab":
            client = "hot" if hot else f"client-{int(v*10)}"
            key = "shared" if f == "global" else client
            tokens, last = self.keys.get(key, (8., time))
            tokens = min(8., tokens + (0 if f == "refill" else (time-last)*.008))
            allowed = tokens >= 1
            self.keys[key] = (tokens-int(allowed), time)
            c["Buckets"] = len(self.keys)
            c["Allowed requests" if allowed else "HTTP 429"] += 1
            c["Tokens consumed"] += int(allowed)
            status = "success" if allowed else "rejected"
            service, op = 4, "Token check"
            detail = {"client": client, "tokens_left": round(tokens-int(allowed), 2), "http": 200 if allowed else 429}
        elif self.lab == "CacheLab":
            key = "hot" if hot else f"cold-{int(v*40)}"
            slot = key if f != "alias" else str(int(v*2)) if hot else str(int(key.split("-")[1]) % 2)
            entry = self.cache.get(slot)
            hit = entry is not None and entry[1] > time
            if hit:
                actual = entry[0]
                self.cache.move_to_end(slot)
                c["Cache hits"] += 1
                service = 3
            else:
                actual = key
                self.cache[slot] = (key, time + (0 if f == "ttl" else 5000))
                self.cache.move_to_end(slot)
                if len(self.cache) > 10: self.cache.popitem(last=False)
                c["Cache misses"] += 1; c["Origin reads"] += 1
                service = 32
            if actual != key: c["Incorrect values"] += 1; status = "error"
            op, detail = "Read key", {"requested": key, "returned": actual, "source": "cache" if hit else "origin"}
        elif self.lab == "QueueLab":
            retries = int(hot)
            exhausted = f == "ack" and v < .30
            attempts = 3 if exhausted else (1 + retries + int(f == "ack" and w < .55))
            effects = attempts if f == "dedup" else 1
            c.update({"Messages": 1, "Deliveries": attempts, "Side effects": effects,
                      "Extra side effects": effects-1, "Dead letters": int(exhausted)})
            service, op = 14 * attempts + (attempts-1)*12, "Process message"
            if exhausted or effects > 1: status = "error"
            detail = {"message": i, "deliveries": attempts, "effects": effects, "terminal": "DLQ" if exhausted else "ACK"}
        elif self.lab == "ChatLab":
            expected = 24 if hot else 4
            delivered = expected + (8 if f == "broadcast" and v < .45 else 0) - (2 if f == "gap" and v < .45 else 0)
            c.update({"Messages": 1, "Expected recipients": expected, "Delivered recipients": delivered,
                      "Unexpected recipients": max(0, delivered-expected), "Missing recipients": max(0, expected-delivered)})
            service, op = 8 + delivered*1.2, "Publish to room"
            if delivered != expected: status = "error"
            detail = {"room": "large" if hot else "small", "expected": expected, "delivered": delivered}
        elif self.lab == "AutocompleteLab":
            scanned = 1000 if f == "scan" else 5 if hot else 25
            wrong = f == "rank" and hot and v < .5
            c.update({"Popular queries": int(hot), "Index lookups": int(not hot or f == "scan"),
                      "Candidates examined": scanned, "Incorrect rankings": int(wrong)})
            service, op = 3 + .12*scanned, "Suggest top-K"
            if wrong: status = "error"
            detail = {"prefix": "popular" if hot else "long tail", "candidates": scanned, "ranking_valid": not wrong}
        elif self.lab == "LoadBalancerLab":
            node = 0 if f == "sticky" else self.cursor % 3
            self.cursor += 1
            name = "ABC"[node]
            c["Upstream " + name] += 1
            demand = 75 if hot else 15
            queue = max(0, self.upstream[node]-time)
            self.upstream[node] = time + queue + demand
            service, op = min(1000, queue) + demand, "Dispatch"
            if f == "health" and node == 1:
                c["Failed upstream responses"] += 1; status = "error"; service += 25
            detail = {"upstream": name, "upstream_wait_ms": round(queue, 1), "http": 503 if status == "error" else 200}
        elif self.lab == "FeedLab":
            expected = 40 if hot else 4
            extra = expected if f == "duplicate" and v < .35 else 0
            c.update({"Posts": 1, "Expected feed inserts": expected, "Actual feed inserts": expected+extra, "Duplicate inserts": extra})
            service, op = 12 + (expected*3 if f == "sync" else expected*.2), "Publish post"
            if extra: status = "error"
            detail = {"followers": expected, "feed_inserts": expected+extra}
        elif self.lab == "LockLab":
            key = "hot" if hot else f"resource-{int(v*12)}"
            overlap = self.keys.get(key, 0) > time
            accepted = not overlap or f == "fence"
            if accepted:
                self.keys[key] = time + (900 if f == "lease" else 85)
                c["Acquired"] += 1; c["Protected writes"] += 1
                c["Overlapping writers"] += int(overlap)
            else: c["Contended"] += 1
            status = "error" if accepted and overlap else "success" if accepted else "rejected"
            service, op = (20 if accepted else 5), "Acquire / write"
            detail = {"resource": key, "acquired": accepted, "write_accepted": accepted, "other_owner_active": overlap}
        elif self.lab == "ObjectStorageLab":
            chunks = [f"shared-{j}" if hot else f"object-{i}-{j}" for j in range(4)]
            reused = sum(key in self.known for key in chunks) if f != "dedup" else 0
            self.known.update(chunks)
            corrupt = w < .08
            c.update({"Objects": 1, "Logical chunks": 4, "Chunk writes": 4-reused,
                      "Reused chunks": reused, "Integrity failures": int(corrupt),
                      "Corrupted reads returned": int(corrupt and f == "checksum")})
            service, op = 10 + (4-reused)*8, "Store / verify object"
            if corrupt and f != "checksum": status = "error"
            detail = {"chunks": 4, "physical_writes": 4-reused, "verification": "mismatch" if corrupt else "valid",
                      "read_returned": not corrupt or f == "checksum"}
        else: raise LabError("Unknown lab")
        return op, status, round(service*(.9+.2*jitter), 2), detail

def percentile(values, q):
    return round(sorted(values)[max(0, ceil(len(values)*q)-1)], 2) if values else None

def simulate(lab, config, fault=None):
    """Return public observations only; never include the hidden fault ID."""
    rng = Random(config["seed"])
    workload = Workload(lab, fault, config["mix"])
    n = config["rate"] * config["duration"]
    workers = [(0., i) for i in range(config["workers"])]
    heapify(workers)
    waiting = []
    tallies = Counter({k: 0 for k in ("success", "error", "rejected", "dropped")})
    latencies, waits, trace, anomalies = [], [], [], []
    windows = [{"second": s+1, "offered": 0, "success": 0, "error": 0, "rejected": 0, "dropped": 0, "peak_queue": 0}
               for s in range(config["duration"])]
    peak = 0; end = 0.
    for i in range(n):
        time = i*1000/config["rate"]
        # Consume the same workload draws even for dropped arrivals, ensuring reproducibility.
        draws = tuple(rng.random() for _ in range(4))
        window = windows[min(int(time/1000), len(windows)-1)]
        window["offered"] += 1
        while waiting and waiting[0] <= time: heappop(waiting)
        available, worker = workers[0]
        start = max(time, available)
        wait = start-time
        if wait > MAX_WAIT_MS or len(waiting) >= MAX_QUEUE:
            status, op, latency, detail = "dropped", "Admission", None, {"reason": "queue limit"}
        else:
            heappop(workers)
            op, status, service, detail = workload.operation(i, time, draws)
            finish = start+service
            heappush(workers, (finish, worker))
            if wait > 0: heappush(waiting, start)
            latency = round(finish-time, 2)
            latencies.append(latency); waits.append(wait); end = max(end, finish)
        tally = len(waiting)
        peak = max(peak, tally)
        window["peak_queue"] = max(window["peak_queue"], tally)
        tallies[status] += 1; window[status] += 1
        entry = {"request": i+1, "arrival_ms": round(time, 2), "operation": op,
                 "outcome": status, "latency_ms": latency, "queue_depth": tally, "observed": detail}
        if len(trace) < TRACE_LIMIT//2: trace.append(entry)
        elif status != "success" and len(anomalies) < TRACE_LIMIT//2: anomalies.append(entry)
        elif i == n-1 and len(anomalies) < TRACE_LIMIT//2: anomalies.append(entry)
    span = max(config["duration"]*1000, end)
    return {"config": dict(config), "metrics": {"offered": n, "succeeded": tallies["success"],
             "errors": tallies["error"], "policy_rejected": tallies["rejected"], "queue_dropped": tallies["dropped"],
             "successful_per_second": round(tallies["success"]*1000/span, 2),
             "p50_ms": percentile(latencies, .5), "p95_ms": percentile(latencies, .95),
             "peak_queue": peak, "max_wait_ms": round(max(waits, default=0), 2),
             "drain_ms": round(max(0, end-config["duration"]*1000), 2)},
            "counters": dict(workload.counts), "windows": windows, "trace": trace+anomalies}

class LoadSession:
    """One independent workload/challenge session per HTTP lab or browser worker."""
    def __init__(self, lab):
        require(lab in PROFILES, "Unknown workload lab")
        self.lab = lab
        self.reset()

    def reset(self):
        self.result = None
        self._choice = None
        self._hints = 0
        self._revealed = False

    def state(self):
        return {"result": self.result, "challenge_active": self._choice is not None,
                "hints_used": self._hints, "revealed": self._revealed}

    def dispatch(self, route, body=None):
        if route == "/api/load/spec": return public_spec(self.lab)
        if route == "/api/load/state": return self.state()
        if route == "/api/load/reset":
            self.reset(); return self.state()
        if route == "/api/load/run":
            config = validate(body)
            faults = PROFILES[self.lab][4]
            choice = Random(config["seed"] ^ 0xA31F5C).randrange(len(faults)) if config["challenge"] else None
            result = simulate(self.lab, config, faults[choice][0] if choice is not None else None)
            self.reset(); self.result = result; self._choice = choice
            return self.state()
        require(self._choice is not None, "Start a debugging challenge first")
        fault = PROFILES[self.lab][4][self._choice]
        if route == "/api/load/baseline":
            config = {**self.result["config"], "challenge": False}
            return simulate(self.lab, config)
        if route == "/api/load/hint":
            self._hints = min(2, self._hints+1)
            return {"hint": fault[self._hints+1], "hints_used": self._hints}
        if route == "/api/load/check":
            require(isinstance(body, dict), "Choose a diagnosis")
            guess = integer(body.get("choice"), "diagnosis", 0, len(PROFILES[self.lab][4])-1)
            return {"correct": guess == self._choice}
        if route == "/api/load/reveal":
            self._revealed = True
            return {"diagnosis": fault[1], "explanation": fault[4]}
        raise LabError("Unknown workload route")
