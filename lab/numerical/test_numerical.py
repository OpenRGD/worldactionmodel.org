import math,os,random,struct,unittest
import dnk_fixture as fx
import dataset as d
import model as b
import risk
import trq_compute as trq
import btr_training as t
import dnk_native as native
import dnk_compute as opt
class Numerical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
        cls.build=native.build();path,sha,receipt=cls.build.__enter__()
        cls.addClassCleanup(cls.build.__exit__,None,None,None)
        cls.kernel=native.Kernel(path,sha);cls.path=path;cls.sha=sha
        cls.groups,cls.views=fx.replay()
        cls.small=[next(g for g in cls.groups if g["family"]==f) for f in sorted({g["family"] for g in cls.groups})[:3]]
    def test_01_exposure_and_binding(self):
        self.assertEqual(len(fx.BLOBS),85)
        self.assertEqual(fx.verify()["remaining_upper_bound"],278)
        with self.assertRaises(ValueError):native.Kernel(self.path,"0"*64)
    def test_02_dot_exact(self):
        rng=random.Random(301)
        cases=[([1.,1.,1.],[1e16,1.,-1e16]),([1.,1.],[-0.,-0.]),([1.,1.],[math.ulp(0.),math.ulp(0.)]),([1.,1.,1.],[1.,2**-54,-1.])]
        for dim in (1,3,99,108,118):
            for _ in range(50):
                cases.append(([rng.uniform(-1,1)*2.**rng.randrange(-40,40) for _ in range(dim)],[rng.uniform(-1,1) for _ in range(dim)]))
        for w,x in cases:self.assertEqual(struct.pack("d",self.kernel.dot(w,x)),struct.pack("d",b.dot(w,x)))
        with self.assertRaises(ValueError):self.kernel.dot([1e308],[1e308])
        with self.assertRaises(ValueError):self.kernel.dot([float("nan")],[1.])
    def test_03_update_order_and_batch_partition(self):
        rng=random.Random(12)
        for dim,heads,logistic in ((108,3,False),(99,2,False),(118,1,True)):
            rows=[]
            for _ in range(259):
                x=tuple(rng.uniform(-2,2) for _ in range(dim));y=tuple(float(rng.randrange(2)) if logistic else rng.uniform(-1,1) for _ in range(heads));rows.append((x,y,1e-6+b.dot(x,x)))
            weights=[[rng.uniform(-.1,.1) for _ in range(dim)] for _ in range(heads)];expected=[w[:] for w in weights]
            rate=.35
            for x,y,den in rows:
                alpha=rate/den
                for w,target in zip(expected,y):
                    z=b.dot(w,x);step=alpha*(target-(risk.sigmoid(z) if logistic else z))
                    for j,v in enumerate(x):w[j]=.99999*w[j]+step*v
            for size in (1,17,128):
                batch=native.Batch(self.kernel,dim,heads,logistic,capacity=size,weights=weights)
                for x,y,den in rows:
                    batch.append(x,y,den)
                    if batch.n==size:batch.flush(rate)
                if batch.n:batch.flush(rate)
                self.assertEqual(batch.updates,len(rows))
                self.assertEqual(d.dump(batch.result()),d.dump(expected[0] if logistic else expected))
    def test_04_sigmoid_extremes(self):
        for z in (-1000.,-40.,-39.999, -0.,0.,39.999,40.,1000.):
            for y in (0.,1.):
                w=[z];x=(1.,);den=1e-6+b.dot(x,x);alpha=.7/den
                expected=.99999*z+(alpha*(y-risk.sigmoid(b.dot(w,x))))*x[0]
                batch=native.Batch(self.kernel,1,1,True,weights=[w]);batch.append(x,(y,),den);batch.flush(.7)
                self.assertEqual(struct.pack("d",batch.result()[0]),struct.pack("d",expected))
    def test_05_reject_and_discard(self):
        with self.assertRaises(ValueError):native.Batch(self.kernel,119,1,False)
        with self.assertRaises(ValueError):native.Batch(self.kernel,1,1,False,capacity=129)
        for x,y,den in (((1.,),(0.,),0.),((float("inf"),),(0.,),1.),((1.,),(2.,),1.)):
            batch=native.Batch(self.kernel,1,1,True)
            batch.append(x,y,den)
            with self.assertRaises(ValueError):batch.flush(.7)
            with self.assertRaises(ValueError):batch.result()
            with self.assertRaises(ValueError):batch.append((1.,),(0.,),1.)
    def test_06_five_seed_fit_exact(self):
        for seed in range(5):
            for arm in ("A-001","B0"):
                with trq.Store() as old,opt.Store(self.kernel) as new:
                    for g in self.small:old.add(g);new.add(g)
                    expected,fold=trq.fit(old,arm,seed);a,receipt=opt.fit(new,arm,seed)
                    self.assertEqual(d.dump(a),d.dump(expected));self.assertEqual(receipt,fold)
                    self.assertLessEqual(new.packed_peak,128*(1+3+118)*8+3*118*8)
                    self.assertLessEqual(new.cache.peak,trq.MAX_BYTES)
        self.assertIsNot(t.train,opt.train)
    def test_07_profile_and_cache_off(self):
        for kind in opt.KINDS:
            with trq.Store(entries=0) as old,opt.Store(self.kernel,entries=0) as new:
                for g in self.small:old.add(g);new.add(g)
                old.finish();new.finish();rows=old.rows_for(sorted(old.spans));q=new.rows_for(sorted(new.spans))
                expected,profile=opt.profile_python(old,rows,kind,31)
                actual=opt.train(new,q,kind,31)
                self.assertEqual(d.dump(actual),d.dump(expected))
                self.assertEqual(new.cache.hits,0)
                self.assertEqual(profile["updates"],new.updates[kind])
    def test_08_adapter_restore(self):
        before=t.train
        with self.assertRaises(ValueError):
            with opt.adapter():raise ValueError("fixture error")
        self.assertIs(t.train,before)
if __name__=="__main__":unittest.main(verbosity=2)
