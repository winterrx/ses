"""Baseline for `ses usage`: one Python process per CPU, substring filter before json.loads. baseline_usage.py CORPUS WORKERS"""
import json, os, subprocess, sys, multiprocessing as mp
def one(a):
    agent, p = a; out = []; prev = None; rec = False
    if p.endswith(".zst"): pr = subprocess.Popen(["zstd", "-dcq", p], stdout=subprocess.PIPE); f = pr.stdout
    else: f = open(p, "rb")
    for l in f:
        if agent == "claude":
            if b'"usage"' not in l or b'"assistant"' not in l: continue
            o = json.loads(l)
            if o.get("type") != "assistant": continue
            m = o["message"]; u = m["usage"]; out.append((m["id"], o["timestamp"], u["input_tokens"], u["cache_creation_input_tokens"], u["cache_read_input_tokens"], u["output_tokens"]))
        elif b'"token_' in l:
            o = json.loads(l); q = o["payload"]
            if o["type"] == "token_usage_record": u = q["usage"]; k = q["response_id"]; rec = True
            elif q.get("type") == "token_count" and q["info"]:
                t = json.dumps(q["info"]["total_token_usage"])
                if t == prev: continue
                prev = t
                if rec: rec = False; continue
                u = q["info"]["last_token_usage"]; k = t + json.dumps(u)
            else: continue
            out.append((k, o["timestamp"], u["input_tokens"] - u["cached_input_tokens"], 0, u["cached_input_tokens"], u["output_tokens"]))
    return out
if __name__ == "__main__":
    fs = [(a, os.path.join(d, f)) for a in ("claude", "codex") for d, _, x in os.walk(os.path.join(sys.argv[1], a)) for f in x]
    fs.sort(key=lambda a: -os.path.getsize(a[1])); E = {}
    with mp.Pool(int(sys.argv[2])) as pool:
        for r in pool.imap_unordered(one, fs):
            for k, t, *n in r:
                e = E.setdefault(k, [t, n]); e[0] = min(e[0], t); e[1] = list(map(max, e[1], n))
    print(len(E), [sum(e[1][i] for e in E.values()) for i in range(4)])
