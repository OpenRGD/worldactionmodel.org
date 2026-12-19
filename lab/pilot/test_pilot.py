import copy
import unittest
import pilot_data as data
import dataset as d
import pilot_model as p
import model as b
import metrics
import supervisor as s
class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.sha,cls.bundles=data.build()
        cls.groups=data.training(cls.raw,cls.sha,cls.bundles)
        cls.view=data.open_bundle(cls.raw,cls.sha,cls.bundles,"selection","views")[0]["view"]
    def test_01_family_and_scope(self):
        plan=data.plan();self.assertEqual([len(plan[k]) for k in data.PHASES],[12,6,6,6])
        self.assertEqual(len({x["family"] for group in plan.values() for x in group}),30)
        self.assertEqual(len(self.groups),24)
        self.assertEqual(set(self.bundles),{k+"."+kind for k in data.PHASES for kind in ("views","labels")})
        with self.assertRaises(ValueError):data.record({"split":"iid"},0)
        with self.assertRaises(ValueError):data.open_bundle(self.raw,self.sha,self.bundles,"shifted","views")
        bad=dict(self.bundles);bad["selection.views"]+=b" "
        with self.assertRaises(ValueError):data.open_bundle(self.raw,self.sha,bad,"selection","views")
    def test_02_capacity_and_prefix(self):
        h=b.encode(self.view);seq=(1,-1,0)
        self.assertEqual(len(p.direct(h,seq,"compact")),99)
        self.assertEqual(len(p.direct(h,seq,"enriched")),139)
        self.assertEqual(len(p.trans(h,seq[:1],0,None,"enriched")),148)
        self.assertEqual(p.trans(h,seq[:1],0,None,"enriched"),p.trans(h,(1,0,1)[:1],0,None,"enriched"))
    def test_03_oof_disjoint_and_artifact(self):
        # Three small family groups suffice for conformance, not the pilot fit.
        groups=[next(g for g in self.groups if g["family"]==f) for f in sorted({g["family"] for g in self.groups})[:3]]
        a,r=p.fit("B1","compact",groups)
        self.assertEqual(r["fold_counts"],[1,1,1])
        self.assertEqual(r["oof_rows"],5*3*27*4)
        self.assertEqual(len(r["fold_receipts"]),15)
        self.assertTrue(all(x["overlap"]==0 and x["train_families"]==2 and x["held_families"]==1 for x in r["fold_receipts"]))
        self.assertEqual(len(s.admit(a)),64)
        self.assertEqual(len(p.predict(a,self.view)["scores"]),27)
        bad=copy.deepcopy(a);bad["members"][0]["head"][0].pop()
        with self.assertRaises(ValueError):s.admit(bad)
    def test_04_calibration_and_brier(self):
        rows=[({"collision":.05},{"hit":1}),({"collision":.95},{"hit":0}),({"collision":1.},{"hit":1})]
        table,counts=metrics.fit_calibration(rows,.2)
        s.valid_table(table);self.assertEqual(sum(counts),3);self.assertEqual(counts[9],2)
        self.assertEqual(metrics.reliability([(0.,0),(1.,1)])[9]["n"],1)
        self.assertEqual(p.bin_index(1.),9)
        with self.assertRaises(ValueError):metrics.fit_calibration([],0.)
    def test_05_external_timeout_output_and_recovery(self):
        self.assertEqual(s.launch("hang",{},deadline_ms=100)["status"],"timeout")
        self.assertEqual(s.launch("oversize",{},deadline_ms=1000)["status"],"invalid")
        a,_=p.fit("B2","compact",self.groups)
        result=s.decision(a,self.view)
        self.assertEqual(result["status"],"ok")
        self.assertEqual(result["result"]["choice"],p.predict(a,self.view)["choice"])
        self.assertLessEqual(result["decision_ns"],100_000_000)
    def test_06_selection_no_assessment_refit(self):
        def trial(v,u,c,to=0):return {"variant":v,"selection":{"raw_decision":{"utility":u,"collision":c},"timeouts":to,"invalid":0}}
        a=trial("compact",.2,.01);x=trial("enriched",.8,.2)
        self.assertEqual(metrics.choose_trial([a,x]),(a,True))
        self.assertEqual(metrics.choose_trial([a,trial("enriched",.2,.01)]),(a,True))
        self.assertFalse(metrics.choose_trial([trial("compact",.2,.2),x])[1])
if __name__=="__main__":unittest.main(verbosity=2)
