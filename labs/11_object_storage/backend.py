from pathlib import Path
import sys
import hashlib
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, require, string

class ObjectStorageLab(Lab):
    def reset(self):
        super().reset()
        self.chunk_size=8
        self.objects={}
        self.blobs={}
    def perform(self,action,data):
        key=string(data.get("key"),"object key",128)
        if action=="put":
            value=string(data.get("text"),"text",4000).encode()
            raw_chunks=[value[i:i+self.chunk_size] for i in range(0,len(value),self.chunk_size)]
            hashes=[hashlib.sha256(chunk).hexdigest() for chunk in raw_chunks]
            # Stage new blocks before switching current metadata.
            for digest,blob in zip(hashes,raw_chunks):
                record=self.blobs.setdefault(digest,{"data":blob,"refs":0})
                record["refs"]+=1
            previous=self.objects.get(key)
            self.objects[key]={"chunks":hashes,"length":len(value),"etag":hashlib.sha256(value).hexdigest()}
            if previous: self._unref(previous["chunks"])
            self.emit("OBJECT_COMMITTED",key=key,chunks=len(hashes))
            return self.objects[key]
        require(key in self.objects,"Object not found")
        obj=self.objects[key]
        if action=="delete":
            del self.objects[key]
            self._unref(obj["chunks"])
            self.emit("OBJECT_DELETED",key=key)
            return {"deleted":key}
        value=b"".join(self.blobs[h]["data"] for h in obj["chunks"])
        require(hashlib.sha256(value).hexdigest()==obj["etag"],"Integrity check failed")
        self.emit("OBJECT_READ",key=key)
        return {"text":value.decode(),"etag":obj["etag"]}
    def _unref(self,hashes):
        for h in hashes:
            self.blobs[h]["refs"]-=1
            if self.blobs[h]["refs"]==0: del self.blobs[h]
    def state(self):
        return {"objects":self.objects,"unique_chunks":len(self.blobs),
                "stored_bytes":sum(len(b["data"]) for b in self.blobs.values()),
                "logical_bytes":sum(o["length"] for o in self.objects.values()),
                "chunk_refcounts":{h[:12]:b["refs"] for h,b in self.blobs.items()}}
if __name__ == "__main__":
    serve(ObjectStorageLab, Path(__file__).parent, 8111)
