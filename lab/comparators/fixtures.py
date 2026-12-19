"""Public fixture construction; only the harness may import W-001."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"w001"))
import world
import oracle

def example(i,phase):
    # Deliberately tiny hand-authored smoke fixtures, not W-001 family allocation.
    shift=0 if phase=="train" else 35
    sign=1 if i%2==0 else -1
    edge=520+40*i+shift
    l,r=(edge,edge+55) if sign==1 else (-edge-55,-edge)
    c=world.Config(1+i%2,i%3,sign*(380+55*i+shift),l,r,10,20,25 if i%3==2 else 0)
    initial=world.State(sign*(10+shift),sign*15,(0,)*c.delay)
    seed=f"public-comparator-{phase}-{i}"
    view,state=world.fixture_snapshot(c,initial,(0,0,0),seed)
    return c,state,view,seed

def data():
    groups=[]
    for i in range(6):
        c,s,view,seed=example(i,"train")
        table=world.branches(c,s,seed,2)
        oracle.check_table(list(table.items()),2)
        rows=[{"seq":list(seq),"draw":d,"trace":[list(f) for f in trace],"u":u,"hit":hit} for (seq,d),(trace,u,hit) in table.items()]
        groups.append({"view":view,"rows":rows,"draws":2})
    views=[example(i,"validation")[2] for i in range(6)]
    return groups,views
