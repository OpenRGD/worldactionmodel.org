"""Replay the BTR fit worker through a scoped exact adapter, no changed caps."""
import sys
import trq_fixture
import btr_fit_worker as worker
import btr_training as t
import trq_compute as c
def main():
    if sys.argv[1]!="optimized":raise ValueError("mode")
    sys.argv[1]="bounded"
    original_store=t.Store
    # Worker opens the new store through the inherited entry; no copy of fit/IPC logic.
    t.Store=c.Store
    try:
        with c.exact_adapter():worker.main()
    finally:t.Store=original_store
if __name__=="__main__":main()
