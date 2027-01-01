"""Small input-to-result program used by the beginner programming note."""

import sys


def parse_minutes_token(field: str) -> int:
    """Parse one field, using the same digit and length rules for CSV and TSV."""
    token = field.strip()
    if not (1 <= len(token) <= 9 and token.isascii() and token.isdecimal()):
        raise ValueError("expected 1-9 ASCII digits (0-9)")
    return int(token)


def summarize_minutes(raw: str) -> tuple[int, int]:
    """Return (count, total) or raise ValueError without returning partial totals."""
    count = 0
    total = 0
    for field in raw.split(","):
        minutes = parse_minutes_token(field)
        count += 1
        total += minutes
    return count, total


def main() -> int:
    try:
        raw = input("Minutes, separated by commas: ")
        count, total = summarize_minutes(raw)
    except (EOFError, ValueError) as error:
        print(f"Invalid input: {error}", file=sys.stderr)
        return 2
    print(f"{count} records; {total} minutes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
