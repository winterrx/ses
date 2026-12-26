# ses: results (2026-12-25)

The tables further below are for commit 1f9834c, and the next section for aa1a2ba.

## Optimization round (aa1a2ba to e61cc56)
All rows with ranges, CPU time and machines: [bench/opt.json](bench/opt.json), made by `bench/opt.py`.

**A correction first.** All versions up to aa1a2ba left out logs behind folder links, without a message. On the desktop, one Claude folder and 114 Codex day folders are junctions to another drive: 2,152 of about 4,100 files, with all 1,863 `.zst` files. So the "all logs" times for the desktop further below covered fewer files than they say. Now links are followed.

Real desktop logs, 9 warm runs in random order, median (range) in ms:
| Task | Threads | aa1a2ba | Only links fixed | Now |
|---|---:|---:|---:|---:|
| Common word, newest 20 | 4 | 606 (480-915) | 666 (501-1,038) | **232** (194-673) |
| No match, `--since 1d` | 4 | 505 (401-676) | 576 (489-746) | **351** (313-424) |
| `usage --since 1d` | 4 | 643 (590-914) | 695 (573-938) | **398** (347-500) |
| Common word, newest 20 | 2 | 804 (652-1,050) | 915 (725-1,252) | **325** (252-498) |
| No match, `--since 1d` | 2 | 879 (684-1,290) | 944 (696-1,391) | **564** (417-740) |
| `usage --since 1d` | 2 | 996 (800-1,348) | 1,133 (788-1,486) | **595** (503-840) |

Synthetic corpus, 4 threads, 21 runs: `usage` 267 to 245 ms, common word with all matches 318 to 301 ms (CPU 756 to 672 ms). Rare text, no match and the newest 20 did not change. A first set with 11 runs showed no match 9% slower; 40 runs showed that this was noise.
Peak memory: `usage` 115 to 85 MB, all matches 26 to 22 MB, newest 20 20 to 18 MB.

What helped: the change time as a second limit (most of it), parallel listing of folders, one read of each usage object, copying printable text in one piece, a bit table in the secret scanner.
What did not help, and is not in: smaller reads (128 to 512 KiB), one pass over the folders of both agents, one-shot Zstandard decoding (12% faster alone, but only for small files that state their size). Zstandard decoding in the standard library is now more than half of the CPU time of a full search.

Check of the limit on all real logs: `--since 2d` with and without `--exhaustive` gave the same 2,073 and 49 records, the same newest 20 and the same usage of complete days (1.2 s against 39.5 s).
Tests: 40 weird seeds and the large-file corpus with 0 differences, 24 regression tests, 14 Blood tests, 180 Zstandard files (157 equal, 23 refused for their window) and 628 damaged ones, redaction table 0 of 1,144 wrong.

## After the review of 1f9834c: aa1a2ba

CPU time of the newest-20 search, 1 thread, 60 mixed runs, EPYC 9355P sandbox (`tools/redact_cost.py`), median (lowest):

| Text | 1f9834c | Now | Now, `--no-redact` |
|---|---:|---:|---:|
| Common word | 93.1 (79.7) ms | 97.3 (79.6) ms | 96.1 (77.6) ms |
| Rare text | 191.4 (167.7) ms | 193.0 (175.6) ms | 192.1 (175.2) ms |

With 4 threads the machine was too noisy to compare: medians 85 to 89 ms and 106 to 112 ms, ranges about 36 to 204 ms.

- Redaction examples (`tools/redact_cases.py`, generated): 82 to hide and 61 to keep, in `search` and `show`, as text and `--json`, 1,144 outputs: 0 wrong. 1f9834c had 376 of 1,136 wrong, before one example was added.
- 200 KB of `_sk-`: 3,369 ms before, 13 ms now. 169 patterns of 1 MB: 33 ms at most on Linux, 29 ms on Windows (limit 50).
- `tools/regress.py`: 22 tests pass on Linux, and on Windows (two are skipped there). `diff.py`: 0 differences in 48 Linux seeds (24 with the final code), 1 Windows seed and 6 real log folders.
- The macOS branch of the memory test was tested on a sample of `time -l` output, not on a Mac.

Blood 0.0.23. Sandbox: 4 vCPU AMD EPYC 9135, 8 GB, Ubuntu; rg 14.1.0, zstd 1.5.5, ccusage 20.1.4.
Corpus: synthetic, 1,373 files, 1.2 GB of JSON (687 MB plain Claude; 527 MB Codex in 146 MB of `.zst`): `gen.py out/bench --mb 400` with seeds 11, 12, 13.
All tools use 4 threads. Medians, (min to max). Commands: `tools/bench.sh search|usage|memory|cold|compare out/bench`.

## Speed, warm cache
| Task | Baseline | Mature alternative | ses |
|---|---:|---:|---:|
| Rare text, all matches | - | `rg -z -i -c` 445 ms (415-610) | **193 ms** (176-202) |
| Same, case-sensitive | - | `rg -z -c` 439 ms (429-469) | **194 ms** (188-204) |
| Common word, all matches | - | `rg -z -i -c` 500 ms (467-522) | **463 ms** (439-475) |
| Rare text, newest 20 | - | rg cannot do this | **54 ms** (49-59) |
| Common word, newest 20 | - | rg cannot do this | **47 ms** (34-64) |
| Usage totals | Python, 4 processes 2,358 ms (2,313-3,295) | ccusage 685 ms (630-716) | **427 ms** (419-444) |
| Usage totals, 1 thread | - | - | 1,162 ms (1,038-1,186) |

Runs: 7 for the rare text, 5 for the others. The work is not equal: `rg` counts raw lines (also copies in request blobs), `ses` parses and filters records.
`rg -z` starts one `zstd` process for each compressed file, so many small files are its weak case.

Cold cache (dropped before each run), 5 runs: `rg -z` 947 ms (811-972), `ses search` 488 ms (475-552), `ses usage` 766 ms (659-796).

## Against 6ef8098, same machine, runs mixed in random order
| Task | 6ef8098 | Now | CPU time |
|---|---:|---:|---:|
| Newest 20, rare text (n=44) | 42.5 ms | 53.7 ms | 108 to 172 ms |
| Newest 20, common word (n=44) | 26.1 ms | 40.1 ms | 66 to 109 ms |
| All matches, rare text (n=11) | 196 ms | 202 ms | +2% |
| All matches, common word (n=11) | 404 ms | 445 ms | +13% |
| Usage (n=7) | 394 ms | 440 ms | +13% |

**The new version is slower.** The newest-20 search reads more files, since the margin for Codex went from 2 to 7 days. `usage` also looks for escaped keys.

Redaction, newest 20 against `--no-redact` (n=44): common word 108.8 against 105.0 ms of CPU (+3.6%) and 40.1 against 37.3 ms of time (+7.5%); rare text -2% in both, which is noise. The limit was 10%. All matches of a common word: +8% of CPU.

## Second machine (independent reviewer, commit 6ef8098)
All matches: rare text 254 ms (`rg` 699 ms), common word 647 ms (`rg` 767 ms). On a MacBook with 9.8 GB of real logs, the newest 20 took about 50 ms. I have these numbers from the summary of the review, without machine type, spread or commands.

## Memory of the whole process tree
`tools/treemem.py` adds the PSS of all processes every 2 ms, median of 3 runs. An earlier version of this file gave the largest process only, which was too low for `rg` and Python.

| Command | Peak | Processes |
|---|---:|---:|
| `rg -z`, rare text | 23 MB | 5 |
| `ses search`, all matches | 18 MB | 1 |
| `ses search`, newest 20 | 20 MB | 1 |
| `ses usage` | 110 MB | 1 |
| Python baseline | 144 MB | 14 |
| ccusage | 190 MB | 2 |

Hostile input (`regress.py t2_memory`): 5 million matches in a 55 KB `.zst`, 355 MiB in 6ef8098, now **12 MiB** (target 64). Eight files with lines of about 60 MiB and 8 threads: 304 MiB at most (target 512).

## Real desktop logs (read only, 2 threads, warm)
18.7 GB: 2,046 Claude files and 2,059 Codex files (1,863 of them `.zst`).
| Command | 6ef8098 | Now |
|---|---:|---:|
| `search <common word>`, newest 20 of all logs | 314 ms | 1,061 ms |
| `search <no match> --since 1d` | 791 ms | 1,081 ms |
| `usage --since 1d` | 632 ms | 1,085 ms |

One warm run each; the difference is the 7-day margin. A full search without a match over all logs was not timed.

## Correctness
- Differential test against `tools/oracle.py` (search, project filter, `show` text, usage), synthetic logs with odd escapes, escaped keys, forks, copies, records out of order, decoy keys, broken lines, CRLF and cut files: **0 differences** in 90 seeds on Linux (30 with the final code) and 1 seed on Windows with the final code.
- `tools/regress.py`: 18 tests, all pass on Linux; 16 run on Windows (time zones and memory need Linux). 16 of the 18 fail on 6ef8098 (Linux); the other two guard behavior that was right.
- Blood tests: 13 of 13 on both systems. They include local days in five zones with both clock changes.
- Real desktop logs against the oracle, 11 folders with the final code, 7 search texts and usage: **0 differences**. Only counts were printed.
- Zstandard, 4 seeds with 45 files: 160 equal to the plain log, 20 with a window over 8 MiB refused with a message. 640 damaged files: no crash, 631 rejected by both, 7 accepted by both with equal output, 2 without a checksum where only `ses` detects the damage.
- ccusage against `ses`: Codex totals are **equal** in the 3 compared corpora with data. Claude totals differ. On the benchmark corpus, where the true answer is known from the generator, ccusage is 3.4% low on output (it keeps an early partial count) and 0.2% high on cache reads. `ses` agrees with the Python baseline there. ccusage was not run on real logs, because that needs an install.

## Faults found by the tests, not by the review
- A message that is a JSON object lost its keys in `show`, and `search` looked inside it. That is now for tool text only.
- The first memory test showed the peak of Python, not of `ses`: Linux gives the peak of the parent to a new process.

## Size
2,436 lines of Blood without tests, 237 lines of tests, 625 lines of Python and shell tools. The Windows program is 1.0 MB.
