"""Beginner TSV task: validate every row, then aggregate minutes by subject."""

from pathlib import Path
import sys

if __package__:
    from .study_minutes import parse_minutes_token
else:
    from study_minutes import parse_minutes_token


def parse_minutes(lines):
    """Return (record_count, overall_minutes, subject_totals) after full validation."""
    count = 0
    total = 0
    by_subject = {}
    saw_header = False
    for line_number, raw in enumerate(lines, start=1):
        line = raw.removesuffix("\n").removesuffix("\r")
        if line_number == 1:
            saw_header = True
            if line != "subject\tminutes":
                raise ValueError("line 1: expected subject<TAB>minutes header")
            continue
        fields = line.split("\t")
        if len(fields) != 2:
            raise ValueError(f"line {line_number}: expected exactly two tab-separated fields")
        subject = fields[0].strip()
        if not subject:
            raise ValueError(f"line {line_number}: empty subject")
        try:
            minutes = parse_minutes_token(fields[1])
        except ValueError as error:
            raise ValueError(f"line {line_number}: {error}") from error
        count += 1
        total += minutes
        by_subject[subject] = by_subject.get(subject, 0) + minutes
    if not saw_header:
        raise ValueError("line 1: missing header")
    if count == 0:
        raise ValueError("line 2: at least one record required")
    return count, total, by_subject


def summarize_file(path):
    with Path(path).open("r", encoding="utf-8", newline="") as source:
        return parse_minutes(source)


def format_summary(summary):
    count, total, by_subject = summary
    lines = [f"{count} records; {total} minutes"]
    lines.extend(f"{subject}: {by_subject[subject]}" for subject in sorted(by_subject))
    return "\n".join(lines)


def main(argv):
    if len(argv) != 2:
        print("Usage: study_minutes_file.py INPUT.tsv", file=sys.stderr)
        return 2
    try:
        result = summarize_file(argv[1])
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Invalid data: {error}", file=sys.stderr)
        return 2
    print(format_summary(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
