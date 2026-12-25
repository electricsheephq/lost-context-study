"""Study 3, test A: runs the test of each fixed bug on the code before and after its fix, with the check watching. The paths at the top are this machine's work folders; change them to rerun."""
import json,subprocess,os,sys,re,shutil,tempfile
from concurrent.futures import ThreadPoolExecutor as T
S='WORK/check'; C='./check'; H='WORK/hermes-agent-1.1.0/src'; PY='WORK'
B=[b for b in json.load(open(C+'/../results/fixed-bugs-selected.json')) if b['include'] and b['project']=='lcmx']
def one(a):
    b,side=a; d=f"{S}/trees/lcmx-{b['rank']:02d}-{side}"; log=f"{S}/logs/bug-lcmx-{b['rank']:02d}-{side}.jsonl"; open(log,'w').close(); node=re.sub(r'\[.*$','',b['test_node'].split(' ')[0]); tmp=tempfile.mkdtemp(prefix='bt-',dir=S+'/tmp'); home=tmp+'/home'; os.mkdir(home)
    env=dict(os.environ,HOME=home,HERMES_HOME=home,LCM_REAL_HERMES_SRC=H,PYTHONPATH=f'{d}:{H}:{C}',CONTEXT_CHECK_LOG=log,PYTHONDONTWRITEBYTECODE='1')
    try: r=subprocess.run([PY,'-m','pytest','-q','-p','no:cacheprovider','-p','watch_lcmx',*(['-c','pytest.ini'] if os.path.exists(d+'/pytest.ini') else ['-c','/dev/null','--rootdir',d]),'--basetemp',tmp+'/b','-rfE','--tb=line',node],cwd=d,env=env,capture_output=True,text=True,timeout=85); out=r.stdout+r.stderr; rc=r.returncode
    except subprocess.TimeoutExpired as e: out='TIMEOUT '+str(e.stdout or '')[-500:]; rc=-1
    open(f"{S}/logs/bug-lcmx-{b['rank']:02d}-{side}.txt",'w').write(out)
    L=[json.loads(l) for l in open(log)]; codes={}
    for x in L:
        for lv in('level1','level2'):
            for k,_ in x.get(lv,[]): codes.setdefault(lv,set()).add(k)
        for k in('never_stored','stored_twice'):
            if x.get(k): codes.setdefault('door',set()).add(k)
    m=re.findall(r'(\d+) (passed|failed|error|errors|skipped)',out); return dict(rank=b['rank'],side=side,rc=rc,tests={k:int(n) for n,k in m},checks=len([x for x in L if 'level2' in x]),skipped=len([x for x in L if 'skipped' in x]),werr=sorted({x['watcher_error'] for x in L if 'watcher_error' in x})[:2],codes={k:sorted(v) for k,v in codes.items()},tail=out.strip().split('\n')[-1][:160])
R=list(T(9).map(one,[(b,s) for b in B for s in('before','after')])); json.dump(R,open(S+'/out/bugs-lcmx.json','w'),indent=1)
for b in B:
    x,y=[next(r for r in R if r['rank']==b['rank'] and r['side']==s) for s in('before','after')]
    print(b['rank'],b['kind'],'| before',x['tests'],'checks',x['checks'],x['codes'],x['werr'],'| after',y['tests'],'checks',y['checks'],y['codes'],y['werr'], '' if x['tests'] else x['tail'])
