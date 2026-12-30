"""Protocol changes 14 and 21 (REPLIES=folder with the replies): compare the blind labels of the second company's model with ours. Usage: carbon_labels.py W OUT.json [n packets]"""
import json,re,sys,random,collections,os
W,OUT=sys.argv[1:3]; D=os.environ.get("REPLIES",W+"/carbon"); B=json.load(open(W+"/carbon/batches.json")); B=B[:int(sys.argv[3])] if len(sys.argv)>3 else B
F=json.load(open(W+"/out/final.json")); M=json.load(open(W+"/out/mech-final.json")); EV=json.load(open(W+"/out/evidence.json")); it={x["id"]:x for x in json.load(open(W+"/items.json"))}
n=lambda s:re.sub(r"[\s*_`>\\]+","",s).lower(); X={}; bad=[]
for k,b in enumerate(B,1):
    p=f"{D}/r{k:02d}.txt"; t=open(p).read() if os.path.exists(p) else ""; m=re.search(r"\[\s*\{.*\}\s*\]",t,re.S)
    try: L=json.loads(m.group(0),strict=False)
    except Exception as e: bad.append((k,str(e)[:80])); continue
    for x in L:
        if x.get("id") in b: X[x["id"]]=x
    if {x.get("id") for x in L}!=set(b): bad.append((k,"ids",sorted(set(b)^{x.get("id") for x in L})))
C={"gone","dropped_by_summary","hidden","repeated"}; Q={"never_started","hung","looped","freed_too_little"}
txt=lambda i:n(it[i]["title"]+"\n"+it[i]["body"]+"\n"+"\n".join(it[i]["comments"]))
qs=collections.Counter()
for i,x in X.items():
    x["q"]="none" if not (x.get("notice_quote") or "").strip() else "found" if n(x["notice_quote"]) in txt(i) else "bad"
    x["N"]=x["notice"] if x["q"]=="found" or x["notice"] not in("error_shown","silent") else "not_stated"; qs[(x["notice"],x["q"])]+=1
ours=lambda i:F[i]["notice"] if F[i]["eligible"]=="yes" and EV[i]["notice"]=="found" else "not_stated"
def grp(e,f,m): return None if e!="yes" else "content" if f in C else "attempt_failed" if (f,m)==("no_progress","attempt_failed") else "quiet_stall" if f=="no_progress" and m in Q else "other"
G0={i:grp(F[i]["eligible"],F[i]["failure"],M.get(i,{}).get("mechanism")) for i in X}; G1={i:grp(x["eligible"],x["failure"],x.get("mechanism")) for i,x in X.items()}
rng=random.Random(20261225)
def draws(ids,fn,k=10000):
    V=collections.defaultdict(list)
    for i in ids: V[F[i]["repo"]].append(fn(i))
    c=[(sum(v),len(v)) for v in V.values()]; return sum(a/l for a,l in c)/len(c),[sum(rng.binomialvariate(l,a/l)/l for a,l in c)/len(c) for _ in range(k)],sum(a for a,_ in c),len(ids),len(c)
def ci(d): d=sorted(d); return [d[int(.025*len(d))],d[int(.975*len(d))-1]]
def kap(P):
    k=len(P); po=sum(a==b for a,b in P)/k; ca,cb=collections.Counter(a for a,_ in P),collections.Counter(b for _,b in P); pe=sum(ca[v]*cb[v] for v in ca)/k/k; return [k,round(po,3),round((po-pe)/(1-pe),3) if pe<1 else None]
R={"packets":len(B),"labelled":len(X),"bad":bad,"quotes":{f"{a}|{b}":v for (a,b),v in qs.items()}}
def shares(G,N,name):
    r={}; dr={}
    for g in("attempt_failed","quiet_stall","content"):
        ids=[i for i in X if G[i]==g]
        if not ids: continue
        for lab in("error_shown","silent"):
            e,d,k,l,c=draws(ids,lambda i:N(i)==lab); r[f"{g}|{lab}"]=[e,*ci(d),k,l,c]
            if lab=="error_shown": dr[g]=(e,d)
    for a in("attempt_failed","quiet_stall"):
        if a in dr and "content" in dr: r[f"gap {a}-content"]=[dr[a][0]-dr["content"][0],*ci([p-q for p,q in zip(dr[a][1],dr["content"][1])])]
    R[name]=r; print(name); [print("  ",k,[round(100*z) for z in v[:3]],v[3:]) for k,v in r.items()]
N1=lambda i:X[i]["N"]
S=B[0]+B[1]+B[2]+B[3] if len(B)>=4 else []
main=[i for i in X if G0[i] in("attempt_failed","quiet_stall","content")]
print(R["packets"],R["labelled"],"bad",bad,"quotes",R["quotes"])
for name,ids in(("sheet",[i for i in S if i in X]),("groups",main)):
    e=[i for i in ids if F[i]["eligible"]=="yes" and X[i]["eligible"]=="yes"]; r={"eligible":kap([(F[i]["eligible"],X[i]["eligible"]) for i in ids])} if ids else {}
    if e:
        for l in("failure","on_disk","rule"): r[l]=kap([(F[i][l],X[i][l]) for i in e])
        r["notice, before the quote check"]=kap([(F[i]["notice"],X[i]["notice"]) for i in e]); r["notice"]=kap([(ours(i),N1(i)) for i in e]); r["error shown or not"]=kap([(ours(i)=="error_shown",N1(i)=="error_shown") for i in e])
        st=[i for i in e if F[i]["failure"]=="no_progress"==X[i]["failure"]]; r["mechanism"]=kap([(M[i]["mechanism"],X[i]["mechanism"]) for i in st]) if st else None
        r["notice table"]={f"{a}>{b}":v for (a,b),v in sorted(collections.Counter((ours(i),N1(i)) for i in e).items())}
    R["agree "+name]=r; print(name,json.dumps(r))
shares(G0,ours,"ours, same reports"); shares(G0,N1,"a: our groups, its notice"); shares(G1,N1,"b: its groups, its notice")
R["group table"]={f"{a}>{b}":v for (a,b),v in sorted(collections.Counter((str(G0[i]),str(G1[i])) for i in main).items())}; print(R["group table"])
R["labels"]={i:{k:x.get(k) for k in("eligible","failure","mechanism","notice","q","on_disk","rule")} for i,x in sorted(X.items())}; json.dump(R,open(OUT,"w"),indent=1)
