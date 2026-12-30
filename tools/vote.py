"""Protocol change 21 (d): notice by majority of three companies, in our groups. Usage: vote.py W CARBON.json SOL.json OUT.json"""
import json,sys,random,collections
W,CA,SO,OUT=sys.argv[1:5]; F=json.load(open(W+"/out/final.json")); M=json.load(open(W+"/out/mech-final.json")); EV=json.load(open(W+"/out/evidence.json"))
C,S=[(lambda d:d.get("labels",d))(json.load(open(p))) for p in(CA,SO)]; lost={"gone","dropped_by_summary","hidden","repeated"}; quiet={"never_started","hung","looped","freed_too_little"}
def grp(i):
    f,m=F[i]["failure"],M.get(i,{}).get("mechanism"); return None if F[i]["eligible"]!="yes" else "content" if f in lost else "failed" if (f,m)==("no_progress","attempt_failed") else "stall" if f=="no_progress" and m in quiet else None
two=lambda x:x["notice"] if x["q"]=="found" or x["notice"] not in("error_shown","silent") else "not_stated"
ours=lambda i:F[i]["notice"] if EV[i]["notice"]=="found" else "not_stated"
I=[i for i in F if grp(i) and i in C and i in S]; votes={i:(ours(i),two(C[i]),two(S[i])) for i in I}
err=lambda i:sum(v=="error_shown" for v in votes[i])>=2
rng=random.Random(20261225); R={}
def draws(ids,k=10000):
    V=collections.defaultdict(list); [V[F[i]["repo"]].append(err(i)) for i in ids]; c=[(sum(v),len(v)) for v in V.values()]
    return sum(a/l for a,l in c)/len(c),[sum(rng.binomialvariate(l,a/l)/l for a,l in c)/len(c) for _ in range(k)],sum(a for a,_ in c),len(ids)
ci=lambda d:[sorted(d)[int(.025*len(d))],sorted(d)[int(.975*len(d))-1]]; D={}
for g in("failed","stall","content"): e,d,k,n=draws([i for i in I if grp(i)==g]); D[g]=(e,d); R[g]=[e,*ci(d),k,n]
for g in("failed","stall"): R["gap "+g]=[D[g][0]-D["content"][0],*ci([a-b for a,b in zip(D[g][1],D["content"][1])])]
E=lambda k:[v[k]=="error_shown" for v in votes.values()]
R["all three agree on error shown or not"]=sum(len({v=="error_shown" for v in t})==1 for t in votes.values())/len(I); R["reports"]=len(I)
R["all three agree, by group"]={g:[sum(len({v=="error_shown" for v in votes[i]})==1 for i in I if grp(i)==g),sum(grp(i)==g for i in I)] for g in("failed","stall","content")}
json.dump(R,open(OUT,"w"),indent=1); print({k:([round(100*z) for z in v[:3]]+v[3:] if isinstance(v,list) else v) for k,v in R.items()})
