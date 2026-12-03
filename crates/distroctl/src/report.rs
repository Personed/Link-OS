use std::fmt::Write;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Status {
    Healthy,
    Problem,
    Unavailable,
    NotApplicable,
}

impl Status {
    fn key(self) -> &'static str {
        match self {
            Self::Healthy => "healthy",
            Self::Problem => "problem",
            Self::Unavailable => "unavailable",
            Self::NotApplicable => "not_applicable",
        }
    }

    fn label(self) -> &'static str {
        match self {
            Self::Healthy => "saudável",
            Self::Problem => "problema",
            Self::Unavailable => "indisponível",
            Self::NotApplicable => "não aplicável",
        }
    }
}

#[derive(Default)]
pub struct Report {
    checks: Vec<Check>,
}

struct Check {
    id: &'static str,
    label: &'static str,
    status: Status,
    detail: String,
}

impl Report {
    pub fn add(
        &mut self,
        id: &'static str,
        label: &'static str,
        status: Status,
        detail: impl Into<String>,
    ) {
        self.checks.push(Check {
            id,
            label,
            status,
            detail: detail.into(),
        });
    }

    fn status(&self) -> Status {
        for status in [Status::Problem, Status::Unavailable, Status::Healthy] {
            if self.checks.iter().any(|check| check.status == status) {
                return status;
            }
        }
        Status::NotApplicable
    }

    pub fn exit_code(&self) -> u8 {
        match self.status() {
            Status::Problem => 1,
            Status::Unavailable => 3,
            Status::Healthy | Status::NotApplicable => 0,
        }
    }

    pub fn human(&self) -> String {
        let mut output = String::new();
        for check in &self.checks {
            let _ = writeln!(
                output,
                "{} [{}] {}",
                check.label,
                check.status.label(),
                check.detail
            );
        }
        output
    }

    pub fn json(&self) -> String {
        let mut output = format!(
            "{{\"schema_version\":1,\"status\":\"{}\",\"checks\":[",
            self.status().key()
        );
        for (index, check) in self.checks.iter().enumerate() {
            if index > 0 {
                output.push(',');
            }
            output.push_str("{\"id\":");
            push_json_string(&mut output, check.id);
            output.push_str(",\"label\":");
            push_json_string(&mut output, check.label);
            output.push_str(",\"status\":");
            push_json_string(&mut output, check.status.key());
            output.push_str(",\"detail\":");
            push_json_string(&mut output, &check.detail);
            output.push('}');
        }
        output.push_str("]}\n");
        output
    }
}

// Only strings need encoding; the structure and schema version are fixed.
fn push_json_string(output: &mut String, value: &str) {
    output.push('"');
    for character in value.chars() {
        match character {
            '"' => output.push_str("\\\""),
            '\\' => output.push_str("\\\\"),
            '\n' => output.push_str("\\n"),
            '\r' => output.push_str("\\r"),
            '\t' => output.push_str("\\t"),
            '\u{0000}'..='\u{001f}' => {
                let _ = write!(output, "\\u{:04x}", u32::from(character));
            }
            _ => output.push(character),
        }
    }
    output.push('"');
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn report_prioritizes_problem_then_unavailable() {
        let mut report = Report::default();
        report.add("container", "Contêiner", Status::NotApplicable, "");
        assert_eq!(report.status(), Status::NotApplicable);
        assert_eq!(report.exit_code(), 0);
        report.add("kernel", "Kernel", Status::Healthy, "");
        assert_eq!(report.exit_code(), 0);
        report.add("gpu", "GPU", Status::Unavailable, "");
        assert_eq!(report.exit_code(), 3);
        report.add("zram", "Zram", Status::Problem, "");
        assert_eq!(report.exit_code(), 1);
    }

    #[test]
    fn json_uses_stable_keys_and_escapes_details() {
        let mut report = Report::default();
        report.add("gpu", "GPU", Status::Unavailable, "Á\"\\\n\r\t\u{0000}");
        report.add("zram", "Zram", Status::NotApplicable, "contêiner");
        assert_eq!(
            report.json(),
            concat!(
                r#"{"schema_version":1,"status":"unavailable","checks":["#,
                r#"{"id":"gpu","label":"GPU","status":"unavailable","detail":"Á\"\\\n\r\t\u0000"},"#,
                r#"{"id":"zram","label":"Zram","status":"not_applicable","detail":"contêiner"}]}"#,
                "\n"
            )
        );
    }
}
