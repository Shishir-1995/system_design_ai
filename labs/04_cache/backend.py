from pathlib import Path
import sys
from collections import OrderedDict
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, integer, string

class CacheLab(Lab):
    def reset(self):
        super().reset()
        self.now = 0
        self.capacity = 3
        self.ttl = 10
        self.db = {"a":"Alpha","b":"Bravo","c":"Charlie","d":"Delta"}
        self.cache = OrderedDict()
        self.hits = self.misses = 0

    def perform(self, action, data):
        if action == "advance":
            self.now += integer(data.get("seconds"), "seconds", 0, 3600)
            return {"clock": self.now}
        key = string(data.get("key"), "key", 64)
        if action == "write":
            self.db[key] = string(data.get("value"), "value")
            self.cache.pop(key, None)
            self.emit("DB_WRITE_CACHE_INVALIDATED", key=key)
            return {"updated": key}
        entry = self.cache.get(key)
        if entry and self.now < entry["expires_at"]:
            self.hits += 1
            self.cache.move_to_end(key)
            self.emit("CACHE_HIT", key=key)
            return {"value":entry["value"],"source":"cache"}
        self.cache.pop(key, None)
        self.misses += 1
        value = self.db.get(key)
        if value is not None:
            if len(self.cache) >= self.capacity:
                evicted, _ = self.cache.popitem(last=False)
                self.emit("LRU_EVICTED", key=evicted)
            self.cache[key] = {"value":value, "expires_at":self.now+self.ttl}
        self.emit("CACHE_MISS", key=key)
        return {"value":value,"source":"database"}
    def state(self):
        return {"clock":self.now,"database":self.db,"cache":self.cache,
                "lru_oldest_first":list(self.cache),"hits":self.hits,"misses":self.misses}
if __name__ == "__main__":
    serve(CacheLab, Path(__file__).parent, 8104)
