"""Second implementation of the rules in DESIGN.md, slow and simple, to compare with `ses`."""
import json, os, re, subprocess, datetime
def load(root):
    out = []
    for agent, top in (("claude", "claude"), ("codex", "codex")):
        for d, _, fs in os.walk(os.path.join(root, top)):
            for f in fs:
                p = os.path.join(d, f)
                if f.endswith(".jsonl.zst") and agent == "codex":
                    if f[:-4] in fs: continue
                    b = subprocess.run(["zstd", "-dcq", p], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout; stem = f[:-10]
                elif f.endswith(".jsonl"): b = open(p, "rb").read(); stem = f[:-6]
                else: continue
                recs = []
                for l in b.split(b"\n"):
                    try: o = json.loads(l)
                    except Exception: continue
                    if isinstance(o, dict): recs.append(o)
                sid = stem[-36:] if agent == "codex" else stem
                cwd = next((c for c in map(first_cwd, recs) if c), os.path.relpath(p, os.path.join(root, top)).split(os.sep)[0])
                out.append((agent, sid, cwd, recs))
    return out
def folders(root):
    """The first folder of each file of `load`, in the same order."""
    return [os.path.relpath(d, os.path.join(root, top)).split(os.sep)[0] for top in ("claude", "codex") for d, _, fs in os.walk(os.path.join(root, top)) for f in fs
        if f.endswith(".jsonl") or (top == "codex" and f.endswith(".jsonl.zst") and f[:-4] not in fs)]
def first_cwd(o): return o.get("cwd") or (o["payload"].get("cwd") if isinstance(o.get("payload"), dict) else None)
def ms(s): return int(round(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000))
def fold(s): return "".join(c.lower() if len(c.lower()) == 1 and (ord(c) < 128) == (ord(c.lower()) < 128) else c for c in s)
def clean(s): return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", re.sub(r"\x1b\[[ -?]*[@-~]?", "", s))
def leaves(v):
    if isinstance(v, str): yield v
    elif isinstance(v, list):
        for x in v: yield from leaves(x)
    elif isinstance(v, dict):
        for x in v.values(): yield from leaves(x)
def deep(v, shown=False):
    """The strings in v, and the strings in a string that is a JSON object. `shown`: such an object replaces its string."""
    for s in leaves(v):
        o = None
        if s.startswith("{"):
            try: o = json.loads(s)
            except Exception: pass
        if o is None or not shown: yield s
        if o is not None: yield from deep(o, shown)
def content(c, role, shown=False):
    def said(s): return ((role, x) for x in (deep(s, shown) if role == "tool" else [s]))
    if isinstance(c, str): yield from said(c); return
    for b in c if isinstance(c, list) else []:
        if isinstance(b, str): yield from said(b); continue
        t = b.get("type")
        if t in ("text", "input_text", "output_text", "summary_text", "reasoning_text"): yield from said(b["text"])
        elif t == "thinking": yield "assistant", b["thinking"]
        elif t == "tool_use":
            yield "tool", b["name"]
            for s in deep(b["input"], shown): yield "tool", s
        elif t == "tool_result": yield from content(b.get("content"), "tool", shown)
def pieces(agent, o, shown=False):
    t = o.get("type")
    if agent == "claude":
        if t in ("user", "assistant"): yield from content(o["message"]["content"], t, shown)
        elif t == "attachment" and o["attachment"]["type"] == "queued_command": yield from content(o["attachment"]["prompt"], "user", shown)
    elif t == "response_item":
        p = o["payload"]; k = p.get("type", "")
        if k == "message" and p["role"] in ("user", "assistant"): yield from content(p["content"], p["role"], shown)
        elif k == "reasoning": yield from content(p.get("summary"), "assistant", shown); yield from content(p.get("content"), "assistant", shown)
        elif k == "agent_message": yield from content(p.get("content"), "assistant", shown)
        elif k.endswith("_call"):
            if isinstance(p.get("name"), str): yield "tool", p["name"]
            for key in ("arguments", "input", "action"):
                if key in p:
                    for s in deep(p[key], shown): yield "tool", s
        elif k.endswith("_output") and "output" in p:
            if isinstance(p["output"], str):
                for s in deep(p["output"], shown): yield "tool", s
            else: yield from content(p["output"], "tool", shown)
def prepare(corpus):
    """(time, session, [(role, text, folded text)]) for each message record."""
    return [(ms(o["timestamp"]), sid, ps) for agent, sid, _, recs in corpus for o in recs if (ps := [(r, t, fold(t)) for r, t in pieces(agent, o)])]
def search(prepared, q, ci=True, role=None):
    q = fold(q) if ci else q; hits = []
    for t, sid, ps in prepared:
        for r, s, f in ps:
            if role in (None, r) and q in (f if ci else s): hits.append((t, sid, r)); break
    return sorted(hits)
def usage(corpus):
    """[time, model, project, tokens, session] for each answer."""
    E = {}; parent = {}
    for agent, sid, _, recs in corpus:
        metas = [o.get("payload") or {} for o in recs if agent == "codex" and o.get("type") == "session_meta"]
        if metas: parent[sid] = metas[0].get("forked_from_id") or next((m["id"] for m in metas if m.get("id") != metas[0].get("id")), None)
    def family(s):
        for _ in range(100):
            if not parent.get(s) or parent[s] == s: return s
            s = parent[s]
        return s
    def put(key, t, model, proj, tok, sid):
        if not sum(tok): return
        if key not in E: E[key] = [t, model or "unknown", proj, tok, sid]; return
        e = E[key]; e[3] = tuple(map(max, e[3], tok))
        if t < e[0]: e[0], e[1], e[2], e[4] = t, model or "unknown", proj, sid
    def cx(u): return (u["input_tokens"] - u["cached_input_tokens"], 0, u["cached_input_tokens"], u["output_tokens"])
    for f, (agent, sid, cwd, recs) in enumerate(corpus):
        model, prev, recorded = "", None, []
        for n, o in enumerate(recs):
            t = o.get("type")
            if agent == "claude":
                if t == "assistant":
                    m = o["message"]; u = m["usage"]; put(m.get("id") or o.get("uuid") or (f, n), ms(o["timestamp"]), m.get("model"), cwd, (u["input_tokens"], u["cache_creation_input_tokens"], u["cache_read_input_tokens"], u["output_tokens"]), sid)
                continue
            p = o.get("payload") or {}
            if t == "turn_context": model = p.get("model", model)
            elif t == "token_usage_record": put(p["response_id"], ms(o["timestamp"]), p.get("model", model), cwd, cx(p["usage"]), sid); recorded.append(cx(p["usage"]))
            elif t == "event_msg" and p["type"] == "token_count" and p["info"]:
                tot = p["info"]["total_token_usage"]; last = p["info"]["last_token_usage"]
                if tot == prev: continue
                prev = tot
                if cx(last) in recorded: recorded.remove(cx(last)); continue
                put(family(sid) + json.dumps([tot, last], sort_keys=True), ms(o["timestamp"]), model, cwd, cx(last), sid)
    return list(E.values())
