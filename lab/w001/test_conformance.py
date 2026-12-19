"""Public deterministic fixtures; no model training, no sealed data."""
import ast
from dataclasses import asdict,replace
import json
from pathlib import Path
import unittest
import world as w
import oracle as o

def oracle(c,s,seq,noise):
    return o.evaluate((c.gain,c.delay,c.goal,c.left,c.right,c.process),(s.x,s.v,s.queue,s.collision),seq,noise)

def check(c,s,seq,noise,expected=None):
    f=w.rollout(c,s,seq,noise)
    r=oracle(c,s,seq,noise)
    if f!=r or (expected is not None and r!=expected):
        raise AssertionError("oracle/forward/hand-vector mismatch")
    return r

class WorldConformance(unittest.TestCase):
    def test_01_hand_vectors(self):
        cases=[
            (w.Config(1,0,120,500,550),w.State(0,0,()),(1,1,0),(((40,40,False),(120,80,False),(200,80,False)),2560,0)),
            (w.Config(1,2,40,500,550),w.State(0,0,(0,0)),(1,0,0),(((0,0,False),(0,0,False),(40,40,False)),2900,0)),
            (w.Config(1,0,500,150,170),w.State(0,200,()),(0,1,-1),(((150,0,True),)*3,-1250,1)),
            (w.Config(1,0,100,150,170),w.State(200,-100,()),(0,0,0),(((170,0,True),)*3,-210,1)),
            (w.Config(1,0,100,100,120),w.State(0,100,()),(0,0,0),(((100,0,True),)*3,0,1)),
            (w.Config(2,0,1000,2000,2100),w.State(0,230,()),(1,1,1),(((240,240,False),(480,240,False),(720,240,False)),1860,0)),
            (w.Config(1,1,0,-500,-450),w.State(0,0,(-1,)),(1,0,0),(((-40,-40,False),(-40,0,False),(-40,0,False)),2780,0)),
        ]
        for c,s,seq,expected in cases:
            with self.subTest(c=c,s=s,seq=seq):
                check(c,s,seq,(0,0,0),expected)
        print("PASS 7 hand-derived vectors (delay, crossing/touch, absorption, effort, velocity cap)")
    def test_02_differential_complete_branch_sets(self):
        count=0
        for gain in (1,2):
            for delay in (0,1,2):
                for sign in (-1,1):
                    l,r=(180,230) if sign==1 else (-230,-180)
                    c=w.Config(gain,delay,sign*360,l,r,20,40,25)
                    s=w.State(0,sign*60,(sign,)*delay)
                    before=asdict(s)
                    for d in range(8):
                        noise=w.disturbances(c,"public-conformance-v1",d)
                        for seq in w.SEQUENCES:
                            trace,u,hit=check(c,s,seq,noise)
                            self.assertTrue(-3300<=u<=3000)
                            self.assertTrue(all(abs(frame[1])<=240 for frame in trace))
                            self.assertEqual(int(trace[-1][2]),hit)
                            count+=1
                    self.assertEqual(asdict(s),before)
        self.assertEqual(count,2592)
        print(f"PASS {count} paired forward/oracle branch comparisons, full 27-sequence coverage")
    def test_03_reflection(self):
        c=w.Config(2,1,300,120,180,20);s=w.State(0,80,(1,))
        rc=w.Config(2,1,-300,-180,-120,20);rs=w.State(0,-80,(-1,))
        for seq in w.SEQUENCES:
            trace,u,hit=check(c,s,seq,(3,-5,9))
            reflected=check(rc,rs,tuple(-a for a in seq),(-3,5,-9))
            self.assertEqual(reflected,(tuple((-x,-v,h) for x,v,h in trace),u,hit))
    def test_04_branch_order_and_rng(self):
        c=w.Config(1,1,300,500,550,10);s=w.State(0,0,(0,))
        forward=w.branches(c,s,"order",8)
        reverse=w.branches(c,s,"order",8,tuple(reversed(w.SEQUENCES)))
        self.assertEqual(forward,reverse)
        self.assertEqual(len(forward),216)
        self.assertEqual(w.disturbances(c,"order",0),w.disturbances(c,"order",0))
        for t in range(100):
            self.assertTrue(-7<=w.uniform("bounds","ns",0,t,"channel",-7,7)<=7)
        # Exact byte-vector locks JSON framing and unsigned big-endian reduction.
        self.assertEqual(w.uniform("vector","ns",0,0,"c",7,7),7)
        import hashlib
        payload=b'["W001-v1","vector","ns",0,0,"c",0]'
        expected=int.from_bytes(hashlib.sha256(payload).digest()[:8],"big")
        self.assertEqual(w.uniform("vector","ns",0,0,"c",0,255),expected%256)
    def test_05_observation_allowlist_and_masks(self):
        for missing in (0,100,25):
            c=w.Config(2,2,320,900,950,10,40,missing)
            x=w.State(0,0,(0,0))
            view,s=w.fixture_snapshot(c,x,(1,-1,0),"public-observation")
            self.assertEqual((view,s),w.fixture_snapshot(c,x,(1,-1,0),"public-observation"))
            self.assertEqual(set(view),{"frames","commands","goal"})
            self.assertEqual(len(view["frames"]),4)
            self.assertEqual(view["commands"],[1,-1,0])
            self.assertEqual(view["goal"],320)
            for frame in view["frames"]:
                self.assertEqual(set(frame),set(w.FIELDS))
                for value in frame.values():
                    self.assertEqual(set(value),{"value","present"})
                    self.assertIs(type(value["present"]),bool)
                    self.assertEqual(value["value"] is None,not value["present"])
                    if missing in (0,100): self.assertEqual(value["present"],missing==0)
            for forbidden in ("gain","delay","queue","seed","family","split","outcome","collision"):
                self.assertNotIn(forbidden,json.dumps(view))
        with self.assertRaises(ValueError):
            w.fixture_snapshot(w.Config(1,0,100,10,20),w.State(0,50,()),(0,0,0),"collision")
    def test_06_invalid_transitions(self):
        c=w.Config(1,0,100,500,550)
        s=w.State(0,0,())
        for cfg,state,seq,noise in [
            (replace(c,delay=3),s,(0,0,0),(0,0,0)),
            (replace(c,delay=1),s,(0,0,0),(0,0,0)),
            (c,s,(0,0,2),(0,0,0)),
            (c,s,(True,0,0),(0,0,0)),
            (c,s,(0,0,0),(0,1,0)),
            (c,w.State(500,0,()),(0,0,0),(0,0,0)),
            (c,w.State(0,241,()),(0,0,0),(0,0,0)),
            (c,w.State(0,0,(),True),(0,0,0),(0,0,0))]:
            with self.assertRaises(ValueError): w.rollout(cfg,state,seq,noise)
            with self.assertRaises(ValueError): oracle(cfg,state,seq,noise)
    def test_07_scoring_and_coverage(self):
        c=w.Config(1,0,0,500,550);s=w.State(0,0,())
        rows=list(w.branches(c,s,"score",4).items())
        self.assertEqual(o.score(rows,4,(0,0,0)),{"utility_numerator_sum":12000,"utility_denominator":12000,"collisions":0,"draws":4,"covered":True})
        self.assertEqual(o.score(rows,4,None),{"utility_numerator_sum":-13200,"utility_denominator":12000,"collisions":0,"draws":4,"covered":False})
        self.assertEqual(o.privileged_choice(rows,4),(0,0,0))
        for bad in (rows[:-1],rows+[rows[0]]):
            with self.assertRaises(ValueError): o.score(bad,4,None)
        extra=(((2,0,0),0),rows[0][1])
        with self.assertRaises(ValueError): o.score(rows+[extra],4,None)
        with self.assertRaises(ValueError): o.score(rows,4,(True,0,0))
        # All choices collide: privileged selection abstains, not zero action.
        blocked=list(w.branches(w.Config(1,0,100,10,20),w.State(0,240,()),"blocked",2).items())
        self.assertIsNone(o.privileged_choice(blocked,2))
    def test_08_independence_and_corruption_detection(self):
        tree=ast.parse(Path(o.__file__).read_text(encoding="utf-8"))
        imports=[node for node in ast.walk(tree) if isinstance(node,(ast.Import,ast.ImportFrom))]
        self.assertEqual(len(imports),1)
        self.assertEqual(imports[0].module,"itertools")
        c=w.Config(1,0,120,500,550);s=w.State(0,0,())
        with self.assertRaises(AssertionError):
            check(c,s,(1,1,0),(0,0,0),(((40,40,False),(120,80,False),(200,80,False)),2561,0))

if __name__=="__main__":
    unittest.main(verbosity=2)
