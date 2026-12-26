"""Peak memory of a command with all its child processes: treemem.py CMD... (Linux). Adds the PSS of the whole tree
every 2 ms, so shared pages count once; very short processes can be missed, so the value is a lower limit."""
import os, subprocess, sys, time
def pss(pid):
    try:
        for l in open("/proc/%d/smaps_rollup" % pid):
            if l.startswith("Pss:"): return int(l.split()[1])
    except OSError: pass
    return 0
def tree(pid):
    out = [pid]
    try:
        for t in os.listdir("/proc/%d/task" % pid):
            for c in open("/proc/%d/task/%s/children" % (pid, t)).read().split(): out += tree(int(c))
    except OSError: pass
    return out
best = procs = 0; p = subprocess.Popen(sys.argv[1:], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
while p.poll() is None:
    t = tree(p.pid); best = max(best, sum(map(pss, t))); procs = max(procs, len(t)); time.sleep(.002)
print("%.0f MB peak, %d processes at most: %s" % (best / 1000, procs, " ".join(sys.argv[1:])[:70]))
