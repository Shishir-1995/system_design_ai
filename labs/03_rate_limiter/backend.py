from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, integer, string

class RateLimiterLab(Lab):
    def reset(self):
        super().reset()
        self.now = 0
        self.capacity = 5
        self.rate = 2
        self.buckets = {}
        self.allowed = self.denied = 0

    def _refill(self, key):
        bucket = self.buckets.setdefault(key, {"tokens": self.capacity, "last": self.now})
        bucket["tokens"] = min(self.capacity, bucket["tokens"] + (self.now - bucket["last"])*self.rate)
        bucket["last"] = self.now
        return bucket

    def perform(self, action, data):
        if action == "advance":
            self.now += integer(data.get("seconds"), "seconds", 0, 3600)
            for key in self.buckets:
                self._refill(key)
            return {"clock": self.now}
        key = string(data.get("key"), "client key", 60)
        count = integer(data.get("count"), "count", 1, 100)
        bucket = self._refill(key)
        results = []
        for _ in range(count):
            allowed = bucket["tokens"] > 0
            if allowed:
                bucket["tokens"] -= 1
                self.allowed += 1
            else:
                self.denied += 1
            results.append(200 if allowed else 429)
        self.emit("REQUEST_BATCH", client=key, statuses=results, remaining=bucket["tokens"])
        return {"http_statuses": results, "remaining": bucket["tokens"],
                "retry_after_seconds": 1 if 429 in results else 0}
    def state(self):
        return {"clock": self.now, "capacity": self.capacity, "refill_per_second": self.rate,
                "buckets": self.buckets, "allowed": self.allowed, "denied": self.denied}
if __name__ == "__main__":
    serve(RateLimiterLab, Path(__file__).parent, 8103)
