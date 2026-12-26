# ses: design

**Scope.** Search, show and measure local Claude Code and Codex transcripts on one machine, plain or Zstandard. Read only: no index, no cache, no network.
**Not in scope.** Other agents, regular expressions, prices, `~/.codex/archived_sessions`, live follow.

## Input
- Claude: `~/.claude/projects/**/*.jsonl` (`CLAUDE_CONFIG_DIR`). Codex: `~/.codex/sessions/**/*.jsonl` and `.jsonl.zst` (`CODEX_HOME`). If both forms of a Codex log exist, the plain one is read.
- Links to folders and files (also Windows junctions) are followed, each target once; a file that is reached twice counts once. A link without a target is an error with exit 2, not a silent gap.
- Limits: a line over 64 MiB is skipped and reported (the longest of ours is 35 MB); a Zstandard window over 8 MiB is refused (Codex uses 2 MiB). Output of the decoder is taken in 1 MiB steps, so a decompression bomb does not use memory.

## Memory target
- `search` with a limit: under 64 MiB for any number of matches in normal lines. A worker holds at most twice the limit of hits.
- Any input, 8 threads: under 512 MiB for `search`, `show`, and `usage` before its table of answers. Only one worker at a time may hold a line over 8 MiB.
- Not bounded: `search --limit 0` keeps all snippets, and `usage` keeps about 0.5 KB for each answer.
- `tools/regress.py t2_memory` tests both numbers.
- The Zstandard decoder is `std.compress.zstd` from the Blood standard library.

## What is searched
One record is one hit. Text: messages, thinking or reasoning summaries, tool names, tool input strings, tool output. If a string of a tool (input or output) is a JSON object, the strings in it are searched too.
Left out, because they repeat other records or are not conversation: Claude request blobs, `toolUseResult`, hooks and other attachments (except queued user messages); Codex `event_msg`, `developer` messages, `compacted`; images.

Case: ASCII letters fold among themselves, other letters use simple Unicode folding.

## How search is fast and complete
1. Find the longest part of the text that JSON always writes as is (no quote, backslash, slash, control character or cased non-ASCII letter) with SIMD in the raw bytes.
2. Also take each line with a `\uXXXX` escape of a character of the text, also behind a second backslash. So `n\u0065edle` is found. Escaped ASCII letters, digits and backslashes always count, since they can be a part of another escape.
3. Parse only these lines, decode the strings, and search them exactly.
4. Files go newest first. When the list is full, a file that cannot hold a newer record is skipped. The file time is not a safe limit for Codex: it is the start of the last turn. Measured over all desktop logs: Codex (2,059 files) half are over 5 minutes older than their last record, 23 over 6 hours, the largest 35 hours; Claude (2,046 files) at most 149 seconds. The margins are 7 days and 24 hours.
   The system also keeps a *change time* for each file (`ctime`, NTFS `ChangeTime`). It moves at each write and at each setting of the file time, and usual programs cannot set it, so a record was written before it. Over 2,058 Codex and 1,578 Claude files no record was newer than it by more than 1 ms, also with a writer that keeps the file open and resets the file time. So a file is also skipped when its change time plus 1 hour (for clocks of other machines) is too old. It is used only when it is not older than the file time: where a system has none, the library gives the creation time, which proves nothing. `--since` uses them too. A note says how many files were skipped, and `--exhaustive` turns this off.
5. Plain files over 32 MiB are split between threads.

## How usage counts once
- Claude writes one line for each block of an answer, with the same message id. Early lines can have partial counts, and resumed sessions copy lines. One id counts once, with the largest counts, at its earliest time. Without a message id the record's `uuid` is used; without both, each line is an answer.
- Codex, new logs: `token_usage_record` with `response_id`. A `token_count` event with the same counts as an open record is the same answer; there can be several open records.
- Codex, old logs: `token_count` only. An unchanged total is a repeat. Forked sessions copy the events of the parent with new times (11,510 of 29,267 events in our logs), so the key is the first session of the family of forks, the running total and the last count. Unrelated sessions with equal counts stay apart. With `--since`, the parents of selected forks are read too, to get the true time.
- Codex counts cached tokens inside input. `ses` shows them apart, as Claude does.
- Days are local time (`--utc` for UTC). A `--since` date starts at the first instant of that local day, also when the clock changes at midnight.
- The project is the first `cwd` of a record itself or of its `payload`, not one inside a tool input.
- If a key is there twice in one object, the first one counts.

## What is printed
- Every string goes through one cleaner: no control characters (C0, DEL, C1) and no colour codes, on stdout and stderr, also in JSON.
- Then secrets are replaced (`secrets.blood`). For `search`, up to 16 KB around the match is examined, so a secret that the snippet cuts is still found.

## How correctness is decided
`tools/regress.py` has one test or more for each finding of the review of 6ef8098. `tools/oracle.py` is a second, simple Python implementation of these rules. `tools/diff.py` compares every hit, every `show` text and every usage row. `tools/zstd_test.py` compares with the `zstd` command.
Map keys from logs use `std.SecureMap`.
