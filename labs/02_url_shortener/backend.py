from pathlib import Path
import sys
from urllib.parse import urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, require, integer, string

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
def base62(n):
    result = ""
    while n:
        n, rem = divmod(n, 62)
        result = ALPHABET[rem] + result
    return result or "0"

class ShortenerLab(Lab):
    def reset(self):
        super().reset()
        self.next_id = 1000
        self.now = 0
        self.links = {}

    def perform(self, action, data):
        if action == "create":
            url = string(data.get("url"), "url", 2000)
            parsed = urlsplit(url)
            require(parsed.scheme in {"http", "https"} and bool(parsed.hostname) and not parsed.username, "Use an HTTP(S) URL without credentials")
            ttl = integer(data.get("ttl"), "ttl", 0, 86400)
            slug = base62(self.next_id)
            self.next_id += 1
            self.links[slug] = {"url": url, "expires_at": self.now + ttl if ttl else None, "hits": 0}
            self.emit("LINK_CREATED", slug=slug)
            return {"slug": slug, **self.links[slug]}
        if action == "advance":
            self.now += integer(data.get("seconds"), "seconds", 0, 86400)
            return {"clock": self.now}
        slug = string(data.get("slug"), "slug", 64)
        link = self.links.get(slug)
        if not link or (link["expires_at"] is not None and self.now >= link["expires_at"]):
            self.emit("NOT_FOUND_OR_EXPIRED", slug=slug)
            return {"status": 404}
        link["hits"] += 1
        self.emit("REDIRECT_RESOLVED", slug=slug, hits=link["hits"])
        # This demo returns a redirect decision rather than navigating to untrusted URLs.
        return {"status": 302, "location": link["url"]}
    def state(self):
        return {"clock": self.now, "next_id": self.next_id, "links": self.links}
if __name__ == "__main__":
    serve(ShortenerLab, Path(__file__).parent, 8102)
