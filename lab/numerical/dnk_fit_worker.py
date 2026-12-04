"""Invoke the exact BTR line-fed fit entry using the local numerical adapter."""
import sys
import dnk_fixture
import btr_fit_worker as worker
import btr_training as t
import dnk_compute as opt
import dnk_native as native
def main():
    if len(sys.argv)!=6 or sys.argv[1]!="native":raise ValueError("fit invocation")
    _,_,arm,seed,path,sha=sys.argv
    # Inherited fit worker sets identical CPU/AS/file caps before ingestion.
    kernel=native.Kernel(path,sha)
    sys.argv=[sys.argv[0],"bounded",arm,seed]
    original=t.Store
    t.Store=lambda:opt.Store(kernel)
    try:
        with opt.adapter():worker.main()
    finally:t.Store=original
if __name__=="__main__":main()
