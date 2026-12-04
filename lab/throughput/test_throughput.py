import copy,random,unittest
import trq_fixture as fx
import dataset as d
import model as b
import btr_training as t
import trq_compute as c
import trq_ledger as l
import compute as peu
class Throughput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups,cls.views=fx.replay()
        cls.small=[next(g for g in cls.groups if g["family"]==f) for f in sorted({g["family"] for g in cls.groups})[:3]]
        with t.Store() as store:
            for g in cls.small:store.add(g)
            cls.a,_=t.fit(store,"B0",0)
    def test_01_exposure_and_mapping(self):
        self.assertEqual(len(fx.BLOBS),77)
        self.assertEqual(fx.verify()["remaining_upper_bound"],278)
        with t.Store() as old,c.Store() as new:
            for g in self.small:old.add(g);new.add(g)
            old.finish();new.finish()
            self.assertEqual(new.bytes,old.bytes)
            for i in range(old.rows):self.assertEqual(new.get(i),old.get(i))
            with self.assertRaises(ValueError):new.add(self.small[0])
    def test_02_cache_bounds_and_eviction(self):
        cache=c.Cache(entries=2,byte_cap=4096)
        for i in range(8):cache.get(("row",i),lambda:[1.,2.,3.])
        m=cache.metrics()
        self.assertEqual(m["entries_peak"],2);self.assertEqual(m["evictions"],6)
        self.assertLessEqual(m["logical_bytes_peak"],4096)
        self.assertEqual(cache.get(("row",7),lambda:[]),((1.,2.,3.),14.000001))
        self.assertEqual(cache.hits,1)
        tiny=c.Cache(entries=1,byte_cap=1)
        tiny.get((1,),lambda:[1.]);self.assertEqual(tiny.metrics()["entries_peak"],0)
    def test_03_feature_parity_and_key_isolation(self):
        with c.Store(entries=8) as st:
            for g in self.small:st.add(g)
            st.finish();rows=st.rows_for(sorted(st.spans))
            for kind in ("transition","direct","risk"):
                n=len(rows)*(3 if kind=="transition" else 1)
                for i in (0,1,2,3,7,n-1,0):
                    x,y=t.feature(rows,i,kind);nx,ny,den=c.cached_feature(st,rows,i,kind)
                    self.assertEqual((tuple(x),tuple(y),1e-6+b.dot(x,x)),(nx,tuple(ny),den))
            self.assertGreater(st.cache.hits,0)
            self.assertLessEqual(st.cache.peak_entries,8)
    def test_04_exact_five_seed_fit(self):
        for seed in range(5):
            for arm in ("A-001","B0"):
                with t.Store() as old,c.Store() as new:
                    for g in self.small:old.add(g);new.add(g)
                    expected,fold=t.fit(old,arm,seed);a,receipt=c.fit(new,arm,seed)
                    self.assertEqual(d.dump(a),d.dump(expected));self.assertEqual(receipt,fold)
                    self.assertGreater(new.cache.hits,0);self.assertLessEqual(new.cache.peak,c.MAX_BYTES)
        self.assertIsNot(t.train,c.train)
    def test_05_adapter_restored_on_error(self):
        previous=t.train
        with self.assertRaises(ValueError):
            with c.exact_adapter():raise ValueError("fixture error")
        self.assertIs(t.train,previous)
    def test_06_reservation_denial(self):
        for kw in ({"byte_cap":1},{"cpu_cap":1},{"session_cap":0},{"as_cap":1}):
            x=l.Ledger(**kw)
            with self.assertRaises(RuntimeError):x.reserve(1)
            self.assertEqual(x.denials,1);self.assertEqual(x.sessions,0)
        x=l.Ledger();token=x.reserve(1)
        with self.assertRaises(RuntimeError):x.reserve(1)
        with self.assertRaises(RuntimeError):x.settle(dict(token),None,status="invalid")
        x.settle(token,None,status="init_failure")
        self.assertEqual(x.summary()["imputed_bytes"],token["bytes"])
    def test_07_real_timeout_and_recovery(self):
        x=l.Ledger();rows,rec=x.run(self.a,"direct",None,self.views[:3],probe="hang")
        self.assertEqual([q["status"] for q in rows],["ok","timeout","unavailable"])
        self.assertGreater(rec["child_cpu_ns"],0);self.assertTrue(rec["session_metrics"]["reaped"])
        self.assertGreater(rec["actual_bytes"],0)
        new,good=x.run(self.a,"direct",None,[self.views[3]],reference=lambda v,p:d.dump(p)==d.dump(peu.predict(self.a,v,None,"direct")[0]))
        self.assertEqual(new[0]["status"],"ok")
        m=x.summary();self.assertEqual(m["sessions"],2)
        self.assertEqual(m["charged_bytes"],rec["charged_bytes"]+good["charged_bytes"]);self.assertTrue(m["all_reaped"])
        self.assertFalse(m["full_qualification"])
    def test_08_failed_admission_charge(self):
        x=l.Ledger();rows,rec=x.run(self.a,"direct",None,self.views[:2],expected_sha="0"*64)
        self.assertEqual([q["status"] for q in rows],["unavailable"]*2)
        self.assertTrue(rec["imputed"]);self.assertEqual(rec["charged_bytes"],rec["reserved_bytes"])
        self.assertGreater(rec["child_cpu_ns"],0)
        self.assertIsNone(x.active)
        self.assertEqual(rec["status"],"init_or_session_failure")
        self.assertTrue(x.summary()["all_reaped"])
        with self.assertRaises(ValueError):l.Ledger(byte_cap=l.MAX_PIPE_BYTES+1)
    def test_09_cache_off_numeric_parity(self):
        with t.Store() as old,c.Store(entries=0) as new:
            for g in self.small:old.add(g);new.add(g)
            old.finish();new.finish()
            a=old.rows_for(sorted(old.spans));q=new.rows_for(sorted(new.spans))
            for kind in ("transition","direct","risk"):
                self.assertEqual(d.dump(t.train(old,a,kind,31)),d.dump(c.train(new,q,kind,31)))
            self.assertEqual(new.cache.hits,0)
            self.assertEqual(new.cache.peak_entries,0)
if __name__=="__main__":unittest.main(verbosity=2)
