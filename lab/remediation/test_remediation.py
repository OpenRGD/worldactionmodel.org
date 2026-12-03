import copy
import unittest
import development as dev
import dataset as d
import model as b
import risk
import diagnostics as diag
import supervised as s
class Remediation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.sha,cls.bundles=dev.build()
        cls.groups=dev.training(cls.raw,cls.sha,cls.bundles)
        cls.view=dev.open_bundle(cls.raw,cls.sha,cls.bundles,"selection","views")[0]["view"]
    def test_01_exposure_and_scope(self):
        plan=dev.plan();ids={g["family"] for rows in plan.values() for g in rows}
        self.assertEqual(len(ids),30)
        self.assertFalse(ids&set().union(*map(set,dev.exposures().values())))
        self.assertEqual(len(self.groups),24)
        with self.assertRaises(ValueError):dev.open_bundle(self.raw,self.sha,self.bundles,"iid","views")
        bad=dict(self.bundles);bad["assessment.labels"]+=b" "
        with self.assertRaises(ValueError):dev.open_bundle(self.raw,self.sha,bad,"assessment","labels")
    def test_02_risk_basis_and_monotone(self):
        h=b.encode(self.view)
        self.assertEqual(len(risk.features(h,(1,0,-1),"compact")),99+risk.EXTRA_CONTEXT)
        self.assertEqual(len(risk.features(h,(1,0,-1),"enriched")),139+risk.EXTRA_CONTEXT)
        pairs=[(.1,0),(.2,0),(.8,1),(.9,1)]
        c=risk.fit_calibration(pairs)
        self.assertTrue(all(risk.calibrated(x,c)<risk.calibrated(y,c) for (x,y) in zip((.1,.2,.3),(.2,.3,.4))))
        self.assertLessEqual(diag.brier((risk.calibrated(q,c),y) for q,y in pairs),diag.brier(pairs))
    def test_03_discrimination_and_abstention_gate(self):
        labels=[];records=[]
        for i in range(6):
            rows=[{"seq":list(seq),"draw":0,"hit":int(j>=14),"u":1500} for j,seq in enumerate(b.SEQS)]
            labels.append({"family":str(i),"metadata":{"stratum":("benign","delayed","missingness")[i%3]},"draws":1,"rows":rows})
            raw={"scores":[{"seq":list(seq),"utility":.5,"collision":.9} for seq in b.SEQS]}
            records.append({"status":"ok","result":{"prediction":{"raw":raw,"head":[.05]*14+[.95]*13,"calibrated":[.05]*14+[.95]*13}}})
        m=diag.report(labels,records,.5)
        self.assertEqual(m["concordance"],1.)
        self.assertTrue(all(diag.gates(m,False,30,True).values()))
        for r in records:r["result"]["prediction"]["calibrated"]=[.2]*27
        m=diag.report(labels,records,.5)
        self.assertEqual(m["coverage"],0)
        self.assertEqual(m["concordance"],.5)
        self.assertFalse(diag.gates(m,False,30,True)["coverage_overall"])
        self.assertFalse(diag.gates(m,False,30,True)["discrimination"])
        self.assertIsNone(m["conditional_collision"])
    def test_04_isolated_risk_and_timeout(self):
        small=[next(g for g in self.groups if g["family"]==f) for f in sorted({g["family"] for g in self.groups})[:3]]
        a,_=risk.fit("B0","compact",small)
        self.assertEqual(len(s.admit(a)),64)
        bad=copy.deepcopy(a);bad["risk_heads"][0].pop()
        with self.assertRaises(ValueError):s.admit(bad)
        self.assertEqual(s.launch("hang",deadline_ms=100)["status"],"timeout")
        out=s.launch("infer",a,self.view,{"slope":1.,"offset":0.})
        self.assertEqual(out["status"],"ok")
        self.assertEqual(out["result"]["prediction"]["choice"],risk.predict(a,self.view,{"slope":1.,"offset":0.})["choice"])
        self.assertLessEqual(out["decision_ns"],100_000_000)
if __name__=="__main__":unittest.main(verbosity=2)
