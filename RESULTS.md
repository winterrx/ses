# ses: results (2026-12-25)

Blood 0.0.23. Sandbox: 4 vCPU AMD EPYC 9255, 8 GB, Ubuntu; rg 14.1.0, zstd 1.5.5, ccusage 20.1.4.
Corpus: synthetic, 1,373 files, 1.2 GB of JSON (687 MB plain Claude; 527 MB Codex in 146 MB of `.zst`): `gen.py out/bench --mb 400` with seeds 11, 12, 13.
All tools use 4 threads. Medians, (min to max). Commands: `tools/bench.sh search|usage|memory|cold out/bench`.

## Speed, warm cache
| Task | Baseline | Mature alternative | ses |
|---|---:|---:|---:|
| Rare text, all matches | - | `rg -z -i -c` 475 ms (428-518) | **194 ms** (176-203) |
| Same, case-sensitive | - | `rg -z -c` 406 ms (392-467) | **182 ms** (169-204) |
| Common word, all matches | - | `rg -z -i -c` 515 ms (473-544) | **406 ms** (394-432) |
| Rare text, newest 20 | - | rg cannot do this | **44 ms** (41-48) |
| Common word, newest 20 | - | rg cannot do this | **30 ms** (26-32) |
| Usage totals | Python, 4 processes 2,172 ms (2,136-2,277) | ccusage 661 ms (624-699) | **369 ms** (331-391) |
| Usage totals, 1 thread | - | - | 1,017 ms (924-1,152) |

Runs: 7 for the rare text, 5 for the others. The work is not equal: `rg` counts raw lines (also copies in request blobs), `ses` parses and filters records.
`rg -z` starts one `zstd` process for each compressed file, so many small files are its weak case.

Cold cache (dropped before each run), 5 runs: `rg -z` 769 ms (649-859), `ses search` 579 ms (455-643), `ses usage` 710 ms (645-845).

Peak memory of the largest process: rg 10 MB (without its `zstd` processes), `ses search` 19 MB; Python 120 MB, ccusage 145 MB, `ses usage` 104 MB. **`rg` uses less memory.**

## Real desktop logs (read only, 2 threads, warm, 2 runs)
18.7 GB: 2,043 Claude files (13.5 GB) and 2,059 Codex files (5.2 GB, 1,863 of them `.zst`).
| Command | Time |
|---|---:|
| `search <common word>` (newest 20, all logs) | 402, 389 ms |
| `search <no match> --since 1d` (about 810 MB on disk) | 726, 695 ms |
| `usage --since 1d --by model` | 600, 605 ms |

The first run of the no-match search, for Claude only and with a cold cache, took 7.7 s: then the disk is the limit. A full search without a match over all 18.7 GB was not timed.

## Correctness
- Differential test, synthetic with odd escapes, forks, copies, broken lines, CRLF and cut files: 72 seeds on Linux (20 of them with the final commit), 2 on Windows, and 1 corpus with 75 MB files that are split between threads: **0 differences** in search, show and usage.
- Real logs on the desktop, 14 folders, search (6 texts) and usage against the Python oracle: **0 differences**. Counts only were printed.
- Zstandard: 135 generated files (levels 1 to 22, `--fast`, `--long=27`, no checksum, several frames, skippable frames) equal to the plain log. 540 damaged files: no crash; 519 rejected by both, 16 accepted by both with equal output, 5 without a checksum where only `ses` detects the damage.
- Hostile input: 6 GB of zeros in a small `.zst`, a 300 MB line, 200,000 nested arrays, binary data, empty and junk `.zst`, unreadable file, broken link, numbers over 64 bits: no crash, clear messages, 454 MB peak (a 256 MiB line is the limit).
- ccusage against `ses`: Codex totals are **equal** in all compared corpora with data (4, one or more with forks). Claude totals differ. On the benchmark corpus, where the true answer is known from the generator, ccusage is 3.4% low on output (it keeps an early partial count) and 0.2% high on cache reads. `ses` agrees with the Python baseline there. ccusage was not run on real logs, because that needs an install.

## Faults found and fixed by these tests
- File time as a limit for Codex: unsafe, replaced by a margin.
- `"cwd": "..."` with a blank gave the wrong project.
- Times had a varying number of digits, which strict parsers refuse.

## Size
1,896 lines of Blood without tests, 135 lines of tests, 370 lines of Python and shell tools. The Linux program is 0.94 MB.
