from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, require, integer, string

class QueueLab(Lab):
    def reset(self):
        super().reset()
        self.now = 0
        self.next_id = 1
        self.next_delivery = 1
        self.ready = []
        self.inflight = {}
        self.dead = []
        self.processed = {}
        self.max_attempts = 3
        self.visibility = 10

    def _return(self, m):
        if m["attempts"] >= self.max_attempts:
            self.dead.append(m)
            self.emit("DEAD_LETTER", message_id=m["id"])
        else:
            self.ready.append(m)
            self.emit("REQUEUED", message_id=m["id"])

    def perform(self, action, data):
        if action == "publish":
            m={"id": self.next_id, "payload":string(data.get("payload"),"payload"), "attempts":0}
            self.next_id += 1
            self.ready.append(m)
            self.emit("PUBLISHED", message_id=m["id"])
            return dict(m)
        if action == "advance":
            self.now += integer(data.get("seconds"), "seconds", 0, 3600)
            for delivery in list(self.inflight):
                if self.inflight[delivery]["deadline"] <= self.now:
                    record=self.inflight.pop(delivery)
                    self.emit("LEASE_EXPIRED", delivery=delivery)
                    self._return(record["message"])
            return {"clock":self.now}
        if action == "consume":
            if not self.ready: return {"empty":True}
            m=self.ready.pop(0)
            m["attempts"] += 1
            tag=self.next_delivery
            self.next_delivery += 1
            self.inflight[tag]={"message":m,"deadline":self.now+self.visibility}
            if m["id"] not in self.processed:
                self.processed[m["id"]]=m["payload"]
                self.emit("SIDE_EFFECT_COMMITTED", message_id=m["id"])
            else:
                self.emit("DUPLICATE_SIDE_EFFECT_SKIPPED", message_id=m["id"])
            self.emit("DELIVERED", delivery=tag)
            return {"delivery_tag":tag,**m}
        tag=integer(data.get("tag"),"delivery tag",1)
        require(tag in self.inflight,"Delivery is not outstanding")
        m=self.inflight.pop(tag)["message"]
        if action == "nack":
            self._return(m)
        else:
            self.emit("ACKED", message_id=m["id"], delivery=tag)
        return {"delivery_tag":tag,"action":action}
    def state(self):
        return {"clock":self.now,"ready":self.ready,"inflight":self.inflight,
                "dead_letter":self.dead,"consumer_side_effects":self.processed}
if __name__ == "__main__":
    serve(QueueLab, Path(__file__).parent, 8105)
