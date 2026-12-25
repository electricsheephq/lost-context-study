"""Change 19: the comparison with one report per bug, whole groups resampled. Usage: one_per_bug.py WORKDIR SOURCES.json GROUPS.json"""
import json,sys,random,collections
W,SF,GF=sys.argv[1:4]; F=json.load(open(W+"/out/final.json")); EV=json.load(open(W+"/out/evidence.json")); M=json.load(open(W+"/out/mech-final.json")); S=json.load(open(SF)); rng=random.Random(20261225)
groups=json.load(open(GF)); cl={}
for k,g in enumerate(groups):
    for i in g["ids"]: cl.setdefault(i,f"g{k}")
el=[i for i in F if F[i]["eligible"]=="yes"]; told=lambda i:F[i]["notice"]=="error_shown" and EV[i]["notice"]=="found"; mc=lambda i:M.get(i,{}).get("mechanism")
G={"failed":[i for i in el if mc(i)=="attempt_failed"],"stall":[i for i in el if mc(i) in("never_started","hung","looped","freed_too_little")],"content":[i for i in el if F[i]["failure"] in("gone","dropped_by_summary","hidden","repeated")]}
def clusters(ids,fn):
    V=collections.defaultdict(lambda:collections.defaultdict(list))
    for i in ids: V[F[i]["repo"]][cl.get(i,i)].append(bool(fn(i)))
    return [[sum(v)/len(v) for v in r.values()] for r in V.values()]
def est(ids,fn,k=10000):
    c=clusters(ids,fn); D=[sum(sum(rng.choices(r,k=len(r)))/len(r) for r in c)/len(c) for _ in range(k)]; return sum(sum(r)/len(r) for r in c)/len(c),D,sum(map(len,c)),len(ids)
ci=lambda D:[sorted(D)[int(.025*len(D))],sorted(D)[int(.975*len(D))-1]]; R={"reports in a group":{g:sum(i in cl for i in ids) for g,ids in G.items()}}; print(R)
for nm,fn in(("any error",told),("harness",lambda i:told(i) and S.get(i)=="harness"),("provider",lambda i:told(i) and S.get(i)=="provider")):
    e={g:est(ids,fn) for g,ids in G.items()}; o={g:[v[0],*ci(v[1]),v[2],v[3]] for g,v in e.items()}
    for a in("failed","stall"): o["gap "+a]=[e[a][0]-e["content"][0],*ci([x-y for x,y in zip(e[a][1],e["content"][1])])]
    R[nm]=o; print(f"{nm:10s}"," | ".join(f"{k} {100*v[0]:.0f} [{100*v[1]:.0f},{100*v[2]:.0f}]"+(f" bugs {v[3]} of {v[4]} reports" if len(v)>3 else "") for k,v in o.items()))
json.dump(R,open(W+"/out/one-per-bug.json","w"),indent=1)
