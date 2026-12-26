"""Differential test: diff.py SES CORPUS. Compares `ses` with oracle.py and prints counts only."""
import collections, concurrent.futures as cf, datetime, itertools, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oracle
ses, root = sys.argv[1], sys.argv[2]; C = oracle.load(root); P = oracle.prepare(C); checks = bad = 0
DIRS = ["--claude-dir", os.path.join(root, "claude"), "--codex-dir", os.path.join(root, "codex")]
def run(cmd, *a):
    r = subprocess.run([ses, cmd, *DIRS, *a], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert r.returncode in (0, 1, 2) and b"--help" not in r.stderr and b"trap" not in r.stderr, (cmd, a, r.returncode, r.stderr[-300:])
    return r.stdout.decode()
def same(name, x, y):
    global checks, bad
    checks += 1
    if x != y: bad += 1; print("DIFF", name, "ses", len(x), "oracle", len(y), "only ses", str(list((collections.Counter(x) - collections.Counter(y)).items())[:2])[:300], "only oracle", str(list((collections.Counter(y) - collections.Counter(x)).items())[:2])[:300])
def hits(*a): return [(oracle.ms(h["time"]), h["session"], h["role"]) for h in map(json.loads, run("search", "--json", *a).split("\n")[:-1])]
QS = ["needle", '"needle"', '\\"', "zebra-quartz", 'said "needle', "path\\to\\needle", "src/needle/", "\\", '"', "/", "éclair", "ÉCLAIR", "日本", "привет", "🚀", "K", "k", "\n    return", "tab\there", "red\x1b[0m", "\\u0041", "\u2028", "Bash", "shell", "why", "bmVlZGxl", "nothing-like-this", "e", "queue w", "a" * 300]
total = 0
def query(q):
    out = []
    for extra, kw in (([], {}), (["-s"], {"ci": False}), (["--role", "tool"], {"role": "tool"}), (["--role", "user"], {"role": "user"})):
        want = oracle.search(P, q, **kw); out.append(len(want))
        out.append((("search", q[:20], extra), sorted(hits("--limit", "0", "--threads", "3", *extra, "--", q)), want))
    want = oracle.search(P, q)
    out.append((("newest", q[:20]), [h[0] for h in hits("--limit", "7", "--", q)], [h[0] for h in sorted(want, reverse=True)[:7]]))
    out.append((("since", q[:20]), sorted(h for h in hits("--limit", "0", "--since", "2026-11-20T00:00:00Z", "--", q)), [h for h in want if h[0] >= oracle.ms("2026-11-20T00:00:00Z")]))
    return out
jobs = int(os.environ.get("JOBS", "2"))
with cf.ThreadPoolExecutor(jobs) as ex:
    for out in ex.map(query, QS):
        for r in out:
            if isinstance(r, int): total += r
            else: same(*r)
U = oracle.usage(C); day = lambda t: datetime.datetime.fromtimestamp(t / 1000, datetime.timezone.utc).strftime("%Y-%m-%d")
for since in (None, "2026-11-20T00:00:00Z"):
    sel = [e for e in U if since is None or e[0] >= oracle.ms(since)]
    for by, key in (("day", lambda e: day(e[0])), ("model", lambda e: e[1]), ("project", lambda e: e[2])):
        g = collections.defaultdict(lambda: [0] * 5)
        for e in sel:
            for i, n in enumerate((*e[3], 1)): g[key(e)][i] += n
        o = json.loads(run("usage", "--utc", "--json", "--by", by, *(["--since", since] if since else [])))
        same(("usage", by, since), sorted((r["key"], r["input"], r["cache_write"], r["cache_read"], r["output"], r["answers"]) for r in o["rows"]), sorted((k, *v) for k, v in g.items()))
top = {sid: (cwd, folder) for (_, sid, cwd, _), folder in zip(C, oracle.folders(root))}
for want in ("ΔΈΛΤΑ", "gamma r", "alpha", "-code-", "nowhere"):
    ok = lambda s: any(oracle.fold(want) in oracle.fold(x) for x in top[s])
    same(("project", want), sorted(hits("--limit", "0", "--project", want, "--", "return")), [h for h in oracle.search(P, "return") if ok(h[1])])
    same(("usage of project", want), [json.loads(run("usage", "--json", "--project", want))["total"]["answers"]], [sum(ok(e[4]) for e in U)])
for agent, sid, _, recs in C[:25]:
    want = []
    for o in recs:
        ps = [p for p in oracle.pieces(agent, o, True) if p[1]]
        for role, g in itertools.groupby(ps, lambda p: p[0]): want.append((oracle.ms(o["timestamp"]), role, "\n".join(oracle.clean(p[1]) for p in g)))
    got = [json.loads(l) for l in run("show", sid, "--json", "--max-bytes", "0", "--max-tool", "0", "--no-redact").split("\n")[:-1]]
    same(("show", sid), [(oracle.ms(g["time"]), g["role"], g["text"]) for g in got], want)
print("files", len(C), "checks", checks, "expected hits", total, "answers", len(U), "differences", bad); sys.exit(bad > 0)
