import ctypes as ct,copy,unittest
import swr_fixture as fx
import dataset as d
import dfp_native as native
import dfp_compute as packed
import dnk_run as numerical
import swr_load as load
import swr_budget as budget
import btr_training as btr
import swr_run as run
class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        numerical.cap();cls.groups,cls.views=fx.replay()
        q=native.build();path,sha,_=q.__enter__();cls.addClassCleanup(q.__exit__,None,None,None);cls.kernel=native.Kernel(path,sha)
    def test_01_exposure_and_capacity(self):
        inv=fx.verify()
        self.assertEqual(len(fx.BLOBS),104)
        self.assertEqual((inv["generated_union_count"],inv["excluded_union_count"],inv["remaining_upper_bound"]),(102,122,278))
        self.assertEqual(load.counts(2400)["spool_bytes"],196992000)
        self.assertEqual(load.counts(2400)["max_index_entries"],6220800)
        self.assertEqual(sum(load.counts(2400)["table_bytes"].values()),113529600)
        with self.assertRaises(ValueError):load.counts(2401)
    def test_02_abstract_address_binding(self):
        with packed.Store(self.kernel) as s,load.LoadStore(self.kernel) as q:
            load.fill_source(s,self.groups);q.populate(s,24)
            for i in (0,107,108,863,864,q.rows-1):
                old=load.collapse(i,"direct",24)
                self.assertEqual(q.get(i),s.get(old))
            with self.assertRaises(ValueError):q.add(self.groups[0])
            with self.assertRaises(ValueError):q.populate(s,24)
            with self.assertRaises(ValueError):load.collapse(q.rows*3,"transition",24)
    def test_03_full_pass_parity_small(self):
        with packed.Store(self.kernel) as s,load.LoadStore(self.kernel) as q:
            load.fill_source(s,self.groups);q.populate(s,24);q.table("direct");q.table("risk")
            for kind in packed.KINDS:
                result=load.pass_pair(s,q,kind)
                self.assertTrue(result["exact"])
                self.assertEqual(result["updates"],q.rows*(3 if kind=="transition" else 1))
    def test_04_oof_probe_no_optimizer(self):
        original=btr.train
        with packed.Store(self.kernel) as s,load.LoadStore(self.kernel) as q:
            load.fill_source(s,self.groups);q.populate(s,24)
            m=load.oof_probe(q)
            self.assertEqual(m["oof_row_step_visits"],5*3*q.rows)
            self.assertEqual(m["stub_calls"],{"transition":20,"risk":5})
            self.assertEqual(m["optimizer_updates"],0);self.assertTrue(m["artifact_discarded"])
        self.assertIs(btr.train,original)
    def test_05_budget_denominators(self):
        def p(k,n):return {"kind":k,"slots":2400,"exact":True,"updates":n,"scattered":{"cpu_ns":n*1000},"shuffle_cpu_ns":n*100,"index_build_cpu_ns":n*40}
        scale={"slots":2400,"passes":[p("transition",6220800),p("direct",2073600),p("risk",2073600)],"table_cpu_ns":{"direct":1000000000,"risk":2000000000}}
        oof={"slots":2400,"optimizer_updates":0,"oof_row_step_visits":31104000,"cpu_ns":3000000000}
        aux={"historical_preprocess_cpu_ns":10000000,"compile_cpu_ns":100000000,"selection_abstract_cpu_ns":1000000000,"calibration_abstract_cpu_ns":2000000000,"abstract_pairs":241920,"no_scientific_scoring":True,"failure_cpu_ns":100000000,"recovery_cpu_ns":50000000,"ledger":{"kernel_parent_limits_applied":True,"all_reaped":True},"resident":[{"mode":m,"valid":48,"scheduled":48,"session_cpu_ns":[100000000,200000000]} for m in ("pooled","context","direct")]}
        z=budget.estimate(fx.verify(),scale,oof,aux)
        self.assertEqual(len(z["scenarios"]),10)
        a=z["scenarios"][0];self.assertAlmostEqual(a["per_trial_cpu_seconds"]["core_native"],373.248)
        self.assertAlmostEqual(a["per_trial_cpu_seconds"]["core_shuffle"],37.3248)
        self.assertAlmostEqual(a["per_trial_cpu_seconds"]["core_index_build"],3.73248)
        self.assertAlmostEqual(a["per_trial_cpu_seconds"]["selection_inference"],2.4)
        self.assertAlmostEqual(a["slack_cpu_seconds"],1800-a["conditional_total_cpu_seconds"])
        self.assertAlmostEqual(a["with_one_tested_timeout_and_recovery_cpu_seconds"],a["conditional_total_cpu_seconds"]+.15)
        self.assertTrue(all(not q["qualified"] for q in z["scenarios"]))
        self.assertFalse(z["freeze_ready"])
        bad=copy.deepcopy(aux);bad["resident"][0]["valid"]=47
        with self.assertRaises(ValueError):budget.estimate(fx.verify(),scale,oof,bad)
        bad=copy.deepcopy(aux);bad["ledger"]["kernel_parent_limits_applied"]=False
        with self.assertRaises(ValueError):budget.estimate(fx.verify(),scale,oof,bad)
        bad=copy.deepcopy(scale);bad["passes"][0]["exact"]=False
        with self.assertRaises(ValueError):budget.estimate(fx.verify(),bad,oof,aux)
    def test_06_abstract_math(self):
        q=run.abstract_processing()
        self.assertEqual(q["abstract_pairs"],241920)
        self.assertTrue(q["no_scientific_scoring"])
        self.assertGreater(q["calibration_abstract_cpu_ns"],0)
if __name__=="__main__":unittest.main(verbosity=2)
