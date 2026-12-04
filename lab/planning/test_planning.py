import unittest
from unittest.mock import patch
from contextlib import ExitStack
import exposure as x
import precision as p
import resources as r
class Planning(unittest.TestCase):
    def test_01_metadata_only_exposure(self):
        # Even accidental generation, replay, or fitting is not needed to inspect plan metadata.
        with ExitStack() as stack:
            for module,names in ((x.d,("snapshot","build")),(x.vp,("record","build")),(x.prd,("build","audit")),(x.peu,("build","audit")),(x.d.world,("fixture_snapshot","rollout","branches")),(x.d.oracle,("evaluate",))):
                for name in names:stack.enter_context(patch.object(module,name,side_effect=AssertionError("generation forbidden")))
            inv=x.inventory()
            self.assertEqual(inv,x.inventory())
        self.assertEqual(inv["generated_counts"],{"DC-001":12,"VP-001":30,"PRD-001":30,"PEU-001":36})
        self.assertEqual(inv["generated_union_count"],102)
        self.assertEqual(inv["excluded_union_count"],122)
        self.assertEqual(inv["remaining_upper_bound"],278)
        self.assertEqual(inv["remaining_original_split"],{"train":82,"validation":4,"iid":33,"shifted":33,"unused":126})
        self.assertEqual(inv["public_geometry_identities"],inv["excluded_union_count"]+inv["remaining_upper_bound"])
        self.assertFalse(inv["new_allocation"])
        self.assertEqual(x.verify_sources(),59)
    def test_02_exposure_reasons(self):
        inv=x.inventory()
        for g,reasons in inv["excluded_with_reasons"].items():
            self.assertTrue(reasons)
            self.assertEqual(len(reasons),len(set(reasons)))
        self.assertEqual(inv["hand_proxy_count"],13)
        self.assertEqual(inv["smoke_proxy_count"],15)
        self.assertTrue(any("Independent" in z for z in inv["known_limitations"]))
    def test_03_informativeness_count_exact(self):
        self.assertEqual(p.informative_probability((2,2,2),(1,1,1)),1.)
        self.assertEqual(p.informative_probability((5,5,5),(1,0,0)),0.)
        self.assertAlmostEqual(p.informative_probability((2,2,2),(.5,.5,.5)),7/64)
        self.assertLess(p.informative_probability((6,6,6),(.2,)*3),p.informative_probability((10,10,10),(.2,)*3))
        self.assertEqual(p.strata_counts(40),(14,13,13))
    def test_04_scored_attempts_and_missing(self):
        rows={seed:[(("selected",.4,.25),("timeout",)),(("abstain",),("selected",.2,0.))] for seed in p.SEEDS}
        u,c=p.family_pair(rows)
        self.assertAlmostEqual(u,.1);self.assertAlmostEqual(c,.125)
        self.assertEqual(p.score_fixture("crash"),(-1.1,0.,0))
        bad=dict(rows);bad.pop(4)
        with self.assertRaises(ValueError):p.family_pair(bad)
        with self.assertRaises(ValueError):p.score_fixture("missing")
    def test_05_exact_bootstrap_and_weights(self):
        # Unequal stratum sizes; constant within strata, equal family rather than equal stratum weight.
        groups={"benign":[(.12,.0)]*2,"delayed":[(.0,.0)],"missingness":[(.0,.0)]}
        out=p.bootstrap(groups)
        self.assertAlmostEqual(out["utility"][0],.06)
        self.assertAlmostEqual(out["utility"][1],.06)
        self.assertEqual(out["collision"],(0.,0.))
        self.assertEqual(out["resamples"],10000)
        self.assertEqual(p.nearest(list(range(1,101)),.025),3)
        self.assertEqual(p.nearest(list(range(1,101)),.975),98)
    def test_06_directional_guards(self):
        a={"utility":(.05,.06),"collision":(-.01,.01)}
        self.assertTrue(p.conditional_rules(a)["joint_A"])
        self.assertFalse(p.conditional_rules(a)["joint_B"])
        self.assertFalse(p.conditional_rules(a,a_resource=False)["joint_A"])
        self.assertFalse(p.conditional_rules(a,a_brier=False)["joint_A"])
        self.assertFalse(p.conditional_rules(a,coverage=False)["joint_A"])
        self.assertFalse(p.conditional_rules(a,valid=False)["joint_A"])
        b={"utility":(-.03,.049),"collision":(-.01,.02)}
        self.assertTrue(p.conditional_rules(b,a_resource=False)["joint_B"])
        self.assertFalse(p.conditional_rules(b,b_resource=False)["joint_B"])
        self.assertFalse(p.conditional_rules({"utility":(-.01,.05),"collision":(-.01,.02)})["joint_B"])
        self.assertFalse(p.conditional_rules({"utility":(-.01,.049),"collision":(-.011,.02)})["joint_B"])
    def test_07_planning_determinism(self):
        a=p.simulate(12,p.SCENARIOS[1],1,reps=4,inner=32)
        self.assertEqual(a,p.simulate(12,p.SCENARIOS[1],1,reps=4,inner=32))
        self.assertTrue(a["not_empirical_power"])
        self.assertTrue(all(x["fraction"]<=1 and 0<=x["wilson_mc_95"][0]<=x["wilson_mc_95"][1]<=1 for x in a["conditional_rule_fractions"].values()))
        self.assertEqual(p.indicative_n(.16,.05),81)
    def test_08_capacity_and_resource_counts(self):
        inv=x.inventory();z=r.report(inv)
        self.assertEqual(z["volume_scenarios"][0]["total_branch_rows"],8294400)
        self.assertEqual(z["train_scale_vs_PEU"],800)
        self.assertEqual(z["one_trial_seed_row_updates"]["A_transition"],373248000)
        self.assertEqual(z["decision_calls"],72400)
        self.assertEqual(z["design"]["max_new_development_if_all_240_fresh"],38)
        self.assertEqual([a["all_fresh_240_count_slack"] for a in z["design"]["options"]],[2,-28,-46])
        self.assertTrue(all(not a["assigned"] for a in z["design"]["options"]))
        self.assertFalse(z["full_scale_qualified"])
if __name__=="__main__":unittest.main(verbosity=2)
