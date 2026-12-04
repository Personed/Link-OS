#!/usr/bin/env bash
# Shared by entry points in scripts/. project.conf is tracked project code.
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
source "$ROOT/project.conf"
source "$ROOT/manifests/arch-snapshot.conf"

die() {
    printf '%s\n' "Erro: $*" >&2
    exit 1
}

need() {
    local command
    for command in "$@"; do
        command -v "$command" >/dev/null || die "ferramenta ausente: $command"
    done
}

require_arch() {
    local system_id
    system_id=$(sed -n 's/^ID=//p' /etc/os-release)
    [[ $system_id == arch && $(uname -m) == "$DISTRO_ARCH" ]] ||
        die "execute em Arch Linux $DISTRO_ARCH"
}

set_iso_namespace_command() {
    if (( EUID == 0 )); then
        run_arch=(unshare --mount --propagation private --)
    else
        # Pacman --sysroot e as montagens compartilham os mapeamentos do build.
        run_arch=(unshare --map-auto --map-root-user --setuid 0 --setgid 0 --mount --propagation private --)
    fi
}

arch_snapshot_server() {
    printf 'https://archive.archlinux.org/repos/%s/$repo/os/$arch\n' "$ARCH_SNAPSHOT_DATE"
}

write_arch_snapshot_repositories() {
    local server
    server=$(arch_snapshot_server)
    printf '\n[core]\nServer = %s\n\n[extra]\nServer = %s\n' "$server" "$server"
}

check_arch_snapshot_databases() {
    local dbpath=$1
    (
        cd -- "$dbpath/sync" &&
            printf '%s  %s\n' "$ARCH_CORE_DB_SHA256" core.db "$ARCH_EXTRA_DB_SHA256" extra.db |
                sha256sum --check
    ) || die "bancos oficiais ausentes ou divergentes do snapshot $ARCH_SNAPSHOT_DATE em $dbpath/sync"
}

lock_arch_snapshot_databases() {
    local config=$1 dbpath=$2 server
    server=$(arch_snapshot_server)
    # Pacman uses CacheServer for packages only. Sync still reads the verified databases.
    awk -v server="$server" -v database="file://$dbpath/sync" '
        $1 == "Server" && $3 == server {
            print "CacheServer = " server
            print "Server = " database
            next
        }
        { print }
    ' "$config"
}

check_mode() {
    [[ $1 == development || $1 == production ]] ||
        die "modo inválido: $1 (use development ou production)"
}

check_fingerprint() {
    [[ $1 =~ ^[0-9A-F]{40}$ ]] || die "informe a impressão digital primária OpenPGP de 40 dígitos hexadecimais"
}

check_repo_url() {
    local mode=$1 url=$2
    [[ $url =~ ^https?://[A-Za-z0-9.:-]+(/[A-Za-z0-9._~/%+-]+)*$ && $url != */ ]] ||
        die "DISTRO_REPO_URL deve ser uma URL HTTP(S) estável sem barra final, incluindo o diretório da arquitetura"
    if [[ $mode == production && $url != https://* ]]; then
        die "DISTRO_REPO_URL de produção deve usar HTTPS"
    fi
}

# Read a literal value from generated metadata. Never execute artifact contents.
build_value() {
    local field=$1 file=$2
    awk -v field="$field" 'index($0, field "=") == 1 {
        print substr($0, length(field) + 2); matches++
    } END { if (matches != 1) exit 1 }' "$file"
}

write_build_info() {
    local mode=$1 url=$2 fingerprint=$3
    printf '%s\n' \
        "DISTRO_ID=$DISTRO_ID" \
        "DISTRO_VERSION=$DISTRO_VERSION" \
        "DISTRO_ARCH=$DISTRO_ARCH" \
        "DISTRO_REPO=$DISTRO_REPO" \
        "DISTRO_BUILD_MODE=$mode" \
        "DISTRO_REPO_URL=$url" \
        "DISTRO_SIGNING_FINGERPRINT=$fingerprint"
}

fingerprint_of() {
    local key=$1 homedir=$2 listing
    listing=$(gpg --batch --homedir "$homedir" --with-colons --show-keys "$key") ||
        die "chave OpenPGP inválida: $key"
    awk -F: '
        $1 == "sec" || $1 == "ssb" { secret=1 }
        $1 == "pub" { primary=1; keys++ }
        $1 == "sub" { primary=0 }
        $1 == "fpr" && primary { fingerprint=$10; primary=0 }
        END { if (secret || keys != 1 || !fingerprint) exit 1; print fingerprint }
    ' <<< "$listing"
}

development_key() {
    local home=$1 identity=$2
    install -d -m 0700 "$home"
    if ! gpg --batch --homedir "$home" --list-secret-keys "$identity" >/dev/null 2>&1; then
        gpg --batch --homedir "$home" --pinentry-mode loopback --passphrase '' \
            --quick-generate-key "$identity" ed25519 sign 0 >&2
    fi
    gpg --batch --homedir "$home" --armor --export "$identity"
}
