"""Build the sampling frame: public issues whose TITLE matches a context-management term. Author logins are not stored."""
import json,subprocess,sys,os,time
from concurrent.futures import ThreadPoolExecutor
W=sys.argv[1]
REPOS={"claude-code":"anthropics/claude-code","codex":"openai/codex","openclaw":"openclaw/openclaw","hermes":"NousResearch/hermes-agent","opencode":"anomalyco/opencode","pi":"earendil-works/pi","gemini-cli":"google-gemini/gemini-cli","cline":"cline/cline","goose":"aaif-goose/goose","lcm-x":"electricsheephq/lcm-x","lossless-claw":"Martian-Engineering/lossless-claw"}
TERMS=["compaction","compact","compacted","compacting","autocompact","\"context compression\"","\"lost context\"","\"context lost\"","\"lost messages\"","\"messages lost\"","\"conversation history\"","\"session history\"","\"message history\"","\"duplicate messages\"","\"context window\""]
Q='''query($q:String!,$c:String){rateLimit{remaining} search(query:$q,type:ISSUE,first:100,after:$c){issueCount pageInfo{hasNextPage endCursor} nodes{... on Issue{number title body createdAt closedAt state stateReason author{__typename} labels(first:15){nodes{name}} comments{totalCount} reactions{totalCount} closedByPullRequestsReferences(first:5){nodes{number merged}}}}}}'''
def gql(q,c=None):
    for k in range(5):
        a=["gh","api","graphql","-f","query="+Q,"-f","q="+q]+(["-f","c="+c] if c else [])
        r=subprocess.run(a,capture_output=True,text=True)
        try:
            d=json.loads(r.stdout)
            if d.get("data") and d["data"].get("search"): return d["data"]["search"]
        except Exception: pass
        time.sleep(3*(k+1))
    raise RuntimeError(q+" | "+(r.stderr or r.stdout)[:200])
def pull(repo,term,lo,hi,out):
    q=f"repo:{repo} is:issue in:title {term} created:{lo}..{hi}"
    s=gql(q)
    if s["issueCount"]>1000 and lo!=hi:
        import datetime as D
        a,b=D.date.fromisoformat(lo),D.date.fromisoformat(hi); m=a+(b-a)//2
        pull(repo,term,lo,m.isoformat(),out); pull(repo,term,(m+D.timedelta(1)).isoformat(),hi,out); return
    while True:
        for n in s["nodes"]:
            if not n: continue
            r=out.setdefault(n["number"],dict(number=n["number"],title=n["title"],body=n["body"],created=n["createdAt"],closed=n["closedAt"],state=n["state"],reason=n["stateReason"],author_type=(n["author"] or {}).get("__typename"),labels=[x["name"] for x in n["labels"]["nodes"]],comments=n["comments"]["totalCount"],reactions=n["reactions"]["totalCount"],prs=[x["number"] for x in n["closedByPullRequestsReferences"]["nodes"] if x["merged"]],terms=[]))
            if term not in r["terms"]: r["terms"].append(term)
        if not s["pageInfo"]["hasNextPage"]: return
        s=gql(q,s["pageInfo"]["endCursor"])
def one(kv):
    k,repo=kv; p=f"{W}/frame/{k}.json"
    if os.path.exists(p): return k,"kept"
    out={}
    try:
        for t in TERMS: pull(repo,t,"2024-01-01","2026-12-24",out)
    except Exception as e: return k,"FAILED "+str(e)[:200]
    json.dump(sorted(out.values(),key=lambda r:r["number"]),open(p,"w"),ensure_ascii=False); return k,len(out)
with ThreadPoolExecutor(6) as ex:
    for k,n in ex.map(one,REPOS.items()): print(k,n,flush=True)
