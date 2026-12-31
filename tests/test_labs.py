import importlib.util
import json
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from common.labkit import LabError

ROOT=Path(__file__).resolve().parents[1]

def model(folder, class_name):
    module_path=ROOT/"labs"/folder/"backend.py"
    spec=importlib.util.spec_from_file_location(folder,module_path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod,class_name)()

class DomainTests(unittest.TestCase):
    def test_payment_lost_credit_and_duplicate(self):
        p=model("01_payments","PaymentLab")
        request={"txn_id":"x","amount":50000,"scenario":"lose_credit_reply"}
        self.assertEqual(p.perform("pay",request)["status"],"PENDING")
        self.assertEqual(p.perform("pay",request)["status"],"PENDING")
        self.assertEqual(p.balances,{"payer":50000,"merchant":50000})
        self.assertEqual(p.perform("reconcile",{"txn_id":"x"})["status"],"SUCCESS")
        self.assertEqual(len(p.journal),2)
        with self.assertRaises(LabError):
            p.perform("pay",{**request,"amount":1})
    def test_payment_reversal_and_dropped_debit_reply(self):
        p=model("01_payments","PaymentLab")
        self.assertEqual(p.perform("pay",{"txn_id":"x","amount":50000,"scenario":"reject_credit"})["status"],"REVERSAL_PENDING")
        self.assertEqual(p.perform("reconcile",{"txn_id":"x"})["status"],"REVERSED")
        p.perform("reconcile",{"txn_id":"x"})
        self.assertEqual(p.balances,{"payer":100000,"merchant":0})
        self.assertEqual(len(p.journal),2)
        self.assertEqual(p.perform("pay",{"txn_id":"y","amount":20000,"scenario":"lose_debit_reply"})["status"],"PENDING")
        self.assertEqual(p.perform("reconcile",{"txn_id":"y"})["status"],"SUCCESS")
        self.assertEqual(p.balances,{"payer":80000,"merchant":20000})
    def test_payment_insufficient_funds(self):
        p=model("01_payments","PaymentLab")
        self.assertEqual(p.perform("pay",{"txn_id":"x","amount":100001,"scenario":"normal"})["status"],"FAILED")
        self.assertEqual(len(p.journal),0)
    def test_shortener_expiration(self):
        l=model("02_url_shortener","ShortenerLab")
        r=l.perform("create",{"url":"https://example.com","ttl":10})
        self.assertEqual(r["slug"],"g8")
        self.assertEqual(l.perform("resolve",{"slug":r["slug"]})["status"],302)
        l.perform("advance",{"seconds":10})
        self.assertEqual(l.perform("resolve",{"slug":r["slug"]})["status"],404)
        with self.assertRaises(LabError): l.perform("create",{"url":"javascript:foo","ttl":1})
    def test_rate_limiter_burst_and_refill(self):
        l=model("03_rate_limiter","RateLimiterLab")
        self.assertEqual(l.perform("request",{"key":"alice","count":7})["http_statuses"],[200]*5+[429]*2)
        self.assertEqual(l.perform("request",{"key":"bob","count":1})["http_statuses"],[200])
        l.perform("advance",{"seconds":2})
        self.assertEqual(l.perform("request",{"key":"alice","count":5})["http_statuses"],[200]*4+[429])
    def test_cache_lru_invalidation_ttl(self):
        l=model("04_cache","CacheLab")
        self.assertEqual(l.perform("read",{"key":"a"})["source"],"database")
        self.assertEqual(l.perform("read",{"key":"a"})["source"],"cache")
        for k in "bcd": l.perform("read",{"key":k})
        self.assertNotIn("a",l.cache)
        l.perform("write",{"key":"b","value":"New"})
        self.assertEqual(l.perform("read",{"key":"b"}),{"value":"New","source":"database"})
        l.perform("advance",{"seconds":11})
        self.assertEqual(l.perform("read",{"key":"b"})["source"],"database")
    def test_queue_redelivery_and_ack(self):
        l=model("05_message_queue","QueueLab")
        l.perform("publish",{"payload":"hello"})
        d1=l.perform("consume",{})
        l.perform("advance",{"seconds":11})
        d2=l.perform("consume",{})
        self.assertEqual(d1["id"],d2["id"])
        self.assertNotEqual(d1["delivery_tag"],d2["delivery_tag"])
        self.assertEqual(len(l.processed),1)
        with self.assertRaises(LabError): l.perform("ack",{"tag":d1["delivery_tag"]})
        l.perform("ack",{"tag":d2["delivery_tag"]})
        self.assertFalse(l.inflight)
    def test_queue_dlq(self):
        l=model("05_message_queue","QueueLab")
        l.perform("publish",{"payload":"hello"})
        for _ in range(3):
            d=l.perform("consume",{})
            l.perform("nack",{"tag":d["delivery_tag"]})
        self.assertEqual(len(l.dead),1)
        self.assertEqual(len(l.processed),1)
    def test_chat_resume_and_dedup(self):
        l=model("06_chat","ChatLab")
        for user in ["alice","bob"]: l.perform("join",{"room":"r","user":user})
        message={"room":"r","user":"alice","message_id":"m1","text":"hello"}
        l.perform("send",message)
        l.perform("disconnect",{"room":"r","user":"bob"})
        self.assertTrue(l.perform("send",message)["duplicate"])
        l.perform("send",{**message,"message_id":"m2","text":"there"})
        l.perform("join",{"room":"r","user":"bob"})
        self.assertEqual([m["seq"] for m in l.perform("history",{"room":"r","user":"bob","after":1})["messages"]],[2])
    def test_autocomplete_ranking(self):
        l=model("07_autocomplete","AutocompleteLab")
        self.assertEqual(l.perform("suggest",{"prefix":"sys","limit":1})["suggestions"][0]["term"],"system design")
        l.perform("record",{"term":"System Design AI","weight":10})
        self.assertEqual(l.perform("suggest",{"prefix":"sys","limit":1})["suggestions"][0]["term"],"system design ai")
    def test_load_balancer_health(self):
        l=model("08_load_balancer","LoadBalancerLab")
        self.assertEqual(l.perform("request",{"algorithm":"round_robin","count":3})["distribution"],["api-a","api-b","api-c"])
        l.perform("health",{"node":"api-b","status":"down"})
        self.assertNotIn("api-b",l.perform("request",{"algorithm":"weighted_least_connections","count":10})["distribution"])
        for node in ["api-a","api-c"]: l.perform("health",{"node":node,"status":"down"})
        self.assertEqual(l.perform("request",{"algorithm":"round_robin","count":1})["distribution"],["503"])
    def test_feed_pagination_and_unfollow(self):
        l=model("09_news_feed","FeedLab")
        l.perform("follow",{"user":"alice","author":"bob"})
        for i in range(3): l.perform("post",{"user":"bob","text":str(i)})
        page=l.perform("feed",{"user":"alice","before":0,"limit":2})
        self.assertEqual([p["id"] for p in page["posts"]],[3,2])
        l.perform("post",{"user":"bob","text":"new"})
        older=l.perform("feed",{"user":"alice","before":page["next_cursor"],"limit":2})
        self.assertEqual([p["id"] for p in older["posts"]],[1])
        l.perform("unfollow",{"user":"alice","author":"bob"})
        self.assertFalse(l.perform("feed",{"user":"alice","before":0,"limit":2})["posts"])
    def test_lock_expiry_and_fencing(self):
        l=model("10_distributed_lock","LockLab")
        a={"key":"report","owner":"a","ttl":5}
        one=l.perform("acquire",a)
        self.assertEqual(one["token"],1)
        self.assertFalse(l.perform("acquire",{**a,"owner":"b"})["acquired"])
        l.perform("write",{"key":"report","owner":"a","token":1,"value":"v1"})
        l.perform("advance",{"seconds":6})
        two=l.perform("acquire",{**a,"owner":"b"})
        self.assertEqual(two["token"],2)
        l.perform("write",{"key":"report","owner":"b","token":2,"value":"v2"})
        with self.assertRaises(LabError):
            l.perform("write",{"key":"report","owner":"a","token":1,"value":"stale"})
        with self.assertRaises(LabError):
            l.perform("release",{"key":"report","owner":"a","token":1})
    def test_object_dedup_and_garbage_collection(self):
        l=model("11_object_storage","ObjectStorageLab")
        l.perform("put",{"key":"a","text":"ABCDEFGHABCDEFGH"})
        l.perform("put",{"key":"b","text":"ABCDEFGH"})
        self.assertEqual(l.state()["unique_chunks"],1)
        self.assertEqual(l.state()["logical_bytes"],24)
        self.assertEqual(l.state()["stored_bytes"],8)
        l.perform("delete",{"key":"a"})
        self.assertEqual(l.perform("get",{"key":"b"})["text"],"ABCDEFGH")
        l.perform("put",{"key":"b","text":"new data"})
        self.assertEqual(l.perform("get",{"key":"b"})["text"],"new data")
        l.perform("delete",{"key":"b"})
        self.assertEqual(l.state()["unique_chunks"],0)

class HttpSmokeTests(unittest.TestCase):
    def test_each_frontend_and_backend(self):
        for folder in sorted((ROOT/"labs").glob("[0-9]*")):
            with self.subTest(lab=folder.name):
                with socket.socket() as sock:
                    sock.bind(("127.0.0.1",0))
                    port=sock.getsockname()[1]
                proc=subprocess.Popen([sys.executable,str(folder/"backend.py"),"--port",str(port)],
                                      stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                base=f"http://127.0.0.1:{port}"
                try:
                    for i in range(50):
                        try:
                            with urlopen(base+"/api/spec",timeout=0.15) as response:
                                spec=json.load(response)
                            break
                        except OSError:
                            time.sleep(0.05)
                    else:
                        self.fail("Lab did not start")
                    for route in ["/","/assets/app.js","/assets/style.css","/assets/load.js","/assets/load.css","/api/state","/api/load/spec","/api/load/state"]:
                        with urlopen(base+route,timeout=2) as response:
                            self.assertEqual(response.status,200)
                            self.assertTrue(response.read())
                    sample=spec["actions"][0]
                    payload={"action":sample["id"],"data":{f["name"]:f["default"] for f in sample["fields"]}}
                    req=Request(base+"/api/action",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
                    with urlopen(req,timeout=2) as response:
                        data=json.load(response)
                        self.assertIn("result",data)
                        self.assertIn("state",data)
                        self.assertIn("events",data)
                    # Exercise the new load API alongside the manual HTTP state.
                    with urlopen(base+"/api/load/spec", timeout=2) as response:
                        cfg = json.load(response)["defaults"]
                    cfg["challenge"] = True
                    def load_call(action, body):
                        req = Request(base+"/api/load/"+action, data=json.dumps(body).encode(),
                                      headers={"Content-Type":"application/json"}, method="POST")
                        with urlopen(req, timeout=2) as response: return json.load(response)
                    workload = load_call("run", cfg)
                    self.assertTrue(workload["challenge_active"])
                    self.assertEqual(workload["result"]["metrics"]["offered"], cfg["rate"]*cfg["duration"])
                    self.assertIn("hint",load_call("hint", {}))
                    self.assertIn("correct",load_call("check", {"choice":0}))
                    self.assertIn("diagnosis",load_call("reveal", {}))
                    self.assertFalse(load_call("baseline", {})["config"]["challenge"])
                    self.assertIsNone(load_call("reset", {})["result"])
                    with urlopen(base+"/api/state", timeout=2) as response:
                        self.assertEqual(json.load(response)["state"], data["state"])
                    invalid=Request(base+"/api/action",data=b'{"action":"bogus"}',headers={"Content-Type":"application/json"},method="POST")
                    with self.assertRaises(HTTPError) as ctx: urlopen(invalid,timeout=2)
                    self.assertEqual(ctx.exception.code,400)
                    with urlopen(Request(base+"/api/reset",data=b"{}",method="POST"),timeout=2) as response:
                        self.assertEqual(json.load(response)["events"],[])
                finally:
                    proc.terminate()
                    proc.wait(timeout=5)

if __name__=="__main__": unittest.main()
