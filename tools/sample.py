"""Seeded sample of 100 per repository, fetch the first six comments, write blind batches. Run: sample.py W"""
import json,random,subprocess,sys,os,time,hashlib,re
from concurrent.futures import ThreadPoolExecutor
W=sys.argv[1]; sys.path.insert(0,W+"/tools")
REPOS={"claude-code":"anthropics/claude-code","codex":"openai/codex","openclaw":"openclaw/openclaw","hermes":"NousResearch/hermes-agent","opencode":"anomalyco/opencode","pi":"earendil-works/pi","gemini-cli":"google-gemini/gemini-cli","cline":"cline/cline","goose":"aaif-goose/goose","lcm-x":"electricsheephq/lcm-x","lossless-claw":"Martian-Engineering/lossless-claw"}
S=[]
for k in sorted(REPOS):
    d=sorted(json.load(open(f"{W}/frame/{k}.json")),key=lambda r:r["number"])
    pick=random.Random(20261225).sample(d,100)
    for r in pick: S.append(dict(repo=k,**r))
def chunk(j):
    k,ns=j; o,n=REPOS[k].split("/")
    q="query{repository(owner:\"%s\",name:\"%s\"){%s}}"%(o,n," ".join(f"i{x}:issue(number:{x}){{comments(first:6){{nodes{{body author{{__typename}}}}}}}}" for x in ns))
    for t in range(5):
        r=subprocess.run(["gh","api","graphql","-f","query="+q],capture_output=True,text=True)
        try:
            d=json.loads(r.stdout)["data"]["repository"]; return {(k,x):[c for c in d[f"i{x}"]["comments"]["nodes"]] for x in ns}
        except Exception: time.sleep(2*(t+1))
    raise RuntimeError(k+str(ns)+r.stderr[:200])
jobs=[]
for k in REPOS:
    ns=[r["number"] for r in S if r["repo"]==k]; jobs+=[(k,ns[i:i+25]) for i in range(0,100,25)]
C={}
with ThreadPoolExecutor(6) as ex:
    for d in ex.map(chunk,jobs): C.update(d)
random.Random(7).shuffle(S)
key={}; items=[]
for i,r in enumerate(S):
    id=f"F{i+1:04d}"; key[id]=dict(repo=r["repo"],number=r["number"],created=r["created"],closed=r["closed"],state=r["state"],reason=r["reason"],prs=r["prs"],author_type=r["author_type"],labels=r["labels"],n_comments=r["comments"])
    cs=[("[bot] " if (c["author"] or {}).get("__typename")=="Bot" else "")+c["body"][:1200] for c in C[(r["repo"],r["number"])]]
    items.append(dict(id=id,title=r["title"],body=(r["body"] or "")[:6000],comments=cs))
os.makedirs(W+"/batches",exist_ok=True)
B=[items[i:i+20] for i in range(0,len(items),20)]
for i,b in enumerate(B):
    with open(f"{W}/batches/b{i+1:02d}.txt","w") as f:
        for x in b:
            f.write(f"\n######## REPORT {x['id']}\nTITLE: {x['title']}\nBODY:\n{x['body']}\n")
            for j,c in enumerate(x["comments"]): f.write(f"\n-- comment {j+1}: {c}\n")
json.dump(key,open(W+"/key.json","w"),indent=0); json.dump(items,open(W+"/items.json","w"),ensure_ascii=False)
print("sample",len(S),"batches",len(B),"sizes KB",sorted(os.path.getsize(f"{W}/batches/b{i+1:02d}.txt")//1024 for i in range(len(B)))[::10])
print("sample sha",hashlib.sha256(json.dumps(sorted((v['repo'],v['number']) for v in key.values())).encode()).hexdigest()[:16])
