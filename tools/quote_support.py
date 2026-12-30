"""The main comparison when a notice counts only if a reader of another company also accepts its quote (change 23). Usage: quote_support.py D RESULTS_DIR"""
import json,sys,random,collections
D,R=sys.argv[1:3]; O=D+"/out"; F=json.load(open(O+"/final.json")); E=json.load(open(O+"/evidence.json")); M=json.load(open(O+"/mech-final.json")); Q=json.load(open(R+"/quote-readings.json"))
lost={"gone","dropped_by_summary","hidden","repeated"}; quiet={"never_started","hung","looped","freed_too_little"}; el=[i for i in F if F[i]["eligible"]=="yes"]; mc=lambda i:M.get(i,{}).get("mechanism")
G={"failed":[i for i in el if mc(i)=="attempt_failed"],"stall":[i for i in el if mc(i) in quiet],"content":[i for i in el if F[i]["failure"] in lost]}; rng=random.Random(20261225)
def est(ids,fn,k=10000):
    V=collections.defaultdict(list); [V[F[i]["repo"]].append(bool(fn(i))) for i in ids]; c=[(sum(v),len(v)) for v in V.values()]
    return sum(a/l for a,l in c)/len(c),[sum(rng.binomialvariate(l,a/l)/l for a,l in c)/len(c) for _ in range(k)],sum(a for a,_ in c),len(ids)
ci=lambda d:[sorted(d)[250],sorted(d)[9749]]; out={}
for who in("carbon","gpt","both"):
    ok=lambda i:F[i]["notice"]=="error_shown" and E[i]["notice"]=="found" and all(Q["B"][i][w]=="yes" for w in(("carbon","gpt") if who=="both" else (who,)))
    r={k:est(v,ok) for k,v in G.items()}; o={k:[round(100*z,1) for z in(e,*ci(d))]+[a,n] for k,(e,d,a,n) in r.items()}
    for k in("failed","stall"): o["gap "+k]=[round(100*z,1) for z in(r[k][0]-r["content"][0],*ci([a-b for a,b in zip(r[k][1],r["content"][1])]))]
    for name,vals in(("outright",("outright",)),("outright or by its effects",("outright","by_effect"))):
        e,d,a,n=est(G["content"],lambda i:i in Q["A"] and all(Q["A"][i][w] in vals for w in(("carbon","gpt") if who=="both" else (who,)))); o["content, nobody told: "+name]=[round(100*z,1) for z in(e,*ci(d))]+[a,n]
    o["quotes not accepted"]={k:sum(1 for i in v if i in Q["B"] and not ok(i)) for k,v in G.items()}; out[who]=o; print(who,o)
json.dump(out,open(R+"/quote-support.json","w"),indent=1)
