//! 工时按编号合计。借来的编号只在处理当前输入时使用。
use rust_record_summary::{InputError, Summary, read_bounded};
use std::collections::BTreeMap;
use std::io::{self, Read, Write};

#[derive(Debug, PartialEq, Eq)]
pub enum DataError {
    Empty,
    TooManyRows(usize),
    BadRow(usize),
    TooManyIds(usize),
    GroupOverflow(usize),
    TotalOverflow,
}

#[derive(Debug)]
pub enum Error {
    Input(InputError),
    Data(DataError),
    Write(io::Error),
}

fn parse(row: &str, line: usize) -> Result<(&str, u64), DataError> {
    let bad = || DataError::BadRow(line);
    let (id, amount) = row.split_once(',').ok_or_else(bad)?;
    if id.is_empty()
        || !id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_')
        || amount.is_empty()
        || !amount.bytes().all(|b| b.is_ascii_digit())
    {
        return Err(bad());
    }
    let hours = amount.parse::<u64>().map_err(|_| bad())?;
    if hours == 0 {
        return Err(bad());
    }
    Ok((id, hours))
}

/// 在最后一次使用借来的编号之前，不能修改存放编号的字符串。
///
/// ```compile_fail,E0502
/// let mut text = String::from("a,4\n");
/// let mut groups = std::collections::BTreeMap::new();
/// groups.insert(text.split_once(',').unwrap().0, 4);
/// text.clear();
/// assert_eq!(groups.get("a"), Some(&4));
/// ```
pub fn summarize(text: &str) -> Result<Summary, DataError> {
    let mut groups: BTreeMap<&str, u64> = BTreeMap::new();
    for (i, row) in text.lines().enumerate() {
        let line = i + 1;
        if line > 5 {
            return Err(DataError::TooManyRows(line));
        }
        let (id, hours) = parse(row, line)?;
        if groups.len() == 3 && !groups.contains_key(id) {
            return Err(DataError::TooManyIds(line));
        }
        let sum = groups.entry(id).or_default();
        *sum = sum.checked_add(hours).ok_or(DataError::GroupOverflow(line))?;
    }
    if groups.is_empty() {
        return Err(DataError::Empty);
    }
    let mut answer = Summary { count: 0, total: 0 };
    for &sum in groups.values() {
        if sum >= 5 {
            answer.count += 1;
            answer.total = answer.total.checked_add(sum).ok_or(DataError::TotalOverflow)?;
        }
    }
    Ok(answer)
}

pub fn run(input: impl Read, mut output: impl Write) -> Result<(), Error> {
    let text = read_bounded(input, 64).map_err(Error::Input)?;
    let answer = summarize(&text).map_err(Error::Data)?;
    writeln!(output, "count={} total={}", answer.count, answer.total)
        .and_then(|()| output.flush())
        .map_err(Error::Write)
}
