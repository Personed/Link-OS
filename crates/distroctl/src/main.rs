mod checks;
mod report;

use std::env;
use std::io::{self, Write};
use std::process::ExitCode;

const USAGE: &str = "Uso: distroctl doctor [--json]";

fn main() -> ExitCode {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let args: Vec<_> = args.iter().map(|arg| arg.to_str().unwrap_or("")).collect();
    let json = match args.as_slice() {
        ["doctor"] => false,
        ["doctor", "--json"] => true,
        ["--help"] | ["-h"] | ["doctor", "--help"] | ["doctor", "-h"] => {
            println!("{USAGE}");
            return ExitCode::SUCCESS;
        }
        _ => {
            eprintln!("{USAGE}");
            return ExitCode::from(2);
        }
    };

    let report = checks::diagnose();
    let output = if json { report.json() } else { report.human() };
    match io::stdout().lock().write_all(output.as_bytes()) {
        Ok(()) => ExitCode::from(report.exit_code()),
        Err(error) if error.kind() == io::ErrorKind::BrokenPipe => {
            ExitCode::from(report.exit_code())
        }
        Err(error) => {
            eprintln!("Falha ao gravar o diagnóstico. {error}");
            ExitCode::from(74)
        }
    }
}
