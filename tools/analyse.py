"""Merge labels, agreement, shares. Written before any label was read. Usage: analyse.py W workflow-output.json OUTDIR"""
import json,sys,random,collections,os,re
W,WF,OUT=sys.argv[1:4]; os.makedirs(OUT,exist_ok=True)
E=dict(eligible="yes no".split(),failure="gone dropped_by_summary hidden repeated malformed no_progress needless misaccounted behaviour cost_wait other not_applicable".split(),trigger="auto_compaction manual_compaction resume_restart undo_edit branch_fork crash_kill concurrency model_switch large_output upgrade other not_stated not_applicable".split(),notice="error_shown silent not_stated not_applicable".split(),on_disk="yes no not_stated not_applicable".split(),consequence="wrong_action session_unusable work_lost_or_redone money_or_time confusion_only not_stated not_applicable".split(),rule="R1 R2 R3 R4 R5 R6 R7 R8 none not_applicable".split())
F=list(E); key=json.load(open(W+"/key.json")); d=json.loads(open(WF).read()); d=d.get("result",d) if isinstance(d,dict) else d
A,B,C,why={},{},collections.defaultdict(dict),{}
for r in d:
    for x in r["a"]:
        if x["id"] in key: A[x["id"]]=x
    for x in r["b"]:
        if x["id"] in key: B[x["id"]]=x
    for x in (r.get("c") or []):
        if x["value"] in E.get(x["label"],[]): C[x["id"]][x["label"]]=x["value"]
final,miss={},[]
for i in key:
    if i not in A or i not in B: miss.append((i,"label")); continue
    f={k:(A[i][k] if A[i][k]==B[i][k] else C[i].get(k)) for k in F}
    if f["eligible"]=="no": f={k:"not_applicable" for k in F}|{"eligible":"no"}
    if None in f.values(): miss.append((i,[k for k in F if f[k] is None])); 
    final[i]=f|{"repo":key[i]["repo"],"number":key[i]["number"],"why":A[i]["why"]}
json.dump(final,open(OUT+"/final.json","w"),indent=0,ensure_ascii=False)
def kappa(P):
    n=len(P); po=sum(a==b for a,b in P)/n; ca=collections.Counter(a for a,_ in P); cb=collections.Counter(b for _,b in P)
    pe=sum(ca[k]*cb[k] for k in ca)/n/n; return n,po,(po-pe)/(1-pe) if pe<1 else 1.0
def agree(X,Y,name):
    ids=[i for i in X if i in Y]; res={}
    for k in F:
        P=[(X[i][k],Y[i][k]) for i in ids if k=="eligible" or (X[i]["eligible"]=="yes" and Y[i]["eligible"]=="yes")]
        if P: res[k]=kappa(P)
    print("AGREEMENT",name,{k:f"n={v[0]} raw={v[1]:.2f} k={v[2]:.2f}" for k,v in res.items()}); return res
R={"agree_AB":agree(A,B,"Opus-Sonnet")}
G={}
import glob
for p in sorted(glob.glob(W+"/gemini/r*.txt")):
    t=open(p).read(); m=re.search(r"\[.*\]",t,re.S)
    try:
        for x in json.loads(m.group(0)):
            if x.get("id") in key and all(x.get(k) in E[k] for k in F): G[x["id"]]=x
    except Exception as e: print("gemini packet unreadable",os.path.basename(p),str(e)[:60])
if G: R["agree_final_G"]=agree({i:final[i] for i in final if None not in final[i].values()},G,"final-Gemini"); R["agree_A_G"]=agree(A,G,"Opus-Gemini")
repos=sorted({v["repo"] for v in key.values()}); ENG=["lcm-x","lossless-claw"]; HAR=[r for r in repos if r not in ENG]
el={r:[f for f in final.values() if f["repo"]==r and f["eligible"]=="yes"] for r in repos}
print("ELIGIBLE",{r:len(v) for r,v in el.items()},"total",sum(map(len,el.values())),"missing",len(miss),miss[:6])
frame={r:len(json.load(open(f"{W}/frame/{r}.json"))) for r in repos}
rng=random.Random(20261225)
def est(fn,rs,n=10000,w=None):
    """fn(report)->None (not in denominator) or bool; mean of repository shares."""
    V={r:[x for x in map(fn,el[r]) if x is not None] for r in rs}; V={r:v for r,v in V.items() if v}
    ww={r:(w[r] if w else 1) for r in V}; T=sum(ww.values())
    pt=sum(ww[r]*sum(v)/len(v) for r,v in V.items())/T; bs=[]
    cnt={r:(sum(v),len(v)) for r,v in V.items()}
    for _ in range(n):
        bs.append(sum(ww[r]*rng.binomialvariate(l,k/l)/l for r,(k,l) in cnt.items())/T)
    bs.sort(); return dict(share=pt,lo=bs[int(.025*n)],hi=bs[int(.975*n)-1],k=sum(k for k,_ in cnt.values()),n=sum(l for _,l in cnt.values()))
def fmt(e): return f"{100*e['share']:.1f} [{100*e['lo']:.1f},{100*e['hi']:.1f}] ({e['k']}/{e['n']})"
sets={"all11":repos,"harness9":HAR,"engines2":ENG,"without_lcmx":[r for r in repos if r!="lcm-x"]}
for k in F[1:]:
    R[k]={}
    for v in E[k]:
        if v=="not_applicable" and k!="on_disk": continue
        fn=lambda f,k=k,v=v: f[k]==v
        R[k][v]={s:est(fn,rs,2000 if s!="all11" else 10000) for s,rs in sets.items()}|{"frame_weighted":est(fn,repos,2000,frame),"by_repo":{r:(sum(map(fn,el[r])),len(el[r])) for r in repos}}
        print(f"{k:12s}{v:22s} all {fmt(R[k][v]['all11']):34s} harness {fmt(R[k][v]['harness9']):34s} engines {fmt(R[k][v]['engines2'])}")
MISS={"gone","hidden"}
R["E1_silent"]=est(lambda f:f["notice"]=="silent",repos); R["E1_silent_of_stated"]=est(lambda f:None if f["notice"]=="not_stated" else f["notice"]=="silent",repos)
R["E2_engines"]={v:est(lambda f,v=v:f["failure"]==v,ENG) for v in E["failure"][:-1]}
R["E3_on_disk"]=est(lambda f:f["on_disk"]=="yes" if f["on_disk"]!="not_applicable" else None,repos)
R["E3_on_disk_of_stated"]=est(lambda f:f["on_disk"]=="yes" if f["on_disk"] in("yes","no") else None,repos)
R["E4_rule"]=est(lambda f:f["rule"]!="none",repos)
for k in("E1_silent","E1_silent_of_stated","E3_on_disk","E3_on_disk_of_stated","E4_rule"): print(k,fmt(R[k]))
def cross(a,b):
    c=collections.Counter((f[a],f[b]) for r in repos for f in el[r]); return {f"{x}|{y}":n for (x,y),n in c.items()}
for a,b in(("failure","notice"),("failure","rule"),("failure","consequence"),("failure","trigger"),("notice","consequence")): R[f"x_{a}_{b}"]=cross(a,b)
# protocol change 1 (2026-12-25, before any label was read): do the search terms drive the mix?
COMP={"compaction","compact","compacted","compacting","autocompact","context compression","context window"}
FR={(r,x["number"]):{t.strip(chr(34)) for t in x["terms"]} for r in repos for x in json.load(open(f"{W}/frame/{r}.json"))}
grp=lambda f:"compaction" if FR[(f["repo"],f["number"])]<=COMP else "history" if not FR[(f["repo"],f["number"])]&COMP else "both"
R["by_terms"]={g:{v:est(lambda f,v=v,g=g:(f["failure"]==v) if grp(f)==g else None,repos,2000) for v in E["failure"][:-1]}|{"silent":est(lambda f,g=g:(f["notice"]=="silent") if grp(f)==g else None,repos,2000)} for g in("compaction","history")}
for g in R["by_terms"]: print("TERMS",g,{v:fmt(e) for v,e in R["by_terms"][g].items()})
R["fixed"]={r:dict(closed=sum(key[i]["state"]=="CLOSED" for i in final if final[i]["repo"]==r and final[i]["eligible"]=="yes"),merged=sum(bool(key[i]["prs"]) for i in final if final[i]["repo"]==r and final[i]["eligible"]=="yes"),n=len(el[r])) for r in repos}
R["meta"]=dict(frame=frame,eligible={r:len(v) for r,v in el.items()},missing=miss)
json.dump(R,open(OUT+"/results.json","w"),indent=1)
