from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, integer, string

class AutocompleteLab(Lab):
    def reset(self):
        super().reset()
        self.weights={}
        self.index={}
        for term,score in [("system design",15),("system design interview",9),("system design ai",12),
                           ("distributed systems",18),("distributed locks",6),("database",14)]:
            self._add(term,score)
    def _add(self, term, weight):
        self.weights[term]=self.weights.get(term,0)+weight
        for i in range(1,len(term)+1):
            self.index.setdefault(term[:i],set()).add(term)
    def perform(self,action,data):
        if action=="record":
            term=string(data.get("term"),"term",100).lower()
            weight=integer(data.get("weight"),"weight",1,1000)
            self._add(term,weight)
            self.emit("PREFIX_INDEX_UPDATED", term=term, score=self.weights[term])
            return {"term":term,"score":self.weights[term]}
        prefix=string(data.get("prefix"),"prefix",100).lower()
        limit=integer(data.get("limit"),"limit",1,20)
        candidates=self.index.get(prefix,set())
        ranked=sorted(candidates,key=lambda term:(-self.weights[term],term))[:limit]
        self.emit("PREFIX_QUERY",prefix=prefix,matched=len(candidates))
        return {"suggestions":[{"term":t,"score":self.weights[t]} for t in ranked]}
    def state(self):
        return {"term_scores":self.weights,"indexed_prefixes":len(self.index)}
if __name__ == "__main__":
    serve(AutocompleteLab, Path(__file__).parent, 8107)
