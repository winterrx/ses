"""CPU time of the newest-20 search with one thread: old build and new build, with and without redaction. Expects ../old/ses and out/bench."""
import resource,statistics as st,subprocess,random
D="--claude-dir out/bench/claude --codex-dir out/bench/codex".split()
def cpu(c):
    a=resource.getrusage(resource.RUSAGE_CHILDREN); subprocess.run(c,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); b=resource.getrusage(resource.RUSAGE_CHILDREN); return (b.ru_utime+b.ru_stime-a.ru_utime-a.ru_stime)*1e3
for q in ("zebra-quartz","timeout"):
    c={"old":["../old/ses"],"old no-redact":["../old/ses","--no-redact"],"new":["./ses"],"new no-redact":["./ses","--no-redact"]}; R={k:[] for k in c}
    for i in range(60):
        ks=list(c); random.shuffle(ks)
        for k in ks: R[k].append(cpu([c[k][0],"search",q,"--threads","1",*c[k][1:],*D]))
    for k in c: x=sorted(R[k]); print("%-13s %-14s CPU min %.1f  p25 %.1f  median %.1f ms"%(q,k,x[0],x[15],x[30]))
