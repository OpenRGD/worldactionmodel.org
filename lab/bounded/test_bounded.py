import copy,io,random,unittest
from array import array
import btr_fixture as fx
import dataset as d
import fit as dense
import compute as c
import btr_training as t
import btr_resident as r
import btr_wire as wire
class Bounded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups,cls.views=fx.replay()
        cls.small=[next(g for g in cls.groups if g["family"]==f) for f in sorted({g["family"] for g in cls.groups})[:3]]
        cls.a,_=dense.fit("B0",cls.small,0)
    def test_01_exposure_and_store(self):
        self.assertEqual(len(fx.BLOBS),66)
        inv=fx.verify();self.assertEqual(inv["excluded_union_count"],122);self.assertEqual(inv["remaining_upper_bound"],278)
        with t.Store() as st:
            for g in self.small:st.add(g)
            st.finish();self.assertEqual(st.bytes,st.rows*95)
            import pilot_model as p
            fam=p.prepare(self.small)
            for key,rows in fam.items():self.assertEqual(list(st.rows_for([key])),rows)
            self.assertEqual(list(t.boot(st,sorted(fam),17)),p.boot(fam,sorted(fam),17))
    def test_02_caps_and_truncation(self):
        with t.Store() as st:
            bad=copy.deepcopy(self.small[0]);bad["draws"]=33
            with self.assertRaises(ValueError):st.add(bad)
            bad=copy.deepcopy(self.small[0]);bad["rows"][1]=bad["rows"][0]
            with self.assertRaises(ValueError):st.add(bad)
            with self.assertRaises(ValueError):st.order(t.MAX_INDEX+1)
            st.add(self.small[0]);st.file.flush();st.file.truncate(0)
            with self.assertRaises(ValueError):st.get(0)
    def test_03_exact_shuffle(self):
        a=list(range(1000));b=array("I",a);x=random.Random(23);y=random.Random(23)
        for _ in range(8):
            x.shuffle(a);y.shuffle(b);self.assertEqual(a,list(b))
    def test_04_seed_and_fold_parity(self):
        for seed in range(5):
            for arm in ("A-001","B0"):
                expected,fold=dense.fit(arm,self.small,seed)
                with t.Store() as st:
                    for g in self.small:st.add(g)
                    a,receipt=t.fit(st,arm,seed)
                    self.assertEqual(d.dump(a),d.dump(expected));self.assertEqual(receipt,fold)
                    self.assertLessEqual(st.index_bytes,3*st.rows*4)
                    self.assertEqual(st.metrics()["active_feature_rows_per_update"],1)
                    if arm=="A-001":self.assertLess(st.residual_evals,receipt["oof_rows"])
    def test_05_frame_bounds(self):
        self.assertEqual(wire.read(io.BytesIO(wire.frame(b"{}"))),b"{}")
        for bad in (b"\0",b"\0\0\0\0",(wire.LIMIT+1).to_bytes(4,"big"),b"\0\0\0\x05{}"):
            with self.assertRaises(ValueError):wire.read(io.BytesIO(bad))
        with self.assertRaises(ValueError):wire.frame(b"")
    def test_06_resident_repeat_and_binding(self):
        cal={"slope":1.,"offset":0.}
        with r.Resident(self.a,"direct",cal) as session:
            refs=[]
            for v in (self.views[0],self.views[1],self.views[0]):
                result=session.decide(v)
                self.assertEqual(result["status"],"ok")
                pred=d.dump(result["result"]["prediction"]);refs.append(pred)
                self.assertEqual(pred,d.dump(c.predict(self.a,v,cal,"direct")[0]))
                self.assertLessEqual(result["decision_ns"],100_000_000)
            self.assertEqual(refs[0],refs[2]);self.assertEqual(session.ordinal,3)
        self.assertTrue(session.summary()["reaped"])
        with self.assertRaises(Exception):r.Resident(self.a,"direct",expected_sha="0"*64)
    def test_07_fatal_failures_and_recovery(self):
        for probe,expected in (("hang","timeout"),("stale","invalid"),("oversize","invalid"),("truncated","invalid")):
            with self.subTest(probe=probe):
                with r.Resident(self.a,"direct",probe=probe) as s:
                    self.assertEqual(s.decide(self.views[0])["status"],"ok")
                    self.assertEqual(s.decide(self.views[1])["status"],expected)
                    self.assertTrue(s.dead);self.assertIsNotNone(s.proc.poll())
                    with self.assertRaises(RuntimeError):s.decide(self.views[0])
        with r.Resident(self.a,"direct") as s:
            self.assertEqual(s.decide(self.views[0])["status"],"ok")
            self.assertEqual(s.decide(self.views[1],ordinal=1)["status"],"invalid")
        with r.Resident(self.a,"direct") as s:self.assertEqual(s.decide(self.views[0])["status"],"ok")
    def test_08_immutable_admission_and_session_cap(self):
        a=copy.deepcopy(self.a);cal={"slope":1.,"offset":0.}
        expected=d.dump(c.predict(a,self.views[0],cal,"direct")[0])
        with r.Resident(a,"direct",cal) as session:
            a["risk_heads"][0][0]+=100
            cal["offset"]=2.
            for _ in range(r.MAX_REQUESTS):
                result=session.decide(self.views[0])
                self.assertEqual(result["status"],"ok")
                self.assertEqual(d.dump(result["result"]["prediction"]),expected)
                self.assertEqual(result["actual_tx_bytes"],result["request_bytes"])
                self.assertEqual(result["actual_rx_bytes"],result["response_bytes"])
            with self.assertRaises(RuntimeError):session.decide(self.views[0])
            self.assertTrue(session.dead)
        m=session.summary()
        self.assertEqual(m["actual_tx_bytes"],m["init_bytes"]+m["request_bytes"])
        self.assertEqual(m["actual_rx_bytes"],m["init_response_bytes"]+m["response_bytes"])
        self.assertTrue(m["reaped"])
    def test_09_local_caps(self):
        self.assertEqual(t.MAX_ROWS*t.RECORD.size,196992000)
        self.assertLessEqual(t.MAX_ROWS*t.RECORD.size,t.MAX_SPOOL)
        self.assertEqual(t.MAX_INDEX*4,24883200)
        self.assertEqual(r.MAX_REQUESTS,24)
        self.assertEqual(wire.LIMIT,2*1024**2)
if __name__=="__main__":unittest.main(verbosity=2)
