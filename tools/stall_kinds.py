"""Change 25: the comparison by kind of stall, and without the reports filed from our own account. Exploratory, after results.
Usage: stall_kinds.py WORKDIR FILED_BY_US.json first|new SOURCES.json OUT.json [LABELS_OF_ANOTHER_COMPANY.json ...]"""
import json,sys,random,collections
W,US,SAMPLE,SRC,OUT=sys.argv[1:6]; O=W+"/out"; F=json.load(open(O+"/final.json")); EV=json.load(open(O+"/evidence.json")); M=json.load(open(O+"/mech-final.json")); S=json.load(open(SRC)); US=set(json.load(open(US))[SAMPLE]); rng=random.Random(20261230)
el=[i for i in F if F[i]["eligible"]=="yes"]; told=lambda i:F[i]["notice"]=="error_shown" and EV[i]["notice"]=="found"; har=lambda i:told(i) and S.get(i)=="harness"; pro=lambda i:told(i) and S.get(i)=="provider"
C={"gone","dropped_by_summary","hidden","repeated"}; mc=lambda i:M.get(i,{}).get("mechanism"); KIND={"never started":{"never_started"},"freed too little":{"freed_too_little"},"hung or looped":{"hung","looped"}}
G={"tried and failed":[i for i in el if mc(i)=="attempt_failed"],**{k:[i for i in el if mc(i) in v] for k,v in KIND.items()},"other stalls":[i for i in el if any(mc(i) in v for v in KIND.values())],"content":[i for i in el if F[i]["failure"] in C]}
def one(ids,fn,jeff=False,k=10000):
    V=collections.defaultdict(list)
    for i in ids: V[F[i]["repo"]].append(bool(fn(i)))
    c=[(sum(v),len(v)) for v in V.values()]; return sum(a/n for a,n in c)/len(c),[sum(rng.betavariate(a+.5,n-a+.5) if jeff else rng.binomialvariate(n,a/n)/n for a,n in c)/len(c) for _ in range(k)],sum(a for a,_ in c),len(ids),len(c)
ci=lambda D:[round(100*sorted(D)[int(q*len(D))-(q>.5)],1) for q in(.025,.975)]
def table(name,keep,fn=told):
    e={g:one([i for i in ids if keep(i)],fn) for g,ids in G.items()}; j={g:one([i for i in ids if keep(i)],fn,True) for g,ids in G.items()}
    R[name]={g:{"share":round(100*x[0],1),"ci":ci(x[1]),"shown":x[2],"reports":x[3],"projects":x[4],"gap to content":[round(100*(x[0]-e["content"][0]),1),*ci([p-q for p,q in zip(x[1],e["content"][1])])],"gap, Jeffreys":ci([p-q for p,q in zip(j[g][1],j["content"][1])])} for g,x in e.items()}
    print("--",name); [print(f"  {g:17s} {v['shown']:3d} of {v['reports']:3d} in {v['projects']:2d} projects; mean {v['share']:.0f}% {v['ci']}; gap to content {v['gap to content']} Jeffreys {v['gap, Jeffreys']}") for g,v in R[name].items()]
R={}; table("any error",lambda i:True); table("harness raised it",lambda i:True,har); table("provider raised it",lambda i:True,pro)
if US: table("any error, without reports filed from our own account",lambda i:i not in US); table("harness raised it, without reports filed from our own account",lambda i:i not in US,har)
R["filed from our own account"]={r:[sum(i in US for i in el if F[i]["repo"]==r),sum(F[i]["repo"]==r for i in el)] for r in sorted({F[i]["repo"] for i in el})}; print("filed from our own account",{r:v for r,v in R["filed from our own account"].items() if v[0]})
for f in sys.argv[6:]:
    L=json.load(open(f)); L=L.get("labels",L); c=collections.defaultdict(lambda:[0,0])
    for v in L.values():
        k="content" if v["failure"] in C else next((g for g,s in KIND.items() if v["failure"]=="no_progress" and v["mechanism"] in s),None) if v["eligible"]=="yes" else None
        if v["eligible"]=="yes" and k: c[k][1]+=1; c[k][0]+=v["notice"]=="error_shown" and v["q"]=="found"
    n=f.split("/")[-1]; R["pooled, labels of "+n]=c; print("pooled, labels of",n,dict(c))
json.dump(R,open(OUT,"w"),indent=1)
