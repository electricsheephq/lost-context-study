"""Protocol change 17: the readings that two scorecard reviews asked for. Usage: review_checks.py W RESULTS_DIR"""
import json,sys,collections,random
W,RD=sys.argv[1:3]; O=W+"/out"; F=json.load(open(O+"/final.json")); K=json.load(open(W+"/key.json")); EV=json.load(open(O+"/evidence.json")); M=json.load(open(O+"/mech-final.json")); rng=random.Random(20261225)
T={}
for r in {v["repo"] for v in K.values()}:
    for x in json.load(open(f"{W}/frame/{r}.json")): T[(r,x["number"])]={t.strip('"') for t in x["terms"]}
tm=lambda i:T[(K[i]["repo"],K[i]["number"])]; el=[i for i in F if F[i]["eligible"]=="yes"]; no=lambda i:F[i]["notice"] if EV[i]["notice"]=="found" else "not_stated"
Q={"never_started","hung","looped","freed_too_little"}; C={"gone","dropped_by_summary","hidden","repeated"}
mm=lambda i:M.get(i,{}).get("mechanism"); G={"failed":[i for i in el if F[i]["failure"]=="no_progress" and mm(i)=="attempt_failed"],"stall":[i for i in el if F[i]["failure"]=="no_progress" and mm(i) in Q],"content":[i for i in el if F[i]["failure"] in C]}
def est(ids,fn,n=10000):
    V=collections.defaultdict(list)
    for i in ids: V[F[i]["repo"]].append(bool(fn(i)))
    c=[(sum(v),len(v)) for v in V.values()]; D=[sum(rng.binomialvariate(l,k/l)/l for k,l in c)/len(c) for _ in range(n)]; return sum(k/l for k,l in c)/len(c),D,sum(k for k,_ in c),len(ids),len(c)
R={}; q=lambda D:[sorted(D)[int(.025*len(D))],sorted(D)[int(.975*len(D))-1]]
def row(name,keep=lambda i:True,cont=None,fn=lambda i:no(i)=="error_shown"):
    e={g:est([i for i in (cont if g=="content" and cont is not None else ids) if keep(i)],fn) for g,ids in G.items()}; o={g:[x[0],*q(x[1]),x[2],x[3],x[4]] for g,x in e.items()}
    for a in("failed","stall"): o["gap "+a]=[e[a][0]-e["content"][0],*q([x-y for x,y in zip(e[a][1],e["content"][1])])]
    R[name]=o; print(f"{name:44s}"," ".join(f"{g} {100*v[0]:.0f} [{100*v[1]:.0f},{100*v[2]:.0f}]"+(f" {v[3]}/{v[4]};" if len(v)>3 else ";") for g,v in o.items()))
row("all"); row("not only 'context window'",lambda i:tm(i)!={"context window"}); row("no 'context window' at all",lambda i:"context window" not in tm(i)); row("reports that state either answer",lambda i:no(i)!="not_stated")
row("lost: gone, hidden, dropped",cont=[i for i in G["content"] if F[i]["failure"]!="repeated"])
for c in("gone","hidden","dropped_by_summary","repeated"): row("content = "+c,cont=[i for i in G["content"] if F[i]["failure"]==c])
row("worst case: every unstated content report had an error",fn=lambda i:no(i)=="error_shown" or (i in set(G["content"]) and no(i)=="not_stated"))
try:
    k=json.load(open(RD+"/content-kinds.json")); json.dumps(k); lab=k.get("labels") or k; print("kinds keys",list(k)[:6] if isinstance(k,dict) else type(k), str(next(iter(lab.items())) if isinstance(lab,dict) else lab[0])[:200])
except Exception as x: print("kinds",x)
for r in sorted({F[i]["repo"] for i in el}): print(r,{g:f"{sum(no(i)=='error_shown' for i in ids if F[i]['repo']==r)}/{sum(F[i]['repo']==r for i in ids)}" for g,ids in G.items()},end="; ")
json.dump(R,open(O+"/review-checks.json","w"),indent=1)
