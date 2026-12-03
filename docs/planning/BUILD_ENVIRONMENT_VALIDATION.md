# Validação do ambiente de build do Link-OS

A LOS-005 verificou a preparação do builder Arch x86_64 em ambiente
descartável, sobre o snapshot de 3 de dezembro de 2026. O preflight
registra sistema, kernel, arquitetura, UID, espaço livre, versões e os
requisitos de cada etapa. Os scripts completos de build executam as
mesmas sondas antes de usar a infraestrutura correspondente.
[Issue #5](https://github.com/Personed/Link-OS/issues/5) ·
[Preparação da VM](../BUILD.md#preparar-a-vm-arch)

## Contêiner Arch

O ensaio usou a imagem oficial `archlinux:base-devel` com digest
`sha256:25f10772416c8021a1a6bbdc2598c76b71645cc405335b52c02d13bdf37059a3`,
em Docker 29.9.2 rootless, kernel Linux 6.18.64 x86_64. A preparação
instalou ferramentas a partir dos bancos `core` e `extra` do snapshot
e conferiu os hashes. O UID de empacotamento e assinatura foi 1000.

| Ferramenta ou pacote | Versão observada |
| --- | --- |
| pacman | `7.1.0.r9.g54d9411-4` |
| archlinux-keyring | `20260909-1` |
| base-devel | `1-2` |
| GCC | `16.2.1+r23+gd564253eb6c8-1` |
| Rust | `1:1.100.1-1` |
| Python | `3.14.10-1` |
| GnuPG | `2.4.9-4` |
| sudo | `1.9.17.p2-7` |

A revisão final do preflight passou nos modos `packages`,
`packages --own-only` e `repo`. A medição registrou 19.259.696 KiB
livres no volume de trabalho durante a primeira dessas verificações.
O modo completo confirmou `sudo -n` e os dois bancos oficiais.

| Ensaio de falha | Resultado observado |
| --- | --- |
| Empacotamento como root | Saída diferente de zero com indicação de conta sem privilégios |
| ISO sem `pacstrap` | Saída diferente de zero com o nome da ferramenta ausente |
| Arquivo no caminho de trabalho da ISO | Saída diferente de zero com o caminho sem diretório gravável |
| Arquivo no caminho de saída da ISO | Saída diferente de zero com o caminho sem diretório gravável |
| ISO no Docker rootless com ferramentas instaladas | Saída diferente de zero na criação do namespace de montagem |

O log `work/los-005/container/final-preflight.log` inclui as sondas
executadas com a revisão final. Os logs individuais de falha ficaram em
`work/los-005/container/results/`.

Com a revisão final, `scripts/build-packages --own-only` e
`scripts/build-repo` construíram e assinaram os oito pacotes próprios
como UID 1000. `scripts/build-iso --profile-only` verificou o repositório
e gerou o perfil UEFI. O log está em
`work/los-005/container/own-final-build.log`. O artefato de componentes
`work/los-005/container/results/own-component-repo.tar` teve SHA-256
`805bf0c7e82368b6b7078c73eb319bcc3f598ce96a02c495e485c7216c1e44e6`.

O build completo no contêiner produziu e assinou 18 arquivos, somando
oito pacotes próprios, seis externos e quatro de símbolos. O perfil
UEFI verificou as assinaturas. A instalação de dependências registrou
um hook de módulos sem systemd como PID 1 e prosseguiu. O build
completo começou antes da revisão final da sonda de espaço e da
checagem do keyring. O preflight final rodou separadamente no mesmo
contêiner e na VM. O log completo está em
`work/los-005/container/session.log`. O artefato
`work/los-005/container/results/component-repo.tar` teve SHA-256
`c95f58387415fa1469ffe25f6471f0ae584fe877a80c64a5064720ddddd4b25c`.

## Host Debian

`scripts/build-preflight packages` informou o sistema e o espaço livre
e retornou erro explícito por exigir Arch Linux x86_64.
`scripts/build-iso --profile-only` verificou o repositório assinado da
LOS-004 e gerou o perfil UEFI no Debian. O modo de perfil usa o
procedimento de validação de fontes e assinaturas já existente.

## VM Arch

O ensaio usou QEMU 10.0.13 com emulação TCG, 2 vCPUs, 1.536 MiB de RAM
e um disco ext4 de 10 GiB. A VM iniciou o kernel Arch x86_64
`7.3.6-arch1-2` a partir do pacote oficial assinado. As ferramentas e
os metadados do pacman vieram do contêiner provisionado pelo snapshot,
copiados para o disco descartável. O checkout do teste foi transferido
em um segundo disco somente leitura, com a rede da VM desativada.
[Bootstrap oficial do Arch](https://archive.archlinux.org/iso/2026.12.01/) ·
[Pacote do kernel](https://archive.archlinux.org/repos/2026/12/03/core/os/x86_64/linux-7.3.6.arch1-2-x86_64.pkg.tar.zst)

A sonda `iso` executou montagens reais de tmpfs e bind em namespace
privado como UID 0 e como UID 1000, com `subuid` e `subgid` no segundo
caso. O volume de trabalho e o de saída registraram 6.566.900 KiB
livres. Entre as versões observadas estavam `util-linux 2.42.4-1`,
`arch-install-scripts 32-1` e `squashfs-tools 4.7.5-1`. As sondas
`packages`, `packages --own-only` e `repo` também passaram como
UID 1000, incluindo `sudo -n` e os hashes de `core` e `extra` na
etapa completa de pacotes.

O guest conferiu o SHA-256
`d0bbf50b47124f691d526c597f4c06b80a1136714d11941c02b031ad1f9f8a1d`
do script de preflight. A execução terminou com código 0 e desligamento
normal. O log `work/los-005/vm-203VK5km/vm-preflight-final.log` teve
SHA-256
`02c82a6981b56b84be68f562ff13f54abca23d1b697274a2a32c82dd791f40c1`.

## Escopo

O ensaio cobre a infraestrutura de build de componentes, a preparação
do perfil e as capacidades usadas pelo `mkarchiso`. A construção e a
reconstrução de uma ISO candidata são verificações da LOS-009. O boot
do Link-OS fica na LOS-010. O procedimento para runner self-hosted está
em [RELEASE.md](../RELEASE.md). A verificação do workflow de release no
runner do GitHub fica na LOS-024.
