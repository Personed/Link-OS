# Construção

A construção completa usa um ambiente Arch Linux x86_64 limpo e descartável. O script de pacotes instala dependências de compilação no builder. Use uma VM recém-criada ou restaure uma imagem limpa entre builds completos. O passo de ISO precisa de um namespace privado de montagem capaz de executar `pacstrap`, preparar o airootfs e rodar o archiso.

## Preparar a VM Arch

Crie uma VM Arch Linux x86_64 descartável com uma conta comum de build.
Para o runner de release, reserve pelo menos 80 GiB livres para cache,
pacotes e imagens. No checkout da revisão que será construída, configure
o pacman com o snapshot de `core` e `extra` e instale as ferramentas.
[`manifests/arch-snapshot.conf`](../manifests/arch-snapshot.conf)

```bash
sudo pacman-key --init
sudo pacman-key --populate archlinux
mkdir -p work
scripts/arch-snapshot > work/pacman-build.conf
sudo install -m 0644 work/pacman-build.conf /etc/pacman.conf
sudo pacman -Syy
scripts/arch-snapshot --check-db "$(pacman-conf DBPath)"
sudo pacman -Suu --needed base-devel archlinux-keyring rust git curl gnupg python openssl \
    arch-install-scripts dosfstools libisoburn squashfs-tools mtools libarchive sudo util-linux
```

A sincronização acima pode rebaixar pacotes para as versões do snapshot. Use
esse procedimento somente no builder descartável.

Use uma conta normal para executar `makepkg`, `repo-add` e GnuPG. O build
completo usa `sudo -n` nessa VM para instalar dependências oficiais e pacotes
externos intermediários. Ele confere os servidores e os hashes dos bancos
antes de resolver as dependências. A chave temporária fica em um keyring
separado que exige assinaturas para arquivos locais. [ArchWiki sobre ambientes limpos](https://wiki.archlinux.org/title/DeveloperWiki:Building_in_a_clean_chroot)

## Conferir o ambiente antes do build

```bash
set -o pipefail
scripts/build-preflight packages 2>&1 | tee work/preflight-packages.log
scripts/build-preflight repo 2>&1 | tee work/preflight-repo.log
scripts/build-preflight iso 2>&1 | tee work/preflight-iso.log
```

O preflight informa sistema, kernel, arquitetura, UID, espaço livre e
versões das ferramentas instaladas. A etapa de pacotes completos verifica
`sudo -n`, os servidores oficiais e os hashes dos bancos. Para um ensaio
apenas dos pacotes próprios, use `scripts/build-preflight packages --own-only`.
As etapas de pacotes e assinatura rodam com uma conta comum.

Para a ISO, a sonda faz montagens temporárias de `tmpfs` e bind no
mesmo tipo de namespace privado usado pelo build. A conta comum precisa
de namespaces de usuário e mapeamentos `subuid` e `subgid`. Se esse
caminho falhar, teste `sudo -n scripts/build-preflight iso` na VM e
execute `sudo scripts/build-iso` com `CAP_SYS_ADMIN`. Para inspecionar
um volume de saída separado, passe o diretório como segundo argumento do
preflight de ISO. As etapas completas executam suas sondas também quando
chamadas diretamente. [Manual mkarchiso](https://man.archlinux.org/man/archiso/mkarchiso.1)

Os resultados dos ensaios estão no [relatório da LOS-005](planning/BUILD_ENVIRONMENT_VALIDATION.md).

## Pacotes e repositório

```bash
scripts/check
scripts/build-packages
scripts/build-repo
```

Os PKGBUILDs próprios são gerados em diretórios temporários a partir de `packages/first-party/`, `configs/`, `installer/` e `crates/distroctl/`. Os `.SRCINFO` gerados e as fontes declaradas ficam em `work/packages/srcinfo/` e `work/packages/source-info.json`. Os pacotes ficam em `work/packages/`. O repositório assinado, com bancos `.db` e `.files`, assinaturas destacadas e chave pública, fica em `work/repo/x86_64`.

O alvo de compilação é o x86-64 de base, com UEFI x86_64 para o boot da
ISO. Os builds C/C++ usam `-march=x86-64 -mtune=generic`. O `distroctl`
usa o alvo Rust `x86_64-unknown-linux-gnu` e `target-cpu=x86-64`.

O modo padrão gera e reutiliza uma chave de desenvolvimento em `work/signing/development/gnupg`. Mantenha esse diretório privado e preserve-o entre builds usados na mesma VM de teste. Defina `DISTRO_REPO_URL` antes de empacotar para mudar a origem instalada. O padrão aponta para `http://10.0.2.2:8080/x86_64`, usando rede de usuário do QEMU. O modo `--mode production` usa chave e URL HTTPS explícitas. [RELEASE.md](RELEASE.md)

Para diagnosticar apenas o empacotamento próprio em Arch, `scripts/build-packages --own-only` pula as receitas externas e gera um repositório parcial depois de `scripts/build-repo`. Esse repositório serve ao teste do pacman e de `distroctl`. O metapacote de desktop ainda referencia Caelestia, por isso o ciclo da ISO usa o build completo.

Para validar instalação, atualização e remoção dos oito pacotes próprios,
siga o [ensaio da LOS-006](planning/PACKAGE_LIFECYCLE_VALIDATION.md) em um
contêiner Arch descartável. A primeira transação instala os metapacotes
do destino com as dependências reais. As etapas seguintes verificam a
versão instalada, os arquivos empacotados e a preservação das preferências
do usuário e do administrador.

Para conferir a composição Hyprland, Caelestia, Quickshell e Qt após
mudar o snapshot ou uma receita externa, siga o
[ensaio de compatibilidade da LOS-007](planning/DESKTOP_STACK_VALIDATION.md).

Os testes do repositório assinado, do bootstrap do keyring e da
rejeição de artefatos alterados estão no
[relatório da LOS-008](planning/REPOSITORY_TRUST_VALIDATION.md).

## ISO UEFI

```bash
scripts/build-iso --profile-only
scripts/build-iso
```

O primeiro comando verifica a chave, as assinaturas do repositório e o arquivo-fonte fixado do archiso, depois gera o perfil em `work/iso/build.*/desktop/`. Pode ser executado fora do Arch com Bash, OpenSSL, GnuPG, curl, tar e Python. O segundo exige um repositório completo registrado com o mesmo snapshot, confere os hashes dos bancos e a versão do Archinstall e entrega os bancos verificados ao `mkarchiso`. Os pacotes oficiais são baixados do Archive. A ISO e o manifesto `packages.txt` ficam em `out/`. Use `DISTRO_ARCHISO_ARCHIVE` com uma cópia local do arquivo-fonte com o mesmo SHA-256 para executar o passo de perfil sem baixar novamente.

O perfil UEFI mantém os hooks `archiso` e `archiso_loop_mnt` do
releng. A preparação remove os hooks de MEMDISK e PXE do initramfs.
O SquashFS da sessão live usa compressão Zstd nível 9.
[Ensaios de construção e reconstrução](planning/ISO_BUILD_VALIDATION.md)

A configuração do instalador foi conferida com Archinstall 4.5 no commit
`78982a624824aa415f59bf88c515676a589e3c55`. O arquivo-fonte desse commit teve
SHA-256 `802a4d3065c1d05f005648a9a39389e12aad566cb04c66b3f57487a13420a3eb`.
O build da ISO seleciona o pacote oficial do Arch e registra a revisão do
pacote efetivamente resolvida. [Archinstall 4.5](https://github.com/archlinux/archinstall/releases/tag/4.5)

O snapshot fixa bancos que registram versões, nomes de arquivo, SHA-256
e assinaturas dos pacotes oficiais. As receitas externas fixam as fontes
por SHA-256 e o `project.conf` define a identidade e a versão da
distribuição. A previsão de atualizações do sistema instalado continua
baseada no Arch rolling. Consulte o
[relatório de resolução](planning/BUILD_INPUTS_VALIDATION.md) para os
resultados observados. A igualdade byte a byte depende de validar também
o ambiente, as datas e os artefatos da reconstrução.
