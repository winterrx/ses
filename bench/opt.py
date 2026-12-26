"""Before and after of the optimization round, runs in random order. Prints one JSON row a line.
  opt.py linux BEFORE AFTER CORPUS RUNS     synthetic corpus; also rg and ccusage (on PATH), CPU time and memory
  opt.py desktop BEFORE AFTER FIXED RUNS    real logs: only times. FIXED is BEFORE with links followed.
  opt.py merge BEFORE_SHA AFTER_SHA FILE... writes bench/opt.json"""
import json, os, random, statistics as st, subprocess, sys, time
mode = sys.argv[1]; T = os.environ.get("T", "4")
def stat(x): return {"median": round(st.median(x), 1), "min": round(min(x), 1), "max": round(max(x), 1), "runs": len(x)}
def usage_of(cmd, env=None):
    if os.name == "posix":
        import resource
        a = resource.getrusage(resource.RUSAGE_CHILDREN); t = time.perf_counter(); r = subprocess.run(cmd, capture_output=True, env=env); w = time.perf_counter() - t; b = resource.getrusage(resource.RUSAGE_CHILDREN)
        return w * 1e3, (b.ru_utime + b.ru_stime - a.ru_utime - a.ru_stime) * 1e3, r.stdout
    import ctypes; from ctypes import wintypes as W
    t = time.perf_counter(); p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); o = p.communicate()[0]; w = time.perf_counter() - t; a = [ctypes.c_int64() for _ in range(4)]
    f = ctypes.WinDLL("kernel32").GetProcessTimes; f.argtypes = [W.HANDLE] + [ctypes.POINTER(ctypes.c_int64)] * 4; f(int(p._handle), *map(ctypes.byref, a)); return w * 1e3, (a[2].value + a[3].value) / 1e4, o
def measure(cmds, runs, env=None):
    R = {k: [] for k in cmds}; out = {}
    for i in range(runs + 1):  # the first round warms the cache
        ks = list(cmds); random.shuffle(ks)
        for k in ks:
            w, c, o = usage_of(cmds[k], env if k == "old" else None)
            if i: R[k].append((w, c))
            else: out[k] = o
    return R, out
if mode == "linux":
    before, after, corpus, runs = sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]); D = ["--claude-dir", corpus + "/claude", "--codex-dir", corpus + "/codex", "--threads", T]
    home = "/tmp/ses-opt-home"; os.makedirs(home + "/c", exist_ok=True); os.makedirs(home + "/x", exist_ok=True)
    for a, b in ((corpus + "/claude", home + "/c/projects"), (corpus + "/codex", home + "/x/sessions")): os.path.lexists(b) or os.symlink(os.path.abspath(a), b)
    env = dict(os.environ, CLAUDE_CONFIG_DIR=home + "/c", CODEX_HOME=home + "/x"); rg = lambda t: ("rg -z -i -c", ["rg", "-z", "-i", "-j" + T, "-c", t, corpus])
    M = "sandbox, 4 vCPU, " + next(l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
    for task, args, old, note in (("search, rare text, all matches", ["search", "zebra-quartz", "--limit", "0"], rg("zebra-quartz"), "rg counts raw lines, ses parses and filters"), ("search, common word, all matches", ["search", "timeout", "--limit", "0"], rg("timeout"), "rg counts raw lines, ses parses and filters"),
        ("search, no match", ["search", "qqzzqqzz", "--limit", "0"], rg("qqzzqqzz"), ""), ("search, common word, newest 20", ["search", "timeout"], None, ""), ("search, rare text, newest 20", ["search", "zebra-quartz"], None, ""), ("usage totals by day", ["usage"], ("ccusage daily --offline", ["ccusage", "daily", "--offline", "--json"]), "")):
        c = {"before": [before, *args, *D], "after": [after, *args, *D]}
        if old: c["old"] = old[1]
        R, out = measure(c, runs, env)
        for k, unit in ((0, "ms"), (1, "ms CPU")):
            row = {"task": task + (" (CPU time)" if k else ""), "unit": unit, "machine": M, "threads": int(T), "old": None, "before": None, "after": None, "equal_output": out["before"] == out["after"], "note": note + (", " if note else "") + "1.2 GB synthetic, warm"}
            for s in R: row[s] = stat([x[k] for x in R[s]])
            if old: row["old"] = {"name": old[0], **row["old"]}
            print(json.dumps(row), flush=True)
elif mode == "desktop":
    before, after, fixed, runs = *map(os.path.abspath, sys.argv[2:5]), int(sys.argv[5]); q = "qq%dzz" % random.randrange(10**9)
    for task, args in (("real logs: common word, newest 20", ["search", "timeout"]), ("real logs: no match, --since 1d", ["search", q, "--since", "1d"]), ("real logs: usage --since 1d", ["usage", "--since", "1d"])):
        R, out = measure({"before": [before, *args, "--threads", T], "after": [after, *args, "--threads", T], "fixed": [fixed, *args, "--threads", T]}, runs)
        for k, unit in ((0, "ms"), (1, "ms CPU")):
            f = stat([x[k] for x in R["fixed"]])
            print(json.dumps({"task": task + (" (CPU time)" if k else ""), "unit": unit, "machine": "desktop, Windows 11", "threads": int(T), "old": None, "before": stat([x[k] for x in R["before"]]), "after": stat([x[k] for x in R["after"]]), "equal_output": False,
                "note": "before missed 2,152 of about 4,100 files behind folder links; before with only that fix: %.0f (%.0f-%.0f). Logs in use, so outputs cannot be compared byte by byte." % (f["median"], f["min"], f["max"])}), flush=True)
else:
    rows = [json.loads(l) for p in sys.argv[4:] for l in open(p, encoding="utf-8") if l.startswith("{")]
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "opt.json"), "w", newline="\n") as f: f.write('{"tool":"ses","before":"%s","after":"%s","rows":[\n%s\n]}\n' % (sys.argv[2], sys.argv[3], ",\n".join(json.dumps(r) for r in rows)))
    for r in rows: print("%-52s %-7s old %-8s before %-8s after %-8s equal %s" % (r["task"], r["unit"], *(r[k]["median"] if r[k] else "-" for k in ("old", "before", "after")), r["equal_output"]))
