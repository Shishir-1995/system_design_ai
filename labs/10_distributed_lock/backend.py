from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, require, integer, string

class LockLab(Lab):
    def reset(self):
        super().reset()
        self.now=0
        self.token=0
        self.leases={}
        self.resource={}
    def perform(self, action, data):
        if action=="advance":
            self.now+=integer(data.get("seconds"),"seconds",0,3600)
            return {"clock":self.now}
        key=string(data.get("key"),"resource key",80)
        owner=string(data.get("owner"),"owner",80)
        lease=self.leases.get(key)
        if action=="acquire":
            ttl=integer(data.get("ttl"),"TTL",1,3600)
            if lease and lease["expires_at"]>self.now:
                self.emit("LOCK_BUSY",key=key,owner=owner)
                return {"acquired":False,"lease":lease}
            self.token+=1
            lease=self.leases[key]={"owner":owner,"token":self.token,"expires_at":self.now+ttl}
            self.emit("LEASE_GRANTED",key=key,owner=owner,token=self.token)
            return {"acquired":True,**lease}
        token=integer(data.get("token"),"fencing token",1)
        valid=lease and lease["owner"]==owner and lease["token"]==token and lease["expires_at"]>self.now
        require(valid,"Lease missing, stale or expired")
        if action=="release":
            del self.leases[key]
            self.emit("LEASE_RELEASED",key=key,token=token)
            return {"released":True}
        last=self.resource.get(key,{"token":0})
        require(token>=last["token"],"Resource rejected stale fencing token")
        self.resource[key]={"token":token,"value":string(data.get("value"),"value")}
        self.emit("FENCED_WRITE",key=key,token=token)
        return self.resource[key]
    def state(self):
        return {"clock":self.now,"last_token":self.token,"leases":self.leases,"protected_resource":self.resource}
if __name__ == "__main__":
    serve(LockLab, Path(__file__).parent, 8110)
