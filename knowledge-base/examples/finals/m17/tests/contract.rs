use hours_by_id::{DataError::*, Error, run, summarize};
use rust_record_summary::{DataError as OldError, InputError, Summary, summarize as old};
use std::io::{self, Cursor, ErrorKind, Read, Write};

#[test]
fn repeated_id_changes_the_rule() {
    let rows = "r,2\ns,7\nr,3\nt,4\n";
    assert_eq!(old(rows, 5), Err(OldError::DuplicateId(3)));
    assert_eq!(summarize(rows), Ok(Summary { count: 2, total: 12 }));
    assert_eq!(summarize("s,7\nt,4\n").unwrap(), old("s,7\nt,4\n", 5).unwrap());
    assert_eq!(summarize("r,2\nr,2"), Ok(Summary { count: 0, total: 0 }));
}

#[test]
fn bad_rows_are_not_filtered_out() {
    assert_eq!(summarize(""), Err(Empty));
    for bad in ["a,0", "a,+3", "a,1 ", "a,1,2", "中,1", ",1", "a,", ""] {
        assert_eq!(summarize(&format!("x,9\n{bad}\n")), Err(BadRow(2)));
    }
    assert_eq!(summarize("_a,005\r\nA,2"), Ok(Summary { count: 1, total: 5 }));
    assert_eq!(summarize("a,18446744073709551616"), Err(BadRow(1)));
}

#[test]
fn grouping_and_reporting_can_each_overflow() {
    let first = format!("x,{}\n", u64::MAX);
    assert_eq!(summarize(&(first.clone() + "x,1")), Err(GroupOverflow(2)));
    assert_eq!(summarize(&(first.clone() + "y,5")), Err(TotalOverflow));
    assert_eq!(summarize(&(first + "y,4")), Ok(Summary { count: 1, total: u64::MAX }));
}

#[test]
fn counts_apply_before_filtering() {
    let full = "a,1\nb,1\nc,1\na,1\nb,1\n";
    assert_eq!(summarize(full), Ok(Summary { count: 0, total: 0 }));
    assert_eq!(summarize(&format!("{full}bad")), Err(TooManyRows(6)));
    assert_eq!(summarize("a,1\nb,1\nc,1\nd,1"), Err(TooManyIds(4)));
    assert_eq!(summarize("a,1\nb,1\nc,1\nd,0"), Err(BadRow(4)));
}

#[test]
fn one_extra_byte_probes_the_limit() {
    let mut data = format!("{},5\n", "a".repeat(61)).into_bytes();
    assert_eq!(data.len(), 64);
    let mut answer = Vec::new();
    run(&data[..], &mut answer).unwrap();
    assert_eq!(answer, b"count=1 total=5\n");
    data.extend_from_slice(b"\xffextra");
    let mut input = Cursor::new(data);
    let mut out = Vec::new();
    assert!(matches!(run(&mut input, &mut out), Err(Error::Input(InputError::TooManyBytes(64)))));
    assert_eq!(input.position(), 65);
    assert!(out.is_empty());
}

#[test]
fn invalid_bytes_and_invalid_rows_are_distinct() {
    let mut out = Vec::new();
    assert!(matches!(
        run(&b"a,1\n\xff"[..], &mut out),
        Err(Error::Input(InputError::InvalidUtf8))
    ));
    assert!(matches!(run(&b"a,0"[..], &mut out), Err(Error::Data(BadRow(1)))));
    assert!(out.is_empty());
}

struct Broken;

impl Read for Broken {
    fn read(&mut self, _: &mut [u8]) -> io::Result<usize> {
        Err(io::Error::other("injected read failure"))
    }
}

#[test]
fn valid_prefix_is_not_end_of_input() {
    let mut out = Vec::new();
    let late_failure = (&b"x,9\n"[..]).chain(Broken);
    assert!(matches!(
        run(late_failure, &mut out),
        Err(Error::Input(InputError::Read(e))) if e.kind() == ErrorKind::Other
    ));
    assert!(out.is_empty());
}

struct Sink {
    accepted: Vec<u8>,
    limit: usize,
}

impl Write for Sink {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        if bytes.is_empty() {
            return Ok(0);
        }
        if self.accepted.len() == self.limit {
            return Err(ErrorKind::BrokenPipe.into());
        }
        let n = bytes.len().min(self.limit - self.accepted.len());
        self.accepted.extend_from_slice(&bytes[..n]);
        Ok(n)
    }

    fn flush(&mut self) -> io::Result<()> {
        Err(io::Error::other("injected flush failure"))
    }
}

#[test]
fn partial_write_and_flush_errors_reach_caller() {
    for (limit, kind, expected) in [
        (3, ErrorKind::BrokenPipe, "cou"),
        (100, ErrorKind::Other, "count=1 total=9\n"),
    ] {
        let mut sink = Sink { accepted: Vec::new(), limit };
        assert!(matches!(
            run(&b"x,9\n"[..], &mut sink),
            Err(Error::Write(e)) if e.kind() == kind
        ));
        assert_eq!(sink.accepted, expected.as_bytes());
    }
}

#[test]
fn owned_keys_survive_reusing_the_line() {
    let mut row = String::new();
    let mut groups = std::collections::BTreeMap::<String, u64>::new();
    for next in ["a,2", "b,1", "a,3"] {
        row.clear();
        row.push_str(next);
        let (id, amount) = row.split_once(',').unwrap();
        *groups.entry(id.to_owned()).or_default() += amount.parse::<u64>().unwrap();
    }
    row.clear();
    assert_eq!(groups.get("a"), Some(&5));
    assert_eq!(groups.get("b"), Some(&1));
}
