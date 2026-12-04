# Construção e reconstrução da ISO em VM

O ensaio usou a árvore `b2aa7ace04f8673bef671209a3d8893ab5d08348`
do Link OS. Os pacotes foram construídos em contêiner Arch, e o
perfil foi executado em uma VM Arch x86_64.
[LOS-009](https://github.com/Personed/Link-OS/issues/9)

## Entradas e ambiente

Os dois bancos do snapshot do Arch Linux Archive de 3 de dezembro de
2026 foram conferidos pelos SHA-256 de
[arch-snapshot.conf](../../manifests/arch-snapshot.conf). O arquivo do
Archiso 92 foi conferido pelo SHA-256 de
[upstream.conf](../../archiso/desktop/upstream.conf).
[Snapshot Arch](https://archive.archlinux.org/repos/2026/12/03/)

`scripts/build-packages` e `scripts/build-repo` passaram em
`archlinux:base-devel` no Docker rootless. Os componentes usaram o commit
`4670b7a47e42288601d33bd7e627056244bf1e48`. A correção posterior
atingiu a preparação do perfil da ISO e a lista de pacotes live.
O tar de entrada
`work/los-009/components/componentes-assinados.tar` tem 123.289.600
bytes e SHA-256
`125456e006b6d8da0a36677be687209f762caf1da5b92400a2408773c1f8eadf`.
Contém 20 pacotes assinados, sendo oito próprios, sete externos e
cinco de símbolos. O fingerprint público de desenvolvimento é
`12FF629CEC63340BD34C95802A8619117137AF05`. O Qt 6.12.1 coincidiu
na compilação e na execução do Quickshell. `qs --private-check-compat`
terminou com código 0.

O builder da ISO partiu da imagem oficial Arch Cloud
`20261201.633489`, cujo SHA-256 publicado foi conferido. A VM usou
QEMU 10.0.13 em TCG, quatro vCPUs, 6.656 MiB de RAM e um disco
descartável de 25 GiB. O kernel do builder era `7.3.6-arch1-2`.
Os pacotes de ferramentas vieram do mesmo snapshot. O preflight
`iso` verificou montagens `tmpfs` e bind em namespace privado como
UID 0. O cache reaproveitou pacotes oficiais de downloads cujos
digests conferiram com os bancos fixados. O pacman verificou os
pacotes e suas assinaturas na transação de build.

A tentativa inicial parou durante os downloads do pacman por
`Operation too slow`. O log está em
`work/los-009/vm/exchange/results/tentativa-download/build.log`.
A partir do plano da transação, o cache recebeu os arquivos ausentes,
com SHA-256 dos pacotes cotejado com os bancos fixados. O repositório
da distribuição continuou com assinatura obrigatória do banco e dos
pacotes. O build começou novamente em um diretório de trabalho novo.

A tentativa seguinte instalou os 652 pacotes do perfil original e
expôs dois erros no hook do mkinitcpio. O perfil herdava `memdisk`
e os hooks `archiso_pxe_*` do releng mesmo com a mídia configurada
para UEFI. Os binários `memdiskfind` e `nbd-client` estavam ausentes.
A tentativa foi interrompida e o log está em
`work/los-009/vm/exchange/results/tentativa-hooks/build.log`.

A revisão corrigida filtra esses hooks ao gerar o perfil, mantém
`archiso` e `archiso_loop_mnt` e retira a dependência explícita do
helper de NFS. O modo `--profile-only` verificou o repositório e a
fonte do Archiso e permitiu conferir a lista de hooks gerada.

Na VM TCG, a primeira tentativa com o SquashFS XZ ficou cinco
minutos na compressão, com 11 min 27 s de CPU agregada e apenas
106 bytes gravados no arquivo intermediário. A execução foi
interrompida nessa etapa. O módulo SquashFS do `linux-zen` da
mídia expõe `zstd_decompress_stream` e `zstd_init_dstream`.
O perfil passou a usar Zstd nível 9, com blocos de 1 MiB.

A primeira montagem retomou a raiz instalada e verificada em
scratch próprio. Antes de retomar o `mkarchiso`, comparei o overlay
e a lista de pacotes dos perfis gerados. A única diferença no
`profiledef.sh` foi a opção de compressão. A reconstrução começou
em outro scratch pelo comando regular `scripts/build-iso`. O
repositório assinado, o snapshot e `SOURCE_DATE_EPOCH=1796347836`
foram mantidos nos dois ensaios.

## Primeira mídia

O arquivo local
`work/los-009/vm/exchange/results/primeira/distro-0.1.0-x86_64.iso`
tem 1.957.957.632 bytes e SHA-256
`35c3eed85daaa4326d2c4acc295fd2e039bb2b39b6d16e05804cfcc945e41e47`.
`sha256sum -c checksums.sha256` conferiu a imagem e o inventário após a
cópia da VM. O inventário de 651 pacotes tem SHA-256
`21126a7134649e89f7ead23462ccae635637385b92f54ba6fac48fc4591e3a8e`.
A lista coincide com a resolução independente do perfil original
depois de retirar `mkinitcpio-nfs-utils`.

O `xorriso` confirmou o rótulo `DISTRO_0_1_0`, a tabela GPT e a
entrada UEFI inicializável no catálogo El Torito. O manifesto embutido
coincidiu com `packages.txt`. A entrada `01-live.conf`, o executável
EFI x86_64, o kernel e o initramfs tiveram cópias coincidentes no ISO
9660 e na partição EFI. A entrada de boot aponta para
`/distro/boot/x86_64/` e usa o UUID derivado do epoch registrado.

A leitura de `airootfs.sfs` com `unsquashfs` confirmou Zstd nível 9,
blocos de 1 MiB e a identidade `IMAGE_ID=distro` e
`IMAGE_VERSION=0.1.0`. `lsinitcpio` leu o initramfs extraído da
ISO e encontrou os hooks `archiso` e `archiso_loop_mnt`. O inventário
registra `linux-zen 7.3.6.zen1-2`, `archinstall 4.5-1`,
`hyprland 0.57.2-2`, `caelestia-shell 2.5.0-3` e
`quickshell-link-os 0.3.2-1`.

O bundle local em `work/los-009/components/local-release-metadata/`
contém `packages.txt`, `sources.json`, `build-info.json`,
`SHA256SUMS`, as assinaturas, a chave pública de desenvolvimento
e `pacman-repo.tar`. `scripts/prepare-release` conferiu o El Torito
e as assinaturas do repositório. `scripts/prepare-release verify
--internal` passou com a imagem e os arquivos do bundle.

## Reconstrução e comparação

A execução completa de `scripts/build-iso` em scratch novo terminou
com código 0. A verificação no host passou depois da cópia da VM.
A segunda ISO está em
`work/los-009/vm/exchange/results/reconstrucao/distro-0.1.0-x86_64.iso`.
Ela tem 1.957.957.632 bytes e SHA-256
`63b0da4fdd22dd9d0ed96a6a08641a40390fbfb39e4287b38924e03d15970d4d`.

`cmp` confirmou os mesmos 651 pacotes na mesma ordem. A inspeção
da segunda imagem confirmou o El Torito UEFI e o SquashFS Zstd. Os
hashes dos executáveis EFI, da partição EFI, do kernel, do initramfs
e das entradas do systemd-boot coincidiram. A inspeção do initramfs
da segunda mídia também passou com os hooks da mídia live.

As imagens diferem byte a byte. A comparação setorial encontrou
4.153 setores de 2.048 bytes com diferenças. O ISO 9660 registrou
horários distintos para arquivos gerados durante a montagem.
Por exemplo, `BOOTx64.EFI` recebeu 01:51 UTC na primeira imagem e
02:20 UTC na reconstrução, embora seu SHA-256 seja idêntico.
O SquashFS e seu arquivo de verificação SHA-512 também diferem.

Na extração dos dois SquashFS, a listagem de caminhos, permissões,
proprietários, tamanhos e datas foi idêntica. A comparação de SHA-256
das 104.334 entradas de arquivos regulares encontrou uma única
diferença de conteúdo. Foi em `/var/cache/ldconfig/aux-cache`, um
cache auxiliar gerado durante a instalação de bibliotecas. O
inventário de pacotes, os executáveis e a configuração da mídia
coincidiram. A comparação fica em
`work/los-009/vm/rootfs-files.sha256.diff`.

| Log | SHA-256 |
| --- | --- |
| `work/los-009/vm/exchange/results/primeira/build.log` | `53354f9f59992e6dda658c3b301d0b280bcb39b48f9996ce4719eb1d4cc9948e` |
| `work/los-009/vm/exchange/results/reconstrucao/build.log` | `91faa105310bf5c1fce270a0c6e238bc83a7ce531ca68db8a2e0e3ae160579e5` |

A primeira imagem é a referência da evidência local porque tem um
bundle verificado e assinado com a chave de desenvolvimento. O
resultado cobre a criação e a inspeção da mídia. A validação do boot
UEFI em VM é a próxima etapa, seguida da instalação e do primeiro
boot pelo disco. [LOS-010](https://github.com/Personed/Link-OS/issues/10)

## Verificações do projeto

`scripts/check` passou na revisão construída, com quatro testes do
repositório, sete testes Rust, formatação, Clippy e build de release.
`python3 scripts/project.py validate`, os 28 testes de
`tests/project`, `node --check site/app.js` e
`python3 scripts/project.py build --offline --output dist` passaram
com o registro da candidata local. A saída em `dist/` é uma prévia
sem sincronização.

## Repetição do build

Prepare um builder descartável conforme [Construção](../BUILD.md). Use
a revisão e o repositório assinado registrados no relatório. Reconstruir
os pacotes antes do segundo ensaio mudaria os bytes e as assinaturas da
entrada local.

```bash
set -e -o pipefail
source ./project.conf
epoch=1796347836
repo="$PWD/work/repo/$DISTRO_ARCH"
for run in primeira reconstrucao; do
    output="$PWD/work/iso-validacao/$run"
    mkdir -p "$output"
    sudo env SOURCE_DATE_EPOCH="$epoch" scripts/build-iso "$repo" "$output" \
        2>&1 | tee "$output/build.log"
    (
        cd "$output"
        sha256sum -- ./*.iso packages.txt > checksums.sha256
        xorriso -indev ./*.iso -pvd_info -report_el_torito plain > iso-layout.txt
    )
done
cmp work/iso-validacao/{primeira,reconstrucao}/packages.txt
```

Preserve as duas saídas e o repositório assinado enquanto comparar os
artefatos. Quando os hashes das imagens divergirem, examine o catálogo
UEFI, os arquivos do ESP, o initramfs e o sistema de arquivos compactado.
Use [a preparação do bundle](../RELEASE.md) com a chave de desenvolvimento
em um ambiente isolado para conferir os metadados e as assinaturas
locais.
