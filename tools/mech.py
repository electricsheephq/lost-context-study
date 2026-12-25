"""Protocol change 12 and the review's recomputations. Usage: mech.py W OUT mech-workflow.json"""
import json,sys,random,collections
W,O,WF=sys.argv[1:4]; F=json.load(open(O+"/final.json")); EV=json.load(open(O+"/evidence.json")); key=json.load(open(W+"/key.json")); d=json.load(open(WF)); d=d.get("result",d) if isinstance(d,dict) else d
A={x["id"]:x for r in d for x in r["a"]}; B={x["id"]:x for r in d for x in r["b"]}; C={}
for r in d:
    for c in (r["c"] or []): C[(c["id"],c["label"])]=c["value"]
want=[i for b in json.load(open(W+"/mech/batches.json")) for i in b]; X={}; miss=[]
el={i:f for i,f in F.items() if f["eligible"]=="yes"}; N=lambda i:el[i]["notice"] if EV[i]["notice"]=="found" else "not_stated"
st=[i for i in want if el[i]["failure"]=="no_progress"]; er=[i for i in want if N(i)=="error_shown"]
for i in want:
    X[i]={}
    for f,S in(("mechanism",st),("source",er)):
        if i not in S: continue
        a,b=A.get(i,{}).get(f),B.get(i,{}).get(f); X[i][f]=a if a==b and a else C.get((i,f)); 
        if X[i][f] in(None,"not_asked"): miss.append((i,f,a,b)); X[i][f]="unclear"
if len(sys.argv)>4:   # protocol change 13: blind redo of the mechanism labels
    d2=json.load(open(sys.argv[4])); d2=d2.get("result",d2) if isinstance(d2,dict) else d2; old={i:X[i]["mechanism"] for i in st}; miss=[m for m in miss if m[1]!="mechanism"]
    A2={x["id"]:x for r in d2 for x in r["a"]}; B2={x["id"]:x for r in d2 for x in r["b"]}; C2={x["id"]:x["mechanism"] for r in d2 for x in (r["c"] or [])}
    for i in st:
        a,b=A2[i]["mechanism"],B2[i]["mechanism"]; X[i]["mechanism"]=a if a==b else C2.get(i)
        if X[i]["mechanism"] is None: miss.append((i,"mechanism",a,b)); X[i]["mechanism"]="unclear"
        A.setdefault(i,{})["mechanism"]=a; B.setdefault(i,{})["mechanism"]=b
    print("redo equals first labels in",sum(old[i]==X[i]["mechanism"] for i in st),"of",len(st))
def kap(P):
    n=len(P); po=sum(a==b for a,b in P)/n; ca,cb=collections.Counter(a for a,_ in P),collections.Counter(b for _,b in P); pe=sum(ca[k]*cb[k] for k in ca)/n/n; return [n,po,(po-pe)/(1-pe)]
R={"agree":{f:kap([(A[i][f],B[i][f]) for i in S if i in A and i in B]) for f,S in(("mechanism",st),("source",er))},"missing":miss}
print("agree",R["agree"],"missing",len(miss),miss[:5])
rng=random.Random(20261225); COMP={"compaction","compact","compacted","compacting","autocompact","context compression","context window"}; T={}
for r in {v["repo"] for v in key.values()}:
    for x in json.load(open(f"{W}/frame/{r}.json")): T[(r,x["number"])]={t.strip('"') for t in x["terms"]}
def est(ids,fn,n=10000):
    V=collections.defaultdict(list)
    for i in ids: V[el[i]["repo"]].append(bool(fn(i)))
    if not V: return None
    c=[(sum(v),len(v)) for v in V.values()]; b=sorted(sum(rng.binomialvariate(l,k/l)/l for k,l in c)/len(c) for _ in range(n)); K,L=sum(k for k,_ in c),sum(l for _,l in c)
    return [sum(k/l for k,l in c)/len(c),b[int(.025*n)],b[int(.975*n)-1],K,L,len(c),K/L]
CONTENT={"gone","dropped_by_summary","hidden","repeated"}; told=lambda i:N(i)=="error_shown"; quiet=lambda i:N(i)=="silent"; fm=lambda e:"-" if not e else f"{100*e[0]:.0f} [{100*e[1]:.0f},{100*e[2]:.0f}] {e[3]}/{e[4]} in {e[5]} repos, pooled {100*e[6]:.0f}"
G={"attempt_failed":[i for i in st if X[i]["mechanism"]=="attempt_failed"],"quiet_stall":[i for i in st if X[i]["mechanism"] in("never_started","hung","looped","freed_too_little")],"content":[i for i in el if el[i]["failure"] in CONTENT],"malformed":[i for i in el if el[i]["failure"]=="malformed"],"control":[i for i in el if el[i]["failure"] in("needless","misaccounted")]}
for m in("never_started","hung","looped","freed_too_little","unclear"): G["m_"+m]=[i for i in st if X[i]["mechanism"]==m]
G["throws"]=G["attempt_failed"]+G["malformed"]; G["no_throw"]=[i for i in el if i not in set(G["throws"])]
R["groups"]={}
for k,ids in G.items(): R["groups"][k]={"told":est(ids,told),"quiet":est(ids,quiet)}; print(f"{k:20s} told {fm(R['groups'][k]['told'])} | not told {fm(R['groups'][k]['quiet'])}")
rp=sorted({f["repo"] for f in el.values()}); R["per_repo"]={r:{k:[sum(told(i) for i in G[k] if el[i]["repo"]==r),sum(el[i]["repo"]==r for i in G[k])] for k in("attempt_failed","quiet_stall","content")} for r in rp}; print(R["per_repo"])
R["source"]={k:dict(collections.Counter(X[i]["source"] for i in ids if told(i))) for k,ids in list(G.items())[:5]+[("all",list(el))]}; print("source of errors",R["source"])
allr=list(el); hm=lambda i:told(i) and X[i].get("source")=="harness"
R["R5strict"]=est(allr,lambda i:el[i]["rule"]=="R5" and not hm(i)); R["R58strict"]=est(allr,lambda i:el[i]["rule"]=="R8" or (el[i]["rule"]=="R5" and not hm(i))); R["anystrict"]=est(allr,lambda i:el[i]["rule"]!="none" and not(el[i]["rule"]=="R5" and hm(i)))
for k in("R5strict","R58strict","anystrict"): print(k,fm(R[k]))
od=[i for i in el if el[i]["on_disk"] in("yes","no") and EV[i]["on_disk"]=="found"]; yes=lambda i:el[i]["on_disk"]=="yes"; tc=lambda i:T[(el[i]["repo"],el[i]["number"])]
R["disk"]={"all":est(od,yes),"compaction":est([i for i in od if tc(i)<=COMP],yes),"history":est([i for i in od if not tc(i)&COMP],yes),"content only":est([i for i in od if el[i]["failure"] in CONTENT],yes)}; print("disk",{k:fm(v) for k,v in R["disk"].items()}); print("disk by class",collections.Counter((el[i]["failure"],el[i]["on_disk"]) for i in od))
R["terms_quiet"]={"compaction":est([i for i in el if tc(i)<=COMP],quiet),"history":est([i for i in el if not tc(i)&COMP],quiet)}; print("terms quiet",{k:fm(v) for k,v in R["terms_quiet"].items()})
R["terms_told_content"]={k:est([i for i in G["content"] if (tc(i)<=COMP if k=="compaction" else not tc(i)&COMP)],told) for k in("compaction","history")}
rt=collections.defaultdict(lambda:[0,0])
for i in el: rt[el[i]["rule"]][0]+=told(i); rt[el[i]["rule"]][1]+=1
R["rule_told"]=dict(rt); print("told by rule",dict(rt)); 
def draws(ids,fn,n=10000):
    V=collections.defaultdict(list)
    for i in ids: V[el[i]["repo"]].append(bool(fn(i)))
    c=[(sum(v),len(v)) for v in V.values()]; return [sum(rng.binomialvariate(l,k/l)/l for k,l in c)/len(c) for _ in range(n)]
def gap(a,b,fn=told):
    x,y=draws(G[a],fn),draws(G[b],fn); z=sorted(p-q for p,q in zip(x,y)); return [est(G[a],fn,10)[0]-est(G[b],fn,10)[0],z[250],z[9749]]
R["gap_AF_content"]=gap("attempt_failed","content"); R["gap_QS_content"]=gap("quiet_stall","content"); print("gaps",R["gap_AF_content"],R["gap_QS_content"])
LB=json.load(open(W+"/out/labels-workflow.json")); LB=LB.get("result",LB) if isinstance(LB,dict) else LB; LA={x["id"]:x for r in LB for x in r["a"]}; LL={x["id"]:x for r in LB for x in r["b"]}
SS={"main":el,"agreed":[i for i in el if LA[i]["failure"]==LL[i]["failure"] and LA[i]["notice"]==LL[i]["notice"]],"compaction":[i for i in el if tc(i)<=COMP],"nolcmx":[i for i in el if el[i]["repo"]!="lcm-x"],"harness":[i for i in el if el[i]["repo"] not in("lcm-x","lossless-claw")],"nodup":[i for i in el if key[i]["reason"]!="DUPLICATE"],"inuse":[i for i in el if EV[i]["origin"]=="met_in_use"]}
R["robust"]={n:{g:est([i for i in G[g] if i in set(ids)],told,4000) for g in("attempt_failed","quiet_stall","content")} for n,ids in SS.items()}
for n,v in R["robust"].items(): print("robust",n,{g:fm(e) for g,e in v.items()})
for g in R["robust"]["main"]: R["robust"]["main"][g]=R["groups"][g]["told"]
R["rest_told"]=est(G["no_throw"],told); R["n_throws"]=len(G["throws"])
json.dump(X,open(O+"/mech-final.json","w"),indent=0); json.dump(R,open(O+"/mech.json","w"),indent=1)
