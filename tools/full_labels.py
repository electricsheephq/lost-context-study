"""Protocol change 22: the comparison with the third company's labels alone, from eligibility to groups. One sample per call.
Usage: full_labels.py D OUT.json FOLDER... (each FOLDER holds batches.json or shares D/carbon/batches.json, and replies rNN.txt); SOURCES=folder with s*.txt"""
import json,re,sys,random,collections,os,glob
D,OUT=sys.argv[1:3]; F=json.load(open(D+"/out/final.json")); M=json.load(open(D+"/out/mech-final.json")); EV=json.load(open(D+"/out/evidence.json")); it={x["id"]:x for x in json.load(open(D+"/items.json"))}
n=lambda s:re.sub(r"[\s*_`>\\]+","",s).lower(); X={}; bad=[]
for fo in sys.argv[3:]:
    B=json.load(open(fo+"/batches.json" if os.path.exists(fo+"/batches.json") else D+"/carbon/batches.json"))
    for k,b in enumerate(B,1):
        p=f"{fo}/r{k:02d}.txt"; t=open(p).read() if os.path.exists(p) else ""; m=re.search(r"\[\s*\{.*\}\s*\]",t,re.S)
        try: L=json.loads(m.group(0),strict=False)
        except Exception as e: bad.append((os.path.basename(fo),k,str(e)[:60])); continue
        for x in L:
            if x.get("id") in b: X[x["id"]]=x
        if {x.get("id") for x in L}!=set(b): bad.append((os.path.basename(fo),k,"ids"))
lost={"gone","dropped_by_summary","hidden","repeated"}; Q={"never_started","hung","looped","freed_too_little"}; q=collections.Counter()
txt=lambda i:n(it[i]["title"]+"\n"+it[i]["body"]+"\n"+"\n".join(it[i]["comments"]))
for i,x in X.items():
    f="none" if not (x.get("notice_quote") or "").strip() else "found" if n(x["notice_quote"]) in txt(i) else "bad"; x["q"]=f
    x["N"]=x["notice"] if f=="found" or x["notice"] not in("error_shown","silent") else "not_stated"; q[f"{x['notice']}|{f}"]+=1
g=lambda e,f,m:"not eligible" if e!="yes" else "content" if f in lost else "failed" if (f,m)==("no_progress","attempt_failed") else "stall" if f=="no_progress" and m in Q else "other"
G0={i:g(F[i]["eligible"],F[i]["failure"],M.get(i,{}).get("mechanism")) for i in X}; G1={i:g(x["eligible"],x["failure"],x.get("mechanism")) for i,x in X.items()}
S={}
for p in glob.glob(os.environ.get("SOURCES","/nonexistent")+"/s*.txt"):
    m=re.search(r"\[\s*\{.*\}\s*\]",open(p).read(),re.S); S.update({x["id"]:x["source"] for x in json.loads(m.group(0),strict=False)} if m else {})
rng=random.Random(20261225)
def draws(ids,fn,k=10000,jeff=False):
    V=collections.defaultdict(list); [V[F[i]["repo"]].append(bool(fn(i))) for i in ids]; c=[(sum(v),len(v)) for v in V.values()]
    d=[sum((rng.betavariate(a+.5,l-a+.5) if jeff else rng.binomialvariate(l,a/l)/l) for a,l in c)/len(c) for _ in range(k)]; return sum(a/l for a,l in c)/len(c),d,sum(a for a,_ in c),len(ids)
ci=lambda d:[sorted(d)[int(.025*len(d))],sorted(d)[int(.975*len(d))-1]]; err=lambda i:X[i]["N"]=="error_shown"
R={"reports":len(X),"bad":bad,"quotes":dict(q),"eligible":sum(x["eligible"]=="yes" for x in X.values()),"errors without a source":sum(err(i) and i not in S for i in X)}
for name,fn in [("error shown",err)]+([("harness raised it",lambda i:err(i) and S.get(i)=="harness"),("provider raised it",lambda i:err(i) and S.get(i)=="provider")] if S else []):
    r={}; dr={}
    for jeff in(False,True):
        for k in("failed","stall","content"):
            e,d,a,l=draws([i for i in X if G1[i]==k],fn,jeff=jeff); dr[k]=(e,d); r.setdefault(k,[e,*ci(d),a,l])
        for k in("failed","stall"): r["gap "+k+(" (Jeffreys)" if jeff else "")]=[dr[k][0]-dr["content"][0],*ci([a-b for a,b in zip(dr[k][1],dr["content"][1])])]
    R[name]=r; print(name,{k:[round(100*z) for z in v[:3]]+v[3:] for k,v in r.items()})
def kap(P):
    k=len(P); po=sum(a==b for a,b in P)/k; ca,cb=collections.Counter(a for a,_ in P),collections.Counter(b for _,b in P); pe=sum(ca[v]*cb[v] for v in ca)/k/k; return [k,round(po,3),round((po-pe)/(1-pe),3)]
R["agree eligible"]=kap([(F[i]["eligible"],X[i]["eligible"]) for i in X]); both=[i for i in X if F[i]["eligible"]==X[i]["eligible"]=="yes"]; R["agree failure class"]=kap([(F[i]["failure"],X[i]["failure"]) for i in both])
ours=lambda i:F[i]["notice"]=="error_shown" and EV[i]["notice"]=="found"; R["agree error shown or not"]=kap([(ours(i),err(i)) for i in both])
R["groups, ours > its"]={f"{a} > {b}":v for (a,b),v in sorted(collections.Counter((G0[i],G1[i]) for i in X).items())}
R["enter"]={k:sum(G1[i]==k!=G0[i] for i in X) for k in("failed","stall","content")}; R["leave"]={k:sum(G0[i]==k!=G1[i] for i in X) for k in("failed","stall","content")}
print({k:v for k,v in R.items() if k not in("error shown","harness raised it","provider raised it")})
R["labels"]={i:{k:x.get(k) for k in("eligible","failure","mechanism","notice","q","on_disk","rule")}|({"source":S[i]} if i in S else {}) for i,x in sorted(X.items())}; json.dump(R,open(OUT,"w"),indent=1)
