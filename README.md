# ses

Search and measure local Claude Code and Codex transcripts, also the compressed ones (`.jsonl.zst`) that plain `rg` misses.
One native program for Windows, Linux and macOS. It only reads: no index, no cache, no network.

    ses search "connection refused" --since 7d --role tool
    ses search deploy --project webshop --agent codex --json
    ses show 0199c1f2 --tail
    ses usage --by model --since 2026-12-01

`ses --help` lists all options. `search` prints local time, agent, project, session id, role and a snippet, newest first.
Exit status: 0 found, 1 nothing found, 2 wrong use or a file that could not be read (the other files are still used).

## Secrets
Transcripts can contain secrets. `search` and `show` replace common shapes with `[redacted]`: provider API keys, GitHub, GitLab, Slack and AWS tokens, JWTs, private key blocks, `Bearer` and `Basic` values, passwords in URLs, and values after names such as `password`, `client_secret` or `api_key`, also as members of a tool input. File paths are kept.
**This is best effort.** A secret without a known shape or name is printed, and so is a placeholder such as `sk-xxxx`. Do not publish the output without reading it. `--no-redact` turns this off. A search for a secret value still finds its record.

## Build
Blood 0.0.23 and Clang 16 or newer:

    blood build ses.main -o ses        # ses.exe on Windows
    blood test

Blood is a young language, so the exact compiler version matters. Get it from https://github.com/anomalyco/blood/releases/tag/v0.0.23.
Then put `ses` in a folder on your `PATH`.

## Test and measure
Needs Python 3 and `zstd`; `bench.sh` also needs Linux, `rg`, `hyperfine` and `ccusage`. The corpus is synthetic.

    python3 tools/gen.py out/w1 --mb 2 --seed 1 --weird && python3 tools/diff.py ./ses out/w1
    python3 tools/regress.py ./ses
    python3 tools/zstd_test.py ./ses out/z1 1 45
    python3 tools/gen.py out/bench --mb 400 --seed 11 && bash tools/bench.sh search out/bench

## Limits
- On x86-64 it needs an x86-64-v3 CPU (AVX2). It also runs on macOS arm64 (built and tested there); CI covers Linux and Windows only.
- To skip old files it trusts the file time with a margin (7 days Codex, 24 h Claude). A second limit is the change time that the system keeps. It prints a note when it skipped files; `--exhaustive` reads all.
- A line over 64 MiB is skipped, and a Zstandard window over 8 MiB is refused (`zstd` levels 20 to 22 or `--long`), both with a message. Codex uses 2 MiB.
- Control characters and colour codes are removed from all output, also from `--json`.
- A forked or resumed session repeats messages of its parent, so `search` can show the same text for both.
- `show` treats a tool string that is a JSON object as its strings, without the keys (`--no-redact` does not change this).
- Rules and left-out records: [DESIGN.md](DESIGN.md). Measurements: [RESULTS.md](RESULTS.md).
