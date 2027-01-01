use std::collections::HashSet;
use std::io::{self, Read};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Summary {
    pub count: usize,
    pub total: u64,
}

#[derive(Debug, PartialEq, Eq)]
pub enum DataError {
    EmptyFile,
    TooManyRecords(usize),
    BadRecord(usize),
    DuplicateId(usize),
    TotalOverflow(usize),
}

impl std::fmt::Display for DataError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::EmptyFile => write!(f, "empty file"),
            Self::TooManyRecords(line) => write!(f, "line {line}: record limit exceeded"),
            Self::BadRecord(line) => write!(f, "line {line}: expected id,positive_amount"),
            Self::DuplicateId(line) => write!(f, "line {line}: duplicate id"),
            Self::TotalOverflow(line) => write!(f, "line {line}: total overflow"),
        }
    }
}

#[derive(Debug)]
pub enum InputError {
    TooManyBytes(u64),
    InvalidUtf8,
    Read(io::Error),
}

impl std::fmt::Display for InputError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::TooManyBytes(limit) => write!(f, "input exceeds max-bytes {limit}"),
            Self::InvalidUtf8 => write!(f, "invalid UTF-8"),
            Self::Read(error) => write!(f, "{error}"),
        }
    }
}

/// Reads no more than `max_bytes + 1` input bytes, so one extra byte detects overflow.
pub fn read_bounded<R: Read>(reader: R, max_bytes: u64) -> Result<String, InputError> {
    let mut bytes = Vec::new();
    reader
        .take(max_bytes.saturating_add(1))
        .read_to_end(&mut bytes)
        .map_err(InputError::Read)?;
    if bytes.len() as u64 > max_bytes {
        return Err(InputError::TooManyBytes(max_bytes));
    }
    String::from_utf8(bytes).map_err(|_| InputError::InvalidUtf8)
}

pub fn summarize(contents: &str, minimum: u64) -> Result<Summary, DataError> {
    summarize_bounded(contents, minimum, usize::MAX)
}

pub fn summarize_bounded(
    contents: &str,
    minimum: u64,
    max_records: usize,
) -> Result<Summary, DataError> {
    let mut ids = HashSet::new();
    let mut summary = Summary { count: 0, total: 0 };
    let mut saw_record = false;

    for (index, line) in contents.lines().enumerate() {
        let line_number = index + 1;
        if line_number > max_records {
            return Err(DataError::TooManyRecords(line_number));
        }
        let (id, raw_amount) = line
            .split_once(',')
            .ok_or(DataError::BadRecord(line_number))?;
        if id.is_empty()
            || !id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_')
            || raw_amount.is_empty()
            || !raw_amount.bytes().all(|b| b.is_ascii_digit())
        {
            return Err(DataError::BadRecord(line_number));
        }
        let amount: u64 = raw_amount
            .parse()
            .map_err(|_| DataError::BadRecord(line_number))?;
        if amount == 0 {
            return Err(DataError::BadRecord(line_number));
        }
        if !ids.insert(id) {
            return Err(DataError::DuplicateId(line_number));
        }
        saw_record = true;
        if amount >= minimum {
            summary.count += 1;
            summary.total = summary
                .total
                .checked_add(amount)
                .ok_or(DataError::TotalOverflow(line_number))?;
        }
    }
    if !saw_record {
        return Err(DataError::EmptyFile);
    }
    Ok(summary)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn filter_does_not_skip_validation() {
        assert_eq!(summarize("a,4\nb,9\n", 5), Ok(Summary { count: 1, total: 9 }));
        assert_eq!(summarize("a,4\nb,0\n", 5), Err(DataError::BadRecord(2)));
        assert_eq!(summarize("a,4\na,1\n", 5), Err(DataError::DuplicateId(2)));
    }

    #[test]
    fn overflow_and_empty_are_explicit() {
        assert_eq!(summarize("", 0), Err(DataError::EmptyFile));
        let input = format!("a,{}\nb,1\n", u64::MAX);
        assert_eq!(summarize(&input, 0), Err(DataError::TotalOverflow(2)));
    }

    #[test]
    fn record_budget_is_checked_before_filtering() {
        assert_eq!(summarize_bounded("a,1\nb,2\n", 10, 2), Ok(Summary { count: 0, total: 0 }));
        assert_eq!(summarize_bounded("a,1\nb,2\nc,3\n", 10, 2), Err(DataError::TooManyRecords(3)));
        assert_eq!(summarize_bounded("a,1\nb,0\n", 10, 2), Err(DataError::BadRecord(2)));
    }

    #[test]
    fn byte_budget_and_late_read_error() {
        assert_eq!(read_bounded(&b"a,1\n"[..], 4).unwrap(), "a,1\n");
        assert!(matches!(read_bounded(&b"a,1\nx"[..], 4), Err(InputError::TooManyBytes(4))));

        struct FailsAfterPrefix(bool);
        impl Read for FailsAfterPrefix {
            fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
                if self.0 {
                    return Err(io::Error::other("injected late read failure"));
                }
                self.0 = true;
                buf[..4].copy_from_slice(b"a,1\n");
                Ok(4)
            }
        }
        assert!(matches!(read_bounded(FailsAfterPrefix(false), 100), Err(InputError::Read(_))));
    }
}
