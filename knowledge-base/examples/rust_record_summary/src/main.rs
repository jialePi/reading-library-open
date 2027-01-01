use std::{env, fs::File, io::{self, Write}, path::PathBuf, process};

use rust_record_summary::{read_bounded, summarize_bounded};

const DEFAULT_MAX_BYTES: u64 = 65_536;
const DEFAULT_MAX_RECORDS: usize = 10_000;
const MAX_BYTES_CEILING: u64 = 16 * 1024 * 1024;
const MAX_RECORDS_CEILING: u64 = 100_000;

struct Config {
    path: PathBuf,
    minimum: u64,
    max_bytes: u64,
    max_records: usize,
}

fn usage() -> String {
    "usage: rust_record_summary <file> <minimum> [--max-bytes N] [--max-records N]".to_string()
}

fn positive_bounded(raw: &str, flag: &str, ceiling: u64) -> Result<u64, String> {
    if raw.is_empty() || !raw.bytes().all(|b| b.is_ascii_digit()) {
        return Err(format!("{flag} must be an integer from 1 to {ceiling}"));
    }
    let value: u64 = raw.parse().map_err(|_| format!("{flag} must be an integer from 1 to {ceiling}"))?;
    if value == 0 || value > ceiling {
        return Err(format!("{flag} must be an integer from 1 to {ceiling}"));
    }
    Ok(value)
}

fn parse_args() -> Result<Config, String> {
    let mut args = env::args_os().skip(1);
    let path = args.next().ok_or_else(usage)?;
    let raw_minimum = args
        .next()
        .ok_or_else(usage)?
        .into_string()
        .map_err(|_| "minimum must be a nonnegative u64 integer".to_string())?;
    if raw_minimum.is_empty() || !raw_minimum.bytes().all(|b| b.is_ascii_digit()) {
        return Err("minimum must be a nonnegative u64 integer".to_string());
    }
    let minimum = raw_minimum
        .parse::<u64>()
        .map_err(|_| "minimum must be a nonnegative u64 integer".to_string())?;
    let mut config = Config {
        path: PathBuf::from(path),
        minimum,
        max_bytes: DEFAULT_MAX_BYTES,
        max_records: DEFAULT_MAX_RECORDS,
    };
    let mut seen_bytes = false;
    let mut seen_records = false;
    while let Some(raw_flag) = args.next() {
        let flag = raw_flag.into_string().map_err(|_| usage())?;
        let raw_value = args.next().ok_or_else(usage)?;
        let value = raw_value.into_string().map_err(|_| format!("{flag} requires an ASCII integer"))?;
        match flag.as_str() {
            "--max-bytes" if !seen_bytes => {
                config.max_bytes = positive_bounded(&value, "--max-bytes", MAX_BYTES_CEILING)?;
                seen_bytes = true;
            }
            "--max-records" if !seen_records => {
                config.max_records = positive_bounded(&value, "--max-records", MAX_RECORDS_CEILING)? as usize;
                seen_records = true;
            }
            "--max-bytes" | "--max-records" => return Err(format!("duplicate {flag}")),
            _ => return Err(usage()),
        }
    }
    Ok(config)
}

fn run() -> Result<String, String> {
    let config = parse_args()?;
    let file = File::open(&config.path).map_err(|e| format!("cannot read {:?}: {e}", config.path))?;
    let contents = read_bounded(file, config.max_bytes)
        .map_err(|e| format!("cannot read {:?}: {e}", config.path))?;
    let summary = summarize_bounded(&contents, config.minimum, config.max_records)
        .map_err(|e| e.to_string())?;
    Ok(format!("count={} total={}", summary.count, summary.total))
}

fn main() {
    match run() {
        Ok(output) => {
            let mut stdout = io::stdout().lock();
            if let Err(error) = writeln!(stdout, "{output}").and_then(|()| stdout.flush()) {
                eprintln!("cannot write stdout: {error}");
                process::exit(2);
            }
        }
        Err(message) => {
            eprintln!("{message}");
            process::exit(2);
        }
    }
}
