from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, require, integer, string

class FeedLab(Lab):
    def reset(self):
        super().reset()
        self.following={}
        self.posts={}
        self.inbox={}
        self.next_id=1
    def perform(self,action,data):
        user=string(data.get("user"),"user",80)
        if action in {"follow","unfollow"}:
            author=string(data.get("author"),"author",80)
            require(author!=user,"Cannot follow yourself")
            following=self.following.setdefault(user,set())
            if action=="follow":
                following.add(author)
                # backfill existing posts; unique set avoids duplicates
                self.inbox.setdefault(user,set()).update(i for i,p in self.posts.items() if p["author"]==author)
            else:
                following.discard(author)
                self.inbox.setdefault(user,set()).difference_update(i for i,p in self.posts.items() if p["author"]==author)
            self.emit("SOCIAL_GRAPH_CHANGED",user=user,author=author,action=action)
            return {"following":sorted(following)}
        if action=="post":
            content=string(data.get("text"),"text")
            post_id=self.next_id
            self.next_id+=1
            post=self.posts[post_id]={"id":post_id,"author":user,"text":content}
            targets=[u for u,authors in self.following.items() if user in authors]+[user]
            for target in targets:
                self.inbox.setdefault(target,set()).add(post_id)
            self.emit("FANOUT_ON_WRITE",post_id=post_id,recipients=targets)
            return post
        before=integer(data.get("before"),"before cursor",0)
        limit=integer(data.get("limit"),"limit",1,20)
        ids=sorted((i for i in self.inbox.get(user,set()) if not before or i<before),reverse=True)
        page=ids[:limit]
        return {"posts":[self.posts[i] for i in page],"next_cursor":page[-1] if len(ids)>limit else None}
    def state(self):
        return {"following":{k:sorted(v) for k,v in self.following.items()},
                "posts":self.posts,"inboxes":{k:sorted(v,reverse=True) for k,v in self.inbox.items()}}
if __name__ == "__main__":
    serve(FeedLab, Path(__file__).parent, 8109)
