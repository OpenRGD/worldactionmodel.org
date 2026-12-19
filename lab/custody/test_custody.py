"""Public fixture tests only. Never log comparative model outcomes or label bytes."""
import copy
import os
import unittest
import dataset as d
import evaluator as e
import model
class CustodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.blobs=d.build()
        cls.sha=d.digest(cls.raw)
        cls.m=d.manifest(cls.raw,cls.sha)
        cls.views=d.read_bundle(cls.m,"iid.views",cls.blobs["iid.views"])
        groups=d.train_export(cls.raw,cls.sha,cls.blobs)
        cls.artifacts={a:model.fit(a,groups,0) for a in model.ARMS}
    def test_01_allocation_generation_replay(self):
        plan=d.allocation()
        d.validate_allocation(plan)
        self.assertEqual(len(plan),400)
        self.assertEqual((self.raw,self.blobs),d.build())
        report=d.validate_dataset(self.raw,self.sha,self.blobs)
        self.assertEqual(report["counts"]["pairs"],216)
        print("PASS 400 allocation groups, 240 allocated, 160 reserved; public smoke 12 families, 24 snapshots, 1296 branch outcomes replayed")
        print("PUBLIC_OVERLAP_AUDIT "+d.dump(report["counts"]).decode()+" requires_review="+str(report["requires_review"]))
    def test_02_manifest_tamper_and_training_export(self):
        with self.assertRaises(ValueError):d.manifest(self.raw,"0"*64)
        with self.assertRaises(ValueError):d.read_bundle(self.m,"iid.labels",self.blobs["iid.labels"]+b" ")
        with self.assertRaises(ValueError):d.load(b'{"x":1,"x":2}')
        with self.assertRaises(ValueError):d.load(b'{"x":NaN}')
        only={k:v for k,v in self.blobs.items() if k in ("allocation","train.views","train.labels")}
        groups=d.train_export(self.raw,self.sha,only)
        self.assertEqual(len(groups),6)
        self.assertTrue(all(set(g)=={"view","rows","draws"} for g in groups))
        plan=d.allocation()
        forged=copy.deepcopy(plan);forged[1]["family"]=forged[0]["family"]
        with self.assertRaises(ValueError):d.validate_allocation(forged)
        labels=d.read_bundle(self.m,"iid.labels",self.blobs["iid.labels"])
        labels[0]["rows"][0]["u"]+=1
        with self.assertRaises(ValueError):d.validate_pair(plan,"iid",self.views,labels)
    def test_03_overlap_reflection_translation_and_near(self):
        v=copy.deepcopy(self.views[0]["view"])
        # Explicit fully observed fixture, translation and reflection preserve geometry.
        for f in v["frames"]:
            for name in d.world.FIELDS:
                f[name]={"value":10 if name not in ("relative_left","relative_right") else (30 if name=="relative_left" else 60),"present":True}
        v["goal"]=50;v["commands"]=[1,0,-1]
        r=copy.deepcopy(v);r["goal"]=-v["goal"]+100;r["commands"]=[-a for a in v["commands"]]
        for f,g in zip(v["frames"],r["frames"]):
            g["x"]["value"]=-f["x"]["value"]+100
            for name in ("v","relative_goal"):g[name]["value"]=-f[name]["value"]
            g["relative_left"]["value"]=-f["relative_right"]["value"];g["relative_right"]["value"]=-f["relative_left"]["value"]
        views={s:[] for s in d.SPLITS};views["train"]=[{"id":"a","view":v}];views["iid"]=[{"id":"b","view":r}]
        self.assertEqual(d.audit(views)["counts"]["exact_normalized"],1)
        r["frames"][0]["v"]["value"]+=5
        self.assertEqual(d.audit(views)["counts"]["near_normalized"],1)
        for vv in (v,r):
            for f in vv["frames"]:
                for k in f:f[k]={"value":None,"present":False}
        self.assertEqual(d.audit(views)["counts"]["low_information"],1)
    def test_04_artifact_allowlist(self):
        for a in self.artifacts.values():self.assertEqual(len(e.admit(a)),64)
        bad=copy.deepcopy(self.artifacts["B0"]);bad["secret"]="label"
        with self.assertRaises(ValueError):e.admit(bad)
        bad=copy.deepcopy(self.artifacts["A-001"]);bad["members"][0]["transition"][0].pop()
        with self.assertRaises(ValueError):e.admit(bad)
        bad=copy.deepcopy(self.artifacts["B1"]);bad["members"][0]["head"][0][0]=float("nan")
        with self.assertRaises(ValueError):e.admit(bad)
        bad=copy.deepcopy(self.artifacts["B2"]);bad["means"][0][1]=2
        with self.assertRaises(ValueError):e.admit(bad)
    def test_05_kernel_boundary(self):
        os.environ["WAM_PRIVATE_CANARY"]="public canary, not a real secret"
        try:r=e.launch("probe",{})
        finally:os.environ.pop("WAM_PRIVATE_CANARY",None)
        self.assertEqual(r["kind"],"ok")
        self.assertEqual(len(r["result"]),16)
        self.assertTrue(all(r["result"].values()),r["result"])
        print("PASS Linux isolation probes 16/16; Landlock ABI="+str(r["abi"]))
    def test_06_supervisor_timeout(self):
        self.assertEqual(e.launch("hang",{},timeout=.15),{"kind":"timeout"})
        self.assertEqual(e.launch("probe",{})["kind"],"ok")
        print("PASS external process timeout and clean subsequent worker")
    def test_07_isolated_complete_commit_and_score(self):
        outputs={}
        for arm,a in self.artifacts.items():
            for record in self.views:
                r=e.infer(a,record["view"])
                self.assertEqual(r["kind"],"ok")
                self.assertEqual(r["result"],d.load(d.dump(model.predict(a,record["view"]))))
                outputs[(arm,record["id"])]=r["result"]
        raw=e.make_commit(self.sha,"iid",self.views,self.artifacts,outputs);sha=d.digest(raw)
        opened=[]
        def labels():
            opened.append(True)
            return self.blobs["iid.labels"]
        args=(self.raw,self.sha,"iid",self.views,self.artifacts,outputs,labels)
        for bad,digest in ((raw,None),(raw+b" ",sha)):
            with self.assertRaises(ValueError):e.score_after_commit(bad,digest,*args)
        self.assertEqual(opened,[])
        changed=copy.deepcopy(outputs);changed.pop(next(iter(changed)))
        with self.assertRaises(ValueError):e.make_commit(self.sha,"iid",self.views,self.artifacts,changed)
        tampered=copy.deepcopy(outputs);k=next(iter(tampered));tampered[k]["scores"][0]["utility"]+=.01
        with self.assertRaises(ValueError):e.score_after_commit(raw,sha,self.raw,self.sha,"iid",self.views,self.artifacts,tampered,labels)
        self.assertEqual(opened,[])
        with self.assertRaises(ValueError):e.score_after_commit(raw,sha,*args[:-1],lambda:self.blobs["iid.labels"]+b" ")
        result=e.score_after_commit(raw,sha,*args)
        self.assertEqual(opened,[True]);self.assertEqual(len(result),24)
        self.assertTrue(all(r["score"]["draws"]==2 for r in result))
        print("PASS 24 isolated decisions, exact local commitment before label open, complete scoring mechanics; no comparative metrics emitted")
if __name__=="__main__":unittest.main(verbosity=2)
