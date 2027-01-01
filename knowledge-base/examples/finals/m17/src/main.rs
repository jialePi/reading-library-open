use hours_by_id::run;
use std::env;
use std::fs::File;
use std::io::{self, Write};
use std::process::ExitCode;

fn command() -> Result<(), String> {
    let mut args = env::args_os().skip(1);
    let path = match (args.next(), args.next()) {
        (Some(path), None) => path,
        _ => return Err("usage: hours_by_id <file>".into()),
    };
    let file = File::open(path).map_err(|e| format!("Open: {e}"))?;
    run(file, io::stdout().lock()).map_err(|e| format!("{e:?}"))
}

fn main() -> ExitCode {
    match command() {
        Ok(()) => ExitCode::SUCCESS,
        Err(message) => {
            let _ = writeln!(io::stderr().lock(), "{message}");
            ExitCode::from(2)
        }
    }
}
