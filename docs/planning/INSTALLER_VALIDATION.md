# Validação parcial do instalador em disco virtual

Em 4 de dezembro de 2026, a [LOS-011](https://github.com/Personed/Link-OS/issues/11)
partiu da `main` em `e19705b2698e0be167108395f77798ea095a2d59`. O ensaio
integral está pendente. A ISO `distro-0.1.0-x86_64.iso` identificada na
[LOS-009](ISO_BUILD_VALIDATION.md) e iniciada na [LOS-010](LIVE_BOOT_VALIDATION.md)
tem 1.957.957.632 bytes e SHA-256
`35c3eed85daaa4326d2c4acc295fd2e039bb2b39b6d16e05804cfcc945e41e47`.
As cópias documentadas ficaram no ambiente de build original. A imagem
estava indisponível no workspace atual, nas releases e nos artefatos do
GitHub Actions consultados.

## Archinstall 4.5-1 em contêiner

O teste usou o pacote oficial do snapshot de 3 de dezembro de 2026 com
assinatura verificada, SHA-256
`26add2c1d6a1d7cd5c1a785f9a41ea67315fbd1771f8965e9bb22d5b7b2b67be`
e Python 3.14.10. A descoberta de dispositivos e o estado de firmware
foram simulados. [Pacote oficial](https://archive.archlinux.org/repos/2026/12/03/extra/os/x86_64/archinstall-4.5-1-any.pkg.tar.zst)

O modo guiado salva a configuração antes de validar o bootloader e
pode sair com código zero ao recusá-lo. O wrapper chama o parser e
o validador do Archinstall diretamente e confere os valores do perfil
normalizado antes de permitir a instalação. Para setores lógicos de
512 e 4096 bytes, os testes aceitaram UEFI, recusaram BIOS e detectaram
uma lista de kernels alterada pelo parser. O perfil de teste confirmou
os seguintes valores normalizados.

| Configuração | Valor |
| --- | --- |
| ESP | FAT32 de 1 GiB em `/boot`, com as flags `boot` e `esp` |
| Raiz | Btrfs com `@` em `/` e `@home` em `/home`, ambos com `compress=zstd:1` |
| Boot | systemd-boot e `linux-zen` |
| Sistema | `pt_BR.UTF-8`, teclado `br-abnt2`, fuso `America/Sao_Paulo` e NetworkManager |

Os três testes de `python -m unittest discover -s installer/tests -v`
passaram no contêiner. Uma mensagem de erro sintética também confirmou
que o Archinstall acrescenta ao log e copia seu conteúdo com modo `0600`.

## Seleção e confirmação em QEMU

Em uma VM descartável com QEMU TCG e kernel Arch `7.3.6-arch1-2`, o
wrapper renderizado usou `lsblk` e `wipefs` reais, com entrada de terminal
simulada. O seletor omitiu o disco montado, o disco somente leitura,
o disco com assinatura ext4 e um zram de 8 GiB. Listou os dois discos
VirtIO vazios de 32 GiB, com setores lógicos de 512 e 4096 bytes. O teste
escolheu `/dev/vdc`, conferiu a prévia e cancelou com uma confirmação
incorreta. As duas imagens vazias continuaram com zero blocos alocados
após o desligamento. O log local é
`work/los-011/block-fixtures/guest-verified.log`, SHA-256
`2e37a3641781431aa496b7d7b6e22c82a279ae63e88d86e0154cbe471d3d9f11`.

## Critérios pendentes

Recuperar a ISO registrada, conferir o SHA-256 e executar a instalação
em QEMU com OVMF, rede e um disco vazio descartável. Conferir GPT, ESP,
subvolumes e opções de montagem, além dos arquivos de boot, locale,
conta administrativa, NetworkManager e kernel no destino. Registrar
o resultado real e os diagnósticos sanitizados. Para validar no live
as mudanças deste wrapper, gerar e identificar uma imagem que as
contenha e registrar seu próprio hash. O primeiro boot pelo disco
pertence à LOS-012.
