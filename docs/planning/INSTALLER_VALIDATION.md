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

## Teste de boot da ISO alfa no GitHub Actions

Os jobs `packages` e `iso` da execução `47427778746` concluíram com
`distro-installer 0.1.0-3` e verificaram o bundle assinado. O
`SHA256SUMS` daquela execução identifica a ISO alfa como
`d387a2811cfe07b92ed4bb436b9bf5c26caf43145a0dbd636b4f9656b551794f`.
A revisão do produto usada no build foi
`5ed5844a34958e0255043b486e73029e88669896`.
[Execução do Actions](https://github.com/Personed/Link-OS/actions/runs/47427778746)

O job `live-boot` falhou antes de iniciar o convidado. O ZIP de
diagnóstico tem SHA-256
`dc7a9bd681c36c083b2114e2a6e76d12cb26cfdf4cda9acb17fe994594fc432b`.
O `serial.log` está vazio. O `qemu.log` registra a indisponibilidade
de KVM, a retomada em TCG e `could not load PC BIOS` para
`OVMF_CODE_4M.fd`. O controlador havia encontrado o caminho do socket
QMP, mas o QEMU já estava encerrando quando tentou conectar.

O ensaio local reproduziu o erro de `-bios` em contêiner Ubuntu
24.04.5 com QEMU `8.2.2+ds-0ubuntu1.20` e OVMF `2024.02-2ubuntu0.10`,
as versões do job. O arquivo de código estava presente e o par de
imagens tinha 3.653.632 e 540.672 bytes, total de 4 MiB. O teste passa
o código do firmware em `pflash` somente leitura e cria uma cópia
gravável e descartável das variáveis UEFI para cada execução.

Com a correção, o OVMF iniciou uma ISO sintética com GRUB EFI, em
Q35/TCG, com 4 GiB de RAM e dois vCPUs. O monitor QMP registrou
o estado da VM, capturou a mensagem da mídia de ensaio e encerrou
com código 0. O QCOW2 vazio de 32 GiB manteve o SHA-256
`d540e67a60a1b940ac9dda21e516b9570e8db916d2fb1a12766d3d67453cc573`
e passou em `qemu-img check`. O template das variáveis também
manteve seu hash. Dois testes adicionais verificaram a repetição
após recusa temporária de conexão e a exposição da causa de uma
saída do QEMU antes do boot.

O log `work/los-011-review/uefi-fixture.log` tem SHA-256
`df6e4928a97da4a0ffa9128fa412e2599ba3aeb9fdaa84c89afb13e13338ce69`.
A mídia sintética em `work/los-011-review/firmware.A5Okuvgl/fixture.iso`
tem 22.724.608 bytes e SHA-256
`c24a97fbdc94367951af7a3db81d93280eab1f8198e0974ae2b3fb1727005be4`.

O download do ZIP completo da alfa recebeu HTTP 403 pelo `gh`.
O conector do GitHub recusou o arquivo de 2.081.276.572 bytes por
exceder seu limite de 512 MiB. O ensaio local cobre a inicialização
do firmware e do monitor com uma mídia sintética. O boot da alfa
e a instalação em disco ainda precisam ser testados com a ISO
resultante do workflow.

### Confirmação do console da alfa

A execução posterior à integração do PR #52 verificou a ISO com
`distro-installer 0.1.0-3` e SHA-256
`1ba71487b2161bbec3d071352129a086fb36499edd9fa06b9e58c41f097f2212`.
O OVMF selecionou a entrada UEFI padrão e o console chegou ao login
automático de `live` no tty2 com o kernel `7.3.6-zen1-2-zen`. A captura
registrou inicialização do chaveiro pacman em andamento. As mensagens
do systemd se sobrepuseram às consultas e o OCR apresentou apenas
o cabeçalho de `findmnt`, sem confirmar o filesystem. O check falhou
na leitura do console. O ZIP de diagnóstico tem SHA-256
`7d1a61efb6cdb8030b9a7a7b882d94b59b59bf3f22f60d9bd36aa4fd0ac02077`.
[Execução do Actions](https://github.com/Personed/Link-OS/actions/runs/47433095169)

O controlador usa OCR para localizar o console tty2. Pelo QMP, pede
ao shell live que execute uma sondagem e envie o resultado para um
servidor HTTP temporário no loopback do host, acessível pela rede de
usuário do QEMU em `10.0.2.2`. O relatório contém o usuário, o kernel,
o filesystem de `/run/archiso/bootmnt`, a presença de UEFI e do
marcador do live, e a versão instalada do pacote `distro-installer`.
O check grava esse resultado em `live-probe.txt` e compara o hash do
QCOW2 descartável ao encerrar a VM, inclusive após falha da sondagem.
O roteiro mantém a entrada UEFI padrão e a ISO anexada em leitura.
A sincronização de horário, o bootstrap do chaveiro e a instalação
em disco exigem seus próprios ensaios.

Em QEMU 10.0.13 TCG, um convidado Arch de controle executou a mesma
sondagem pelo tty2. O `curl` leu o script via HTTP 200 e entregou o
relatório via HTTP 204. O relatório confirmou a montagem da mídia
sintética em ISO9660. O check recusou o controle, que usava `root`,
kernel `7.3.6-arch1-2` e boot direto, sem UEFI. O arquivo base do disco
manteve tamanho e data de modificação com `-snapshot`. Em teste
local do protocolo, a sonda aceitou o relatório esperado e recusou
usuário, kernel, filesystem, UEFI ou marcador do live divergentes.
Os logs estão em `work/los-011-review/`.

| Log | SHA-256 |
| --- | --- |
| `live-probe-host.log` | `87615036380b60ff6fa37c5c08623a5b6dcc8cf24099b875da8fcff30e6d5a7a` |
| `live-probe-vm.log` | `4f20179eb23c9956d3861e2799d994b89b31406a2d85bbd222168fffe213e77f` |

### Transporte da ISO alfa

O job `iso` publica `iso-los-011-alpha1-<tentativa>-metadata` com as assinaturas,
as chaves públicas, os manifestos e `ISO_PARTS.sha256`. A imagem é
dividida em partes de até 480 MiB em ZIPs individuais com nomes
`iso-los-011-alpha1-<tentativa>-part-00` a `iso-los-011-alpha1-<tentativa>-part-04`, conforme
o tamanho da imagem. A retenção desses artefatos continua em sete
dias. O limite por parte deixa margem para os metadados ZIP no
download pelo conector do GitHub.

O job de boot baixa os artefatos da tentativa que produziu a ISO, confere o
manifesto das partes e recompõe a imagem em ordem numérica. O
`scripts/prepare-release verify --internal` confere a assinatura da
ISO, o `SHA256SUMS` assinado, a tag, o commit e o digest do arquivo
do pacman antes de iniciar o QEMU. Os fingerprints são propagados
pelo job `iso` e registrados no log dessa execução.

Para reconstituir a imagem para um teste local, extraia os ZIPs da
mesma tentativa em um diretório. Confira o `ISO_PARTS.sha256`, concatene
os arquivos `distro-0.1.0-x86_64.iso.part-*` em ordem numérica e aplique
a [verificação do bundle](../RELEASE.md#verificar-um-bundle-baixado),
com os fingerprints registrados na execução e o modo `--internal`.

O ensaio local executou os trechos Bash da divisão e da remontagem
com um arquivo sintético assinado de 2.147.483.647 bytes. Os cinco
ZIPs de teste usaram armazenamento sem compressão. O maior tinha
503.316.640 bytes. O SHA-256 original e o remontado coincidiram em
`eb57cced5ef9f117543d0d7c6bb77bda0b83ceeb11f87dccbe25eb88e0582add`.
A remontagem recusou partes ausentes, extras ou alteradas. Também
recusou uma parte adulterada com o manifesto de transporte recalculado,
um commit divergente e um fingerprint diferente do esperado. A
seleção dos nomes incluiu somente a tentativa que produziu a ISO.
O log `work/los-011-review/iso-transfer.log` tem SHA-256
`feec4d798c021b6ea9bf9978f3f2c25fd640c751f80bf1cb24210d6d119f053e`.
O ensaio comprovou a remontagem e a verificação local antes do
reteste da alfa no Actions.

### Reteste da alfa após o transporte em partes

A execução `47438582107` publicou quatro partes e os metadados da
ISO com SHA-256
`b1de863838230c3e31f4953730809713bcd9dfb2d082d91cac0b2242ef0224e1`.
Os ZIPs foram baixados e conferidos pelo SHA-256 publicado pelo
Actions. A verificação local do bundle remontado passou nas duas
assinaturas, nos checksums, na tag e no commit `5ed5844a`.
[Execução do Actions](https://github.com/Personed/Link-OS/actions/runs/47438582107)

O QEMU chegou ao menu UEFI, mas a contagem parou em `Boot in 2s`
enquanto o controlador já enviava `Ctrl+Alt+F2`. O teste encerrou
sem chegar à sondagem, e o QCOW2 descartável manteve seu SHA-256.
O ZIP de diagnóstico tem SHA-256
`70825d81739970724214ff4645570be206baf8e76e84fab2845e1920bb56e50b`.
O controlador agora aguarda a entrada live no log serial e a
seleciona com `Enter`. A troca para o tty2 começa após a saída do menu.

Dois retestes locais usaram a ISO remontada em leitura, QEMU 8.2.2,
OVMF `2024.02-2ubuntu0.10`, Q35 com TCG, 4 GiB e dois vCPUs.
Nos dois, o convidado buscou a sondagem com HTTP 200 e devolveu HTTP 204.
O relatório confirmou `live`, UEFI, a montagem `iso9660`, o kernel
`7.3.6-zen1-2-zen` e `distro-installer 0.1.0-3`. O QEMU retornou
código 0 nas duas execuções. Os QCOW2 vazios de 32 GiB mantiveram
o SHA-256 e passaram em `qemu-img check`.

| Log em `work/los-011-review/boot-menu-retest/` | SHA-256 |
| --- | --- |
| `live.log` | `6ce01c4cf17bb1ef202e9b2af47bbd74f82ea83ec9293512350b0b725550c75f` |
| `repeat.log` | `52abc2e25585882708a50f9c0ad50c7050807dfd692d74618bdf52e7f755c84c` |

## Critérios pendentes

O aceite permanece pendente para a candidata registrada nas LOS-009 e
LOS-010. Uma nova candidata precisa incorporar a correção do instalador
e ter o próprio SHA-256 acompanhado pelas evidências de build, boot
live e instalação aplicáveis àquela imagem. Preserve a ISO e seu
manifesto em armazenamento acessível aos próximos ensaios. O primeiro
boot pelo disco pertence à LOS-012.
