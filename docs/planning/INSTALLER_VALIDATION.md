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

## Instalador corrigido no repositório de desenvolvimento

O commit `7ff344283abf0e89cc9c9c181494e390fb61fc58` separa a revisão
de empacotamento do instalador. O build nativo dos oito pacotes próprios
confirmou `distro-installer 0.1.0-2`, `distroctl 0.1.0-2` e os demais
em `0.1.0-1`.

O repositório de desenvolvimento foi refeito com `distro-installer 0.1.0-2`.
Os outros 19 pacotes e suas assinaturas permaneceram idênticos aos do
repositório anterior. A verificação independente conferiu as assinaturas
dos 20 pacotes e dos dois bancos com a chave pública
`D1E41DF4A9BC1D3180ED5840784C7393255A103C`. O pacote novo tem SHA-256
`e631003384cf7816a9904597bd2f6d20ae84c8bca55c093456ddcf990899c59e`.
Seu `configure.py` e seu perfil coincidiram byte a byte com os arquivos
renderizados. O repositório assinado ficou em
`work/los-011/packaged/components/component-repo.tar`, SHA-256
`83a8c0eb4987f1388b07d828df3c85b856f0a5d434ca7742654a8bc78ca64b74`.

## ISO com o instalador empacotado

O Archiso 92 montou a mídia com a árvore de `7ff3442` e os bancos
oficiais do snapshot de 3 de dezembro de 2026. O builder descartável
usou `SOURCE_DATE_EPOCH=1796347836` e o cache verificado dos pacotes
oficiais em leitura. A ISO tem 1.957.998.592 bytes e SHA-256
`92e1ccebf9d9f125a8e2267bb6eaabf39e18f794072fe19bc2488299f07f332e`.
O manifesto de 651 entradas tem SHA-256
`33f23a54239b1de5d87707d663e457582fe6375af9ecf4a9131ed42705d81ce0`.
A única mudança de versão é o `distro-installer`, de `0.1.0-1` para
`0.1.0-2`.

No host, o `xorriso` conferiu o catálogo UEFI e o `unsquashfs` conferiu
o wrapper, o perfil e o pacote assinado diretamente dentro da ISO.
Esses três arquivos coincidiram com os hashes dos componentes
verificados. O log do build está em
`work/los-011/packaged/builder/full.log` e a conferência da mídia em
`work/los-011/packaged/builder/verify-artifact.log`.

A ISO nova está em armazenamento temporário. Para preservá-la com o
espaço disponível, o ensaio gerou o delta VCDIFF de 797.310 bytes em
`work/los-011/packaged/distro-installer-0.1.0-2.iso.vcdiff`, SHA-256
`b7e6c1bac5ebc1cbe79e125ae393d2d9fa308d6d95b5333a0ed5dc2729bec50f`.
A restauração a partir da ISO de desenvolvimento `2e2a003e…` produziu
em fluxo o mesmo SHA-256 da nova ISO.

```bash
xdelta3 -d -D -R -c -s work/los-011/rebuild/builder/results/distro-0.1.0-x86_64.iso \
  work/los-011/packaged/distro-installer-0.1.0-2.iso.vcdiff | sha256sum
```

### Boot padrão da mídia em VM

Uma VM QEMU TCG com OVMF e 4 GiB iniciou pela entrada UEFI padrão.
O sistema montou o SquashFS, iniciou o NetworkManager e apresentou o
login automático `live` no tty2. A rede de usuário manteve o DHCP da
mídia. O DNS de teste no host encaminhou a consulta ao pool de tempo do
Arch para o servidor SNTP local, e o console confirmou a sincronização.
A captura final confirmou que o `pacman-init` terminou e que o sistema
chegou ao `tuigreet`. O controlador não conseguiu concluir as consultas
no tty2 antes de a interface mudar para o `tuigreet`.

A VM encerrou por ACPI. O QCOW2 anexado em leitura manteve o SHA-256
`d540e67a60a1b940ac9dda21e516b9570e8db916d2fb1a12766d3d67453cc573`.
O console sanitizado ficou em
`work/los-011/packaged/install-vm/run.4MzY9dHc/default-live-observations.log`,
SHA-256 `f916fc2f643638a1c671c328249dd21c5259731c0acc8268666d3bca4aadca21`.

### Instalação com o pacote da mídia

Uma segunda VM OVMF, com 3 GiB e um QCOW2 vazio de 32 GiB, usou a
mesma ISO em leitura. O console serial, a rede de teste e o espelho
fixado serviram para conduzir a instalação. O live confirmou
`distro-installer 0.1.0-2` e usou o wrapper e o perfil do SquashFS,
com os mesmos hashes dos arquivos renderizados. O `--dry-run` validou
o perfil. O QMP e as consultas ao disco confirmaram zero gravações
até a aceitação de `APAGAR /dev/vda`.

O instalador gravou 158 pacotes da base e 436 do desktop, retornou
código 0 e liberou o destino, as montagens do live e o workspace de
credenciais. A inspeção em leitura confirmou GPT, ESP FAT32 de 1 GiB,
`@` e `@home` com `compress=zstd:1`, o locale `pt_BR.UTF-8`, o teclado
`br-abnt2` e o fuso `America/Sao_Paulo`. Conferiu também a conta `wheel`
com acesso por `sudo`, NetworkManager, greetd e timesyncd habilitados,
o kernel e initramfs do `linux-zen`, o binário EFI de fallback e a
entrada do systemd-boot.

O log do Archinstall no destino tinha modo `0600` e 23.567 bytes.
A busca pela senha sintética e pelo hash yescrypt cadastrado deu
resultado negativo. O SHA-256 do log é
`eac3d972873fdd640ce2350802da77871552536f6a1717cdb31e7adf5b220bba`.
O console sanitizado está em
`work/los-011/packaged/install-vm/run.lm5gORLl/console.log`, SHA-256
`8601ba8c97c955e6690072b40f6ce11b6420c4b3e1eb80fa6432854b37a95ab7`.
A VM desligou normalmente. O QCOW2 instalado tem SHA-256
`0eb95d8f18389d133187f494b8db1193a7cda47975bb8f83864250a88dad56f1`,
com zero erros no `qemu-img check` registrado em `disk-check.json`.

### Falha controlada com o pacote da mídia

Uma terceira VM com a mesma ISO e um QCOW2 novo de 32 GiB recebeu
os bancos oficiais fixados. O espelho devolveu HTTP 503 aos pedidos
de pacotes. Após a criação da GPT, o `pacstrap` falhou no download
e o instalador retornou código 1. O teste confirmou a remoção do
destino, das montagens do live e do workspace de credenciais.

O diagnóstico de 19.973 bytes, pertencente ao root e com modo `0600`,
identificou o `pacstrap`. A busca pela senha sintética e por hashes
yescrypt deu resultado negativo. O log tem SHA-256
`36c81550271d131c5828aeca838678b2babb19ca93f3570a3e92e4855cde1e31`.
O console sanitizado está em
`work/los-011/packaged/install-vm/run.MWRS5qqI/console.log`, SHA-256
`7eb7232069efb4ed017c2d97217a0c1d3af93b3d9490a62dc54eec91687190a3`.
A VM desligou normalmente, e o `qemu-img check` conferiu o disco de
falha com zero erros.

## Verificação dos mirrors antes do particionamento

A revisão `distro-installer 0.1.0-3` verifica as dependências da base
e do desktop com os mirrors do Arch configurados no live e o banco
assinado da distro. O pacman resolve a transação com um banco local
vazio e temporário, antes de pedir a senha, montar o destino ou
particionar. A rodada usou um contêiner Arch x86_64 com pacman 7.1.0
e libalpm 16.0.1. Os bancos `core` e `extra` de 3 de dezembro de 2026
conferiram com os hashes de [arch-snapshot.conf](../../manifests/arch-snapshot.conf).
O banco de teste da distro usou metadados gerados dos manifests e das
receitas do checkout e foi assinado com uma chave descartável.

| Cenário | Resultado observado no contêiner |
| --- | --- |
| Snapshot com Qt 6.12.1 e banco da distro assinado | O pacman resolveu as dependências da base e do desktop. |
| Cópia de `extra` com Qt Base, Declarative e Wayland em 6.12.2 | A sincronização anterior, limitada aos bancos oficiais, passou. A nova checagem recusou a transação e mostrou as três dependências de versão exigidas pelo Quickshell. |
| Banco da distro sem o arquivo de assinatura | O pacman recusou a sincronização e o instalador indicou a etapa da falha. |

A regressão automatizada injeta uma recusa do pacman no fluxo de
instalação. Confere a mensagem da dependência, o modo `0700` do diretório
temporário após a falha e a interrupção antes das montagens e das
credenciais. Os cinco testes do instalador passaram com Archinstall
4.5-1 e Python 3.14.10-1, com firmware e dispositivos simulados no teste
do perfil. Os oito testes do repositório também passaram no Arch.

`scripts/build-packages --own-only` gerou os oito pacotes próprios em
contêiner Arch. O pacote `distro-installer-0.1.0-3-any.pkg.tar.zst`
tem SHA-256 `aa0f12e6e06fee6f836ba0939298b5c8ea5659fdb17b9ba0d544181049174fee`.
O `configure.py` extraído do pacote coincidiu byte a byte com o template
renderizado. O log ficou em `work/los-011-preflight/package-build.log`.

O log dos três cenários ficou em `work/los-011-preflight/arch-pacman.log`,
SHA-256 `b50c7ddf23f23e3b3942c7dc9471a275f9db0aaf7b2e5fc93ff99bd09d438516`.
A checagem cobre os bancos disponíveis naquele momento. A validação
de downloads, montagem e escrita da revisão `0.1.0-3` exige novo ensaio
com o pacote embarcado em uma ISO.

## Alfa assinada do Actions

A execução [47443767187](https://github.com/Personed/Link-OS/actions/runs/47443767187)
usou o workflow de `3c19d3d2ffcd83a8f65fb26c08c0bd262a2d9bf8` e
fixou os fontes da imagem em `5ed5844a34958e0255043b486e73029e88669896`.
A tentativa 1 produziu a tag interna `test-los-011-0.1.0-build1`.
O manifesto registra `archinstall 4.5-1` e `distro-installer 0.1.0-3`.

Foram conferidos os SHA-256 publicados pelo Actions para os quatro ZIPs
da ISO, o ZIP de metadados e o ZIP do boot. As partes foram remontadas
após conferência de `ISO_PARTS.sha256`. A ISO resultante tem SHA-256
`5aba53c0b9cf2f3df4f894b83d2ec2f8ad191ee0ca1a609ae8638fb08be1ef31`.
`scripts/prepare-release verify --internal` verificou as assinaturas da
ISO e de `SHA256SUMS`, os checksums, a tag, o commit e o digest do
arquivo do repositório. Os fingerprints esperados vieram do
[job de build](https://github.com/Personed/Link-OS/actions/runs/47443767187/job/145433912410).

| Chave de desenvolvimento | Fingerprint OpenPGP |
| --- | --- |
| Artefatos | `1A4A75AC34D606E5951A44FB09DB471BF5B4FEEC` |
| Repositório pacman | `7AFB168C01B5770D1C79599D487748128205FDBF` |

O [job de boot](https://github.com/Personed/Link-OS/actions/runs/47443767187/job/145436476558)
selecionou a entrada live em OVMF e confirmou `live`, UEFI, ISO9660,
`7.3.6-zen1-2-zen` e `distro-installer 0.1.0-3` com QEMU 8.2.2, 4 GiB
e duas vCPUs. O QCOW2 vazio de 32 GiB manteve seu SHA-256. O endpoint
de pacotes desta alfa foi configurado para a rede local do QEMU.
Os ZIPs da ISO expiram em 11 de dezembro de 2026 a partir de 20h22
(horário de Brasília). Preserve a imagem e o bundle assinado para os
próximos ensaios.

### Instalação da alfa em QEMU

O ensaio local usou a imagem remontada em leitura, Q35 com TCG,
QEMU 8.2.2, OVMF `2024.02-2ubuntu0.10`, 6 GiB, quatro vCPUs
e dois QCOW2 VirtIO vazios de 32 GiB com setores lógicos de 512 bytes.
O console serial de diagnóstico no live configurou o relógio via SNTP
local e apontou o pacman para um espelho de teste do Arch Linux Archive.
Os bancos `core` e `extra` de 3 de dezembro de 2026 coincidiram com
os hashes de [arch-snapshot.conf](../../manifests/arch-snapshot.conf).
O usuário `live` chamou o instalador da mídia via `sudo`.

O live confirmou o pacote `archinstall 4.5-1` e a interface
`archinstall 4.5`. O script e o perfil empacotados coincidiram
com os templates renderizados de `5ed5844`.

| Arquivo na mídia | SHA-256 |
| --- | --- |
| `configure.py` | `757455727642368169d06fd23b363a01ca962c40ccfb9d99b7c9c55ae7552e5d` |
| `user_configuration.json` | `30d55828b60ba9dacc750d7a1e26a6d716377e0f72c3aab1a6dddf05d6bd2eb1` |

O `--dry-run` retornou 0 e validou o layout e o bootloader
com o parser da mídia. A confirmação incorreta `APAGAR /dev/vdz`
foi recusada com código 1 depois da prévia de `/dev/vda`, que mostrou
GPT, ESP FAT32 de 1.024 MiB e os subvolumes `@` e `@home` com
`compress=zstd:1`. Um HTTP 503 nos bancos oficiais gerou código 1
e indicou a falha de sincronização antes do particionamento.
`wipefs --no-act` confirmou que `/dev/vda` continuava sem assinaturas.

Na falha de download, o espelho serviu os bancos e devolveu HTTP 503
aos pedidos de pacotes. Após `APAGAR /dev/vdb`, o instalador criou GPT
no disco de teste. O `pacstrap` falhou com código 1 e o wrapper mostrou
o caminho do diagnóstico. O teste conferiu a liberação do destino,
das montagens temporárias e do workspace de credenciais. O diagnóstico
do Archinstall pertencia ao root, tinha modo `0600`, identificava o
`pacstrap` e passou na busca pela senha sintética e por hashes yescrypt.

Restabelecido o espelho, `APAGAR /dev/vda` iniciou a instalação do zero.
O instalador registrou a transação de 158 pacotes da base e a de
436 pacotes que incluiu `distro-base` e `distro-desktop`. Retornou
código 0 e liberou o destino, as montagens temporárias e o workspace
de credenciais. A primeira inspeção conferiu a GPT, a ESP FAT32
e a partição Btrfs. O kernel recusou a opção de montagem
`nologreplay` do teste. A inspeção seguinte usou `rescue=nologreplay`
em uma VM com o disco anexado em leitura.

A leitura confirmou a ESP FAT32 de 1 GiB, Btrfs em `@` e `@home` com
`compress=zstd:1`, locale `pt_BR.UTF-8`, teclado `br-abnt2` e fuso
`America/Sao_Paulo`. A conta de teste tinha senha yescrypt, pertencia
ao grupo `wheel` e recebeu sua própria regra de `sudo`. O destino tinha
NetworkManager, greetd e timesyncd habilitados, os metapacotes da
distro, o kernel Zen, o initramfs, o executável EFI de fallback e a
entrada do systemd-boot com as opções esperadas. O log privado do
destino tinha modo `0600` e passou na busca pela senha e pelo hash da
conta de teste. O `qemu-img check` conferiu os dois QCOW2 após
o desligamento, sem erros.

O disco manteve o SHA-256
`277da7fc9bc18c5deaf6999e43d573a4bee57b5acd46eb1382a65ab30db20ac4`
antes e depois da inspeção. O QCOW2 do cenário de falha tem SHA-256
`39af4e6316b7c4d1a37a4d0eee95be947e82cb6d5b6a22c421f9183c5e1a49e6`.

| Log sanitizado em `LOS-011-evidencias.zip` | SHA-256 |
| --- | --- |
| `installer-dry.log` | `ef825809d20b15dc33b77d7e04d38ea54af1474c782a47aeb3869223e2da978d` |
| `installer-cancel.log` | `d8431e1f56625d8e46530c9b37b3c86b49b461a12617067ba8abb0283339b52c` |
| `installer-preflight.log` | `50ce914adac31f831403e2295441734ef794ddb4e973c3cb065aae2264fde0cb` |
| `installer-fail.log` | `edfcff162ba7dcb9017c7e8f6621096632732cd87a2778ba37f91d2685aa9132` |
| `archinstall-failure.log` | `14a2aeb299ca4d8b88781b21e7f6484d9010468223190b72573e9320be066bb2` |
| `installer-install.log` | `f2738436db1c774c887bf377152bb3d3440863b808c6566f57508d6bb3ee6a2e` |
| `archinstall-success.log` | `b071d981c5a7d8ae7a643b5896cb55d991dbf8e7770e76a14e3e83e909e0d2fe` |
| `inspecao-destino.log` | `0b1b054ec654d6aa2eb85d1873d7f2d7006017e44772621c63d8173aba440a7f` |

## Critérios pendentes

O aceite permanece pendente para a candidata registrada nas LOS-009 e
LOS-010. Uma nova candidata precisa incorporar a correção do instalador
e ter o próprio SHA-256 acompanhado pelas evidências de build, boot
live e instalação aplicáveis àquela imagem. Preserve a ISO e seu
manifesto em armazenamento acessível aos próximos ensaios. O primeiro
boot pelo disco pertence à LOS-012.
