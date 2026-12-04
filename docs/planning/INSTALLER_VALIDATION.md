# Validação parcial do instalador em disco virtual

Em 4 de dezembro de 2026, a [LOS-011](https://github.com/Personed/Link-OS/issues/11)
partiu da `main` em `e19705b2698e0be167108395f77798ea095a2d59`. O aceite
na candidata registrada está pendente. A ISO `distro-0.1.0-x86_64.iso` identificada na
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

## Reconstrução de desenvolvimento

O ensaio seguinte partiu do commit
`8b56df38369b373419c3e04fd21b51a570952a65`. O build em contêiner Arch
gerou 20 pacotes. A verificação independente aceitou as assinaturas
dos 20 arquivos e dos dois bancos com a chave pública de desenvolvimento
`D1E41DF4A9BC1D3180ED5840784C7393255A103C`. O tar
`work/los-011/rebuild/components/component-repo.tar` tem SHA-256
`175d83e89495cde90b8128dc099c60c8a5fd2ed78691e6cfd99fb513909323aa`.
O instalador empacotado coincidiu byte a byte com o template renderizado.
O teste de compatibilidade do Quickshell passou com Qt 6.12.1.

O builder usou QEMU TCG, Arch Linux com kernel `7.3.6-arch1-2`, Archiso
92 e `SOURCE_DATE_EPOCH=1796347836`. Em uma cópia descartável do checkout,
o build apontou os downloads ao espelho local e configurou a saída em
um volume compartilhado. O espelho serviu os bancos fixados
de 3 de dezembro de 2026, conferiu os SHA-256 e usou HTTPS para buscar
os pacotes ausentes no cache. O pacman conferiu as assinaturas oficiais
e o `scripts/build-iso` verificou as assinaturas do repositório da distro.

A imagem de desenvolvimento em
`work/los-011/rebuild/builder/results/distro-0.1.0-x86_64.iso` tem
1.957.998.592 bytes e SHA-256
`2e2a003e89ba81b4629ccedc67b48465d9e0457c49d879b062653b078ba5418b`.
O manifesto de 651 pacotes tem SHA-256
`21126a7134649e89f7ead23462ccae635637385b92f54ba6fac48fc4591e3a8e`,
igual ao inventário da LOS-009. Ele registra `archinstall 4.5-1`,
`distro-installer 0.1.0-1`, `linux-zen 7.3.6.zen1-2`,
`caelestia-shell 2.5.0-3` e `quickshell-link-os 0.3.2-1`.
O `xorriso` confirmou no host o rótulo `DISTRO_0_1_0`, a tabela GPT
e a entrada UEFI inicializável no catálogo El Torito.

## Preparação da VM de instalação

A VM OVMF iniciou a imagem de desenvolvimento e conferiu os hashes de
`configure.py` e `user_configuration.json` na mídia. O ensaio usou o
console serial de depuração com `multi-user.target`. Nessa configuração,
`systemd-firstboot` e a espera pela sincronização mantiveram
NetworkManager e D-Bus na fila de inicialização. A sessão de teste
atribuiu temporariamente o endereço da rede virtual, sincronizou com o
relógio do host e interrompeu o `systemd-firstboot` do live para liberar
os demais serviços. A configuração de rede e horário foi aplicada à
sessão descartável, com a ISO anexada em leitura.

O instalador empacotado verificou o banco assinado da distro e listou
somente `/dev/vda`, um QCOW2 de 32 GiB. O `--dry-run` aceitou o perfil
com `pt_BR.UTF-8`, teclado `br-abnt2` e fuso `America/Sao_Paulo`.
Na tentativa com confirmação incorreta, a prévia mostrou GPT, a ESP
FAT32 de 1.024 MiB em `/boot` e os subvolumes `@` e `@home` com
`compress=zstd:1`. As consultas ao QMP registraram zero bytes escritos
no disco durante o `--dry-run` e o cancelamento. `lsblk` e `wipefs`
confirmaram que o disco continuava sem partições ou assinaturas.

## Instalação e correção da desmontagem

A confirmação exata de `/dev/vda` iniciou a instalação real. O Archinstall
gravou a base de 158 pacotes e o wrapper concluiu a transação de 436
pacotes do desktop. A mídia encerrou o comando com código 1 porque
`umount --recursive /mnt/distro-install` encontrou o volume ocupado.
A inspeção do ponto de montagem identificou o `gpg-agent` do chaveiro
`/mnt/distro-install/etc/pacman.d/gnupg` como o processo responsável.

O commit `5a1a733ef6de73efcda17910bbb510956cb39b04` encerra os agentes
desse chaveiro antes da desmontagem e preserva o diagnóstico privado
quando a limpeza falha. O wrapper renderizado com a correção tem SHA-256
`4844482ea94d75f2e9495e10f1e90887880a8a2eb8e96b519fa3455aa5711d34`.
Executada no ponto de montagem que estava ocupado, a rotina corrigida
desmontou o disco normalmente. A comparação dos PIDs confirmou que o
agente da mídia live seguiu ativo.

O disco da primeira instalação foi inspecionado em leitura, com replay
do log Btrfs desativado. Foram verificados GPT, ESP FAT32 de 1 GiB,
`@` e `@home` com `compress=zstd:1` no `fstab`, locale `pt_BR.UTF-8`,
teclado `br-abnt2` e fuso `America/Sao_Paulo`. A conta de teste pertencia
ao grupo `wheel`, tinha permissão `sudo` e usava yescrypt. A inspeção
confirmou NetworkManager, greetd e timesyncd habilitados, os metapacotes
da distro, o kernel e o initramfs, o binário EFI de fallback e a entrada
do systemd-boot com `rootflags=subvol=@,compress=zstd:1` e `zswap.enabled=0`.
O log privado do destino tinha modo `0600` e a busca pelo hash de senha
armazenado deu resultado negativo.

O console da primeira execução está em
`work/los-011/rebuild/install-vm/run.qN4xFJGS/console.log`, SHA-256
`bf0843c0bbc9f8ffcad24fef993fd878e1ca854ce0b4ea28c8c18ac72d1b7017`.
A inspeção em leitura está em
`work/los-011/rebuild/install-vm/positive-target-inspection.log`, SHA-256
`b57fe97132c5ff10127d23adeec0d2553cc440f1a5fdc912aa752b45a0e07732`.
Após o desligamento da VM, o QCOW2 instalado da primeira execução
teve SHA-256 `a0052a42ff555159558cc6f76428c7fa658d496a6b52d37ac00ce9afe58194a0`.
O `qemu-img check` confirmou zero erros na imagem.

## Repetição com o wrapper corrigido

Uma VM OVMF nova recebeu a mesma ISO em leitura e um QCOW2 vazio de
32 GiB. O teste conferiu o wrapper empacotado e montou em leitura o
arquivo renderizado do commit `5a1a733` sobre aquele caminho em RAM.
O perfil, a ISO, o repositório assinado e as verificações de assinatura
foram usados na instalação. A preparação do console serial repetiu os
ajustes de rede, horário e `systemd-firstboot` do live.

O `--dry-run` e o cancelamento com destino incorreto repetiram a
verificação de zero gravações. A confirmação exata iniciou a instalação
do zero. Desta vez `distro-install` retornou código 0 e liberou a
montagem do destino, as montagens temporárias do live e o workspace de
credenciais. A inspeção independente repetiu as verificações de disco,
conta, locale, rede e boot em leitura. O log privado do destino tinha
23.567 bytes e modo `0600`. O teste confirmou a ausência da senha
sintética e do hash armazenado. O SHA-256 desse log é
`e615fa83690ee9d7477479cc470444f6c7703ebf5ea0cc943febc64a429d8c12`.
A VM desligou normalmente.

O console sanitizado está em
`work/los-011/rebuild/install-vm/run.3nfnZT9b/console.log`, SHA-256
`447831b8f822dc4f45b691b6b63142448887772c9fe3bdc38b1d606594792c6e`.
O QCOW2 do reteste foi criado em armazenamento temporário. Após o
desligamento, seu SHA-256 foi
`a9f6ed5d6ac3dd1227f0c99483f25e1b50cd4b551bbc9806a24302d764d290ba`,
com zero erros em `qemu-img check`. Os checksums e os metadados estão
no mesmo diretório do console.

## Falha controlada do pacstrap

Em outro disco descartável, o wrapper corrigido foi montado sobre seu
arquivo no live usando `/run`. O espelho da VM serviu os mesmos bancos
oficiais fixados e respondeu HTTP 503 às requisições de pacotes. A
confirmação exata permitiu criar GPT. O pacstrap falhou durante o
download e o wrapper saiu com código 1. O volume, as montagens do live
e o workspace temporário foram liberados, e o caminho do diagnóstico
foi exibido.

A inspeção confirmou um log de 19.973 bytes, pertencente ao root, com
modo `0600`, identificação do pacstrap e ausência de hash yescrypt.
O SHA-256 do log é
`69d42e305fd9a4e4f4241a946e0eb7988b537914e5731c3d62f2cd8d73e888b7`.
O console sanitizado ficou em
`work/los-011/rebuild/install-vm/run.rqiAmLeL/console.log`.

Em uma segunda VM descartável, o teste repetiu o HTTP 503 e conferiu,
além dos controles anteriores, que o log privado omitia a senha sintética
usada naquela tentativa. O log tinha 19.973 bytes, SHA-256
`90d3a56d8d5b168ab56873b63e59aa23e45547f70709123bb7fc50aeea84d3d3`.
O console sanitizado ficou em `work/los-011/rebuild/install-vm/run.t2DYHQWN/console.log`,
SHA-256 `6c6b108fb9c40c17c5c4d98229a61985a83f3ce9b77611e40638242b4b6645eb`.
O disco de falha foi preservado após o desligamento normal.

## Critérios pendentes

O aceite permanece pendente para a candidata registrada nas LOS-009 e
LOS-010. Uma nova candidata precisa incorporar a correção do instalador
e ter o próprio SHA-256 acompanhado pelas evidências aplicáveis àquela
imagem. O primeiro boot pelo disco pertence à LOS-012.
