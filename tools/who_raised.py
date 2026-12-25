"""Change 18: who raised the error, and the main comparison restricted by kind of fault. Usage: who_raised.py WORKDIR RESULTS_DIR [new-source.json]
The work folder needs out/final.json, evidence.json, mech-final.json; sources come from RESULTS_DIR/error-source.json or the third argument."""
import json,sys,random,collections
W,RD=sys.argv[1:3]; O=W+"/out"; F=json.load(open(O+"/final.json")); EV=json.load(open(O+"/evidence.json")); M=json.load(open(O+"/mech-final.json")); S=json.load(open(sys.argv[3] if len(sys.argv)>3 else RD+"/error-source.json")); rng=random.Random(20261225)
el=[i for i in F if F[i]["eligible"]=="yes"]; told=lambda i:F[i]["notice"]=="error_shown" and EV[i]["notice"]=="found"; src=lambda i:S.get(i) if told(i) else None
Q={"never_started","hung","looped","freed_too_little"}; C={"gone","dropped_by_summary","hidden","repeated"}; mc=lambda i:M.get(i,{}).get("mechanism")
G={"failed":[i for i in el if mc(i)=="attempt_failed"],"stall":[i for i in el if mc(i) in Q],"content":[i for i in el if F[i]["failure"] in C]}
print("told without a source",[i for g in G.values() for i in g if told(i) and not src(i)]); R={}
def one(ids,fn,k=10000,jeff=False):
    V=collections.defaultdict(list)
    for i in ids: V[F[i]["repo"]].append(bool(fn(i)))
    c=[(sum(v),len(v)) for v in V.values()]
    D=[sum(rng.betavariate(a+.5,n-a+.5) if jeff else rng.binomialvariate(n,a/n)/n for a,n in c)/len(c) for _ in range(k)]; return sum(a/n for a,n in c)/len(c),D,sum(a for a,_ in c),len(ids)
ci=lambda D:[sorted(D)[int(.025*len(D))],sorted(D)[int(.975*len(D))-1]]
def row(name,fn,keep=lambda i:True):
    o={}
    for jeff in(False,True):
        e={g:one([i for i in ids if g!="content" or keep(i)],fn,jeff=jeff) for g,ids in G.items()}
        for g in e: o[g+(" beta" if jeff else "")]=[e[g][0],*ci(e[g][1]),e[g][2],e[g][3]]
        for a in("failed","stall"): o["gap "+a+(" beta" if jeff else "")]=[e[a][0]-e["content"][0],*ci([x-y for x,y in zip(e[a][1],e["content"][1])])]
    R[name]=o; f=lambda v:f"{100*v[0]:.0f} [{100*v[1]:.0f},{100*v[2]:.0f}]"+(f" {v[3]}/{v[4]}" if len(v)>3 else ""); print(f"{name:38s}"," | ".join(f"{k} {f(v)}" for k,v in o.items() if "beta" not in k or k.startswith("gap")))
row("any error",told); row("harness raised it",lambda i:src(i)=="harness"); row("provider raised it",lambda i:src(i)=="provider"); row("not the provider",lambda i:told(i) and src(i)!="provider")
print({g:dict(collections.Counter(src(i) for i in ids if told(i))) for g,ids in G.items()})
R["per repo, harness"]={r:{g:[sum(src(i)=="harness" for i in ids if F[i]["repo"]==r),sum(F[i]["repo"]==r for i in ids)] for g,ids in G.items()} for r in sorted({F[i]["repo"] for i in el})}; print(R["per repo, harness"])
try: K=json.load(open(RD+"/content-kinds.json"))["reports"]
except Exception: K={}
if len(sys.argv)<=3 and K:
    a=lambda i:K[i]["first"][0] if i in K else "?"; b=lambda i:K[i]["second"][0] if i in K else "?"; print("kinds",collections.Counter(a(i) for i in G["content"]),collections.Counter(b(i) for i in G["content"]))
    for nm,ok in (("content: not screen only (either)",lambda i:"N" not in(a(i),b(i))),("content: no N, E, F or O (either)",lambda i:not {a(i),b(i)}&{"N","E","F","O"})):
        row(nm,told,ok); row(nm+", harness",lambda i:src(i)=="harness",ok)
json.dump(R,open(O+"/who-raised.json","w"),indent=1)
