import copy
import unittest
import data as dev
import dataset as d
import model as b
import pilot_model as p
import risk
import compute as c
import fit
import peu_supervised as s
class Efficiency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.sha,cls.bundles=dev.build()
        cls.groups=dev.training(cls.raw,cls.sha,cls.bundles)
        cls.view=dev.open_bundle(cls.raw,cls.sha,cls.bundles,"assessment","views")[0]["view"]
        cls.small=[next(g for g in cls.groups if g["family"]==f) for f in sorted({g["family"] for g in cls.groups})[:3]]
        cls.a,cls.receipt=fit.fit("A-001",cls.small,0)
    def test_01_exposure_and_reserve(self):
        plan=dev.plan();ids={g["family"] for rows in plan.values() for g in rows}
        self.assertEqual(len(ids),36)
        self.assertFalse(ids&set().union(*map(set,dev.exposures().values())))
        unused={g["family"] for g in d.allocation() if g["split"]=="unused"}
        self.assertEqual(len([g for p in dev.PHASES[1:] for g in plan[p]]),24)
        self.assertTrue(all(g["family"] in unused for p in dev.PHASES[1:] for g in plan[p]))
        with self.assertRaises(ValueError):dev.open_bundle(self.raw,self.sha,self.bundles,"shifted","views")
        bad=dict(self.bundles);bad["assessment.views"]+=b" "
        with self.assertRaises(ValueError):dev.open_bundle(self.raw,self.sha,bad,"assessment","views")
    def test_02_seed0_fit_and_risk_parity(self):
        core,_=p.fit("A-001","compact",self.small,0)
        self.assertEqual(d.dump(core),d.dump(self.a["core"]))
        direct,_=fit.fit("B0",self.small,0)
        self.assertEqual(self.a["risk_heads"],direct["risk_heads"])
        self.assertEqual(c.probabilities(self.a,self.view),risk.probabilities(self.a,self.view))
    def test_03_exact_across_seeds_and_views(self):
        for seed in range(5):
            a=copy.deepcopy(self.a);a["seed"]=seed;a["core"]["seed"]=seed
            for v in dev.open_bundle(self.raw,self.sha,self.bundles,"selection","views")[:3]:
                x,m=c.predict(a,v["view"],{"slope":1.,"offset":1.},"reference")
                y,n=c.predict(a,v["view"],{"slope":1.,"offset":1.},"pooled")
                self.assertEqual(d.dump(x),d.dump(y))
                self.assertLessEqual(n["active_transitions"],m["active_transitions"])
                self.assertEqual(n["active_transitions"],c.transition_counts(y["raw"])[1])
    def test_04_analytic_counts_and_absorption(self):
        a=copy.deepcopy(self.a)
        for member in a["core"]["members"]:
            member["transition"]=[[0.]*108 for _ in range(3)];member["residuals"]=[[[0.,0.,0.] for _ in range(64)] for _ in range(3)]
        _,m=c.cached_core(a,self.view)
        self.assertEqual((m["reference_active_transitions"],m["active_transitions"]),(2592,1248))
        for member in a["core"]["members"]:member["transition"][2][0]=1.
        x,m=c.cached_core(a,self.view)
        self.assertEqual((m["reference_active_transitions"],m["active_transitions"]),(864,96))
        self.assertEqual(d.dump(x),d.dump(p.predict(a["core"],self.view)))
    def test_05_context_fallback_and_admission(self):
        a=copy.deepcopy(self.a);z=c.context(b.encode(self.view))
        for m in a["contexts"]:m[z]=[None,None,None]
        x,_=c.cached_core(a,self.view,"pooled");y,m=c.cached_core(a,self.view,"context")
        self.assertEqual(d.dump(x),d.dump(y));self.assertEqual(m["fallback_member_steps"],15)
        self.assertEqual(len(s.admit(a)),64)
        bad=copy.deepcopy(a);bad["contexts"][0][z][0]=[]
        with self.assertRaises(ValueError):s.admit(bad)
        self.assertTrue(all(r["fallback"] or (r["rows"]>=64 and r["families"]>=2) for member in self.receipt["context_support"] for rows in member.values() for r in rows))
    def test_06_isolated_deadline(self):
        self.assertTrue(s.__file__.endswith('/efficiency/peu_supervised.py'))
        self.assertEqual(s.launch("hang",deadline_ms=100)["status"],"timeout")
        result=s.launch("pooled",self.a,self.view)
        self.assertEqual(result["status"],"ok")
        x,_=c.predict(self.a,self.view,None,"pooled")
        self.assertEqual(d.dump(result["result"]["prediction"]),d.dump(x))
        self.assertLessEqual(result["decision_ns"],100_000_000)
if __name__=="__main__":unittest.main(verbosity=2)
