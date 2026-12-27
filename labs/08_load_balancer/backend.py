from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.labkit import Lab, serve, require, integer, string

class LoadBalancerLab(Lab):
    def reset(self):
        super().reset()
        self.nodes={n:{"healthy":True,"active":0,"served":0,"weight":w} for n,w in [("api-a",1),("api-b",2),("api-c",1)]}
        self.round=0
    def perform(self, action, data):
        if action=="request":
            algorithm=data.get("algorithm")
            require(algorithm in {"round_robin","weighted_least_connections"},"Unknown algorithm")
            count=integer(data.get("count"),"count",1,100)
            distribution=[]
            for _ in range(count):
                healthy=[n for n,node in self.nodes.items() if node["healthy"]]
                if not healthy:
                    distribution.append("503")
                    continue
                if algorithm=="round_robin":
                    choice=healthy[self.round%len(healthy)]; self.round+=1
                else:
                    # choose the lowest normalized connection count
                    choice=min(healthy,key=lambda n:(self.nodes[n]["active"]/self.nodes[n]["weight"],n))
                self.nodes[choice]["active"]+=1
                self.nodes[choice]["served"]+=1
                distribution.append(choice)
            self.emit("DISPATCH",algorithm=algorithm,nodes=distribution)
            return {"distribution":distribution}
        node=string(data.get("node"),"node")
        require(node in self.nodes,"Unknown node")
        if action=="health":
            require(data.get("status") in {"up","down"},"Invalid health")
            self.nodes[node]["healthy"]=data["status"]=="up"
            self.emit("HEALTH_CHANGED",node=node,status=data["status"])
        else:
            count=integer(data.get("count"),"count",0,1000)
            self.nodes[node]["active"]=max(0,self.nodes[node]["active"]-count)
            self.emit("CONNECTIONS_COMPLETED",node=node)
        return self.nodes[node]
    def state(self): return {"upstreams":self.nodes}
if __name__ == "__main__":
    serve(LoadBalancerLab, Path(__file__).parent, 8108)
