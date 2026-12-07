"""Public fixture correctness tests, never a hypothesis comparison."""
import ast
import copy
import json
import unittest
from pathlib import Path
import model as m
from fixtures import data
from worker import percentile

class ComparatorConformance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups,cls.views=data()
        cls.artifacts={a:m.fit(a,cls.groups,0) for a in m.ARMS}
        cls.outputs={a:m.predict(x,cls.views[0]) for a,x in cls.artifacts.items()}
    def test_01_common_output_and_artifact(self):
        for arm,a in self.artifacts.items():
            self.assertEqual(len(a["members"]),0 if arm=="B2" else 5)
            self.assertEqual(m.predict(json.loads(m.dump(a)),self.views[0]),self.outputs[arm])
            out=self.outputs[arm]
            self.assertEqual(len(out["scores"]),27)
            self.assertEqual(out["choice"],m.choose(out["scores"]))
            self.assertTrue(all(-1.1<=r["utility"]<=1 and 0<=r["collision"]<=1 for r in out["scores"]))
            self.assertGreater(m.stats(a)["artifact_bytes"],0)
    def test_02_predictive_joint_samples_and_absorption(self):
        for row in self.outputs["A-001"]["scores"]:
            self.assertEqual(len(row["samples"]),32)
            for trace in row["samples"]:
                self.assertEqual(len(trace),3)
                for k,frame in enumerate(trace):
                    self.assertLessEqual(abs(frame[1]),1.)
                    if frame[2]:
                        self.assertEqual(frame[1],0.)
                        self.assertTrue(all(x==frame for x in trace[k:]))
            self.assertAlmostEqual(row["collision"],sum(x[-1][2] for x in row["samples"])/32)
            h=m.encode(self.views[0])
            self.assertAlmostEqual(row["utility"],sum(m.sample_utility(t,h,row["seq"]) for t in row["samples"])/32)
    def test_03_comparator_boundary(self):
        for r in self.outputs["B0"]["scores"]+self.outputs["B2"]["scores"]:
            self.assertNotIn("samples",r);self.assertNotIn("first_step",r)
        for r in self.outputs["B1"]["scores"]:
            self.assertEqual(len(r["first_step"]),5);self.assertNotIn("samples",r)
        self.assertEqual(m.predict(self.artifacts["B2"],self.views[0]),m.predict(self.artifacts["B2"],self.views[1]))
        self.assertTrue(any("head" in x and "transition" not in x for x in self.artifacts["B0"]["members"]))
        tree=ast.parse(Path(m.__file__).read_text())
        imported=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]+[a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names]
        self.assertFalse({"world","oracle","fixtures"}&set(imported))
    def test_04_no_privileged_view_fields_and_masks(self):
        for field in ("gain","delay","queue","family","seed","outcome","split","hidden"):
            v=copy.deepcopy(self.views[0]);v[field]=0
            for a in self.artifacts.values():
                with self.assertRaises(ValueError): m.predict(a,v)
        v=copy.deepcopy(self.views[0]);v["frames"][0]["x"]={"value":0,"present":False}
        with self.assertRaises(ValueError): m.encode(v)
        v["frames"][0]["x"]={"value":None,"present":False}
        h=m.encode(v);self.assertEqual(h[2:4],[0.,0.])
        v["frames"][0]["x"]={"value":0,"present":True}
        self.assertEqual(m.encode(v)[2:4],[0.,1.])
    def test_05_choice_and_negative_scores(self):
        rows=[{"seq":list(s),"utility":.4,"collision":.1} for s in m.SEQS]
        self.assertEqual(m.choose(rows),[-1,-1,-1])
        rows[0]["collision"]=.10001;self.assertEqual(m.choose(rows),[-1,-1,0])
        for r in rows:r["collision"]=.2
        self.assertIsNone(m.choose(rows))
        rows[0]["utility"]=float("nan")
        with self.assertRaises(ValueError): m.choose(rows)
        with self.assertRaises(ValueError): m.choose(rows[:-1])
    def test_06_prefix_and_training_coverage(self):
        h=m.encode(self.views[0])
        self.assertEqual(m.transition(h,(1,),0,None),m.transition(h,(1,0,-1)[:1],0,None))
        g=copy.deepcopy(self.groups);g[0]["rows"].pop()
        with self.assertRaises(ValueError):m.fit("B2",g,0)
        g=copy.deepcopy(self.groups);g[0]["rows"].append(g[0]["rows"][0])
        with self.assertRaises(ValueError):m.fit("B0",g,0)
    def test_07_deterministic_fit_and_accounting(self):
        self.assertEqual(m.dump(m.fit("B0",self.groups,0)),m.dump(self.artifacts["B0"]))
        self.assertNotEqual(m.dump(m.fit("B0",self.groups,1)),m.dump(self.artifacts["B0"]))
        self.assertEqual(m.stats(self.artifacts["A-001"])["residual_scalars"],5*64*3)
        self.assertEqual(m.stats(self.artifacts["B2"])["learned_scalars"],54)
        self.assertEqual(percentile(list(range(1,13)),.95),12)
        self.assertEqual(percentile(list(range(1,13)),.5),6)
    def test_08_direct_head_responds_to_history(self):
        a=self.artifacts["B0"];other=copy.deepcopy(self.views[0])
        other["goal"]+=600
        first=self.outputs["B0"]["scores"];second=m.predict(a,other)["scores"]
        self.assertTrue(any(abs(x["utility"]-y["utility"])>1e-8 for x,y in zip(first,second)))

if __name__=="__main__":unittest.main(verbosity=2)
