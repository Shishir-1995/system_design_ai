from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, require, integer, string

class ChatLab(Lab):
    def reset(self):
        super().reset()
        self.rooms={}
        self.clients={}
        self.dedup={}
    def perform(self, action, data):
        room=string(data.get("room"),"room",80)
        user=string(data.get("user"),"user",80)
        messages=self.rooms.setdefault(room,[])
        key=(room,user)
        if action=="join":
            self.clients[key]=True
            self.emit("SUBSCRIBED", room=room, user=user)
            return {"room":room,"last_sequence":len(messages)}
        if action=="disconnect":
            self.clients.pop(key,None)
            self.emit("DISCONNECTED",room=room,user=user)
            return {"connected":False}
        require(key in self.clients,"Join the room first")
        if action=="send":
            msg_id=string(data.get("message_id"),"message ID",80)
            text=string(data.get("text"),"text")
            unique=(room,user,msg_id)
            if unique in self.dedup:
                old=self.dedup[unique]
                require(old["text"]==text,"Message ID already used")
                return {"duplicate":True,"message":old}
            m={"seq":len(messages)+1,"message_id":msg_id,"user":user,"text":text}
            self.dedup[unique]=m
            messages.append(m)
            recipients=[u for r,u in self.clients if r==room]
            self.emit("PUBLISHED_TO_ROOM",room=room,seq=m["seq"],subscribers=recipients)
            return m
        after=integer(data.get("after"),"after sequence",0)
        return {"messages":[m for m in messages if m["seq"]>after],"last_sequence":len(messages)}
    def state(self):
        return {"rooms":self.rooms,"connected":[{"room":r,"user":u} for r,u in self.clients]}
if __name__ == "__main__":
    serve(ChatLab, Path(__file__).parent, 8106)
