#!/bin/bash
# bench.sh search|usage|memory|cold CORPUS: hyperfine, 4 threads for every tool. Linux, needs rg, zstd, python3, hyperfine, ccusage.
set -e; cd "$(dirname "$0")/.."; C=$2; S=./ses; D="--claude-dir $C/claude --codex-dir $C/codex"
mkdir -p /tmp/ses-home/claude /tmp/ses-home/codex; ln -sfn "$(realpath $C)/claude" /tmp/ses-home/claude/projects; ln -sfn "$(realpath $C)/codex" /tmp/ses-home/codex/sessions
hf(){ hyperfine -N -i --style none --export-json out/hf.json "$@" >/dev/null 2>&1; python3 - <<'P'
import json
for r in json.load(open("out/hf.json"))["results"]: print("%-44s median %7.0f ms  min %7.0f  max %7.0f  n=%d" % (r["command"], r["median"]*1e3, r["min"]*1e3, r["max"]*1e3, len(r["times"])))
P
}
CC="env CLAUDE_CONFIG_DIR=/tmp/ses-home/claude CODEX_HOME=/tmp/ses-home/codex ccusage daily --offline --json"
case $1 in
search)
  hf -w1 -r7 -n "rg -z -i -c, rare text" "rg -z -i -j4 -c zebra-quartz $C" -n "rg -z -c, case-sensitive" "rg -z -j4 -c zebra-Quartz $C" \
    -n "ses search --limit 0, rare text" "$S search zebra-quartz --limit 0 --threads 4 $D" -n "ses search --limit 0 -s" "$S search zebra-Quartz -s --limit 0 --threads 4 $D" \
    -n "ses search (newest 20), rare text" "$S search zebra-quartz --threads 4 $D" -n "ses search --limit 0, no match" "$S search qqzzqqzz --limit 0 --threads 4 $D"
  hf -w1 -r5 -n "rg -z -i -c, common word" "rg -z -i -j4 -c timeout $C" -n "ses search --limit 0, common word" "$S search timeout --limit 0 --threads 4 $D" -n "ses search (newest 20), common word" "$S search timeout --threads 4 $D";;
usage)
  hf -w1 -r5 -n "python3 baseline, 4 processes" "python3 tools/baseline_usage.py $C 4" -n "ses usage" "$S usage --threads 4 $D" -n "ses usage --threads 1" "$S usage --threads 1 $D" -n "ccusage daily --offline" "$CC";;
memory)
  for c in "rg -z -i -j4 -c zebra-quartz $C" "$S search zebra-quartz --limit 0 --threads 4 $D" "$S usage --threads 4 $D" "python3 tools/baseline_usage.py $C 4" "$CC"; do
    /usr/bin/time -f "%M KB peak (largest process)  %e s  ${c:0:60}" $c 2>&1 >/dev/null | tail -1; done;;
cold)
  P='sh -c "sync; echo 3 | sudo tee /proc/sys/vm/drop_caches"'
  hf -r5 -p "$P" -n "cold rg -z -i -c, rare text" "rg -z -i -j4 -c zebra-quartz $C" -n "cold ses search --limit 0" "$S search zebra-quartz --limit 0 --threads 4 $D" -n "cold ses usage" "$S usage --threads 4 $D";;
esac
