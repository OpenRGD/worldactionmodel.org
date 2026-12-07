"""Use unchanged BTR line-fed fit entry and limits."""
import sys
import dfp_fixture
import btr_fit_worker as worker
import btr_training as t
import dfp_native as native
import dfp_compute as opt
def main():
    if len(sys.argv)!=6 or sys.argv[1]!="packed":raise ValueError("fit invocation")
    _,_,arm,seed,path,sha=sys.argv
    kernel=native.Kernel(path,sha)
    sys.argv=[sys.argv[0],"bounded",arm,seed]
    original=t.Store;t.Store=lambda:opt.Store(kernel)
    try:
        with opt.adapter():worker.main()
    finally:t.Store=original
if __name__=="__main__":main()
