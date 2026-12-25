"""Study 3, test A: compares the two logs of each bug at the same check of the same test. The paths at the top are this machine's work folders; change them to rerun."""
import json,sys
S='WORK/check'
def checks(p,r,side):
    T={}
    for l in open(f"{S}/{p}/bug-{sys.argv[2]}-{r:02d}-{side}.jsonl"):
        x=json.loads(l)
        if 'level2' in x: T.setdefault(x['test'].split(' ')[0],[]).append({'c2':{**x.get('counts',{}),**{k:x[k] for k in('never_stored','stored_twice') if x.get(k)}},'c1':x.get('counts1',{}),'rows':x['rows']})
    return T
B=[b for b in json.load(open('./results/fixed-bugs-selected.json')) if b['include'] and b['project']==sys.argv[2]]
out=[]
for b in B:
    X,Y=[checks(sys.argv[1],b['rank'],s) for s in('before','after')]; more,less=set(),set(); l1=set(); n=0
    for t in set(X)&set(Y):
        for x,y in zip(X[t],Y[t]):
            n+=1
            for k in set(x['c2'])|set(y['c2']):
                d=x['c2'].get(k,0)-y['c2'].get(k,0)
                if d>0: more.add(k)
                if d<0: less.add(k)
            l1|={k for k in x['c1'] if x['c1'][k]>y['c1'].get(k,0)}
    bef={k for T in X.values() for c in T for k in c['c2']}; aft={k for T in Y.values() for c in T for k in c['c2']}
    strict='caught' if bef and not aft else 'quiet' if not bef and not aft else 'after too' if bef else 'after only'
    out.append(dict(rank=b['rank'],kind=b['kind'],strict=strict,pairs=n,more=sorted(more),less=sorted(less),level1=sorted(l1),after=sorted(aft))); print(b['rank'],b['kind'],'|',strict,'| paired checks',n,'| more before the fix:',sorted(more),'| more after:',sorted(less),'| level 1:',sorted(l1),'| still said after:',sorted(aft))
json.dump(out,open(f"{S}/out/paired-{sys.argv[2]}.json",'w'),indent=1); import collections; print(collections.Counter(o['strict'] for o in out),'separates',sum(bool(o['more']) for o in out),'at level 1',sum(bool(o['level1']) for o in out))
