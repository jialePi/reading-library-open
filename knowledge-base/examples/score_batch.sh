#!/bin/bash
# Bash 3.2 teaching workflow: scan *.score names as NUL records, validate all, then publish.
set -u

fail() { printf 'score_batch: %s\n' "$2" >&2; exit "$1"; }
[[ $# == 2 ]] || fail 10 'usage: score_batch.sh INPUT_DIR OUTPUT_FILE'
input_dir=$(cd -- "$1" 2>/dev/null && pwd -P) || fail 11 'input directory unavailable'
[[ "$input_dir" != / ]] || fail 11 'root directory is outside this teaching task'

case "$2" in
    */*) output_dir=${2%/*}; output_name=${2##*/}; [[ -n "$output_dir" ]] || output_dir=/ ;;
    *) output_dir=.; output_name=$2 ;;
esac
[[ -n "$output_name" && "$output_name" != . && "$output_name" != .. ]] || fail 10 'invalid output name'
output_dir=$(cd -- "$output_dir" 2>/dev/null && pwd -P) || fail 11 'output directory unavailable'
case "$output_dir/" in "$input_dir/"*) fail 12 'output must be outside input tree' ;; esac
output="$output_dir/$output_name"
[[ ! -d "$output" ]] || fail 10 'output is a directory'

manifest=$(mktemp "$output_dir/.score-manifest.XXXXXXXX") || fail 40 'cannot stage manifest'
staging=$(mktemp "$output_dir/.score-summary.XXXXXXXX") || { rm -f "$manifest"; fail 40 'cannot stage result'; }
cleanup() { rm -f "$manifest" "$staging"; }
trap cleanup EXIT
trap 'exit 130' INT TERM

# A partial NUL stream is not accepted if the producer exits nonzero.
if ! find "$input_dir" -type f -name '*.score' -print0 > "$manifest"; then
    fail 20 'file scan failed'
fi
[[ -s "$manifest" ]] || fail 32 'no score files'

count=0
total=0
while IFS= read -r -d '' path; do
    [[ -f "$path" && -r "$path" ]] || fail 31 'score file disappeared or is unreadable'
    # One ASCII decimal line, 0..100; no extra records or leading zeros.
    if ! value=$(LC_ALL=C awk '
        NR == 1 { if ($0 ~ /^(100|[0-9]|[1-9][0-9])$/) value=$0; else bad=1 }
        NR > 1 { bad=1 }
        END { if (NR != 1 || bad) exit 5; print value }
    ' "$path"); then
        printf 'score_batch: invalid score in %q\n' "$path" >&2
        exit 30
    fi
    (( count < 1000 )) || fail 30 'over 1000 score files'
    count=$((count + 1))
    total=$((total + value))
done < "$manifest"

(( count > 0 )) || fail 32 'no complete score records'
printf 'count=%d\ntotal=%d\n' "$count" "$total" > "$staging" || fail 40 'result write failed'
mv -f "$staging" "$output" || fail 40 'result publish failed'
printf 'processed=%d\n' "$count"
