# Compatibilidade da pilha do desktop

A LOS-007 verifica a composição Hyprland, Caelestia, Quickshell e Qt
necessária ao marco M1. A lista oficial vem dos bancos `core` e `extra`
do Arch Linux Archive de 3 de dezembro de 2026. As receitas externas
foram conferidas na ordem do manifesto. Cada receita usa um arquivo de
release ou de commit fixado por SHA-256. Os hashes das fontes e dos
bancos estão registrados no relatório de entradas.
[Issue #7](https://github.com/Personed/Link-OS/issues/7) ·
[Entradas do build](BUILD_INPUTS_VALIDATION.md#fontes-verificadas) ·
[Manifesto externo](../../manifests/external-packages.txt)

## Fontes da composição

| Componente | Release ou revisão upstream |
| --- | --- |
| Hyprland | `v0.57.2`, commit `11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947` |
| Quickshell | `v0.3.2`, commit `4f508be500dea6e5732cc3d50382a0048b17e7b1` |
| Qt Base | `v6.12.1`, commit `5af1a37e31a869cd6eb8a73d82e2c71a450e6634` |
| Caelestia Shell | `v2.5.0`, commit `d999d4878ee4cec134168e60d913714566a8cfa6` |
| Caelestia CLI | `v1.1.3`, commit `82265df3665b40184e8bdc2165541e072c5a4971` |
| libcava | `1.0.0`, commit `f03278ef9e5e7948fb206453d2f02758f8db216c` |
| MaterialYouColor | `v3.0.4`, commit `4e45f9f66552e2555bd39b6f7d3a145ec8a5624b` |
| M3Shapes | Commit `32ad9ce328bb77ed349b40a3be10ee9ea610b8ab` |
| Rubik | Commit `e337a5f69a9bea30e58d05bd40184d79cc099628` |

O flake do Caelestia declara o mesmo commit de M3Shapes usado pela
receita. Também declara a revisão de Quickshell `2d3b3e9c70ef380dff751b61d334dc88df016c29`,
que está contida na release `v0.3.2` distribuída pelo Archive.
[Flake do Caelestia](https://github.com/caelestia-dots/shell/blob/v2.5.0/flake.lock) ·
[Comparação do Quickshell](https://github.com/quickshell-mirror/quickshell/compare/2d3b3e9c70ef380dff751b61d334dc88df016c29...v0.3.2) ·
[Empacotamento Arch do Hyprland](https://gitlab.archlinux.org/archlinux/packaging/packages/hyprland/-/tree/0.57.2-2) ·
[Empacotamento Arch do Quickshell](https://gitlab.archlinux.org/archlinux/packaging/packages/quickshell/-/tree/0.3.2-1)

## Build inicial de componentes

O checkout construído foi `f286a9e848f5628a38929d9a1bef62b05c83e706`.
O builder e o destino de instalação partiram de contêineres distintos da
imagem oficial `archlinux:base` x86_64, digest
`sha256:5d5afbcdeaddc1d57f4ac5dcd65d71d9f4d68469aec2e5398ca9d1406548abc8`,
em Docker 29.9.2 rootless. O builder instalou `base-devel` e usou UID
1000 para o empacotamento. Os hashes dos bancos passaram no preflight.
[Commit avaliado](https://github.com/Personed/Link-OS/commit/f286a9e848f5628a38929d9a1bef62b05c83e706) ·
[Snapshot Arch](https://archive.archlinux.org/repos/2026/12/03/)

O `scripts/build-packages` verificou os seis SHA-256 das fontes externas
e produziu seis pacotes externos, oito próprios e quatro de símbolos.
O `scripts/build-repo` assinou os 18 pacotes e os bancos `.db` e
`.files` com a chave de desenvolvimento
`95AAFA129E3D6FEB97C1E34D6125A76B01BBCC9A`. O hook de carregamento de
módulos registrou a ausência de systemd como PID 1 no contêiner. A
compilação e a assinatura terminaram com código 0.

O artefato local `work/los-007/initial/componentes-assinados.tar` tem
50.524.160 bytes e SHA-256
`bd07d17d1a33efbcd647287943187857251aed1e8b71494f1fc238e1e2eabba5`.
Ele contém o repositório assinado, `build.env`, os arquivos `.SRCINFO`
e `source-info.json`. O log de build e os hashes por componente estão
em `work/los-007/builder-final.log` e
`work/los-007/initial/componentes.sha256`.

## Instalação inicial em Arch descartável

O pacman instalou `distro-desktop` a partir do repositório de teste
em `file://`, com `SigLevel = Required TrustedOnly`. O destino ficou
com 592 pacotes. `pacman -Dk` confirmou a consistência do banco e
`pacman -Qkk` verificou 889 entradas de `distro-desktop-config` e dos
seis pacotes externos, com zero alterações. O manifesto completo e o
log estão em `work/los-007/initial/installed-packages.txt` e
`work/los-007/initial/target-install.log`.

| Pacote | Versão instalada |
| --- | --- |
| Hyprland / Aquamarine | `0.57.2-2` / `0.16.0-1` |
| Quickshell | `0.3.2-1` |
| Qt Base, Declarative, Wayland e Multimedia | `6.12.1-1` |
| Caelestia Shell / CLI | `2.5.0-2` / `1.1.3-1` |
| libcava / MaterialYouColor | `1.0.0-2` / `3.0.4-2` |
| M3Shapes / Rubik | `r20260828.32ad9ce-2` / `2.3.0-3` |
| UWSM / Mesa | `0.27.2-1` / `1:26.3.1-3` |

## Divergência de ABI e correção

A sessão inicial carregou a configuração do Caelestia e respondeu ao
IPC de teste. A checagem `qs --private-check-compat` retornou 1. A
versão detalhada mostrou `Qt: 6.12.1 (built against 6.12.0)`, tanto
no contêiner quanto na VM. A saída está em
`work/los-007/component-runtime.log` e
`work/los-007/initial/vm-session.log`.

A receita `quickshell-link-os` recompila a release `v0.3.2` com a
fonte fixada por SHA-256 `f14115a73c9fff6aa6399f924b632e88c3ce2cead2657f814a7825341f35baad`.
Ela fixa Qt Base, Declarative e Wayland na versão usada para compilar
as APIs privadas. A checagem `--private-check-compat` é executada sobre
o executável recém instalado em `pkgdir`. O pacote
publica a capacidade `quickshell=0.3.2` e entra em conflito com a
instalação simultânea do Quickshell oficial, pois ambos fornecem os
mesmos executáveis. `caelestia-shell 2.5.0-3` depende explicitamente
do novo pacote.

No build da revisão `a3957d5b20e407166895bdc0e72f229198e303fc`, o
Quickshell registrou a revisão upstream `4f508be500dea6e5732cc3d50382a0048b17e7b1`
e informou `Qt: 6.12.1 (built against 6.12.1)`. A checagem de ABI
terminou com código 0. O hash do PKGBUILD gravado em `.BUILDINFO`
conferiu com a receita versionada.

O instalador atual usa os mirrors rolling do Arch no destino. Se o Qt
nesses mirrors já tiver avançado, a transação que instala o desktop
pode falhar depois do particionamento. A validação da instalação em
disco precisa confirmar a disponibilidade da composição da mídia
antes da escrita. Na atualização do destino, publique os pacotes
reconstruídos para a nova ABI junto com a mudança do Qt.
[LOS-011](https://github.com/Personed/Link-OS/issues/11) ·
[LOS-020](https://github.com/Personed/Link-OS/issues/20)

## Instalação do conjunto corrigido

O build corrigido produziu sete pacotes externos, oito próprios e cinco
de símbolos. O repositório com os 20 pacotes, bancos assinados e
manifests está em `work/los-007/componentes-assinados.tar`, com
123.289.600 bytes e SHA-256
`9fdc3aa8bc7883265c19d1c31b156798750529a2d76031f2003863a980f47c91`.
O log do build está em `work/los-007/builder-fixed.log`.

Com o banco de pacotes instalados vazio, `pacman -Sp` resolveu 574
pacotes e escolheu `distro/quickshell-link-os 0.3.2-1` para
`distro-desktop`. Na atualização do destino de teste, o pacman
removeu o Quickshell oficial após a confirmação da substituição,
instalou `quickshell-link-os` e atualizou o Caelestia Shell de
`2.5.0-2` para `2.5.0-3`. O destino voltou a informar Qt 6.12.1 no
build e em execução. `pacman -Dk` passou e `pacman -Qkk` conferiu
1.012 entradas dos oito pacotes selecionados sem alterações. O
manifesto, a resolução limpa e a transação estão em
`work/los-007/installed-packages.txt`, `clean-resolution.txt` e
`target-install.log` no mesmo diretório.

`scripts/build-iso --profile-only` verificou o arquivo do Archiso 92, os
20 pacotes e os bancos assinados. O perfil gerado inclui `distro-desktop`
e `distro-installer` e aponta para o snapshot conferido e o
repositório local com assinatura obrigatória. O log está em
`work/los-007/iso-profile-final.log`. A construção da imagem pertence
à [LOS-009](https://github.com/Personed/Link-OS/issues/9).

## Sessão gráfica em VM

O ensaio iniciou o sistema Arch preparado pelo pacman em um disco
ext4 descartável de 10 GiB. A VM usou QEMU 10.0.13 em TCG, duas vCPUs,
4 GiB de RAM, `virtio-vga-gl` com renderização por software e rede
desativada. O QEMU carregou diretamente o kernel Arch
`7.3.6-arch1-2` e o initramfs. O greetd iniciou a conta descartável
pelo comando empacotado `/usr/bin/distro-session`, que usa UWSM e
a configuração Lua da distribuição. O login automático foi
configurado no disco de teste para capturar o ensaio pela serial.
O boot da mídia UEFI e a instalação pelo Archinstall pertencem às
[LOS-010](https://github.com/Personed/Link-OS/issues/10) e
[LOS-011](https://github.com/Personed/Link-OS/issues/11).

| Verificação | Resultado na sessão corrigida |
| --- | --- |
| ABI do Quickshell | Qt 6.12.1 na compilação e em execução. `qs --private-check-compat` retornou 0. |
| Hyprland | `hyprctl` confirmou o compositor 0.57.2, um monitor `Virtual-1` a 1280×800 e as camadas do Caelestia. `hyprctl configerrors` retornou sem erros. |
| Caelestia | O serviço estava ativo com `NRestarts=0`. O IPC do launcher confirmou os estados `0 → 1 → 0` ao abrir e fechar. |
| Plugins e extensão nativa | O processo carregou as bibliotecas de Caelestia, M3Shapes, libcava, Qt Wayland e PipeWire. O MaterialYouColor quantizou um pixel vermelho e a CLI informou as versões instaladas. |

O teste terminou com código 0 e a VM desligou normalmente. O log
`work/los-007/vm-session.log` tem SHA-256
`d3aa6c12884dd17730de7f3d172bf3bdfddf7fd0a962b29a2b1ded8684357982`.
O launcher registrou avisos de ícones ausentes durante o teste.
A revisão da integração visual dos aplicativos segue na
[LOS-017](https://github.com/Personed/Link-OS/issues/17).

## Reconstruir após uma atualização

1. Escolha um snapshot do Archive com a composição a testar e atualize
   a data e os hashes de ambos os bancos em `manifests/arch-snapshot.conf`.
   Revise as revisões do flake de Caelestia e as versões dos pacotes
   oficiais. Quando uma fonte externa mudar, atualize a URL fixada e o
   SHA-256 da receita. Incremente `pkgrel` dos pacotes reconstruídos
   contra uma ABI nova conforme necessário. Atualize `_qt_version`
   na receita do Quickshell quando o snapshot trocar o conjunto Qt.
2. Prepare um builder Arch descartável com os dois bancos conferidos.
   Execute `scripts/build-packages` e `scripts/build-repo` e guarde o
   log, os arquivos `.SRCINFO`, `source-info.json`, `build.env` e os
   digests do repositório de componentes. [Guia de build](../BUILD.md)
3. Em um destino Arch descartável no mesmo snapshot, confie na chave
   pública de desenvolvimento pelo fingerprint conferido e adicione o
   repositório com `SigLevel = Required TrustedOnly`. Instale
   `distro-desktop` via pacman. Registre as versões instaladas e o
   resultado de `pacman -Dk`. Se o destino já usa o Quickshell oficial,
   confirme sua substituição pelo `quickshell-link-os` na transação.
4. Em uma sessão de teste iniciada pelo `distro-session`, rode as
   verificações abaixo como o usuário da sessão. Registre também as
   bibliotecas mapeadas pelo PID de `caelestia-shell.service`, incluindo
   Caelestia, M3Shapes, libcava, Qt Wayland e PipeWire. Se o Qt de
   compilação e o de execução divergirem, reconstrua o Quickshell no
   mesmo snapshot e repita o teste.

```bash
hyprctl version
hyprctl configerrors
hyprctl -j monitors
hyprctl -j layers
qs --version -v
qs --private-check-compat
systemctl --user is-active graphical-session.target
systemctl --user show caelestia-shell.service -p MainPID -p NRestarts -p ExecMainStatus
qs -c caelestia ipc call drawers list
qs -c caelestia ipc call drawers isOpen launcher
qs -c caelestia ipc call drawers toggle launcher
qs -c caelestia ipc call drawers isOpen launcher
qs -c caelestia ipc call drawers toggle launcher
qs -c caelestia ipc call drawers isOpen launcher
journalctl --user -b -u caelestia-shell.service
```
