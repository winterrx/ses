# ses

Search and measure local Claude Code and Codex transcripts, also the compressed ones (`.jsonl.zst`) that plain `rg` misses.
One native program for Windows and Linux. It only reads: no index, no cache, no network.

    ses search "connection refused" --since 7d --role tool
    ses search deploy --project webshop --agent codex --json
    ses show 0199c1f2 --tail
    ses usage --by model --since 2026-12-01

`ses --help` lists all options. `search` prints local time, agent, project, session id, role and a snippet, newest first.
Exit status: 0 found, 1 nothing found, 2 wrong use or a file that could not be read (the other files are still used).

**Transcripts can contain secrets, and `ses` prints what it finds.** It does not hide them.

## Build
Blood 0.0.23 and Clang 16 or newer:

    blood build ses.main -o ses        # ses.exe on Windows
    blood test

## Test and measure
Needs Python 3 and `zstd`; `bench.sh` also needs Linux, `rg`, `hyperfine` and `ccusage`. The corpus is synthetic.

    python3 tools/gen.py out/w1 --mb 2 --seed 1 --weird && python3 tools/diff.py ./ses out/w1
    python3 tools/zstd_test.py ./ses out/z1 1 45
    python3 tools/gen.py out/bench --mb 400 --seed 11 && bash tools/bench.sh search out/bench

## Limits
- Needs a CPU with AVX2. macOS code is generated, but was not linked or run.
- To skip old files it trusts the file time with a margin (48 h Codex, 10 min Claude). A single Codex turn longer than that can be missed; use `--exhaustive`.
- A forked or resumed session repeats messages of its parent, so `search` can show the same text for both.
- `show` treats a tool string that is a JSON object as its strings, without the keys.
- Rules and left-out records: [DESIGN.md](DESIGN.md). Measurements: [RESULTS.md](RESULTS.md).
