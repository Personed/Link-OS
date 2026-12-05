# Validação da seleção de perfis gráficos

A [LOS-041](https://github.com/Personed/Link-OS/issues/55) seleciona a pilha Vulkan do destino durante a instalação. O instalador identifica controladores PCI de vídeo, permite escolher o perfil explicitamente e usa o perfil genérico quando a detecção não identifica uma opção única. A mídia live continua com os pacotes VirtIO. [Guia de instalação](../INSTALL.md#selecionar-o-perfil-gráfico)

## Builds de componentes e repositório

Em `archlinux:base-devel` com digest `sha256:25f10772416c8021a1a6bbdc2598c76b71645cc405335b52c02d13bdf37059a3`, `scripts/build-packages --own-only` produziu os oito pacotes próprios com Rust 1.100.1. O `distro-desktop 0.1.0-2` declarou Mesa e deixou a escolha de driver para o instalador. O `distro-installer 0.1.0-5` incluiu o código renderizado com SHA-256 `fe1090ba4462ae221c4c0cea22c1bf6dc2009cad6d035afa0546a0e48e7d58ca`.

Para resolver o desktop completo, foram reaproveitados 12 pacotes externos e de símbolos da alfa assinada da LOS-011. O ZIP original do repositório tinha SHA-256 `572f872577faaac660313be4b27dd9395b978d5f185bb1dc51663847e09a27f2`. `gpgv` verificou 20 pacotes e dois bancos contra o fingerprint original `7AFB168C01B5770D1C79599D487748128205FDBF`. `scripts/build-repo` assinou e verificou os 20 pacotes e os bancos do novo conjunto de desenvolvimento com o fingerprint `C86808F1BD8134E6DEDA7C97C91818155F341CC8`. [Execução que produziu o repositório da alfa](https://github.com/Personed/Link-OS/actions/runs/47443767187)

`scripts/build-iso --profile-only work/los-041/build/repo/x86_64` verificou o repositório, conferiu a fonte fixada do Archiso 92 e gerou o perfil UEFI. A lista live incluiu `vulkan-icd-loader`, `vulkan-virtio`, `distro-desktop` e `distro-installer`. Essa etapa gerou o perfil. A construção completa da ISO exige as montagens de um builder Arch descartável. A montagem `tmpfs` de controle foi recusada no contêiner deste ambiente.

## Resolução e transações de pacotes

O snapshot do Arch Linux Archive de 3 de dezembro de 2026 foi usado em `core`, `extra` e `multilib`. Os SHA-256 de `core.db` e `extra.db` coincidiram com `manifests/arch-snapshot.conf`. O banco `multilib.db` teve SHA-256 `0bf64f5bf75717cacc7fdbb7778fbf811e6143932b9e9b187fbee590ab750b64`. Os bancos oficiais estavam disponíveis sem arquivo de assinatura separado, conforme a política `Required DatabaseOptional TrustedOnly`. O repositório local exigiu assinatura tanto para os pacotes quanto para o banco. [Snapshot Arch](https://archive.archlinux.org/repos/2026/12/03/)

O preflight foi executado com o código retirado do pacote `distro-installer`. O pacman resolveu `distro-base`, `distro-desktop`, o carregador Vulkan e o driver indicado nas dez combinações. A resolução incluiu Caelestia e Quickshell. Cada perfil resolveu 614 pacotes sem multilib e 670 com multilib. O pacman recusou os alvos `lib32` quando o banco multilib foi omitido e recusou a sincronização quando o banco local ficou sem a assinatura.

Em duas raízes descartáveis `archlinux:base-devel`, a configuração produzida pelo instalador também foi usada em `pacman -Syu --needed` com a base e o desktop completos. O perfil VirtIO processou 476 pacotes com multilib desabilitado. O perfil AMD processou 532 pacotes e instalou `vulkan-radeon`, `lib32-mesa`, `lib32-vulkan-icd-loader` e `lib32-vulkan-radeon`, sem instalar `vulkan-virtio`. Ambos geraram o initramfs do `linux-zen` e passaram em `pacman -Dk` e nas verificações `pacman -Qkk` dos pacotes de destino. As duas raízes foram verificadas antes de instalar ferramentas exclusivas do live. O primeiro ensaio parou antes de aplicar os pacotes porque faltavam as assinaturas destacadas no espelho local. A repetição forneceu as assinaturas dos bancos já conferidos e manteve a verificação do pacman.

| Perfil | Pacote Vulkan de 64 bits | Pacote Vulkan adicional com multilib |
| --- | --- | --- |
| VirtIO | `vulkan-virtio` | `lib32-vulkan-virtio` |
| AMD | `vulkan-radeon` | `lib32-vulkan-radeon` |
| Intel | `vulkan-intel` | `lib32-vulkan-intel` |
| NVIDIA | `vulkan-nouveau` | `lib32-vulkan-nouveau` |
| Genérico | `vulkan-swrast` | `lib32-vulkan-swrast` |

Nesta composição, Mesa, os drivers da tabela e `lib32-mesa` vieram na revisão `1:26.3.1-3`. Os carregadores Vulkan de 64 e 32 bits vieram na revisão `1.4.363.0-1`. O pacote `linux-zen 7.3.6.zen1-2` contém os módulos VirtIO GPU, AMDGPU, Intel `i915`/`xe` e Nouveau. `linux-firmware 20261124-1` depende dos pacotes de firmware AMDGPU, Intel e NVIDIA. O inventário de `linux-firmware-amdgpu` inclui 21 arquivos de Polaris 10. O pacote Vulkan Intel verificado contém ANV e HasVK. [Mesa RADV](https://docs.mesa3d.org/drivers/radv.html) · [Mesa NVK](https://docs.mesa3d.org/drivers/nvk.html)

No Archinstall `4.5-1`, a seleção de microcode faz parte da lista base de pacotes, depende do fabricante da CPU e é pulada em VM. No snapshot, `amd-ucode` é `20261124-1` e `intel-ucode` é `20261110-1`. A configuração de vídeo do instalador mantém essa política.

O ensaio de componentes em dois contêineres Arch descartáveis instalou os pacotes assinados de VirtIO e AMD com multilib no snapshot de 20 de novembro, executou a atualização inteira para 3 de dezembro e retornou ao snapshot anterior com uma transação coerente de `pacman -Syyuu`. Mesa e drivers avançaram de `1:26.3.1-2` para `-3` e voltaram a `-2`. A variante AMD incluiu o mesmo ciclo para `lib32-mesa`, `lib32-vulkan-radeon` e `amd-ucode`. `pacman -Dk` e `pacman -Qkk` passaram por fase. Ambos os contêineres retornaram código zero. O pacote Vulkan Intel passou na verificação de assinatura, que recusou uma cópia com um byte acrescentado.

## Detecção em VM

Dois convidados descartáveis iniciaram a imagem Arch Cloud `20261201.633489` com QEMU 10.0.13, Q35, TCG, OVMF `2025.02-8+deb13u1`, duas vCPUs e 3 GiB de RAM. Cada convidado executou as funções de seleção do instalador renderizado usando o próprio `/sys/bus/pci/devices`. O SHA-256 do código coincidiu com o do pacote construído.

| Dispositivo PCI no convidado | Driver do kernel observado | Perfil selecionado |
| --- | --- | --- |
| `1af4:1050` VirtIO, classe `0x030000` | `virtio-pci` | `virtio`, carregador e `vulkan-virtio` |
| `1234:1111` VGA QEMU, classe `0x030000` | `bochs-drm` | `generic`, carregador e `vulkan-swrast` |

Os dois probes retornaram zero. As VMs desligaram e `qemu-img check` aprovou os overlays. O SHA-256 da imagem-base foi reconferido. As fixtures cobrem AMD, Intel, NVIDIA, VirtIO, VGA genérico, dispositivo não gráfico, dados inválidos e GPU de mais de um fornecedor. O teste do `--dry-run` com override AMD e multilib confirmou o plano e a ausência de chamada à instalação.

No contêiner VirtIO, instalamos separadamente o `distro-installer 0.1.0-5` com a dependência oficial `archinstall 4.5-1` após conferir os pacotes de destino. Os nove testes de `python3 -m unittest discover -s installer/tests -v` passaram, inclusive o parser do Archinstall. `scripts/check` também passou no ambiente de desenvolvimento Debian, onde esse teste específico foi pulado.

`python3 scripts/project.py validate`, os 28 testes de `tests/project`, `node --check site/app.js` e `python3 scripts/project.py sync --dry-run` passaram. `python3 scripts/project.py build --offline --output work/los-041/painel` gerou a prévia identificada como sem sincronização.

## Referências locais

| Evidência | SHA-256 |
| --- | --- |
| `work/los-041/build/build.log` | `08db146af2693f11ce7510b4f9ec9ba475d16e6a3af3aef4288af43d20a63325` |
| `work/los-041/build/closure.log` | `a17a6da37cc62edee81c412b8ee97e21d805e47974d296897f83aefef983fa3b` |
| `work/los-041/build/transaction-virtio.log` | `1d866c47d3068786b4fdb139e2611bdf4cf563a7006e3d05afb957a729529bcc` |
| `work/los-041/build/transaction-amd.log` | `aab7ecb3eca28447dbc506e7be64a2aba51b8e6c49eeb920277d16fdf2147796` |
| `work/los-041-audit/virtio-repeat.log` | `d6f3faa0f10701385a517fea1c4d6e7a7223c17c96cfcecbd490d947af1e78f5` |
| `work/los-041-audit/amd32-repeat.log` | `cf3177ed863ddea998a923bf2fb67ca5a4c55cd2b0d8f4605c2ae81b6d2f56b6` |
| `work/los-041-vm/virtio/result.json` | `8156e5dbed3ff0a8f22cadac51f543df746b2917fd962f611bd8f5d557f6b2b1` |
| `work/los-041-vm/vga/result.json` | `a0629afe53ad334783c0455de95f863523a40780619833ba7c4116c7eb474892` |

A instalação a partir de uma ISO com o novo instalador, a recuperação após regressão de boot e a aceleração física ainda exigem os ensaios de candidata e hardware. A evidência desta rodada cobre seleção, construção de componentes, resolução, transações de pacotes e detecção em VM. [Prontidão](READINESS.md) · [LOS-029](https://github.com/Personed/Link-OS/issues/29)
