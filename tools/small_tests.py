"""Section 4.3: stricter interval (Jeffreys draws) and within-project permutation test on the summed counts, from Table 6."""
import random
R={'copilot-cli':((3,9),(2,10)),'kilocode':((8,19),(0,11)),'qwen-code':((5,6),(3,11)),'t3code':((1,10),(4,19))}; rng=random.Random(1)
def run(n):
    g=sorted(sum(rng.betavariate(a+.5,k-a+.5)-rng.betavariate(b+.5,m-b+.5) for (a,k),(b,m) in (R[x] for x in n))/len(n) for _ in range(40000)); return [round(100*z) for z in (g[20000],g[1000],g[39000])]
print("four",run(list(R))); [print("without",x,run([y for y in R if y!=x])) for x in R]
o=sum(a for (a,_),_ in R.values()); c=0
for _ in range(100000): c+=sum(sum(z<a+b for z in rng.sample(range(n+m),n)) for (a,n),(b,m) in R.values())>=o
print("permutation, summed counts, one-sided p",c/1e5)
