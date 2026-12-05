# Primeiro boot da instalação em VM

A [LOS-012](https://github.com/Personed/Link-OS/issues/12) usou o disco
instalado na [LOS-011](INSTALLER_VALIDATION.md). O SHA-256 do QCOW2 de
origem é `277da7fc9bc18c5deaf6999e43d573a4bee57b5acd46eb1382a65ab30db20ac4`.
A alfa que originou o disco foi construída a partir de
`5ed5844a34958e0255043b486e73029e88669896` e tem SHA-256
`5aba53c0b9cf2f3df4f894b83d2ec2f8ad191ee0ca1a609ae8638fb08be1ef31`.
As assinaturas do bundle, os checksums, a tag interna e o commit foram
conferidos novamente. [Execução que gerou a alfa](https://github.com/Personed/Link-OS/actions/runs/47443767187)

## Boot e isolamento

O ensaio usou QEMU 8.2.2 em TCG, máquina Q35, quatro vCPUs, 6 GiB de
RAM e OVMF `2024.02-2ubuntu0.10` com uma cópia das variáveis UEFI da
instalação. A VM recebeu rede VirtIO em modo de usuário. O QCOW2
VirtIO de 32 GiB foi usado como base em leitura de um overlay descartável.
O comando do QEMU anexou apenas o disco de sistema e o firmware. O
`query-block` do QMP confirmou os dispositivos removíveis vazios.

O sistema iniciou por systemd-boot e carregou `7.3.6-zen1-2-zen`.
Foram conferidos o kernel e o initramfs anunciados na entrada selecionada,
a compatibilidade entre o kernel executado e `/usr/lib/modules` e a
presença de Btrfs e VirtIO na configuração do kernel. As montagens da
raiz e de `/home` vieram de `/dev/vda2`, com `@` e `@home` e
`compress=zstd:1`. A ESP FAT foi montada em `/boot`.

O console preservou o login manual com a conta instalada. O NetworkManager
obteve endereço e rota via DHCP, e uma requisição HTTP ao host virtual
retornou o conteúdo esperado. O sistema informou a identidade distribuída
por `distro-base` e possuía 616 pacotes. A identidade de máquina era válida
e diferia da observada na sessão live usada durante a instalação.

Os probes confirmaram a ausência de usuário, grupo, diretório de home,
marcador e repositório da mídia live. Os pacotes `distro-installer`,
`archinstall` e `mkinitcpio-archiso` estavam ausentes. O `getty` não
tinha drop-in de autologin. A conta exigiu senha para usar `sudo` e
recebeu a regra administrativa individual gerada pelo instalador.
O `visudo -c` aprovou as regras e a consulta aos arquivos de sudoers
não encontrou concessões temporárias do live.

`pacman -Qo` confirmou os proprietários do iniciador da sessão, do
launcher e do TOML do greetd, da configuração do Hyprland e da unidade
do Caelestia em `distro-desktop-config`. O greetd usou o drop-in
empacotado e apresentou `tuigreet` com seleção manual de usuário.

## Sessão gráfica

Na VM com `virtio-vga` sem VirGL, a autenticação no `tuigreet` iniciou
o UWSM e o Hyprland. O journal registrou `CBackend::create() failed!`
e o encerramento do compositor. Essa tentativa confirmou o caminho de
login até o compositor. O teste gráfico foi repetido em um overlay novo
com `virtio-vga-gl` e Mesa llvmpipe no host.

A VM com VirGL iniciou pelo mesmo disco de origem sem dispositivos
removíveis. Após autenticação manual no `tuigreet`, o atalho
`Super+Enter` abriu o Alacritty. O probe executado nesse terminal
confirmou a sessão `wayland` ativa de `losvm` em `tty1`, autenticada
pelo `greetd`, e o monitor `Virtual-1` a 640×480. O Hyprland 0.57.2
reportou zero erros de configuração. `graphical-session.target` e
`caelestia-shell.service` estavam ativos, e o Quickshell 0.3.2 passou
na checagem de compatibilidade. A renderização do host usou llvmpipe.

## Evidências do ensaio

Os dois desligamentos ACPI terminaram normalmente. O `qemu-img check`
passou nos overlays, e o SHA-256 do QCOW2 de origem permaneceu igual.
O arquivo `LOS-012-evidencias.zip` reúne os comandos dos probes,
o journal de boot sanitizado, o inventário de pacotes, os dispositivos
do QMP e a captura de tela obtida dentro da sessão com `grim`.

| Arquivo | SHA-256 |
| --- | --- |
| `boot-journal.log` | `17bafbd698512862c7f1d957e313f86fc6540a04518fd279577c757e482426f6` |
| `system.log` | `9e44089782acadbf6131149c448967198c0096bdd0c165185e6eb9ee020148e4` |
| `wayland-session.log` | `2084e0258eb918572f255c096310fde02b924d1772e70e506419c9b9444b34f9` |
| `packages.txt` | `a800d24474b6937a39f07fd250a62b9fb266bc721eb37dc9e219cb4c207bd056` |
| `desktop.png` | `57724717b7a4b5fe804d5166eb81d16f3f15aca4f9c8b270dfc935bf92ede8ba` |

## Aceite da candidata

A candidata registrada no catálogo tem outro SHA-256. As observações
deste relatório são da alfa identificada acima. O aceite da candidata
e o gate G3 continuam pendentes.
