"""Zstandard test: zstd_test.py SES DIR SEED COUNT. The same log, plain and compressed in many ways,
must give the same `ses show`. Damaged files must give exit 2 when `zstd` rejects them, and never a crash."""
import collections, json, os, random, re, shutil, subprocess, sys
ses, root, seed, count = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); R = random.Random(seed); C = collections.Counter()
SID = "0000000-0000-4000-8000-000000000000"
WAYS = [["-%d" % n] for n in range(1, 20)] + [["--ultra", "-22"], ["--ultra", "-20", "--long=27"], ["-3", "--long=27"], ["--fast=5"], ["--fast=100"], ["-3", "--no-check"], ["-19", "--no-check"], ["-3", "--no-compress-literals"], ["-1", "-T2", "-B65536"], ["-9", "--rsyncable"]]
def zstd(b, way): return subprocess.run(["zstd", "-qc", *way], input=b, stdout=subprocess.PIPE, check=True).stdout
def window(z):
    """The largest window of one frame, as `zstd -lv` prints it."""
    open(root + ".zst", "wb").write(z); r = subprocess.run(["zstd", "-lv", root + ".zst"], capture_output=True, text=True)
    return max([int(m) for m in re.findall(r"Window Size:.*\((\d+) B\)", r.stdout)] or [0])
def payload():
    kind = R.randrange(6); n = R.choice([0, 1, 50, 3000, 140000, 900000]); out = []
    alpha = {0: "a", 1: "ab", 2: "0123456789abcdef", 3: "etaoin shrdlu", 4: "".join(map(chr, range(32, 127))), 5: "xé日🚀"}[kind]
    seen = []
    while sum(map(len, out)) < n:
        t = R.choice(seen)[: R.randrange(1, 5000)] if seen and R.random() < .5 else "".join(R.choices(alpha, k=R.choice([3, 40, 700, 9000])))
        seen.append(t); out.append(t)
    return "\n".join(json.dumps({"timestamp": "2026-12-01T00:00:00.000Z", "type": "response_item", "payload": {"type": "message", "role": "user", "content": t}}, ensure_ascii=False) for t in out).encode()
def show(name, b):
    d = os.path.join(root, "codex"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    open(os.path.join(d, "rollout-x-" + "0" + SID + name), "wb").write(b)
    r = subprocess.run([ses, "show", "0" + SID, "--json", "--max-bytes", "0", "--codex-dir", d, "--claude-dir", d + "x"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    if r.returncode not in (0, 1, 2) or b"trap" in r.stderr or b"failure" in r.stderr: C["CRASH"] += 1; print("crash", r.returncode, r.stderr[-200:])
    return r.returncode, r.stdout
for i in range(count):
    raw = payload(); want = show(".jsonl", raw); way = R.choice(WAYS) if i >= len(WAYS) else WAYS[i]
    if R.random() < .3:  # several frames, with a skippable one between them
        cut = R.randrange(len(raw) + 1); parts = [zstd(raw[:cut], way), zstd(raw[cut:], R.choice(WAYS))]; z = (b"\x5a\x2a\x4d\x18\x03\x00\x00\x00abc").join(parts); C["multi-frame"] += 1
    else: z = zstd(raw, way); parts = [z]
    if max(map(window, parts)) > 8 << 20:  # refused with a message, to bound memory
        C["window over 8 MiB, refused" if show(".jsonl.zst", z)[0] == 2 else "WINDOW NOT REFUSED"] += 1; continue
    ok = show(".jsonl.zst", z) == want; C["same" if ok else "DIFFERENT"] += 1
    if not ok: print("different", way, len(raw))
    for _ in range(4):
        b = bytearray(z)
        if R.random() < .4: b = b[: R.randrange(len(b))]
        else:
            for _ in range(R.choice([1, 1, 3, 20])): b[R.randrange(len(b))] = R.randrange(256)
        r = subprocess.run(["zstd", "-dqc"], input=bytes(b), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        code, out = show(".jsonl.zst", bytes(b))
        if r.returncode == 0:
            # Without a checksum `zstd` can accept damage that this decoder detects: stricter is fine.
            key = "damaged, both accept" if (code, out) == show(".jsonl", r.stdout) else "damaged, only ses detects it" if code == 2 else "ACCEPTED BUT DIFFERENT"
            C[key] += 1
        else: C["damaged, both reject" if code == 2 else "ONLY ZSTD REJECTS"] += 1
        if r.returncode and code != 2: print("only zstd rejects: size", len(b), "of", len(z), way)
print("seed", seed, dict(C)); sys.exit(any(k.isupper() for k in C))
