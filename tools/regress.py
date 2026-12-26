"""Regression tests for the review of 9c4a8eb: regress.py SES [NAME...]. Small synthetic logs, fake secrets only."""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, time
SES = os.path.abspath(sys.argv[1]); POSIX = os.name == "posix"; TESTS = []
def test(f): TESTS.append(f); return f
class Logs:
    def __init__(s): s.dir = tempfile.mkdtemp(prefix="ses-"); s.c = os.path.join(s.dir, "c"); s.x = os.path.join(s.dir, "x"); os.makedirs(s.c); os.makedirs(s.x)
    def add(s, rel, lines, mtime=None, end="\n"):
        p = os.path.join(s.dir, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
        b = lines if isinstance(lines, bytes) else "".join((l if isinstance(l, str) else json.dumps(l, ensure_ascii=False, separators=(",", ":"))) + end for l in lines).encode("utf-8", "surrogatepass")
        open(p, "wb").write(b)
        if mtime: os.utime(p, (mtime, mtime))
        return p
    def run(s, *a, env=None, ok=(0, 1)):
        r = subprocess.run([SES, a[0], "--claude-dir", s.c, "--codex-dir", s.x, *a[1:]], capture_output=True, env=dict(os.environ, **(env or {})))
        s.err = r.stderr.decode("utf-8", "replace"); s.raw = r.stdout + r.stderr
        assert r.returncode in ok, (r.returncode, s.err[-300:]); return r.stdout.decode("utf-8", "replace")
    def hits(s, *a, **k): return [json.loads(l) for l in s.run("search", "--json", *a, **k).split("\n")[:-1]]
    def usage(s, *a, **k): return json.loads(s.run("usage", "--json", *a, **k))
T = "2026-12-01T00:00:%02d.000Z"
def user(text, t=T % 0, **k): return {"type": "user", "timestamp": t, "cwd": "/w/p", "message": {"role": "user", "content": text}, **k}
def cmsg(text, t=T % 0): return {"timestamp": t, "type": "response_item", "payload": {"type": "message", "role": "user", "content": text}}
def answer(i, t=T % 0, out=5, **k): return {"type": "assistant", "timestamp": t, "cwd": "/w/p", "message": {**({"id": i} if i else {}), "model": "m", "role": "assistant", "content": [], "usage": {"input_tokens": 1, "output_tokens": out}}, **k}
def tok(n, o=1): return {"input_tokens": n, "cached_input_tokens": 0, "output_tokens": o, "reasoning_output_tokens": 0, "total_tokens": n + o}
def count(total, last, t=T % 0): return {"timestamp": t, "type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": total, "last_token_usage": last}}}
def record(i, u, t=T % 0, **k): return {"timestamp": t, "type": "token_usage_record", "payload": {"response_id": i, "usage": u, **k}}
def meta(i, **k): return {"timestamp": T % 0, "type": "session_meta", "payload": {"id": i, "cwd": "/w/x", **k}}
def sid(n): return "00000000-0000-4000-8000-%012d" % n
def cx(n): return "x/2026/12/01/rollout-2026-12-01T00-00-00-%s.jsonl" % sid(n)
def same(got, want): assert got == want, "got %r, want %r" % (got, want)

@test
def t1_since_and_days_are_local():
    if not POSIX: return "skipped: needs TZ"
    from zoneinfo import ZoneInfo
    days = {"America/Los_Angeles": ["2026-03-08", "2026-03-09", "2026-11-01", "2026-11-02", "2026-07-01"], "Pacific/Auckland": ["2026-04-05", "2026-04-06", "2026-09-27", "2026-09-28", "2026-07-01"],
        "Asia/Kolkata": ["2026-07-01"], "Australia/Adelaide": ["2026-04-05", "2026-10-04", "2026-10-05"], "America/St_Johns": ["2026-03-08", "2026-11-01"], "Australia/Lord_Howe": ["2026-04-05", "2026-10-04"], "America/Santiago": ["2026-04-05", "2026-09-06"], "UTC": ["2026-07-01"]}
    for zone, ds in days.items():
        z = ZoneInfo(zone)
        for d in ds:
            L = Logs(); y = datetime.datetime.fromisoformat(d).replace(tzinfo=datetime.timezone.utc)
            ts = [y + datetime.timedelta(minutes=15 * k, milliseconds=m) for k in range(-120, 220) for m in (-1, 0)]
            f = lambda t: t.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (t.microsecond // 1000)
            L.add("c/p/a.jsonl", [r for i, t in enumerate(ts) for r in (user("needle", f(t)), answer("m%d" % i, f(t)))])
            local = lambda t: t.astimezone(z).strftime("%Y-%m-%d"); E = {"TZ": zone}
            same((zone, d, sorted(h["time"] for h in L.hits("needle", "--limit", "0", "--since", d, env=E))), (zone, d, [f(t) for t in ts if local(t) >= d]))
            want = {}
            for t in ts:
                if local(t) >= d: want[local(t)] = want.get(local(t), 0) + 1
            same((zone, d, {r["key"]: r["answers"] for r in L.usage("--since", d, env=E)["rows"]}), (zone, d, want)); shutil.rmtree(L.dir)

@test
def t2_newest_from_unordered_records():
    L = Logs(); n = 5000; L.add("c/p/a.jsonl", [user("needle %d" % i, "2026-12-01T%02d:%02d:%02d.000Z" % (j // 3600, j // 60 % 60, j % 60)) for i in range(n) for j in [i * 7919 % n]])
    got = L.hits("needle", "--limit", "9"); same([h["time"] for h in got], ["2026-12-01T01:23:%02d.000Z" % s for s in range(19, 10, -1)])

def peak(cmd):
    # Through `time`: a direct child of this process would inherit the peak of Python itself.
    mac = sys.platform == "darwin"  # no -f there; -l prints bytes
    r = subprocess.run(["/usr/bin/time", *(["-l"] if mac else ["-f", "%M"]), *cmd], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE); assert r.returncode in (0, 1, 2), r.stderr[-300:]
    return peak_of(r.stderr.decode("utf-8", "replace"), mac)
def peak_of(err, mac): return int(re.search(r"(\d+)\s+maximum resident set size", err).group(1)) / 2**20 if mac else int(err.split()[-1]) / 1024
@test
def t2_memory():
    if not POSIX: return "skipped: needs /usr/bin/time"
    # The target in DESIGN.md: 64 MiB for many matches in one small file, 512 MiB for any input.
    L = Logs(); line = (json.dumps(cmsg("needle")) + "\n").encode()
    z = subprocess.run(["zstd", "-qc", "-19"], input=line * 5_000_000, stdout=subprocess.PIPE).stdout; L.add("x/r.jsonl.zst", z)
    m = peak([SES, "search", "needle", "--limit", "20", "--claude-dir", L.c, "--codex-dir", L.x]); assert m < 64, "5 M matches: %d MiB" % m
    print("   5 M matches in %d KB: %d MiB" % (len(z) // 1024, m)); shutil.rmtree(L.dir); L = Logs()
    for i in range(8):
        body = json.dumps(cmsg("é\\u0041needle " * 4_400_000), ensure_ascii=False).encode()[: (60 + i) << 20]
        L.add("x/r%d.jsonl.zst" % i, subprocess.run(["zstd", "-qc", "-3", "--long=%d" % (27 if i % 2 else 23), "--no-check"], input=body + b'"}}\n' + line, stdout=subprocess.PIPE).stdout)
    for a in (["search", "É\\u0041needle", "--limit", "20"], ["usage"], ["show", "r1"], ["show", "r0", "--max-bytes", "0", "--max-tool", "0"]):
        m = peak([SES, *a, "--threads" , "8", "--claude-dir", L.c, "--codex-dir", L.x] if a[0] != "show" else [SES, *a, "--claude-dir", L.c, "--codex-dir", L.x]); print("   8 files with 60 MiB lines, %s: %d MiB" % (a[0], m)); assert m < 512, "%s: %d MiB" % (a[0], m)
    shutil.rmtree(L.dir)

@test
def t3_no_terminal_escapes():
    evil = "\x1b]0;t\x07\x1b[2J\x7f\u009b31m\u0085"; bad = re.compile(rb"[\x00-\x08\x0b-\x1f\x7f]|\xc2[\x80-\x9f]")
    L = Logs(); names = ["evil"] + (["e\x1b[2Jv\x7f\u009bil", "\x1b]0;x\x07"] if POSIX else ["e\u009bv\x7fil"])
    for i, n in enumerate(names):
        L.add("c/p%s/%s.jsonl" % (evil if POSIX else "", n), [user("needle" + evil, cwd="/w/" + evil), {**answer("m" + str(i)), "cwd": "/w/" + evil}, {**answer("n" + str(i)), "message": {**answer("n" + str(i))["message"], "model": evil}}])
    L.add("x/rollout-" + (evil.replace("/", "") if POSIX else "\x7f") + ".jsonl.zst", b"junk")
    for a in (["search", "needle"], ["search", "needle", "--json"], ["show", names[0]], ["show", names[0], "--json"], ["show", "e"], ["show", evil], ["usage", "--by", "model"], ["usage", "--by", "project"], ["usage", "--by", "model", "--json"], ["usage", "--by", "project", "--json"], ["search", "x", evil, evil], ["search", "x", "--since", evil], ["search", "x", "--limit", evil], [evil]):
        L.run(*a, ok=(0, 1, 2)); assert not bad.search(L.raw), (a, bad.search(L.raw).group(), L.raw[:200])

@test
def t4a_two_records_before_their_counts():
    L = Logs(); a, b = tok(10), tok(20); L.add(cx(1), [meta(sid(1)), record("r1", a), record("r2", b), count(a, a), count(tok(30, 2), b)])
    u = L.usage("--by", "model"); same((u["total"]["answers"], u["total"]["input"], [r["key"] for r in u["rows"]]), (2, 30, ["unknown"]))
    L = Logs(); L.add(cx(1), [meta(sid(1)), count(a, a), record("r2", b), count(tok(30, 2), b), record("r3", a), record("r4", b), count(tok(60, 4), b)]); same(L.usage()["total"]["input"], 60)
@test
def t4b_unrelated_files_with_equal_counts():
    L = Logs(); a = tok(10); e = [count(a, a), count(tok(30, 2), tok(20))]
    L.add(cx(1), [meta(sid(1)), *e]); L.add(cx(2), [meta(sid(2)), *e]); L.add(cx(3), [meta(sid(3), forked_from_id=sid(1)), *e, count(tok(35, 3), tok(5))]); L.add(cx(4), [meta(sid(4), forked_from_id=sid(3)), *e, count(tok(35, 3), tok(5))])
    L.add(cx(5), [meta(sid(5), forked_from_id=sid(99)), *e]); L.add(cx(6), [meta(sid(6), forked_from_id=sid(99)), *e])
    same((L.usage()["total"]["answers"], L.usage()["total"]["input"]), (7, 95))
@test
def t4c_answers_without_any_id():
    L = Logs(); L.add("c/p/a.jsonl", [answer(None), answer("", T % 1), answer(None, T % 2, uuid="u"), answer(None, T % 3, uuid="u"), answer(None, T % 4, uuid=None), answer(None, T % 5, uuid=None), answer(None, T % 6, uuid=7), answer(None, T % 7, uuid=7)]); L.add("c/p/b.jsonl", [answer(None)]); same(L.usage()["total"]["answers"], 8)
@test
def t4d_adjacent_repeats():
    L = Logs(); L.add("c/p/a.jsonl", [answer("m", "2026-12-02T12:00:00.000Z", 1), answer("m", "2026-12-01T12:00:00.000Z", 9), answer("m", "2026-12-03T12:00:00.000Z", 3)])
    u = L.usage("--utc"); same(([(r["key"], r["output"]) for r in u["rows"]], u["repeats_ignored"]), ([("2026-12-01", 9)], 2))

@test
def t5_project_with_other_letters():
    L = Logs(); L.add("c/p/a.jsonl", [user("needle", cwd="/srv/ΔΈΛΤΑ-Éclair"), {**answer("m"), "cwd": "/srv/ΔΈΛΤΑ-Éclair"}])
    for p in ("δέλτα", "ΔΈΛΤΑ", "éCLAIR", "Éclair", "SRV"):
        same((p, len(L.hits("needle", "--project", p)), L.usage("--project", p)["total"]["answers"]), (p, 1, 1))
    same(len(L.hits("needle", "--project", "delta")), 0)

@test
def t6_body_key_belongs_to_the_type():
    L = Logs(); L.add("c/p/a.jsonl", [user("needle one", attachment={"type": "x"}, payload={"a": 1}), {"type": "attachment", "timestamp": T % 1, "attachment": {"type": "queued_command", "prompt": "needle two"}, "message": {"content": "no"}}])
    L.add(cx(1), [{**cmsg("needle three"), "message": {"content": "no"}, "attachment": 5}]); same(len(L.hits("needle")), 3)
@test
def t6_escaped_keys_and_types():
    L = Logs(); esc = lambda o, *ws: __import__("functools").reduce(lambda s, w: s.replace('"%s"' % w, '"\\u%04x%s"' % (ord(w[0]), w[1:])), ws, json.dumps(o, separators=(",", ":")))
    L.add("c/p/a.jsonl", [esc(user("needle"), "type", "user", "message", "content", "timestamp", "cwd"), esc(user([{"type": "text", "text": "needle"}]), "text", "type"), esc(answer("m"), "usage", "assistant", "input_tokens", "id", "message")])
    L.add(cx(1), [esc(cmsg("needle"), "payload", "response_item", "message", "role"), esc(record("r", tok(7), model="z"), "token_usage_record", "usage", "response_id"), esc(count(tok(9), tok(2)), "token_count", "event_msg", "info")])
    h = L.hits("needle"); same((len(h), h[0]["project"], {x["time"] for x in h}), (3, h[0]["project"], {"2026-12-01T00:00:00.000Z"})); assert "/w/p" in {x["project"] for x in h}
    same(L.usage()["total"]["input"], 10)
@test
def t6_top_level_cwd():
    L = Logs(); L.add("c/p/a.jsonl", [{"type": "assistant", "timestamp": T % 0, "message": {"content": [{"type": "tool_use", "name": "x", "input": {"cwd": "/wrong"}}]}, "cwd": "/right"}, user("needle")])
    L.add(cx(1), [{"timestamp": T % 0, "type": "response_item", "payload": {"type": "function_call", "name": "x", "arguments": {"cwd": "/wrong"}}}, meta(sid(1)), cmsg("needle")]); same(sorted(h["project"] for h in L.hits("needle")), ["/right", "/w/x"])
@test
def t6_escapes_behind_escapes():
    raw = [r'{\"cmd\":\"n%sedle\"}' % e for e in (r"\\u0065", r"\u005cu0065", r"\\\u00750065", r"\\u\u0030065", r"\\u00\u00365", r"\u005c\u0075\u00300\u00365")]
    L = Logs()
    for i, r in enumerate(raw): L.add("x/2026/12/01/rollout-%s.jsonl" % sid(i), ['{"timestamp":"%s","type":"response_item","payload":{"type":"function_call","name":"x","arguments":"%s"}}' % (T % 0, r)])
    want = sum("needle" in json.loads(json.loads('"%s"' % r))["cmd"] for r in raw); same((want, len(L.hits("needle"))), (len(raw), len(raw)))
@test
def t6_file_time_margins():
    now = time.time(); iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"); H = 3600
    L = Logs(); L.add("x/a.jsonl", [cmsg("needle", iso(now - H))], now - 80 * H); L.add("c/p/a.jsonl", [user("needle", iso(now - H))], now - 20 * H); same(len(L.hits("needle", "--since", "2h")), 2)
    L.add("x/old.jsonl", [cmsg("needle", iso(now - 900 * H))], now - 900 * H); L.hits("needle", "--since", "2h"); assert "--exhaustive" in L.err and "1 " in L.err, L.err
    L.hits("needle", "--since", "2h", "--exhaustive"); same(L.err, ""); L.usage("--since", "2h"); assert "--exhaustive" in L.err, L.err; L.hits("needle"); same(L.err, "")

def link(path, target):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if POSIX or os.path.isfile(target): os.symlink(target, path)
    else: subprocess.run(["cmd", "/c", "mklink", "/J", path.replace("/", "\\"), target.replace("/", "\\")], check=True, capture_output=True)
@test
def t6_linked_folders():
    # Folders that were moved to another drive, with a link in their place.
    L = Logs(); far = os.path.join(L.dir, "far"); L.add("far/02/a.jsonl", [cmsg("needle")]); L.add("far/02/deep/b.jsonl", [cmsg("needle")]); L.add("far/pr/c.jsonl", [user("needle"), answer("m")]); L.add("x/2026/12/01/d.jsonl", [cmsg("needle")])
    link(os.path.join(L.x, "2026", "12", "02"), os.path.join(far, "02")); link(os.path.join(L.c, "pr"), os.path.join(far, "pr"))
    same(sorted(h["session"] for h in L.hits("needle")), ["a", "b", "c", "d"]); same(L.usage()["total"]["answers"], 1); assert "needle" in L.run("show", "a")
    # Loops, and a second way to the same files, count once.
    link(os.path.join(far, "02", "loop"), L.x); link(os.path.join(far, "02", "self"), os.path.join(far, "02")); link(os.path.join(L.x, "again"), os.path.join(far, "02", "deep")); link(os.path.join(L.x, "2026", "up"), far)
    got = sorted(h["session"] for h in L.hits("needle", "--agent", "codex")); same(got, ["a", "b", "c", "d"][: len(got)] if len(got) == 4 else ["a", "b", "d"])
    link(os.path.join(L.x, "gone"), L.add("gone/x.jsonl", [cmsg("z")]).replace("x.jsonl", "")[:-1]); shutil.rmtree(os.path.join(L.dir, "gone")); L.hits("needle", ok=(2,)); assert "gone" in L.err, L.err
    if POSIX:
        M = Logs(); p = M.add("far/f.jsonl", [cmsg("needle")]); link(os.path.join(M.x, "f.jsonl"), p); link(os.path.join(M.x, "g.jsonl"), p); same(len(M.hits("needle")), 1)

@test
def t6_change_time():
    # A writer that keeps the file open and sets its file time back 6 days after each write, as Codex does.
    iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"); L = Logs(); p = L.add("x/a.jsonl", [cmsg("older", iso(time.time()))]); now = time.time()
    with open(p, "ab", buffering=0) as f:
        for i in range(3):
            f.write((json.dumps(cmsg("needle", iso(time.time()))) + "\n").encode()); os.utime(p, (now - 144 * 3600,) * 2); same((i, len(L.hits("needle", "--since", "5m"))), (i, i + 1))
        os.utime(p, (now - 30 * 24 * 3600,) * 2); same(len(L.hits("needle", "--since", "5m", "--exhaustive")), 3)
    # Records of the future (a clock that was wrong) and the newest-N order do not depend on file times.
    for i in range(40): L.add("x/b%02d.jsonl" % i, [cmsg("pin %d" % i, iso(now - 60 * (i * 7 % 40)))], now - 3600 * (i % 100))
    same([h["time"] for h in L.hits("pin", "--limit", "5")], [iso(now - 60 * k) for k in range(5)])

@test
def t8_json_text():
    inner = json.dumps({"kind": "outer", "body": json.dumps({"deep": 'say "needle"'})})
    L = Logs(); L.add("c/p/a.jsonl", [user(inner), {"type": "user", "timestamp": T % 1, "message": {"content": [{"type": "tool_result", "content": inner}]}}])
    same([h["role"] for h in L.hits('"needle"')], ["tool"])  # inside JSON only for tool text
    out = [json.loads(l)["text"] for l in L.run("show", "a", "--json").split("\n")[:-1]]; same(out[0], inner); assert "kind" not in out[1] and 'say "needle"' in out[1], out[1]

@test
def t7_blank_crlf_lines():
    L = Logs(); L.add("c/p/a.jsonl", [user("needle"), "", "   ", user("needle")], end="\r\n"); same(len(L.hits("a", "--limit", "0", "--", )) if False else len(L.hits("\\")), 0); same(L.err, ""); L.run("show", "a"); same(L.err, "")

FAKE = {  # invented values with the right shape
    "anthropic": "sk-ant-api03-" + "Ab3_x-Z9" * 6, "openai": "sk-proj-" + "Qw7eRt5y" * 5, "github": "ghp_" + "a1B2c3D4" * 5, "github2": "github_pat_" + "11ABCDE0" * 6, "aws": "AKIA" + "Z7Q4" * 4,
    "slack": "xoxb-" + "123456789012-" + "aB3dE5fG" * 3, "google": "AIza" + "Sy4-Xk_" * 5, "stripe": "sk_live_" + "9zY8xW7v" * 3, "gitlab": "glpat-" + "x9Y8z7W6" * 3, "jwt": "eyJhbGciOiJI." + "eyJzdWIiOiIx." + "S1gn4tur3" * 3, "npm": "npm_" + "k3J4h5G6" * 5}
@test
def t9_redaction():
    pem = "-----BEGIN RSA PRIVATE KEY-----\n" + "MIIEfake0Key\n" * 40 + "-----END RSA PRIVATE KEY-----"
    cases = [(v, v) for v in FAKE.values()] + [("x=%s;" % v, v) for v in FAKE.values()] + [(pem, "MIIEfake0Key"), (pem.replace("\n", "\\n"), "MIIEfake0Key"),
        ("Authorization: Bearer abc123DEF456ghi", "abc123DEF456ghi"), ("authorization: basic dXNlcjpwYXNz", "dXNlcjpwYXNz"), ("password=hunter2-x", "hunter2-x"), ("DB_PASSWORD: 'two words 9'", "two words 9"), ('{"client_secret":"s3cr3tValue99"}', "s3cr3tValue99"),
        ('{\\"password\\":\\"inner9Pass\\"}', "inner9Pass"), ("AWS_SECRET_ACCESS_KEY=wJalr/Fake+Key0123456789", "wJalr/Fake+Key0123456789"), ("postgres://bob:p4ss!word@db.example/x", "p4ss!word"), ("Server=db;User Id=u;Password=Zz9!q;", "Zz9!q"), ("AccountKey=ab12CD34ef56==;", "ab12CD34ef56"),
        ("tool --password s3same9 --x", "s3same9"), ("export API_KEY=\"k-123456789abc\"", "k-123456789abc"), ("sk-ant-api03-\x1b[0m" + "Ab3_x-Z9" * 6, "Ab3_x-Z9Ab3_x-Z9")]
    L = Logs()
    for i, (text, _) in enumerate(cases): L.add("c/p/s%03d.jsonl" % i, [user("findme " + text + " tail"), {"type": "user", "timestamp": T % 1, "message": {"content": [{"type": "tool_result", "content": "y" * 590 + " " + text + " findme"}]}}])
    for i, (text, secret) in enumerate(cases):
        for a in (["search", "findme", "--limit", "0"], ["search", "findme", "--limit", "0", "--json"], ["search", secret, "--limit", "0"], ["search", "tail"], ["show", "s%03d" % i], ["show", "s%03d" % i, "--json"], ["show", "s%03d" % i, "--max-tool", "0"]):
            if a[0] == "search" and i and "findme" in a: continue
            out = L.run(*a)
            for t, s in (cases if a[0] == "search" else [(text, secret)]):
                for part in (s, s[:12], s[-12:]) if len(s) > 14 else (s,): assert part not in out, ("leak", i, a, part)
            assert "[redacted]" in out, (a, out[:200])
        assert secret.split("\x1b")[0][:12] in L.run("show", "s%03d" % i, "--no-redact").replace("\\\\", "\\")
    assert FAKE["aws"] in L.run("search", FAKE["aws"], "--no-redact")
@test
def t9_ordinary_text_stays():
    L = Logs(); keep = ["max_tokens: 4096", "password: string", "const token = getToken()", "the password is not here", "risk-based-approach-with-long-name", "https://example.com/a:b@c", "git@github.com:a/b.git", "token usage: 1234567", "password=$DB_PASSWORD", "api_key = os.environ['X']", "sha 0123456789abcdef0123456789abcdef01234567", "tokenize(secretary)", "input_tokens\":123456789012,", "key: value"]
    L.add("c/p/a.jsonl", [user(k) for k in keep]); out = L.run("show", "a")
    for k in keep: assert k in out, ("changed", k)

@test
def t10_numbers():
    same(peak_of("        0.01 real\n             2097152  maximum resident set size\n   7  page reclaims\n", True), 2.0)
    M = 2**64 - 1; L = Logs(); L.add("c/p/a.jsonl", [user("needle %d" % i, T % i) for i in range(50)] + [answer("m")]); D = ["--claude-dir", L.c, "--codex-dir", L.x]
    def rc(*a):
        r = subprocess.run([SES, a[0], *D, *a[1:]], capture_output=True); e = r.stderr.decode(); assert "trap" not in e and (r.returncode != 2 or e.startswith("ses: ")), (a, r.returncode, e[:200]); return r.returncode, len(r.stdout.splitlines())
    for n in (0, 1, 7, 10**19, M // 2 + 1, M): same((n, rc("search", "needle", "--limit", str(n))), (n, (0, 50 if n in (0,) else min(50, n))))
    for n in (0, 1, 7, 10**19, M // 2 + 1, M):
        for o in ("--max-bytes", "--max-tool"):
            for x in ([], ["--tail"], ["--json"], ["--tail", "--json"]): assert rc("show", "a", o, str(n), *x)[0] in (0, 1), (o, n, x)
    for c in (["search", "needle"], ["show", "a"], ["usage"]):
        for o in ("--limit", "--max-bytes", "--max-tool", "--threads"):
            for n in (M + 1, 10**30, -1, "", "1.5", "1e3"): same((c, o, n, rc(*c, o, str(n))[0]), (c, o, n, 2))
        for n in (0, 257, M, M + 1): same((n, rc(*c, "--threads", str(n))[0]), (n, 2))
        for n in ("0d", "1m", "1000000d", "1000000h", "1970-01-01", "1700-01-01", "2200-01-01", "1700-01-01T00:00:00Z", "2262-01-01T00:00:00Z"): assert rc(*c, "--since", n)[0] in (0, 1), (c, n)
        for n in ("1000001d", "%dd" % M, "%dh" % (M + 1), "%dm" % 10**30, "-1d", "0", str(M), "0000-00-00", "9999-12-31", "0001-01-01", "9999-12-31T23:59:59Z", "0001-01-01T00:00:00Z", "2262-12-31T00:00:00Z", "1677-01-01T00:00:00Z", "é", "éd"): same((c, n, rc(*c, "--since", n)[0]), (c, n, 2))
    L.add("c/p/b.jsonl", [user("far", t) for t in ("9999-12-31T23:59:59Z", "0001-01-01T00:00:00Z", "2262-04-11T23:47:16Z")] + [answer("z", "9999-12-31T23:59:59Z")]); same(rc("search", "far")[0], 0); same(rc("usage")[0], 0); same(rc("show", "b")[0], 0)

import importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); K = importlib.import_module("redact_cases")
@test
def t11_redaction_table():
    L = Logs(); rows = [(t, s) for t, s in K.HIDE] + [(t, None) for t in K.KEEP]
    for i, (t, _) in enumerate(rows): L.add("c/p/r%03d.jsonl" % i, [user("mark%03d " % i + t, T % 1), {"type": "user", "timestamp": T % 2, "message": {"content": [{"type": "tool_result", "content": "mark%03d " % i + t}]}}])
    wrong = []; done = 0
    for a in (["search", "mark", "--limit", "0"], ["search", "mark", "--limit", "0", "--json"], ["show"], ["show", "--json"]):
        for i, (t, s) in enumerate(rows):
            if a[0] == "search":
                if i == 0: out = L.run(*a).split("\n"); all_ = ([json.loads(l)["snippet"] for l in out[:-1]] if "--json" in a else out)
                got = [l for l in all_ if "mark%03d" % i in l]
            else:
                out = L.run("show", "r%03d" % i, *a[1:]); got = [json.loads(l)["text"] for l in out.split("\n")[:-1]] if "--json" in a else out.split("\n\n")[1:3]
            done += len(got); assert len(got) == 2, (a, i, len(got))
            for g in got:
                if s is None: ok = "mark%03d " % i + t in g
                else: ok = "[redacted]" in g and not any(s[k:k + 8] in g for k in range(max(1, len(s) - 7)))
                if not ok: wrong.append((" ".join(a), "KEEP" if s is None else "HIDE", re.sub(r"[A-Za-z0-9]{30,}", "~", t)[:60]))
    print("   %d to hide, %d to keep, %d outputs checked, %d wrong" % (len(K.HIDE), len(K.KEEP), done, len(wrong))); assert not wrong, sorted({w[1:] for w in wrong})

@test
def t11_structured_input():
    inp = {"password": "fakeHunter-22", "deep": {"api_key": "k1" * 9}, "pwd": "/home/dev/p1", "note": "plain text", "token_kind": "abc12345"}; use = lambda i, t: {"type": "assistant", "timestamp": t, "message": {"content": [{"type": "tool_use", "name": "x", "input": i}]}}
    L = Logs(); L.add("c/p/a.jsonl", [use(inp, T % 0), use({"cmd": json.dumps(inp)}, T % 1)]); L.add("x/a2.jsonl", [{"timestamp": T % 0, "type": "response_item", "payload": {"type": "function_call", "name": "x", "arguments": json.dumps(inp)}}])
    for a in (["show", "a"], ["show", "a", "--json"], ["show", "a2"], ["show", "a2", "--json"], ["search", "fakeHunter"], ["search", "fakeHunter", "--json"], ["search", "k1k1"], ["search", "k1k1", "--json"]):
        if a[1] == "a": a = [a[0], "a", "--agent", "claude", *a[2:]]
        o = L.run(*a); assert "fakeHunter" not in o and "k1k1" not in o and "[redacted]" in o, (a, o[:300])
        if a[0] == "show": assert "/home/dev/p1" in o and "plain text" in o and "abc12345" in o, o[:300]
        assert "fakeHunter-22" in L.run(*a, "--no-redact") or "k1k1" in L.run(*a, "--no-redact")

@test
def t12_redaction_is_linear():
    L = Logs(); n = len(K.SLOW)
    for i, p in enumerate(K.SLOW): L.add("c/p/q%03d.jsonl" % i, [user((p * (1_000_000 // len(p) + 1))[:1_000_000])])
    def took(i, *a):
        t = spent(); L.run("show", "q%03d" % i, "--max-bytes", "0", "--agent", "claude", *a); return spent() - t
    def spent():  # CPU time where the system gives it, so that a busy machine does not fail the test
        if not POSIX: return time.perf_counter()
        import resource; u = resource.getrusage(resource.RUSAGE_CHILDREN); return u.ru_utime + u.ru_stime
    slow = []
    for i, p in enumerate(K.SLOW):
        t = took(i) - took(i, "--no-redact")
        if t > .03: t = min(took(i) for _ in range(5)) - min(took(i, "--no-redact") for _ in range(5))  # noise, or really slow
        slow.append((round(t * 1e3, 1), p[:24]))
    slow.sort(reverse=True); print("   %d patterns of 1 MB, slowest (ms):" % n, slow[:4]); assert slow[0][0] < 50, slow[:8]

bad = 0
for f in TESTS:
    if len(sys.argv) > 2 and not any(n in f.__name__ for n in sys.argv[2:]): continue
    try: r = f(); print("ok  ", f.__name__, r or "")
    except Exception as e: bad += 1; print("FAIL", f.__name__, "%s: %s" % (type(e).__name__, str(e)[:1500].encode("ascii", "backslashreplace").decode()))
print(bad, "failed"); sys.exit(bad > 0)
