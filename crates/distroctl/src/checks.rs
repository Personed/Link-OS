use crate::report::{Report, Status};
use std::collections::BTreeMap;
use std::env;
use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

const DISTRO_ID: &str = match option_env!("DISTRO_ID") {
    Some(id) => id,
    None => "distro",
};
const DISTRO_REPO: &str = match option_env!("DISTRO_REPO") {
    Some(name) => name,
    None => DISTRO_ID,
};

type Observation = (Status, String);

pub fn diagnose() -> Report {
    let mut report = Report::default();
    let target_os = check_identity(&mut report);
    let target = check_profile(&mut report, target_os);
    let container = container_type();
    let (status, detail) = check_kernel(target && container.is_none());
    report.add("kernel", "Kernel", status, detail);

    if let Some(container) = container {
        for (id, label) in [
            ("gpu", "GPU e driver"),
            ("session", "Sessão gráfica"),
            ("zram", "Zram e swap"),
            ("zswap", "Zswap"),
        ] {
            report.add(
                id,
                label,
                Status::NotApplicable,
                format!("Executando em contêiner ({container})."),
            );
        }
        for service in SERVICES {
            report.add(
                service.unit,
                service.label,
                Status::NotApplicable,
                "Executando em contêiner.",
            );
        }
    } else {
        let (status, detail) = check_gpu();
        report.add("gpu", "GPU e driver", status, detail);
        let active_session = check_session(&mut report, target);
        let (status, detail) = check_zram(target);
        report.add("zram", "Zram e swap", status, detail);
        let (status, detail) = check_zswap(target);
        report.add("zswap", "Zswap", status, detail);
        check_services(&mut report, target, active_session);
    }

    let (status, detail) = check_repositories(target);
    report.add("repositories", "Repositórios pacman", status, detail);
    report
}

fn read_os_release() -> io::Result<String> {
    match fs::read_to_string("/etc/os-release") {
        Err(error) if error.kind() == io::ErrorKind::NotFound => {
            fs::read_to_string("/usr/lib/os-release")
        }
        result => result,
    }
}

fn os_release_fields(content: &str) -> BTreeMap<&str, String> {
    content
        .lines()
        .filter_map(|line| line.trim().split_once('='))
        .filter(|(key, _)| {
            !key.is_empty()
                && key
                    .bytes()
                    .all(|byte| byte.is_ascii_uppercase() || byte.is_ascii_digit() || byte == b'_')
        })
        .map(|(key, value)| (key, unquote_os_release(value)))
        .collect()
}

fn unquote_os_release(value: &str) -> String {
    if let Some(value) = value.strip_prefix('\'').and_then(|s| s.strip_suffix('\'')) {
        return value.to_owned();
    }
    let quoted = value.starts_with('"') && value.ends_with('"') && value.len() >= 2;
    let value = if quoted {
        &value[1..value.len() - 1]
    } else {
        value
    };
    let mut characters = value.chars().peekable();
    let mut unquoted = String::new();
    while let Some(character) = characters.next() {
        if character == '\\' {
            if let Some(&next) = characters.peek() {
                if !quoted || matches!(next, '$' | '"' | '\\' | '\x60') {
                    characters.next();
                    unquoted.push(next);
                    continue;
                }
            }
        }
        unquoted.push(character);
    }
    unquoted
}

fn check_identity(report: &mut Report) -> bool {
    let content = match read_os_release() {
        Ok(content) => content,
        Err(error) => {
            report.add("os", "Sistema", Status::Unavailable, error.to_string());
            return false;
        }
    };
    let fields = os_release_fields(&content);
    let Some(id) = fields.get("ID").filter(|id| !id.is_empty()) else {
        report.add(
            "os",
            "Sistema",
            Status::Unavailable,
            "ID ausente em os-release.",
        );
        return false;
    };
    let name = fields
        .get("PRETTY_NAME")
        .or_else(|| fields.get("NAME"))
        .unwrap_or(id);
    report.add(
        "os",
        "Sistema",
        Status::Healthy,
        format!("{name} (ID={id})"),
    );
    id == DISTRO_ID
}

fn check_profile(report: &mut Report, target_os: bool) -> bool {
    const LABEL: &str = "Perfil da distribuição";
    let path = format!("/usr/lib/{DISTRO_ID}/identity");
    let content = match fs::read_to_string(&path) {
        Ok(content) => content,
        Err(error) if error.kind() == io::ErrorKind::NotFound => {
            let status = if target_os {
                Status::Problem
            } else {
                Status::NotApplicable
            };
            report.add(
                "profile",
                LABEL,
                status,
                format!("Identidade ausente em {path}."),
            );
            return target_os;
        }
        Err(error) => {
            report.add(
                "profile",
                LABEL,
                Status::Unavailable,
                format!("{path}: {error}"),
            );
            return target_os;
        }
    };
    let (status, detail) = classify_profile(&content, DISTRO_ID);
    report.add("profile", LABEL, status, detail);
    true
}

fn classify_profile(content: &str, expected: &str) -> Observation {
    let fields = os_release_fields(content);
    match (
        fields.get("ID"),
        fields.get("NAME"),
        fields.get("VERSION_ID"),
    ) {
        (Some(id), Some(name), Some(version))
            if id == expected && !name.is_empty() && !version.is_empty() =>
        {
            (Status::Healthy, format!("{name} {version} (ID={id})"))
        }
        _ => (
            Status::Problem,
            format!("Identidade inválida. Esperado ID={expected}, NAME e VERSION_ID."),
        ),
    }
}

fn container_type() -> Option<String> {
    if let Ok(output) = Command::new("systemd-detect-virt")
        .arg("--container")
        .output()
    {
        if output.status.success() {
            return Some(String::from_utf8_lossy(&output.stdout).trim().to_owned());
        }
    }
    fs::read_to_string("/run/systemd/container")
        .ok()
        .map(|content| content.trim().to_owned())
        .filter(|content| !content.is_empty())
        .or_else(|| {
            ["/.dockerenv", "/run/.containerenv"]
                .into_iter()
                .any(|marker| Path::new(marker).exists())
                .then(|| "ambiente isolado".to_owned())
        })
}

fn check_kernel(expect_zen: bool) -> Observation {
    match fs::read_to_string("/proc/sys/kernel/osrelease") {
        Ok(release) if !release.trim().is_empty() => {
            let release = release.trim();
            let description = format!("{release} ({})", env::consts::ARCH);
            if expect_zen && !release.contains("-zen") {
                return (
                    Status::Problem,
                    format!("{description}. Kernel linux-zen esperado."),
                );
            }
            (Status::Healthy, description)
        }
        Ok(_) => (Status::Unavailable, "Versão do kernel ausente.".to_owned()),
        Err(error) => unavailable(error),
    }
}

fn unavailable(error: impl ToString) -> Observation {
    (Status::Unavailable, error.to_string())
}

fn check_gpu() -> Observation {
    let entries = match fs::read_dir("/sys/bus/pci/devices") {
        Ok(entries) => entries,
        Err(error) => return unavailable(error),
    };
    let mut devices = Vec::new();
    let mut unreadable = false;
    let mut unbound = false;
    for entry in entries {
        let entry = match entry {
            Ok(entry) => entry,
            Err(_) => {
                unreadable = true;
                continue;
            }
        };
        let path = entry.path();
        let class = match sysfs_value(path.join("class")) {
            Ok(class) => class,
            Err(_) => {
                unreadable = true;
                continue;
            }
        };
        if !class.starts_with("0x03") {
            continue;
        }
        let mut read_id = |name| {
            sysfs_value(path.join(name)).unwrap_or_else(|_| {
                unreadable = true;
                "?".to_owned()
            })
        };
        let vendor = read_id("vendor");
        let device = read_id("device");
        let driver = match fs::read_link(path.join("driver")) {
            Ok(driver) => driver
                .file_name()
                .map(|name| name.to_string_lossy().into_owned())
                .unwrap_or_default(),
            Err(error) if error.kind() == io::ErrorKind::NotFound => {
                unbound = true;
                "sem driver vinculado".to_owned()
            }
            Err(error) => {
                unreadable = true;
                format!("driver indisponível ({error})")
            }
        };
        devices.push(format!(
            "{} {vendor}:{device}, {driver}",
            entry.file_name().to_string_lossy()
        ));
    }
    if devices.is_empty() {
        return unavailable("Nenhum controlador gráfico PCI pôde ser identificado em sysfs.");
    }
    devices.sort();
    let status = if unbound {
        Status::Problem
    } else if unreadable {
        Status::Unavailable
    } else {
        Status::Healthy
    };
    (status, devices.join(" | "))
}

fn sysfs_value(path: PathBuf) -> io::Result<String> {
    fs::read_to_string(path).map(|value| value.trim().to_owned())
}

fn nonempty_env(name: &str) -> Option<String> {
    env::var(name).ok().filter(|value| !value.is_empty())
}

fn classify_session(
    session_type: Option<&str>,
    desktop: Option<&str>,
    wayland: bool,
    x11: bool,
    hyprland: bool,
    target: bool,
) -> (bool, Observation) {
    let session_type = match session_type {
        Some("wayland") => Some("Wayland"),
        Some("x11") => Some("X11"),
        Some("tty") => None,
        _ if wayland => Some("Wayland"),
        _ if x11 => Some("X11"),
        _ => None,
    };
    let Some(session_type) = session_type else {
        return (
            false,
            (
                Status::NotApplicable,
                "Execute dentro de uma sessão gráfica para verificá-la.".to_owned(),
            ),
        );
    };
    let desktop = desktop.unwrap_or("desktop não identificado");
    let status = if target && (!hyprland || session_type != "Wayland") {
        Status::Problem
    } else {
        Status::Healthy
    };
    let name = if hyprland { "Hyprland" } else { desktop };
    (true, (status, format!("{session_type}, {name}")))
}

fn check_session(report: &mut Report, target: bool) -> bool {
    let desktop = nonempty_env("XDG_CURRENT_DESKTOP");
    let hyprland = nonempty_env("HYPRLAND_INSTANCE_SIGNATURE").is_some();
    let (active, (status, detail)) = classify_session(
        nonempty_env("XDG_SESSION_TYPE").as_deref(),
        desktop.as_deref(),
        nonempty_env("WAYLAND_DISPLAY").is_some(),
        nonempty_env("DISPLAY").is_some(),
        hyprland,
        target,
    );
    report.add("session", "Sessão gráfica", status, detail);
    active
}

struct Swap<'a> {
    name: &'a str,
    priority: i32,
}

fn parse_swaps(content: &str) -> Result<Vec<Swap<'_>>, &'static str> {
    let mut lines = content.lines();
    if lines.next().and_then(|line| line.split_whitespace().next()) != Some("Filename") {
        return Err("Cabeçalho inválido em /proc/swaps.");
    }
    lines
        .filter(|line| !line.trim().is_empty())
        .map(|line| {
            let fields: Vec<_> = line.split_whitespace().collect();
            let [name, _, _, _, priority] = fields.as_slice() else {
                return Err("Entrada inválida em /proc/swaps.");
            };
            let priority = priority
                .parse()
                .map_err(|_| "Prioridade de swap inválida.")?;
            Ok(Swap { name, priority })
        })
        .collect()
}

fn active_compressor(content: &str) -> Option<&str> {
    content
        .split_whitespace()
        .find_map(|algorithm| algorithm.strip_prefix('[')?.strip_suffix(']'))
}

fn check_zram(target: bool) -> Observation {
    let content = match fs::read_to_string("/proc/swaps") {
        Ok(content) => content,
        Err(error) => return unavailable(error),
    };
    let swaps = match parse_swaps(&content) {
        Ok(swaps) => swaps,
        Err(error) => return unavailable(error),
    };
    let devices = if swaps.is_empty() {
        "nenhum swap ativo".to_owned()
    } else {
        swaps
            .iter()
            .map(|device| format!("{} (prioridade {})", device.name, device.priority))
            .collect::<Vec<_>>()
            .join(", ")
    };
    let compressor = match fs::read_to_string("/sys/block/zram0/comp_algorithm") {
        Ok(content) => content,
        Err(error) if error.kind() == io::ErrorKind::NotFound => {
            let status = if target {
                Status::Problem
            } else {
                Status::NotApplicable
            };
            return (status, format!("zram0 ausente. Swap: {devices}."));
        }
        Err(error) => return unavailable(format!("{error}. Swap: {devices}.")),
    };
    let Some(compressor) = active_compressor(&compressor) else {
        return unavailable(format!("Compressor ativo indisponível. Swap: {devices}."));
    };
    let zram = swaps.iter().find(|device| device.name == "/dev/zram0");
    let mut status = if zram.is_some() {
        Status::Healthy
    } else {
        Status::Problem
    };
    if target && (compressor != "zstd" || zram.is_some_and(|device| device.priority != 100)) {
        status = Status::Problem;
    }
    let mut detail = format!("Compressor de zram0: {compressor}. Swap: {devices}.");
    if target && status == Status::Problem {
        detail.push_str(" Esperado /dev/zram0 ativo, zstd e prioridade 100.");
    }
    if let Ok(swappiness) = sysfs_value(PathBuf::from("/proc/sys/vm/swappiness")) {
        detail.push_str(&format!(" vm.swappiness={swappiness}."));
    }
    (status, detail)
}

fn check_zswap(target: bool) -> Observation {
    match fs::read_to_string("/sys/module/zswap/parameters/enabled") {
        Ok(content) => match content.trim() {
            "N" | "0" => (Status::Healthy, "Desativado.".to_owned()),
            "Y" | "1" if target => (
                Status::Problem,
                "Ativo. A política da distro desativa o zswap.".to_owned(),
            ),
            "Y" | "1" => (Status::Healthy, "Ativo.".to_owned()),
            _ => unavailable("O kernel retornou um estado de zswap desconhecido."),
        },
        Err(error) if error.kind() == io::ErrorKind::NotFound => (
            Status::NotApplicable,
            "Parâmetro de zswap ausente no kernel.".to_owned(),
        ),
        Err(error) => unavailable(error),
    }
}

fn command_failure(output: &Output) -> String {
    let stderr = String::from_utf8_lossy(&output.stderr);
    let detail = stderr.lines().find(|line| !line.trim().is_empty());
    detail
        .map(str::to_owned)
        .unwrap_or_else(|| output.status.to_string())
}

fn check_repositories(target: bool) -> Observation {
    let output = match Command::new("pacman-conf").arg("--repo-list").output() {
        Ok(output) if output.status.success() => output,
        Ok(output) => return unavailable(command_failure(&output)),
        Err(error) if error.kind() == io::ErrorKind::NotFound && !target => {
            return (
                Status::NotApplicable,
                "pacman-conf ausente neste sistema.".to_owned(),
            );
        }
        Err(error) => return unavailable(error),
    };
    let stdout = String::from_utf8_lossy(&output.stdout);
    let repos: Vec<_> = stdout
        .lines()
        .map(str::trim)
        .filter(|name| !name.is_empty())
        .collect();
    if repos.is_empty() {
        return (
            Status::Problem,
            "Nenhum repositório configurado.".to_owned(),
        );
    }
    let names = repos.join(", ");
    if target && !repos.contains(&DISTRO_REPO) {
        return (
            Status::Problem,
            format!("Repositório [{DISTRO_REPO}] ausente. Configurados: {names}."),
        );
    }
    (Status::Healthy, names)
}

#[derive(Clone, Copy)]
struct Service {
    unit: &'static str,
    label: &'static str,
    user: bool,
    lazy: bool,
    socket: Option<&'static str>,
}

const SERVICES: [Service; 10] = [
    Service {
        unit: "NetworkManager.service",
        label: "NetworkManager",
        user: false,
        lazy: false,
        socket: None,
    },
    Service {
        unit: "greetd.service",
        label: "Gerenciador de login",
        user: false,
        lazy: false,
        socket: None,
    },
    Service {
        unit: "caelestia-shell.service",
        label: "Caelestia Shell",
        user: true,
        lazy: false,
        socket: None,
    },
    Service {
        unit: "hyprpolkitagent.service",
        label: "Autenticação gráfica",
        user: true,
        lazy: false,
        socket: None,
    },
    Service {
        unit: "pipewire.service",
        label: "PipeWire",
        user: true,
        lazy: false,
        socket: Some("pipewire.socket"),
    },
    Service {
        unit: "pipewire-pulse.service",
        label: "PipeWire Pulse",
        user: true,
        lazy: false,
        socket: Some("pipewire-pulse.socket"),
    },
    Service {
        unit: "wireplumber.service",
        label: "WirePlumber",
        user: true,
        lazy: false,
        socket: None,
    },
    Service {
        unit: "xdg-desktop-portal.service",
        label: "Portal de desktop",
        user: true,
        lazy: true,
        socket: None,
    },
    Service {
        unit: "xdg-desktop-portal-hyprland.service",
        label: "Portal Hyprland",
        user: true,
        lazy: true,
        socket: None,
    },
    Service {
        unit: "xdg-desktop-portal-gtk.service",
        label: "Portal GTK",
        user: true,
        lazy: true,
        socket: None,
    },
];

fn check_services(report: &mut Report, target: bool, active_session: bool) {
    for service in SERVICES {
        let (status, detail) = if !target {
            (
                Status::NotApplicable,
                "Serviços esperados para a distro.".to_owned(),
            )
        } else if service.user && !active_session {
            (
                Status::NotApplicable,
                "Execute dentro de uma sessão gráfica para verificar este serviço.".to_owned(),
            )
        } else {
            check_service(service)
        };
        report.add(service.unit, service.label, status, detail);
    }
}

fn systemd_state(unit: &str, user: bool) -> Result<(String, String), String> {
    let mut command = Command::new("systemctl");
    if user {
        command.arg("--user");
    }
    let output = command
        .args([
            "show",
            "--no-pager",
            "--property=LoadState",
            "--property=ActiveState",
            unit,
        ])
        .output()
        .map_err(|error| error.to_string())?;
    let stdout = String::from_utf8_lossy(&output.stdout);
    parse_systemd_state(&stdout)
        .map(|(load, active)| (load.to_owned(), active.to_owned()))
        .ok_or_else(|| command_failure(&output))
}

fn parse_systemd_state(content: &str) -> Option<(&str, &str)> {
    let fields: BTreeMap<_, _> = content
        .lines()
        .filter_map(|line| line.split_once('='))
        .collect();
    Some((*fields.get("LoadState")?, *fields.get("ActiveState")?))
}

fn classify_service(load: &str, active: &str, lazy: bool, socket_active: bool) -> Status {
    match (load, active) {
        ("loaded", "active") => Status::Healthy,
        ("loaded", "inactive" | "activating") if lazy || socket_active => Status::Healthy,
        ("loaded", "activating" | "deactivating" | "reloading" | "refreshing") => {
            Status::Unavailable
        }
        ("error" | "bad-setting" | "masked" | "not-found", _) => Status::Problem,
        ("loaded", "failed" | "inactive" | "maintenance") => Status::Problem,
        _ => Status::Unavailable,
    }
}

fn check_service(service: Service) -> Observation {
    let (load, active) = match systemd_state(service.unit, service.user) {
        Ok(state) => state,
        Err(error) => return unavailable(error),
    };
    let socket_active = if load == "loaded" && active == "inactive" {
        service.socket.is_some_and(|name| {
            systemd_state(name, service.user)
                .is_ok_and(|(load, active)| load == "loaded" && active == "active")
        })
    } else {
        false
    };
    let status = classify_service(&load, &active, service.lazy, socket_active);
    let mut detail = format!("{} ({load}, {active})", service.unit);
    if socket_active {
        detail.push_str(", socket ativo");
    } else if service.lazy && active == "inactive" && status == Status::Healthy {
        detail.push_str(", ativação sob demanda");
    }
    (status, detail)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_os_release_quoting_and_last_assignment() {
        let fields = os_release_fields("# comment\nID=arch\nID=distro\nPRETTY_NAME=\"Distro \\\"teste\\\"\"\nBUILD_ID='a \\ b'\nNAME=Distro\\ Linux\n");
        assert_eq!(fields["ID"], "distro");
        assert_eq!(fields["PRETTY_NAME"], "Distro \"teste\"");
        assert_eq!(fields["BUILD_ID"], "a \\ b");
        assert_eq!(fields["NAME"], "Distro Linux");
    }

    #[test]
    fn checks_profile_identity_independently_of_base_os() {
        assert_eq!(
            classify_profile("ID=custom\nNAME='Custom Linux'\nVERSION_ID=0.1\n", "custom"),
            (Status::Healthy, "Custom Linux 0.1 (ID=custom)".to_owned())
        );
        assert_eq!(
            classify_profile("ID=arch\nNAME=Arch\nVERSION_ID=0.1\n", "distro").0,
            Status::Problem
        );
        assert_eq!(
            classify_profile("ID=distro\nNAME=distro\n", "distro").0,
            Status::Problem
        );
    }

    #[test]
    fn reads_swap_devices_and_compressor() {
        let swaps = parse_swaps("Filename Type Size Used Priority\n/dev/zram0 partition 8192 0 100\n/swap\\040file file 1024 100 -2\n").unwrap();
        assert_eq!(swaps[0].name, "/dev/zram0");
        assert_eq!(swaps[0].priority, 100);
        assert_eq!(swaps[1].name, "/swap\\040file");
        assert_eq!(swaps[1].priority, -2);
        assert_eq!(active_compressor("lzo [zstd] lz4\n"), Some("zstd"));
        assert_eq!(active_compressor("lzo zstd\n"), None);
        assert!(parse_swaps("Filename Type Size Used Priority\n/invalid\n").is_err());
        assert!(parse_swaps("").is_err());
    }

    #[test]
    fn distinguishes_missing_session_and_unexpected_desktop() {
        assert_eq!(
            classify_session(Some("tty"), None, false, false, false, true)
                .1
                 .0,
            Status::NotApplicable
        );
        assert_eq!(
            classify_session(Some("wayland"), Some("GNOME"), true, false, false, true)
                .1
                 .0,
            Status::Problem
        );
        assert_eq!(
            classify_session(Some("wayland"), None, true, true, true, true)
                .1
                 .0,
            Status::Healthy
        );
    }

    #[test]
    fn explicit_session_type_takes_precedence_over_display_variables() {
        let (active, (status, detail)) =
            classify_session(Some("x11"), None, true, true, true, true);
        assert!(active);
        assert_eq!(status, Status::Problem);
        assert!(detail.starts_with("X11"));

        let (active, (status, _)) = classify_session(Some("tty"), None, true, true, false, true);
        assert!(!active);
        assert_eq!(status, Status::NotApplicable);

        let (active, (status, _)) = classify_session(None, None, true, false, true, true);
        assert!(active);
        assert_eq!(status, Status::Healthy);
    }

    #[test]
    fn understands_lazy_active_failed_and_inaccessible_services() {
        assert_eq!(
            parse_systemd_state("ActiveState=inactive\nLoadState=loaded\n"),
            Some(("loaded", "inactive"))
        );
        assert_eq!(parse_systemd_state("Failed to connect to bus"), None);
        assert_eq!(
            classify_service("loaded", "inactive", true, false),
            Status::Healthy
        );
        assert_eq!(
            classify_service("loaded", "inactive", false, true),
            Status::Healthy
        );
        assert_eq!(
            classify_service("loaded", "failed", true, false),
            Status::Problem
        );
        assert_eq!(
            classify_service("not-found", "inactive", true, false),
            Status::Problem
        );
        assert_eq!(
            classify_service("loaded", "activating", false, false),
            Status::Unavailable
        );
        assert_eq!(
            unavailable(io::Error::from(io::ErrorKind::PermissionDenied)).0,
            Status::Unavailable
        );
    }
}
