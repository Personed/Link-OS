# Revalidação da LOS-011 com a ISO de desenvolvimento atual

A ISO registrada das LOS-009 e LOS-010, SHA-256
`35c3eed85daaa4326d2c4acc295fd2e039bb2b39b6d16e05804cfcc945e41e47`, ficou no
ambiente de build original. O workspace atual e os artefatos do GitHub
consultados não contêm essa mídia. A alfa assinada do [ensaio
anterior](INSTALLER_VALIDATION.md) tem outro digest e inclui o instalador
0.1.0-3. [LOS-011](https://github.com/Personed/Link-OS/issues/11) · [Registro
do primeiro build](https://github.com/Personed/Link-OS/pull/47)

## Mídia construída

A imagem `distro-0.1.0-x86_64.iso` foi gerada a partir de
`a3cad42aafc31cdbce3809ccd019e465d79eed93`. Tem 1.957.933.056 bytes e SHA-256
`2d3738c331308289b307d9cb06d1d4101eb6f2126a1d8460bc547ed8f1ff4928`. O catálogo
El Torito tem uma entrada UEFI inicializável. O manifesto `packages.txt` tem
SHA-256 `4ba50a114eab153ea98da98d7393e2c51e644ccc488d45a4cafd38fd505b66a4` e
coincide byte a byte com o arquivo embarcado. Os 651 pares de nome e versão
coincidem com o plano resolvido pelo pacman. A mídia inclui `archinstall
4.5-1`, `distro-installer 0.1.0-5` e `linux-zen 7.3.6.zen1-2`.

O builder usou Arch Cloud `20261201.633489` com QEMU 10.0.13, TCG, Q35, OVMF,
quatro vCPUs, 6.656 MiB de RAM e um overlay de 25 GiB. `scripts/build-iso`
rodou em namespace de montagem privado com `SOURCE_DATE_EPOCH=1796438556`. O
builder verificou os hashes de `core.db` e `extra.db` do snapshot de 3 de
dezembro de 2026, a fonte do Archiso 92 e o repositório local de
desenvolvimento. A adaptação temporária do mirror apontou os downloads para um
cache 9p e preservou os bancos e as assinaturas. [Snapshot
Arch](https://archive.archlinux.org/repos/2026/12/03/)

O repositório combinou os oito pacotes próprios construídos na LOS-041 e os
doze arquivos externos e de símbolos da alfa assinada. Os arquivos
reaproveitados coincidiram byte a byte com os originais verificados. Os 20
pacotes e os dois bancos do conjunto foram verificados com a chave de
desenvolvimento `C86808F1BD8134E6DEDA7C97C91818155F341CC8`. Os arquivos de
empacotamento, manifests e scripts são idênticos aos da revisão `78ef2e2` que
gerou os pacotes da LOS-041. [Relatório da
LOS-041](GRAPHICS_PROFILE_VALIDATION.md) · [Origem dos arquivos
externos](https://github.com/Personed/Link-OS/actions/runs/47443767187)

O mkinitcpio gerou o initramfs e o Archiso configurou o systemd-boot em uma
partição FAT UEFI. A geração do manifesto consultou a raiz live antes de o
chaveiro do runtime existir e registrou a mensagem `keyring is not writable`. A
comparação do manifesto com o plano do pacman confirmou o inventário completo.
O log também registrou os avisos de firmware de alguns controladores e a
alternativa `cp` quando `pv` estava indisponível.

## Assinatura do bundle local

`scripts/prepare-release prepare` gerou o bundle de desenvolvimento
`dev-los-011-a3cad42`. A verificação com `scripts/prepare-release verify
--internal` conferiu o catálogo UEFI, os arquivos assinados, o inventário, o
repositório pacman e a proveniência para o commit completo. A chave de
assinatura dos artefatos tem o fingerprint
`32AF4E9679E2C4A69108E1897D67FA305C0778B9`. O identificador do bundle é local,
e a verificação usou as chaves de desenvolvimento.

| Arquivo no workspace | SHA-256 |
| --- | --- |
| `work/los-011-iso/share/jobs/build.log` | `6a86c33079ee073348e5d70bb5b11d5a10a7b2db66fe27d69a491e89a3fa9b91` |
| `work/los-011-iso/share/results/iso-build-tools.txt` | `49e9000fe3801cc6d28c3f1cc8dabd197a100e9c05d070f68cadcc4ef719e857` |
| `work/los-011-iso/share/results/iso-layout.txt` | `6c7a76fd7a276c68cba724c3159867f5489d92fb69a5b1e1bdc46651b0d98bc3` |

## Ambiente do ensaio de instalação

QEMU 10.0.13 com Q35, TCG e OVMF iniciou a ISO por UEFI, com 6 GiB de RAM,
quatro vCPUs, GPU VirtIO `1af4:1050` e três discos virtuais QCOW2 de 32 GiB
com setores lógicos de 512 bytes. A VM montou a mídia ISO9660 em leitura e
carregou o kernel `7.3.6-zen1-2-zen`.

Para automatizar os cenários no console serial, o ensaio selecionou
`multi-user.target` e direcionou o shell de diagnóstico para `ttyS0`. O
primeiro ensaio de diagnóstico que sincronizou o relógio ficou aguardando o
chaveiro. `systemctl list-jobs` mostrou o `systemd-firstboot` interativo
mantendo `sysinit.target` e `pacman-init.service` na fila mesmo após a
sincronização. O parâmetro `systemd.condition_first_boot=0` controla essa
condição no boot de diagnóstico. Este ensaio cobre o instalador no live por
UEFI. O boot gráfico padrão e a matriz de memória pertencem à LOS-010.

A rede virtual usou configuração IPv4 temporária. A VM sincronizou por SNTP
com o host e conferiu os dois bancos oficiais pelo SHA-256 fixado no snapshot
do projeto. O mirror local serviu os arquivos do snapshot e permitiu induzir
falhas HTTP controladas. Os ajustes da sessão ocorreram na camada gravável do
live, com a ISO de desenvolvimento anexada em leitura.

Com o `pacman-init` ativo, o live confirmou `NTPSynchronized=yes`, o pacote
`distro-installer 0.1.0-5`, o pacote `archinstall 4.5-1` e a interface
`archinstall 4.5`. Os dois arquivos empacotados coincidiram com a renderização
dos templates do commit do build.

| Arquivo sob `/usr/lib/distro/installer/` | SHA-256 |
| --- | --- |
| `configure.py` | `fe1090ba4462ae221c4c0cea22c1bf6dc2009cad6d035afa0546a0e48e7d58ca` |
| `user_configuration.json` | `30d55828b60ba9dacc750d7a1e26a6d716377e0f72c3aab1a6dddf05d6bd2eb1` |

## Seleção e confirmação do destino

O usuário `live` chamou `sudo /usr/bin/distro-install`. A mídia verificou
a assinatura do banco da distro e ofereceu somente os discos vazios
`/dev/vda` e `/dev/vdc`. O instalador recusou `/dev/vdb`, que continha um
sistema Ext4 com um arquivo de controle. A seleção automática de gráficos
indicou `virtio`, `vulkan-icd-loader` e `vulkan-virtio`.

O `--dry-run` retornou 0 após validar o perfil e o bootloader com o
Archinstall da mídia. A prévia de instalação apresentou o destino `/dev/vda`,
GPT, ESP FAT32 de 1.024 MiB e os subvolumes Btrfs `@` e `@home` com
`compress=zstd:1`. A confirmação incorreta `APAGAR /dev/vdz` e o HTTP 503
dos bancos oficiais retornaram 1, com mensagens de cancelamento e de falha
nos mirrors antes do particionamento. `wipefs --no-act` confirmou que o
destino continuava sem assinaturas. Os três cenários registraram zero bytes
escritos nos três discos, medidos com `query-blockstats` do QEMU.

## Falha após o particionamento

Na execução com `APAGAR /dev/vdc`, o mirror devolveu HTTP 200 para os bancos
oficiais e HTTP 503 para os arquivos de pacotes. O Archinstall criou as
partições no disco escolhido e o `pacstrap` falhou com código 1. O instalador
identificou o risco de uma instalação parcial em `/dev/vdc`, indicou o uso de
um novo disco vazio e mostrou o caminho do diagnóstico. O QEMU registrou
13.940.224 bytes de escrita nesse disco e zero nos discos `/dev/vda` e
`/dev/vdb` nessa etapa.

Após a falha, o instalador liberou o destino, as montagens temporárias e o
diretório de trabalho. O diagnóstico com `pacstrap` tinha modo `0600` e
pertencia ao root. As buscas pela senha sintética e por hashes yescrypt no
log retornaram vazias.

## Instalação em disco vazio

Com o mirror restabelecido, o instalador recebeu `APAGAR /dev/vda` e
entregou ao Archinstall um perfil `guided` 4.5. O perfil sanitizado registra
esse destino, a ESP FAT32 de 1.024 MiB em `/boot`, a partição Btrfs de
31.742 MiB, `@` em `/` e `@home` em `/home`. O perfil seleciona systemd-boot,
`linux-zen`, NetworkManager, NTP, `pt_BR.UTF-8`, `br-abnt2` e
`America/Sao_Paulo`.

Na primeira tentativa, os 158 pacotes da base foram instalados e o
initramfs foi gerado. O cache local devolveu HTTP 404 para `efibootmgr 18-4`
e `efivar 39-2`, usados na etapa do systemd-boot. O instalador retornou 1,
identificou `/dev/vda` como parcialmente instalado e indicou o diagnóstico.
O espelho de teste recebeu os dois arquivos e as respectivas assinaturas
do cache do builder. Os SHA-256 coincidiram com `core.db` do snapshot
fixado. A repetição começou com a mesma mídia e um QCOW2 vazio novo.

Na repetição, o mirror retornou HTTP 200 para os dois pacotes e suas
assinaturas. O Archinstall passou pela etapa do bootloader e o wrapper
iniciou a transação de 436 pacotes da distro. O perfil sanitizado da
repetição coincidiu com o da primeira tentativa, descontados os
identificadores gerados para as duas partições.

O instalador retornou 0 e liberou as montagens temporárias e o diretório
de trabalho. A inspeção colocou o dispositivo em modo somente leitura e
montou a raiz Btrfs com `rescue=nologreplay` e a ESP em leitura. O destino
apresentou GPT, ESP FAT32 de 1.073.741.824 bytes e `@` e `@home` com
`compress=zstd:1` no `fstab`. O usuário `losvm` tinha senha yescrypt,
pertencia a `wheel` e tinha sua própria regra de `sudo`. A inspeção confirmou
o locale, o teclado, o fuso e as unidades `NetworkManager`, `greetd` e
`systemd-timesyncd` habilitadas.

A ESP continha `vmlinuz-linux-zen`, `initramfs-linux-zen.img`, o executável
de fallback `EFI/BOOT/BOOTX64.EFI` e a entrada do systemd-boot com
`rootflags=subvol=@,compress=zstd:1` e `zswap.enabled=0`. O destino tinha
`distro-base`, `distro-desktop` e `vulkan-virtio` e o repositório da distro
exigia assinaturas confiáveis. `lib32-mesa` estava ausente na instalação
padrão. O log do Archinstall no destino pertencia ao root e tinha modo
`0600`. A busca pela senha sintética e por hashes yescrypt retornou vazia.

O contador do disco de instalação registrou 4.344.091.136 bytes escritos
ao sair do instalador e o mesmo valor após a inspeção. Os outros dois
discos registraram zero bytes escritos durante a repetição, e o arquivo
de controle em Ext4 manteve o conteúdo esperado.

A VM desligou normalmente. `qemu-img check` aprovou os três QCOW2 e a ISO
manteve seu SHA-256. O disco instalado tem SHA-256
`0fb3a4dd3d7c24e20cbdbc196130ac4f92460c965d886c3a32e5d42bd9c03f06`.

## Arquivos e verificações

O workspace preserva a mídia em `work/los-011-iso/share/results/`, o bundle
assinado em `work/los-011-lab/bundle/` e as evidências em
`work/los-011-lab/LOS-011-evidencias.zip`. O ZIP contém o console, os logs
do Archinstall, os perfis sanitizados, a configuração do QEMU e os
contadores de disco. Os 37 arquivos listados em `SHA256SUMS` passaram pela
verificação do ZIP e de seus hashes.

| Arquivo | SHA-256 |
| --- | --- |
| `LOS-011-evidencias.zip` | `cd57488e34e60f9ea80949bfe37d7c70b1f323f4c31a10421f6078ec2e59cc21` |
| `vm/serial.log` | `2bb718b0a748d58b97837f8be2872809b1acccbb6684691ca6b68fa81e28c91d` |
| `vm/profile.json` | `f4b0a9ffdf3a1dd34cb7d7bd124afff72e86dc61cdf6d05e66b852449b7d3a9d` |
| `vm/archinstall-installed.log` | `77c0c39d33a56f8f6dec30e9d67dcdbec87558ecb3629234f8f3e781ce420b61` |
| `vm/falhas/archinstall-failure.log` | `25d3329c01e6678c570cac9867c23aea15a1f65eef9d19a9d5141552f1d335d6` |

`scripts/check` passou no host Debian com o teste que exige o módulo
Archinstall pulado. O Archinstall empacotado foi exercitado na VM. O
catálogo passou em `scripts/project.py validate`, nos 28 testes de
`tests/project`, em `node --check site/app.js` e em `scripts/project.py
sync --dry-run`. A prévia gerada com `scripts/project.py build --offline`
registrou `sync.status=unavailable` em `work/los-011-lab/painel/`.

## Escopo da evidência

O ensaio comprova a instalação em VM para a ISO `2d3738c3…`. O registro de
aceite da LOS-011 continua pendente para a candidata `35c3eed8…`. Para
qualificar a nova mídia, preserve a ISO e o manifesto, registre sua
identidade na LOS-009 e execute a matriz de boot live da LOS-010 com esse
digest. A LOS-012 cobre o primeiro boot pelo disco instalado.
