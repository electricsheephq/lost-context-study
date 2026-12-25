"""Main comparison after the evidence check (protocol change 9): only quote-backed notice labels count. Usage: told.py W OUT"""
import json,sys,random,collections
W,O=sys.argv[1:3]; F=json.load(open(O+"/final.json")); EV=json.load(open(O+"/evidence.json")); key=json.load(open(W+"/key.json"))
LB=json.load(open(O+"/labels-workflow.json")); LB=LB.get("result",LB) if isinstance(LB,dict) else LB
A={x["id"]:x for r in LB for x in r["a"]}; B={x["id"]:x for r in LB for x in r["b"]}
COMP={"compaction","compact","compacted","compacting","autocompact","context compression","context window"}; T={}
for r in {v["repo"] for v in key.values()}:
    for x in json.load(open(f"{W}/frame/{r}.json")): T[(r,x["number"])]={t.strip('"') for t in x["terms"]}
el={i:f for i,f in F.items() if f["eligible"]=="yes"}; repos=sorted({f["repo"] for f in el.values()})
CONTENT={"gone","dropped_by_summary","hidden","repeated"}; STALL={"no_progress"}; rng=random.Random(20261225)
N=lambda i:el[i]["notice"] if EV[i]["notice"]=="found" else "not_stated"
def est(ids,fn,cl,n=4000):
    V=collections.defaultdict(list)
    for i in ids:
        if el[i]["failure"] in cl: V[el[i]["repo"]].append(fn(i))
    c=[(sum(v),len(v)) for v in V.values()]
    b=sorted(sum(rng.binomialvariate(l,k/l)/l for k,l in c)/len(c) for _ in range(n)); return [sum(k/l for k,l in c)/len(c),b[int(.025*n)],b[int(.975*n)-1],sum(k for k,_ in c),sum(l for _,l in c),len(c)],b
told=lambda i:N(i)=="error_shown"; quiet=lambda i:N(i)=="silent"; C=list(el); R={}
S={"main":C,"both labellers agreed first time":[i for i in C if A[i]["failure"]==B[i]["failure"] and A[i]["notice"]==B[i]["notice"]],"compaction terms only":[i for i in C if T[(el[i]["repo"],el[i]["number"])]<=COMP],"history terms only":[i for i in C if not T[(el[i]["repo"],el[i]["number"])]&COMP],
"without LCM-X":[i for i in C if el[i]["repo"]!="lcm-x"],"nine harnesses":[i for i in C if el[i]["repo"] not in("lcm-x","lossless-claw")],"without reports closed as duplicate":[i for i in C if key[i]["reason"]!="DUPLICATE"],"met in use only":[i for i in C if EV[i]["origin"]=="met_in_use"]}
for n,ids in S.items():
    R[n]={}
    for q,fn in(("told",told),("quiet",quiet)):
        (c,bc),(s,bs)=est(ids,fn,CONTENT),est(ids,fn,STALL); d=sorted(x-y for x,y in zip(rng.sample(bc,4000),rng.sample(bs,4000))); R[n][q]=dict(content=c,stall=s,diff=[c[0]-s[0],d[100],d[3899]])
    f=lambda e:f"{100*e[0]:.0f} [{100*e[1]:.0f},{100*e[2]:.0f}] {e[3]}/{e[4]}"; print(f"{n:38s} TOLD c {f(R[n]['told']['content'])} s {f(R[n]['told']['stall'])} | QUIET c {f(R[n]['quiet']['content'])} s {f(R[n]['quiet']['stall'])}")
print("diff told",R["main"]["told"]["diff"],"quiet",R["main"]["quiet"]["diff"])
pr={r:{k:[sum(1 for i in C if el[i]["repo"]==r and el[i]["failure"] in cl and N(i)==z) for z in("error_shown","silent","not_stated")] for k,cl in(("content",CONTENT),("stall",STALL))} for r in repos}; R["per_repo"]=pr
print(pr); g=lambda v,j:v[j]/sum(v); print("told higher for stalls in",sum(g(v["stall"],0)>g(v["content"],0) for v in pr.values()),"quiet higher for content in",sum(g(v["content"],1)>g(v["stall"],1) for v in pr.values()),"of",len(pr))
R["by_class"]={k:[sum(1 for i in C if el[i]["failure"]==k and N(i)==z) for z in("error_shown","silent","not_stated")] for k in sorted({f["failure"] for f in el.values()})}; print("by class told/quiet/none",R["by_class"])
al=set(f["failure"] for f in el.values()); R["all_told"]=est(C,told,al)[0]; R["all_quiet"]=est(C,quiet,al)[0]; print("all",R["all_told"],R["all_quiet"])
od=lambda i:el[i]["on_disk"] in("yes","no") and EV[i]["on_disk"]=="found"; R["on_disk"]=est([i for i in C if od(i)],lambda i:el[i]["on_disk"]=="yes",al)[0]; R["on_disk_applies"]=sum(el[i]["on_disk"]!="not_applicable" for i in C); print("on disk, quoted",R["on_disk"],"applies",R["on_disk_applies"])
json.dump(R,open(O+"/told.json","w"),indent=1)
