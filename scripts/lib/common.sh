#!/usr/bin/env bash
# Shared by entry points in scripts/. project.conf is tracked project code.
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
source "$ROOT/project.conf"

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
        $1 == "pub" { primary=1; keys++ }
        $1 == "sub" { primary=0 }
        $1 == "fpr" && primary { fingerprint=$10; primary=0 }
        END { if (keys != 1 || !fingerprint) exit 1; print fingerprint }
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
