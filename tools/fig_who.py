"""Figure 1 with the error split by who raised it (change 18). Usage: fig_who.py WORKDIR RESULTS_DIR TEXDIR"""
import json,sys,collections
W,RD,T=sys.argv[1:4]; F=json.load(open(W+"/out/final.json")); EV=json.load(open(W+"/out/evidence.json")); M=json.load(open(W+"/out/mech-final.json")); S=json.load(open(RD+"/error-source.json"))
el=[i for i in F if F[i]["eligible"]=="yes"]; mc=lambda i:M.get(i,{}).get("mechanism"); no=lambda i:F[i]["notice"] if EV[i]["notice"]=="found" else "not_stated"
def kind(i): n=no(i); return "quiet" if n=="silent" else "ns" if n!="error_shown" else {"provider":"prov","harness":"harn"}.get(S.get(i),"oth")
G=[("Content missing or repeated",[i for i in el if F[i]["failure"] in("gone","dropped_by_summary","hidden","repeated")]),("Size wrong or compaction needless",[i for i in el if F[i]["failure"] in("misaccounted","needless")]),("Compaction never ran or did not help",[i for i in el if mc(i) in("never_started","hung","looped","freed_too_little")]),("Prompt malformed",[i for i in el if F[i]["failure"]=="malformed"]),("Compaction tried and failed",[i for i in el if mc(i)=="attempt_failed"])]
def sh(ids,k):
    V=collections.defaultdict(list); [V[F[i]["repo"]].append(kind(i)==k) for i in ids]; return 100*sum(sum(v)/len(v) for v in V.values())/len(V)
K=[("harn","Error from the harness","orange!85!black","white"),("prov","Error from the provider","orange!35","black!75"),("ns","Report does not say","black!12","black!75"),("quiet","Nobody was told","blue!55!black","white")]
D={g:{k:sh(ids,k)+(sh(ids,"oth") if k=="harn" else 0) for k,*_ in K} for g,ids in G}; O={g:sum(kind(i)=="oth" for i in ids) for g,ids in G}
for g,ids in G: print(g,len(ids),{k:round(v,1) for k,v in D[g].items()},"other source",O[g],round(sum(D[g].values()),1))
lab=""
for y,(g,ids) in enumerate(G):
    x=0
    for k,_,_,c in K:
        v=D[g][k]
        if v>=3: lab+=f"\\node[font=\\footnotesize,text={c}] at (axis cs:{x+v/2:.1f},{y}) {{{v:.0f}}}; "
        x+=v
o="\\begin{tikzpicture}\n\\begin{axis}[xbar stacked,bar width=15pt,width=0.62\\linewidth,height=0.44\\linewidth,xmin=0,xmax=100,ymin=-0.6,ymax=4.6,xlabel={Reports (\\%)},ytick={0,1,2,3,4},yticklabels={"+",".join(f"{{{g} ({len(ids)})}}" for g,ids in G)+"},axis line style={black!45},tick style={black!45},ytick style={draw=none},after end axis/.code={"+lab+"},legend style={draw=none,fill=none,font=\\small,at={(0.22,1.03)},anchor=south,legend columns=2,column sep=6pt,cells={anchor=west}},legend image code/.code={\\draw[#1] (0cm,-0.09cm) rectangle (0.32cm,0.14cm);},tick label style={font=\\small},label style={font=\\small}]\n"
for k,n,c,_ in K: o+=f"\\addplot+[fill={c},draw=white,mark=none] coordinates {{"+" ".join(f"({D[g][k]:.1f},{y})" for y,(g,_) in enumerate(G))+f"}};\\addlegendentry{{{n}}}\n"
open(T+"/fig-loud.tex","w").write(o+"\\end{axis}\n\\end{tikzpicture}\n")
