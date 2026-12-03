# Ciclo de vida dos pacotes próprios

A [LOS-006](https://github.com/Personed/Link-OS/issues/6) cobre as
transações de pacotes e a separação entre as configurações da distro,
as preferências pessoais e os arquivos exclusivos da mídia live.

## Build de 3 de dezembro de 2026

Os pacotes partiram de `1dc3931932651ae57456a3599da79c8d0a08fadc`.
O builder usou Arch x86_64, Docker 29.9.2 rootless e a imagem oficial
`archlinux:base-devel` com digest
`sha256:25f10772416c8021a1a6bbdc2598c76b71645cc405335b52c02d13bdf37059a3`.
A primeira tentativa atingiu o limite de espaço durante a compilação da
Caelestia. A repetição usou 3,5 GiB de armazenamento temporário em
`tmpfs` para o diretório de trabalho. O preflight conferiu os hashes de
`core` e `extra` do snapshot de 3 de dezembro de 2026. A conta de build
tinha UID 1000 e usou pacman `7.1.0.r9.g54d9411-4`, GCC
`16.2.1+r23+gd564253eb6c8-1` e Rust `1:1.100.1-1`.
[Revisão avaliada](https://github.com/Personed/Link-OS/commit/1dc3931932651ae57456a3599da79c8d0a08fadc) · [Snapshot Arch](https://archive.archlinux.org/repos/2026/12/03/)

O repositório inicial contém oito pacotes próprios, seis externos e
quatro pacotes de símbolos. O de atualização contém os oito pacotes
próprios, com as revisões avançadas e o default do Alacritty modificado
na cópia descartável. Os dois bancos e seus pacotes foram assinados
com a chave de desenvolvimento `135283D7652BE62C9735052F04DD1358E111F920`.

`scripts/build-iso --profile-only` verificou as assinaturas dos 18
arquivos iniciais e gerou o perfil UEFI com archiso 92. A lista do
perfil contém `distro-base`, `distro-desktop`, `distro-installer` e
`mkinitcpio-archiso`. O overlay gerado contém o marcador live,
autologin, sudo específico, drop-ins e configuração do repositório da
mídia. A construção e a reconstrução da ISO pertencem à
[LOS-009](https://github.com/Personed/Link-OS/issues/9).

## Transações em Arch descartável

O ensaio de instalação, atualização e remoção usou outro contêiner
x86_64, com a imagem oficial `archlinux:base` no digest
`sha256:5d5afbcdeaddc1d57f4ac5dcd65d71d9f4d68469aec2e5398ca9d1406548abc8`
e kernel do host Linux `6.18.64`. O pacman exigiu assinaturas para
consumir o repositório local de desenvolvimento.

| Etapa | Resultado observado |
| --- | --- |
| Instalação de `distro-base` e `distro-desktop` | A transação instalou ou atualizou 484 pacotes. O destino ficou com 614 pacotes. O script conferiu a propriedade dos arquivos de identidade, desktop, memória, repositório, chave e diagnóstico, e confirmou a ausência de `distro-installer`, `archinstall`, `mkinitcpio-archiso`, da conta e dos arquivos exclusivos da mídia. |
| Instalação separada de `distro-installer` | O pacman resolveu `archinstall 4.5-1` e as demais dependências. `pacman -Qkk` verificou 63 entradas dos oito pacotes próprios com zero alterações. |
| Atualização | Os sete pacotes de dados passaram de `0.1.0-1` para `0.1.0-2`, e `distroctl` passou de `0.1.0-2` para `0.1.0-3`. Os hashes das preferências pessoais de Alacritty, Hyprland e Caelestia foram preservados. O arquivo administrativo do Alacritty permaneceu idêntico ao arquivo editado, e o `.pacnew` correspondeu ao novo default do pacote. |
| Remoção | O pacman removeu os oito pacotes próprios, manteve as preferências pessoais e salvou a configuração administrativa editada como `.pacsave`. |

`pacman -Dk` passou após a instalação, a atualização e a remoção.
O ensaio retornou código 0. Uma execução de controle com duas versões
iguais foi recusada antes das transações. O upgrade da imagem base
registrou avisos sobre manuais ausentes. O hook de carregamento de
módulos falhou por falta de systemd como PID 1. O hook posterior gerou
o initramfs no contêiner. A validação de boot e de instalação persistente
em disco virtual segue nas [LOS-010](https://github.com/Personed/Link-OS/issues/10) e
[LOS-011](https://github.com/Personed/Link-OS/issues/11).

## Artefatos locais

| Caminho em `work/los-006/` | Conteúdo |
| --- | --- |
| `repositorios-assinados.tar` | Dois repositórios com pacotes, bancos, assinaturas, chave pública, `.SRCINFO` e `source-info.json` |
| `SHA256SUMS` | SHA-256 do arquivo tar e dos dois bancos pacman |
| `builder.log` | Preflight, build e assinatura dos dois conjuntos |
| `ciclo-pacotes.log` e `pacman.log` | Manifests de conteúdo, transações, asserções e registro do pacman |
| `perfil-uefi.log` | Verificação das assinaturas e inspeção do perfil gerado |

O artefato de componentes tem 50.882.560 bytes e SHA-256
`dbb3a6fe96561e26562a6fe5d4db886776877b1a27803aceaec9810d22455c69`.

## Repetir o ensaio

Use um builder Arch descartável preparado conforme o [guia de build](../BUILD.md#preparar-a-vm-arch)
e um segundo contêiner Arch descartável para as transações. Execute
`makepkg` e a assinatura com uma conta comum no builder.

1. No checkout descartável, construa o conjunto inicial completo e guarde
   o repositório e os manifests de fontes.

   ```bash
   scripts/build-packages
   scripts/build-repo
   mkdir -p work/los-006
   cp -a work/repo work/los-006/inicial
   cp -a work/packages/srcinfo work/packages/source-info.json work/los-006/
   ```

2. No mesmo checkout descartável, gere uma revisão de teste com
   `DISTRO_PKGREL=2`, `DISTRO_CTL_PKGREL=3` e `size = 12` no default
   do Alacritty em `configs/desktop/etc/alacritty/alacritty.toml`.
   Preserve a chave de desenvolvimento usada no primeiro build.

   ```bash
   scripts/build-packages --own-only
   scripts/build-repo
   cp -a work/repo work/los-006/atualizacao
   ```

3. Disponibilize os dois repositórios e o checkout com o script no
   contêiner de transações. Inicialize o keyring do pacman e execute o
   ensaio como root nesse contêiner. O script confia na chave pública
   desse repositório de teste e mantém a exigência de assinaturas.

   ```bash
   pacman-key --init
   pacman-key --populate archlinux
   set -o pipefail
   scripts/test-package-lifecycle /teste/inicial/x86_64 /teste/atualizacao/x86_64 \
       2>&1 | tee /tmp/ciclo-pacotes.log
   ```

4. Gere o perfil com o repositório completo inicial e confira que a lista
   de pacotes acrescenta `distro-installer` à mídia live e que seu overlay
   contém as configurações exclusivas dessa sessão.

   ```bash
   scripts/build-iso --profile-only work/los-006/inicial/x86_64
   ```

O ensaio começa pelos metapacotes solicitados pelo instalador no destino.
Depois da verificação de ausência dos componentes exclusivos da mídia,
instala `distro-installer` separadamente para incluir o oitavo pacote no
ciclo. O repositório de atualização contém os oito pacotes próprios
com revisões maiores. As dependências externas instaladas no primeiro
passo continuam registradas no pacman. O arquivo administrativo de
Alacritty recebe uma configuração local diferente dos dois defaults,
para exercitar `.pacnew` e `.pacsave`. O teste também compara os hashes
das preferências de Alacritty, Hyprland e Caelestia escritas por uma
conta sem privilégios.
