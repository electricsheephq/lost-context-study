"""Exploratory: do the shares move with the date of the report? Usage: time_trend.py W"""
import json,sys,collections,random,statistics as st
W=sys.argv[1]; O=W+"/out"; F=json.load(open(O+"/final.json")); K=json.load(open(W+"/key.json")); EV=json.load(open(O+"/evidence.json")); M=json.load(open(O+"/mech-final.json")); rng=random.Random(20261225)
C={"gone","dropped_by_summary","hidden","repeated"}; Q={"never_started","hung","looped","freed_too_little"}
el=[i for i in F if F[i]["eligible"]=="yes"]; told=lambda i:F[i]["notice"]=="error_shown" and EV[i]["notice"]=="found"
g=lambda i:"content" if F[i]["failure"] in C else ("failed" if M[i]["mechanism"]=="attempt_failed" else "stall" if M[i]["mechanism"] in Q else "other") if F[i]["failure"]=="no_progress" else F[i]["failure"]
print("sampled by half-year",sorted(collections.Counter(K[i]["created"][:4]+("a" if K[i]["created"][5:7]<"07" else "b") for i in F).items()))
print("eligible by quarter",sorted(collections.Counter(K[i]["created"][:4]+"Q"+str((int(K[i]["created"][5:7])+2)//3) for i in el).items()))
med={r:st.median_low(sorted(K[i]["created"] for i in el if F[i]["repo"]==r)) for r in {F[i]["repo"] for i in el}}; print("median date",{r:d[:10] for r,d in sorted(med.items())})
old=lambda i:K[i]["created"]<med[F[i]["repo"]]
def est(ids,fn,n=4000):
    V=collections.defaultdict(list)
    for i in ids: V[F[i]["repo"]].append(bool(fn(i)))
    c=[(sum(v),len(v)) for v in V.values()]; D=[sum(rng.binomialvariate(l,k/l)/l for k,l in c)/len(c) for _ in range(n)]; return sum(k/l for k,l in c)/len(c),D,sum(k for k,_ in c),len(ids)
def show(name,ids,fn):
    a,b=est([i for i in ids if old(i)],fn),est([i for i in ids if not old(i)],fn); d=sorted(y-x for x,y in zip(a[1],b[1])); print(f"{name:34s} earlier {100*a[0]:.0f} ({a[2]}/{a[3]}) later {100*b[0]:.0f} ({b[2]}/{b[3]}) change {100*(b[0]-a[0]):+.0f} [{100*d[100]:.0f},{100*d[3899]:.0f}]")
for k in("content","stall","failed","malformed"): show("error shown, "+k,[i for i in el if g(i)==k],told)
show("error shown, all",el,told)
for k in("content","stall","failed","malformed"): show("share of reports, "+k,el,lambda i:g(i)==k)
print("open now, by kind",{k:f"{sum(K[i]['state']=='OPEN' for i in el if g(i)==k)}/{sum(g(i)==k for i in el)}" for k in("content","stall","failed","malformed")})
print("closed with a merged fix linked",{k:sum(any((p.get('merged') if isinstance(p,dict) else False) for p in (K[i]['prs'] or [])) for i in el if g(i)==k) for k in("content","stall","failed","malformed")}); print("reasons",collections.Counter((g(i) if g(i) in("content","stall","failed","malformed") else "rest",K[i]["state"],K[i]["reason"]) for i in el).most_common(24))
print("frame per half-year",sorted(collections.Counter(r["created"][:4]+("a" if r["created"][5:7]<"07" else "b") for k in med for r in json.load(open(f"{W}/frame/{k}.json"))).items()))
