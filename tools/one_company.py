"""Protocol change 22 from saved labels: the comparison with the third company's labels alone. Usage: one_company.py D LABELS.json (needs only D/key.json)"""
import json,sys,random,collections
D,L=sys.argv[1:3]; K=json.load(open(D+"/key.json")); X=(lambda d:d.get("labels",d))(json.load(open(L))); lost={"gone","dropped_by_summary","hidden","repeated"}; Q={"never_started","hung","looped","freed_too_little"}
g=lambda x:None if x["eligible"]!="yes" else "content" if x["failure"] in lost else "failed" if (x["failure"],x.get("mechanism"))==("no_progress","attempt_failed") else "stall" if x["failure"]=="no_progress" and x.get("mechanism") in Q else None
err=lambda i:X[i]["notice"]=="error_shown" and X[i]["q"]=="found"; rng=random.Random(20261225); ci=lambda d:[sorted(d)[int(.025*len(d))],sorted(d)[int(.975*len(d))-1]]
for name,fn in(("error shown",err),("harness raised it",lambda i:err(i) and X[i].get("source")=="harness"),("provider raised it",lambda i:err(i) and X[i].get("source")=="provider")):
    r={}; dr={}
    for k in("failed","stall","content"):
        V=collections.defaultdict(list); [V[K[i]["repo"]].append(bool(fn(i))) for i in X if g(X[i])==k]; c=[(sum(v),len(v)) for v in V.values()]; e=sum(a/l for a,l in c)/len(c)
        d=[sum(rng.binomialvariate(l,a/l)/l for a,l in c)/len(c) for _ in range(10000)]; dr[k]=(e,d); r[k]=[round(100*z) for z in(e,*ci(d))]+[sum(a for a,_ in c),sum(l for _,l in c)]
    for k in("failed","stall"): r["gap "+k]=[round(100*z) for z in(dr[k][0]-dr["content"][0],*ci([a-b for a,b in zip(dr[k][1],dr["content"][1])]))]
    print(f"{name:20s}",r)
