# Resolução das entradas do build do Link-OS

Em 3 de dezembro de 2026, a LOS-004 verificou as entradas da edição
x86_64 UEFI sobre o snapshot oficial do Arch Linux Archive de 3 de
dezembro. Os bancos comprimidos de `core` e `extra` corresponderam aos
dois SHA-256 versionados no [manifesto](../../manifests/arch-snapshot.conf).
Nesta rodada, os dois endpoints responderam HTTP 200, e o pacman
sincronizou os bancos no contêiner Arch.
[Issue #4](https://github.com/Personed/Link-OS/issues/4) ·
[Banco core](https://archive.archlinux.org/repos/2026/12/03/core/os/x86_64/core.db) ·
[Banco extra](https://archive.archlinux.org/repos/2026/12/03/extra/os/x86_64/extra.db)

## Resolução oficial

Os bancos contêm 300 registros em `core` e 15.302 em `extra`, com
versões, nomes de arquivo e SHA-256. O cruzamento das 133 entradas diretas
dos manifests, das receitas e das ferramentas de build identificou
pacotes oficiais, provedores virtuais ou receitas locais para todas.
O pacman resolveu, entre outros, os seguintes pacotes:

| Pacote | Versão no snapshot |
| --- | --- |
| Archinstall | `4.5-1` |
| linux-zen | `7.3.6.zen1-2` |
| Hyprland | `0.57.2-2` |
| Quickshell | `0.3.2-1` |
| Qt Base | `6.12.1-1` |
| GCC | `16.2.1+r23+gd564253eb6c8-1` |
| Rust | `1:1.100.1-1` |
| Python | `3.14.10-1` |
| pacman | `7.1.0.r9.g54d9411-4` |
| archlinux-keyring | `20260909-1` |

O pacote binário de Archinstall teve SHA-256
`26add2c1d6a1d7cd5c1a785f9a41ea67315fbd1771f8965e9bb22d5b7b2b67be`,
igual ao publicado em `extra.db`. A assinatura destacada também
correspondeu ao banco e foi verificada com o chaveiro oficial da mesma
data. Os endpoints das assinaturas dos bancos responderam HTTP 404. O
pacman preserva a exigência de assinatura dos pacotes oficiais, e o
build confere os hashes versionados dos bancos.
[Pacote Archinstall](https://archive.archlinux.org/repos/2026/12/03/extra/os/x86_64/archinstall-4.5-1-any.pkg.tar.zst) ·
[Assinatura](https://archive.archlinux.org/repos/2026/12/03/extra/os/x86_64/archinstall-4.5-1-any.pkg.tar.zst.sig)

## Fontes verificadas

Os sete arquivos foram baixados das URLs fixadas pelo projeto, e seus
SHA-256 corresponderam aos valores declarados nas receitas.
As referências Git registram a origem observada dos arquivos.

| Fonte | Revisão Git | SHA-256 do arquivo |
| --- | --- | --- |
| Archiso 92 | `8e3ead17e1e5cfde503534d23be918b8787d3dd3` | `0ed5e2ebf928efc095146df1e30f33eaef2e01f6fbbe6b50a951455f7008e942` |
| libcava 1.0.0 | `f03278ef9e5e7948fb206453d2f02758f8db216c` | `437df0a29e52e555357a06238f4c5cbe6d51b5dd4225700cb7adbb19d8bb9474` |
| python-materialyoucolor 3.0.4 | `4e45f9f66552e2555bd39b6f7d3a145ec8a5624b` | `1c7c7d4e57ac39d05f0aed767e7534e9a845b288807493915c9c478203b4bae1` |
| qt6-m3shapes-git | `32ad9ce328bb77ed349b40a3be10ee9ea610b8ab` | `484e4ee71efe12f0b486532c4352b361b3fcda70ec3b260483d7cd6ef9f3778f` |
| ttf-rubik-vf 2.3.0 | `e337a5f69a9bea30e58d05bd40184d79cc099628` | `084747d015f017e784d5e9673c1f6479ab36100e3fead20573fef3623e438334` |
| Caelestia CLI 1.1.3 | `82265df3665b40184e8bdc2165541e072c5a4971` | `f31447efdd94a18556e338bcf8a38236f34660a56b241657817e6cbe80b067e3` |
| Caelestia Shell 2.5.0 | `d999d4878ee4cec134168e60d913714566a8cfa6` | `6bef9feff9f9c6afeb6fdf0b9bb1cfc3cfd7dff4c2a020e8079d6720975f3b6a` |

## Ensaios de build

O ambiente foi um contêiner Arch Linux x86_64 descartável, a partir da
imagem oficial `archlinux:base-devel` com digest
`sha256:25f10772416c8021a1a6bbdc2598c76b71645cc405335b52c02d13bdf37059a3`.
A configuração de [build](../BUILD.md) foi gerada por
`scripts/arch-snapshot`. O teste de perfil executou o gerador sobre o
releng de Archiso 92 e conferiu os dois servidores resultantes. O
verificador aceitou os bancos baixados por `pacman -Syy` e rejeitou um
banco adulterado e um banco ausente.

Um segundo ensaio do pacman usou a configuração passada ao
`mkarchiso`. A sincronização leu os bancos verificados a partir de
`file://`, e a transferência de Archinstall usou o Archive como
`CacheServer`. O pacman conferiu a integridade e a assinatura, e os
três SHA-256 conferiram novamente.

A receita de `distroctl` foi executada com `makepkg` em Arch, com e sem
um alvo AArch64 e flags x86-64-v3 herdados. A receita corrigida compilou
para `x86_64-unknown-linux-gnu` nas duas execuções. Os binários extraídos
tinham SHA-256 idêntico
`1b883a15f8536b3c98fd86357363b8164a0eeb542196959fa8dc019eb2ef383b`.
O ELF x86-64 executou `--help` no contêiner.

A etapa de assinatura expôs que o `makepkg --packagelist` anunciava
um pacote de símbolos para Rubik, embora a receita só empacote fontes.
As receitas Rubik e Caelestia CLI desativam esse empacotamento de
símbolos, pois entregam arquivos de fonte tipográfica e Python puro.

A identidade da distribuição vem de [project.conf](../../project.conf).
O PKGBUILD de `distroctl`, os pacotes de dados e os campos do perfil
Archiso leem os mesmos valores de nome, ID, arquitetura e versão.

`scripts/build-packages` construiu oito pacotes próprios, seis externos
e quatro pacotes de símbolos. O log de compilação do MaterialYouColor
confirmou `-march=x86-64 -mtune=generic` com `-march=native` no
`makepkg.conf` do contêiner. `scripts/build-repo` assinou os 18 arquivos
e os bancos `.db` e `.files` com a chave de desenvolvimento.
`scripts/build-iso --profile-only` verificou essas assinaturas e gerou
o perfil UEFI. O registro `build.env` do repositório contém a data e os
dois hashes do snapshot.

O artefato local `work/los-004/container/results/component-repo.tar`
teve SHA-256
`aec1ab45860472f8246716a612fa874af62b493616c8b726ed529482ccb9bf5e`.
O log de construção está em `work/los-004/container/build-final.log`.
A consulta anexada a esse log tomou o perfil baseline do upstream.
O ensaio do perfil desktop gerado foi repetido a partir do repositório
assinado e registrado em `work/los-004/container/check-built-final.log`.

No perfil desktop, `pacman -Sp` resolveu 652 pacotes, sendo 181 de
`core`, 457 de `extra` e 14 do repositório `distro`. A lista local
`work/los-004/container/results/iso-package-resolution.txt` registra
repositório, nome, versão, SHA-256 e origem de cada entrada. O
SHA-256 da lista foi
`55e399471755eba958ea505b81e1725057ecc47857211446613bfb45a18af71d`.
A resolução das ferramentas do builder está em `toolchain-resolution.txt`
no mesmo diretório, com SHA-256
`19998b13a648612edb371ac8be1fec1ee6d1f0cb14f0c9a5f805afec46a7fa93`.

O hook de carregamento de módulos registrou a ausência de systemd como
PID 1 no contêiner. O teste de `unshare --mount --propagation private -- true`
recebeu `Operation not permitted`. A produção da ISO fica para LOS-009,
em um executor Arch com namespace de montagem, e a validação de boot
fica para LOS-010.
