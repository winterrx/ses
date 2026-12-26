# ses: design

**Scope.** Search, show and measure local Claude Code and Codex transcripts on one machine, plain or Zstandard. Read only: no index, no cache, no network.
**Not in scope.** Other agents, regular expressions, prices, `~/.codex/archived_sessions`, live follow.

## Input
- Claude: `~/.claude/projects/**/*.jsonl` (`CLAUDE_CONFIG_DIR`). Codex: `~/.codex/sessions/**/*.jsonl` and `.jsonl.zst` (`CODEX_HOME`). If both forms of a Codex log exist, the plain one is read.
- Limits: a line over 256 MiB is skipped and reported; a Zstandard window over 128 MiB is refused (as `zstd` does). Output of the decoder is taken in 1 MiB steps, so a decompression bomb does not use memory.
- The Zstandard decoder is `std.compress.zstd` from the Blood standard library.

## What is searched
One record is one hit. Text: messages, thinking or reasoning summaries, tool names, tool input strings, tool output. If a tool string is a JSON object, the strings in it are searched too.
Left out, because they repeat other records or are not conversation: Claude request blobs, `toolUseResult`, hooks and other attachments (except queued user messages); Codex `event_msg`, `developer` messages, `compacted`; images.

Case: ASCII letters fold among themselves, other letters use simple Unicode folding.

## How search is fast and complete
1. Find the longest part of the text that JSON always writes as is (no quote, backslash, slash, control character or cased non-ASCII letter) with SIMD in the raw bytes.
2. Also take each line with a `\uXXXX` escape of a character of the text, also behind a second backslash. So `n\u0065edle` is found.
3. Parse only these lines, decode the strings, and search them exactly.
4. Files go newest first. When the list is full, a file that cannot hold a newer record is skipped. The file time is not a safe limit for Codex: it was older than the last record in 85 of 130 sampled files, by up to 10 hours. So the margin is 48 hours for Codex and 10 minutes for Claude. `--exhaustive` turns this off. `--since` uses the same margins.
5. Plain files over 32 MiB are split between threads.

## How usage counts once
- Claude writes one line for each block of an answer, with the same message id. Early lines can have partial counts, and resumed sessions copy lines. One id counts once, with the largest counts, at its earliest time.
- Codex, new logs: `token_usage_record` with `response_id`. The `token_count` event after it is the same answer.
- Codex, old logs: `token_count` only. An unchanged total is a repeat. Forked sessions copy the events of the parent with new times (11,510 of 29,267 events in our logs), so the key is running total plus last count. With `--since`, the parents of selected forks are read too, to get the true time.
- Codex counts cached tokens inside input. `ses` shows them apart, as Claude does.
- Days are local time (`--utc` for UTC). The project is the first `cwd` of the file.

## How correctness is decided
`tools/oracle.py` is a second, simple Python implementation of these rules. `tools/diff.py` compares every hit, every `show` text and every usage row. `tools/zstd_test.py` compares with the `zstd` command.
Map keys from logs use `std.SecureMap`.
