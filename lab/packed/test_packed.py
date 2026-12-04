import ctypes as ct,random,struct,unittest
from array import array
import dfp_fixture as fx
import dataset as d
import model as b
import btr_training as t
import trq_run as rep
import dnk_native as dnk
import dnk_compute as old
import dfp_native as native
import dfp_compute as opt
import dfp_run as run
class Packed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run.prior.cap()
        a=dnk.build();dp,ds,_=a.__enter__();cls.addClassCleanup(a.__exit__,None,None,None)
        q=native.build();pp,ps,_=q.__enter__();cls.addClassCleanup(q.__exit__,None,None,None)
        cls.dk=dnk.Kernel(dp,ds);cls.pk=native.Kernel(pp,ps)
        cls.groups,cls.views=fx.replay()
        cls.small=[next(g for g in cls.groups if g["family"]==f) for f in sorted({g["family"] for g in cls.groups})[:3]]
    def test_01_exposure(self):
        self.assertEqual(len(fx.BLOBS),94)
        self.assertEqual(fx.verify()["remaining_upper_bound"],278)
    def test_02_every_feature(self):
        self.assertEqual(run.feature_parity(self.groups,self.pk)["exact_rows"],12960)
    def test_03_physical_shuffle_and_repeats(self):
        with opt.Store(self.pk) as s:
            for g in self.small:s.add(g)
            s.finish()
            keys=sorted(s.spans);rows=t.boot(s,keys,17)
            for kind in opt.KINDS:
                stride=3 if kind=="transition" else 1
                base=[i for start,n in rows.spans for i in range(start*stride,(start+n)*stride)]
                for factor in (1,4):
                    order=opt.physical_order(s,rep.Repeated(rows,factor),kind)
                    self.assertEqual(list(order),base*factor)
                    mapped=base*factor
                    logical=array("I",range(len(order)));rng1=random.Random(23);rng2=random.Random(23)
                    for _ in range(4):
                        rng1.shuffle(logical);rng2.shuffle(order)
                        self.assertEqual(list(order),[mapped[i] for i in logical])
            with self.assertRaises(ValueError):opt.physical_order(s,rep.Repeated(rows,t.MAX_INDEX+1),"transition")
    def test_04_reject_bounds_and_closed_buffer(self):
        with opt.Store(self.pk) as s:
            for g in self.small:s.add(g)
            s.finish()
            with self.assertRaises(ValueError):self.pk.row(s,"transition",s.rows*3)
            with self.assertRaises(ValueError):self.pk.row(s,"risk",-1)
            with self.assertRaises(ValueError):
                with native.borrow(s.mapping,s.bytes+1,True):pass
            w=(ct.c_double*108*3)() # wrong shape (three arrays, not flat)
            with self.assertRaises(ValueError):self.pk.epoch(s,"transition",array("I",[0]),w,.35)
            flat=(ct.c_double*324)()
            with self.assertRaises(ValueError):self.pk.epoch(s,"transition",array("I",[0,s.rows*3]),flat,.35)
            self.assertLessEqual(s.table_bytes_peak,opt.TABLE_CAP)
        with self.assertRaises(ValueError):s.table("direct")
    def test_05_strict_native_buffer_types(self):
        with opt.Store(self.pk) as s:
            for g in self.small:s.add(g)
            s.finish()
            flat=(ct.c_double*324)()
            with self.assertRaises(ValueError):self.pk.epoch(s,"transition",array("f",[0.]),flat,.35)
            with self.assertRaises(ValueError):self.pk.epoch(s,"transition",array("I",[0]),(ct.c_float*324)(),.35)
            with self.assertRaises(ValueError):self.pk.row(s,"unknown",0)
            original=s.table("direct")
            try:
                s.tables["direct"]=array("f",[0.])*len(original)
                with self.assertRaises(ValueError):self.pk.row(s,"direct",0)
                s.tables["direct"]=array("d",[0.])
                with self.assertRaises(ValueError):self.pk.row(s,"direct",0)
            finally:s.tables["direct"]=original
            self.assertEqual(len(self.pk.row(s,"direct",0)),102)
    def test_06_exact_five_seed_fit(self):
        for seed in range(5):
            for arm in ("A-001","B0"):
                with old.Store(self.dk) as a,opt.Store(self.pk) as q:
                    for g in self.small:a.add(g);q.add(g)
                    expected,fold=old.fit(a,arm,seed);actual,receipt=opt.fit(q,arm,seed)
                    self.assertEqual(d.dump(actual),d.dump(expected));self.assertEqual(receipt,fold)
                    self.assertLessEqual(q.table_bytes_peak,opt.TABLE_CAP)
        self.assertIsNot(t.train,opt.train)
    def test_07_abstract_capacity(self):
        sizes=opt.table_bytes(2400)
        self.assertEqual(sizes,{"direct":51840000,"risk":61689600})
        self.assertEqual(sum(sizes.values()),113529600)
        self.assertLessEqual(sum(sizes.values()),opt.TABLE_CAP)
        with self.assertRaises(ValueError):opt.table_bytes(2401)
    def test_08_restore_on_failure(self):
        orig=t.train
        with self.assertRaises(ValueError):
            with opt.adapter():raise ValueError("fixture failure")
        self.assertIs(t.train,orig)
if __name__=="__main__":unittest.main(verbosity=2)
