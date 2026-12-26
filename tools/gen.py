"""Makes a synthetic corpus: gen.py OUT --mb N --seed S [--weird]. No real transcript data.
--weird adds odd JSON escapes, broken lines and odd layouts (for the differential test)."""
import argparse, json, os, random, subprocess, datetime, uuid as U, concurrent.futures as cf
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--mb", type=float, default=2)
ap.add_argument("--seed", type=int, default=1); ap.add_argument("--weird", action="store_true"); ap.add_argument("--file-mb", type=float, default=0)
a = ap.parse_args()
R = random.Random(a.seed); Q = random.Random(a.seed + 1000)  # Q: only for --weird, so the plain corpus of a seed never changes
def odd(p): return a.weird and Q.random() < p
WORDS = ("the build failed because of missing symbol in parser return value cargo test npm run error warning function module "
 "const let import export struct Deploy release branch merge commit review player server render shader vertex database query "
 "index latency timeout retry queue worker thread buffer decode encode window socket packet cache token session project").split()
WORDS += ["w%x" % R.getrandbits(28) for _ in range(6000)]
ODD = ["naïve", "ÉCLAIR", "éclair", "日本語", "Привет", "ПРИВЕТ", "🚀", "C:\\Users\\dev\\src", 'say "hi"', "a/b/c", "tab\there", "\x1b[31mred\x1b[0m", "nul\x00x", "back\\slash", "\u2028", "\\u0041", "K"]
RARE = "zebra-Quartz", 'He said "Needle Here"', "path\\To\\needle", "src/Needle/main.rs"
T0 = datetime.datetime(2026, 11, 1, tzinfo=datetime.timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (t.microsecond // 1000)
def uid(): return str(U.UUID(int=R.getrandbits(128), version=4))
def text(n):
    w = R.choices(WORDS, k=max(1, n // 7))
    if a.weird:
        for _ in range(R.randrange(3)): w.insert(R.randrange(len(w) + 1), R.choice(ODD))
    if R.random() < (0.05 if a.weird else 0.0005): w.insert(R.randrange(len(w) + 1), R.choice(RARE))
    s = " ".join(w)
    return s.replace(" return ", "\n    return ")
def size(): return int(min(60000, R.lognormvariate(5.5, 1.6)))
def dump(o):
    if not a.weird: return json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    r = R.random()
    s = json.dumps(o, ensure_ascii=r < .3, separators=(",", ":") if r < .8 else (", ", ": "))
    if R.random() < .15: s = s.replace("/", "\\/")
    if R.random() < .15:  # hide plain letters of values behind \uXXXX (keys stay)
        s = s.replace("eedle", "\\u0065edl\\u0065").replace("uartz", "\\u0075art\\u007A")
    if odd(.1):  # escaped keys and types
        for k in ("type", "message", "payload", "timestamp", "cwd", "usage", "content", "assistant", "user", "response_item", "token_count", "text"):
            if Q.random() < .4: s = s.replace('"%s"' % k, '"\\u%04x%s"' % (ord(k[0]), k[1:]))
    return s
class Clock:
    def __init__(s): s.t = T0 + datetime.timedelta(minutes=R.randrange(60 * 24 * 40))
    def __call__(s): s.t += datetime.timedelta(milliseconds=R.randrange(1, 90000)); return s.t
MODELS = ["claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"]; GPT = ["gpt-6.3-astra", "gpt-6.2-sol"]
PROJ = ["C:\\Users\\dev\\code\\alpha", "/home/dev/code/beta", "/home/dev/Code/Gamma Ray", "/srv/δέλτα"]
files = []  # (path, bytes, last time, level or None, damage)
def claude(target):
    sid, cwd, ck = uid(), R.choice(PROJ), Clock(); out, n = [], 0; model = R.choice(MODELS)
    top = "".join(c if c.isalnum() else "-" for c in cwd)
    def add(o):
        nonlocal n
        if odd(.05): o["attachment" if "message" in o else "message"] = {"type": "x", "content": "needle decoy", "prompt": "needle decoy"}
        s = dump(o); out.append(s); n += len(s)
        if odd(.03): out.append("  ")
    def env(t, **k): return dict(k, uuid=uid(), timestamp=iso(ck()), cwd=cwd, sessionId=sid, version="9.9", type=t) if R.random() < .5 else dict(type=t, **k, uuid=uid(), timestamp=iso(ck()), cwd=cwd, sessionId=sid)
    add({"type": "mode", "mode": "x", "sessionId": sid})
    while n < target:
        add(env("user", message={"role": "user", "content": text(size()) if R.random() < .6 else [{"type": "text", "text": text(80)}, {"type": "image", "source": {"type": "base64", "data": "bmVlZGxl" * 9}}]}))
        for _ in range(R.randrange(1, 9)):
            u = {"input_tokens": R.randrange(9), "cache_creation_input_tokens": R.randrange(5000), "cache_read_input_tokens": R.randrange(200000), "output_tokens": R.randrange(1, 3000)}
            js = json.dumps({"out": text(60), "more": json.dumps({"deep": '"needle" "type"', "n": 1})}) if odd(.15) else None
            mid, tid = "msg_%024x" % R.getrandbits(96), "toolu_%x" % R.getrandbits(60)
            blocks = [{"type": "thinking", "thinking": text(size()), "signature": "c2ln" * 40}, {"type": "text", "text": text(size())},
                {"type": "tool_use", "id": tid, "name": R.choice(["Bash", "Read"]), "input": {"command": text(100), "opts": {"deep": [text(30), 5, None, True]}}}][R.randrange(3):]
            for i, b in enumerate(blocks):
                v = dict(u)
                if R.random() < .05: v["output_tokens"] = 1  # an early, partial count
                if b["type"] == "tool_use" and odd(.2): b["input"]["cwd"] = "/wrong/place"
                if odd(.05): e = env("assistant", message={"model": model, "role": "assistant", "content": [b], "usage": v}); (Q.random() < .5) and e.pop("uuid"); add(e); continue
                if odd(.1): ck.t -= datetime.timedelta(minutes=9)
                add(env("assistant", message={"model": model, "id": mid, "type": "message", "role": "assistant", "content": [b], "usage": v}))
            body = text(size() * 2); body = js or body; add(env("user", message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": tid, "content": body if R.random() < .5 else [{"type": "text", "text": body}]}]}, toolUseResult={"stdout": body, "usage": {"input_tokens": 999999}}))
            if R.random() < .3: add({"type": "api-request-blob", "sessionId": sid, "hash": "x", "message": {"role": "user", "content": [{"type": "text", "text": body}]}})
        if odd(.3): add(env("user", message={"role": "user", "content": json.dumps({"a": '"needle"', "b": [1, "x"]})}))
        if R.random() < .1: add(env("attachment", attachment={"type": "queued_command", "prompt": text(100)}))
        if R.random() < .3: add(env("attachment", attachment={"type": "hook_success", "stdout": text(300)}))
    p = os.path.join("claude", top, sid + ".jsonl")
    if R.random() < .3: p = os.path.join("claude", top, sid, "subagents", "agent-%016x.jsonl" % R.getrandbits(64))
    files.append([p, out, ck.t, None, None]); return files[-1]
def codex(target):
    sid, cwd, ck = uid(), R.choice(PROJ), Clock(); out, n = [], 0; new = R.random() < .6; model = R.choice(GPT)
    tot = dict.fromkeys(("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens"), 0)
    start = ck.t; held = False
    def add(t, p):
        nonlocal n
        s = dump({"timestamp": iso(ck()), "type": t, "payload": p}); out.append(s); n += len(s)
    add("session_meta", {"id": sid, "timestamp": iso(start), "cwd": cwd, "base_instructions": {"text": text(3000)}})
    add("turn_context", {"cwd": cwd, "model": model})
    while n < target:
        msg = text(size()); add("response_item", {"type": "message", "role": R.choice(["user", "user", "developer"]), "content": [{"type": "input_text", "text": msg}]})
        add("event_msg", {"type": "user_message", "message": msg})
        for _ in range(R.randrange(1, 9)):
            add("response_item", {"type": "reasoning", "summary": [{"type": "summary_text", "text": text(90)}], "content": None, "encrypted_content": "%x" % R.getrandbits(2400)})
            add("response_item", {"type": "function_call", "name": "shell", "arguments": json.dumps({"cmd": text(120), "n": [1, {"why": text(20)}]}), "call_id": "c"} if R.random() < .5 else {"type": "custom_tool_call", "name": "apply", "input": text(200)})
            o = text(size() * 2)
            if odd(.1): o = json.dumps({"output": o, "x": json.dumps({"y": '"needle"'})})
            add("response_item", {"type": "function_call_output", "call_id": "c", "output": o if R.random() < .5 else [{"type": "input_text", "text": o}]})
            inp = R.randrange(1000, 200000); l = {"input_tokens": inp, "cached_input_tokens": R.randrange(inp), "output_tokens": R.randrange(1, 4000), "reasoning_output_tokens": 0}
            l["total_tokens"] = inp + l["output_tokens"]
            for k in tot: tot[k] += l[k]
            two = new and odd(.15)  # two records, then their two events
            if two and not held: held = None
            if new: add("token_usage_record", {"response_id": "resp_%x" % R.getrandbits(90), "model": model, "usage": l})
            tc = {"type": "token_count", "info": {"total_token_usage": dict(tot), "last_token_usage": l}}
            if two and held is None: held = tc; R.random(); R.random(); continue
            if held: add("event_msg", held); held = None
            add("event_msg", tc)
            if R.random() < .2: add("event_msg", tc)
            if R.random() < .05: add("event_msg", {"type": "token_count", "info": None})
        add("response_item", {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text(size())}]})
    rec = [cx_path(start, sid), out, ck.t, R.choice([None, 1, 3, 9, 19]) if a.weird else 3, None]; files.append(rec)
    if a.weird and R.random() < .4:  # a fork: copies the parent's lines with new times
        fid = uid(); fk = Clock(); fk.t = ck.t + datetime.timedelta(hours=30); st = fk.t; lines = []
        lines.append(dump({"timestamp": iso(fk()), "type": "session_meta", "payload": {"id": fid, "forked_from_id": sid, "cwd": cwd}}))
        for s in out[: R.randrange(2, len(out))]:
            o = json.loads(s); o["timestamp"] = iso(fk()); lines.append(dump(o))
        files.append([cx_path(st, fid), lines, fk.t, R.choice([None, 3]), None])
def cx_path(t, sid): return os.path.join("codex", t.strftime("%Y"), t.strftime("%m"), t.strftime("%d"), "rollout-%s-%s.jsonl" % (t.strftime("%Y-%m-%dT%H-%M-%S"), sid))
done, total = 0, a.mb * 1e6
while done < total:
    t = a.file_mb * 1e6 if a.file_mb else min(R.lognormvariate(12.5, 1.5), 60e6); f = (claude if R.random() < .5 else codex)(min(t, total)); done += sum(map(len, files[-1][1]))
if a.weird:
    c = [f for f in files if f[0].startswith("claude")]
    if c:  # a resumed session copies old lines unchanged
        f = R.choice(c); files.append([os.path.join(os.path.dirname(f[0]), uid() + ".jsonl"), f[1][: len(f[1]) // 2], f[2], None, None])
    if Q.random() < .6:  # two unrelated old sessions that start with the same counts
        for _ in range(2):
            i, k = uid(), Clock(); u = {"input_tokens": 100, "cached_input_tokens": 0, "output_tokens": 5, "reasoning_output_tokens": 0, "total_tokens": 105}
            st = k.t; files.append([cx_path(st, i), [dump({"timestamp": iso(k()), "type": t, "payload": p}) for t, p in (("session_meta", {"id": i, "cwd": "/w"}), ("event_msg", {"type": "token_count", "info": {"total_token_usage": u, "last_token_usage": u}}))], k.t, None, None])
    for f in files:
        r = R.random()
        if r < .1: f[4] = "cut"
        elif r < .2: f[1].insert(R.randrange(len(f[1])), R.choice(["", "not json needle", "{\"type\":\"user\"", "[1,2]", "{}", "null", "\"needle\""]))
        elif r < .3: f[4] = "crlf"
def write(f):
    p, lines, last, level, dmg = f; p = os.path.join(a.out, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    b = ("\r\n" if dmg == "crlf" else "\n").join(lines).encode("utf-8", "surrogatepass") + b"\n"
    if dmg == "cut": b = b[: len(b) - 40]
    if level: b = subprocess.run(["zstd", "-qc", "-%d" % level] + (["--no-check"] if a.seed % 2 else []), input=b, stdout=subprocess.PIPE, check=True).stdout; p += ".zst"
    open(p, "wb").write(b); os.utime(p, (last.timestamp(), last.timestamp()))
with cf.ThreadPoolExecutor(os.cpu_count() if not a.weird else 2) as ex: list(ex.map(write, files))
print(len(files), "files", done, "bytes of JSON")
