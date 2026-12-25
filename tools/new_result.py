"""Change 15: the test on four new projects. Written before the quotes and mechanisms were returned. Usage: new_result.py X workflow-output.json"""
import json,sys,re,collections,random
X,WF=sys.argv[1:3]; O=X+"/out"; d=json.load(open(WF)); d=d.get("result",d); json.dump(d,open(O+"/quotes-mechanisms.json","w")); F=json.load(open(O+"/final.json")); K=json.load(open(X+"/key.json")); it={x["id"]:x for x in json.load(open(X+"/items.json"))}
n=lambda s:re.sub(r"[\s*_`>\\]+","",s).lower(); el=[i for i in F if F[i]["eligible"]=="yes"]; txt={i:n(it[i]["title"]+"\n"+it[i]["body"]+"\n"+"\n".join(it[i]["comments"])) for i in el}; EV={}
for r in d["quotes"]:
    for x in r["items"]:
        if x["id"] in txt: EV[x["id"]]={k:("none" if not x[k+"_quote"].strip() else "found" if n(x[k+"_quote"]) in txt[x["id"]] else "bad") for k in("failure","notice","on_disk")}|{"origin":x["origin"],"q":x["notice_quote"]}
A={x["id"]:x["mechanism"] for r in d["mech"] for x in r["a"]};B={x["id"]:x["mechanism"] for r in d["mech"] for x in r["b"]};C={x["id"]:x["mechanism"] for r in d["mech"] for x in (r["c"] or [])}
st=[i for i in el if F[i]["failure"]=="no_progress"]; M={i:{"mechanism":A[i] if A.get(i)==B.get(i) else C.get(i,"unclear")} for i in st}
print("no evidence row",[i for i in el if i not in EV],"no mechanism",[i for i in st if i not in A or i not in B],"mechanism agreement",sum(A[i]==B[i] for i in st),len(st),collections.Counter(m["mechanism"] for m in M.values()))
print("notice quotes",collections.Counter((F[i]["notice"],EV[i]["notice"]) for i in el))
json.dump(EV,open(O+"/evidence.json","w"),indent=0); json.dump(M,open(O+"/mech-final.json","w"),indent=0)
rng=random.Random(20261225); no=lambda i:F[i]["notice"] if EV[i]["notice"]=="found" else "not_stated"; T={}
for r in {v["repo"] for v in K.values()}:
    for x in json.load(open(f"{X}/frame/{r}.json")): T[(r,x["number"])]={t.strip('"') for t in x["terms"]}
Q={"never_started","hung","looped","freed_too_little"}; CC={"gone","dropped_by_summary","hidden","repeated"}
G={"failed":[i for i in st if M[i]["mechanism"]=="attempt_failed"],"stall":[i for i in st if M[i]["mechanism"] in Q],"content":[i for i in el if F[i]["failure"] in CC]}
def est(ids,fn,k=10000):
    V=collections.defaultdict(list)
    for i in ids: V[F[i]["repo"]].append(bool(fn(i)))
    c=[(sum(v),len(v)) for v in V.values()]; D=[sum(rng.binomialvariate(l,a/l)/l for a,l in c)/len(c) for _ in range(k)]; return sum(a/l for a,l in c)/len(c),D,sum(a for a,_ in c),len(ids)
q=lambda D:[sorted(D)[int(.025*len(D))],sorted(D)[int(.975*len(D))-1]]; R={}
def row(name,keep=lambda i:True,fn=lambda i:no(i)=="error_shown",cont=None):
    e={g:est([i for i in (cont if g=="content" and cont is not None else ids) if keep(i)],fn) for g,ids in G.items() if any(keep(i) for i in ids)}; o={g:[x[0],*q(x[1]),x[2],x[3]] for g,x in e.items()}
    for a in("failed","stall"):
        if a in e and "content" in e: o["gap "+a]=[e[a][0]-e["content"][0],*q([x-y for x,y in zip(e[a][1],e["content"][1])])]
    R[name]=o; print(f"{name:36s}"," ".join(f"{g} {100*v[0]:.0f} [{100*v[1]:.0f},{100*v[2]:.0f}]"+(f" {v[3]}/{v[4]};" if len(v)>3 else ";") for g,v in o.items()))
row("MAIN: four projects"); row("without t3code",lambda i:F[i]["repo"]!="t3code"); row("without only 'context window'",lambda i:T[(F[i]["repo"],F[i]["number"])]!={"context window"}); row("state either answer",lambda i:no(i)!="not_stated")
row("lost content only",cont=[i for i in G["content"] if F[i]["failure"]!="repeated"]); row("met in use",lambda i:EV[i]["origin"]=="met_in_use"); row("nobody told",fn=lambda i:no(i)=="silent")
for r in sorted({F[i]["repo"] for i in el}): R["repo "+r]={g:[sum(no(i)=="error_shown" for i in ids if F[i]["repo"]==r),sum(F[i]["repo"]==r for i in ids)] for g,ids in G.items()}; print(r,R["repo "+r])
m=R["MAIN: four projects"]; v=lambda g:"holds" if g[1]>0 else "fails" if g[2]<0 else "unclear"; R["verdict"]={"first (stall v content)":v(m["gap stall"]),"second (failed v content)":v(m["gap failed"]),"third (content at most 25%)":m["content"][0]<=.25}; print(R["verdict"]); json.dump(R,open(O+"/new-result.json","w"),indent=1)
