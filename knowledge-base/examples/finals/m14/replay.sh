#!/usr/bin/env bash
# All inputs, outputs and deliberately induced failures stay under this directory.
set -eu
export LC_ALL=C
root=$(mktemp -d /tmp/weighted-batch.XXXXXXXX) || exit 1
trap 'rm -rf -- "$root"' EXIT
cd -- "$root"
mkdir -p input/group output

# Run the batch in a subshell so its EXIT trap only owns the two staging files.
summarize() (
    manifest=$(mktemp output/.paths.XXXXXXXX) || exit 40
    stage=''
    trap 'rm -f -- "$manifest" "$stage"' EXIT
    stage=$(mktemp output/.stage.XXXXXXXX) || exit 40
    find ./input -type f -name '*.score' -print0 > "$manifest" || exit 20
    [[ -s "$manifest" ]] || exit 32

    rows=0
    weight=0
    weighted=0
    while IFS= read -r -d '' path; do
        if ! part=$(awk -F, '
            NF != 2 || $1 !~ /^(100|[0-9]|[1-9][0-9])$/ || $2 !~ /^[1-5]$/ {
                bad = 1
                exit
            }
            { weight += $2; weighted += $1 * $2 }
            END {
                if (bad || NR == 0 || NR > 1000) exit 1
                print NR, weight, weighted
            }
        ' < "$path"); then
            printf 'invalid file: %q\n' "$path" >&2
            exit 30
        fi
        read -r n w result <<< "$part" || exit 30
        rows=$((rows + n))
        (( rows <= 1000 )) || exit 30
        weight=$((weight + w))
        weighted=$((weighted + result))
    done < "$manifest"

    (( rows > 0 )) || exit 32
    printf 'rows=%d\nweight=%d\nweighted=%d\n' "$rows" "$weight" "$weighted" > "$stage" || exit 40
    if [[ "$1" == lose_stage ]]; then
        # Fault injection: make the actual rename command fail even as root.
        rm -- "$stage" || exit 40
    fi
    mv -f -- "$stage" output/report.txt || exit 40
)

# Check codes, bytes (including final LF) and leftovers after each run.
check_run() {
    local code=0
    summarize "$1" 2>diagnostic || code=$?
    if [[ "$code" != "$2" ]]; then
        cat diagnostic >&2
        printf 'wanted %d, got %d\n' "$2" "$code" >&2
        exit 1
    fi
    cmp "$3" output/report.txt
    if compgen -G 'output/.paths.*' >/dev/null || compgen -G 'output/.stage.*' >/dev/null; then
        printf 'temporary file left behind\n' >&2
        exit 1
    fi
    printf '%s: exit=%d, bytes=%s, clean\n' "$4" "$code" "$3"
    if [[ -s diagnostic ]]; then cat diagnostic; fi
}

first='input/room [1].score'
second='input/group/-*.score'
third=$'input/line\nbreak.score'
printf 'old\n' > output/report.txt
printf '80,2\n60,1\n' > "$first"
printf '0,4\n' > "$second"
printf '95,3\n' > "$third"
printf 'ignored\n' > input/note.txt
printf 'rows=4\nweight=10\nweighted=505\n' > expected
check_run normal 0 expected 'special names'
cp output/report.txt saved

printf '70,0\n' >> "$third"
check_run normal 30 saved 'bad last line'
printf '95,3\n70,5\n' > "$third"
check_run lose_stage 40 saved 'missing staging file'
printf 'rows=5\nweight=15\nweighted=855\n' > corrected
check_run normal 0 corrected 'retry'
printf '95,3\n70,5' > "$third"
check_run normal 0 corrected 'last input without LF'

cp output/report.txt saved
printf '05,1\n' > "$second"
check_run normal 30 saved 'leading zero'
: > "$second"
check_run normal 30 saved 'empty file'
awk 'BEGIN { for (i=1; i<=999; ++i) print "100,5" }' > "$first"
printf '100,5\n' > "$second"
rm -- "$third"
printf 'rows=1000\nweight=5000\nweighted=500000\n' > limit
check_run normal 0 limit 'exactly 1000 records'
cp output/report.txt saved
printf '1,1\n' >> "$second"
check_run normal 30 saved 'combined count too large'
rm -- "$first" "$second"
check_run normal 32 saved 'no score files'
rmdir input/group
rm -- input/note.txt
rmdir input
check_run normal 20 saved 'scan failure'
