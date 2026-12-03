# Perfil opcional Easy Anti-Cheat Linux v2

A Epic lançou o beta de Fortnite para Linux em 2 de dezembro de 2026. O jogo usa Proton e é distribuído pelo Epic Games Launcher. A Epic inclui CachyOS entre as distribuições que testou e deixa torneios fora do escopo inicial do beta. A aceitação em `distro` depende de teste próprio na instalação final. [Anúncio do beta](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta) · [Suporte do Fortnite](https://www.epicgames.com/help/c-34254770/c-38015632/can-i-play-fortnite-on-linux-a22610900)

## Requisitos e estado em 3 de dezembro de 2026

| Item | Estado | Evidência e integração prevista |
| --- | --- | --- |
| Kernel EAC | Confirmado no CachyOS | `linux-cachyos-eac` é o kernel dedicado. Usar o binário distribuído pelo CachyOS e verificar a assinatura PE antes e depois de copiá-lo para a ESP. [Receita oficial](https://github.com/CachyOS/linux-cachyos/blob/master/linux-cachyos-eac/PKGBUILD) |
| Boot manager | Confirmado no CachyOS | `systemd-boot-cachyos-signed` fornece o systemd-boot assinado que verifica o kernel e registra medições. Adotar essa rota como referência para a entrada dedicada. [Guia do CachyOS](https://wiki.cachyos.org/configuration/easy_anti_cheat/) |
| Certificados reconhecidos | Confirmado nas fontes | A Epic exige que os certificados usados na cadeia efetiva e na confiança de módulos sejam reconhecidos. O CachyOS documenta seu certificado público `CachyOS EAC CA`, distribuído em `cachyos-eac-signing-key` para a base `db` da UEFI. Selecionar e verificar o certificado contra artefatos oficiais antes de qualquer integração. [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) · [Guia do CachyOS](https://wiki.cachyos.org/configuration/easy_anti_cheat/) |
| Secure Boot e measured boot | Depende de teste em hardware | Verificar Secure Boot ativo, firmware fora de Setup Mode, validação dos binários carregados, medições e certificados efetivamente usados no log de eventos do TPM. [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) |
| TPM 2.0 | Depende de teste em hardware | Verificar disponibilidade e versão do TPM, PCRs e log de eventos da inicialização real. [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) |
| IOMMU | Depende de teste em hardware | Verificar DMA remapping ativo e modo padrão sem passthrough no hardware de teste. A Epic explicita esse requisito para computadores fora da categoria handheld. [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) |
| Lockdown | Confirmado como requisito | A entrada precisa solicitar modo `integrity` no boot. Conferir o modo selecionado em `/sys/kernel/security/lockdown`. [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) |
| BPF LSM | Confirmado como requisito | A configuração do kernel deve oferecer BPF LSM. Confirmar `bpf` na lista ativa em `/sys/kernel/security/lsm`. [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) |
| Restrição de kexec | Confirmado como requisito | Desativar o carregamento por kexec na entrada dedicada durante o boot e conferir `1` em `/proc/sys/kernel/kexec_load_disabled`. [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) · [Documentação do kernel](https://docs.kernel.org/admin-guide/sysctl/kernel.html#kexec-load-disabled) |
| Módulos externos | Confirmado no CachyOS | O kernel fornece opções pré-compiladas e assinadas para NVIDIA, ZFS e Realtek r8125. O guia identifica `linux-cachyos-eac-nvidia-open` e `linux-cachyos-eac-nvidia-580xx`. Módulos DKMS locais ficam fora do conjunto de confiança do kernel publicado. Confirmar versão dos módulos, correspondência com o kernel e bibliotecas gráficas e carregamento com assinaturas obrigatórias. [Guia do CachyOS](https://wiki.cachyos.org/configuration/easy_anti_cheat/) · [Assinaturas de módulos](https://docs.kernel.org/admin-guide/module-signing.html) |
| Arquitetura e matriz de teste | Implementado na documentação | O perfil futuro tem entrada, dependências, registros de origem e aceite próprios. |
| Empacotamento, boot e atualização do perfil | Pendente | Integrar e testar o conjunto em uma instalação de `distro`, inclusive após atualização e reinício de ambas as entradas. |
| Fortnite | Depende de teste em hardware | Iniciar o beta pelo launcher oficial e entrar em uma sessão online protegida com a instalação final. Registrar data, versão do jogo, versões dos pacotes e hardware. |

O espelho oficial listava `linux-cachyos-eac` `7.3.7-2`, `systemd-boot-cachyos-signed` `262.2_1-1` e `cachyos-eac-signing-key` `1-2`, com assinaturas destacadas. Esse levantamento registra disponibilidade no espelho. A seleção da combinação, o pinning e a validação criptográfica dos arquivos ficam para a implementação. [Espelho oficial do CachyOS](https://build.cachyos.org/repo/x86_64/cachyos/)

## Integração prevista

1. Criar um manifesto opcional próprio com versão, origem, SHA-256 e assinatura original de cada pacote selecionado. Resolver a compatibilidade com as bibliotecas Arch, especialmente os componentes de espaço de usuário do driver NVIDIA. Avaliar conflitos com os pacotes Arch antes de introduzir o conjunto.
2. Preparar uma entrada exclusiva para o kernel EAC, associando o systemd-boot assinado, o kernel, seu initramfs e os parâmetros de segurança documentados pelo CachyOS. O layout de Btrfs e ESP da instalação deve orientar a geração das entradas. A seleção padrão do sistema usa `linux-zen`. Reservar um caminho de recuperação para falhas de boot e de atualização.
3. Preservar os bytes e assinaturas dos binários EFI e dos módulos publicados. Excluir os binários CachyOS de hooks de assinatura genéricos. Recompilar muda o binário e invalida a assinatura original. Reassinar com um certificado local pode criar uma cadeia aceita pelo firmware local, porém fora da lista de confiança da Epic. Mudar o carregador, os parâmetros ou outros artefatos medidos pode mudar o log e as medições mesmo com um kernel assinado. [Guia do CachyOS](https://wiki.cachyos.org/configuration/easy_anti_cheat/) · [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2)
4. Testar atualização casada de kernel, módulos, initramfs, arquivos EFI e entrada. A recuperação precisa restaurar a ESP além do Btrfs. Registrar artefatos anteriores, assinaturas e um caminho de recuperação antes de alterar a instalação de teste.
5. Validar a entrada com inspeção das assinaturas e do evento de boot, diagnóstico `eac-status` do CachyOS e teste online real. O sucesso do diagnóstico e de um boot em VM serve como evidência parcial. Alterações em firmware, variáveis EFI ou chaves de Secure Boot exigem etapa própria e confirmação do usuário. Incluir recuperação de volumes vinculados ao TPM e de sistemas em dual boot nessa etapa. [Verificação do CachyOS](https://wiki.cachyos.org/configuration/easy_anti_cheat/#verifying-the-setup)

## Assinaturas

| Camada | O que se verifica |
| --- | --- |
| Pacotes e banco pacman | OpenPGP autentica os arquivos e o índice do repositório. Pacotes CachyOS devem conservar sua assinatura distribuída e ser verificados contra as chaves do fornecedor. |
| ISO e checksums | As assinaturas destacadas e os hashes protegem a distribuição da mídia. |
| Arranque EAC | UEFI verifica assinaturas PE/COFF de executáveis EFI e do kernel pela cadeia de confiança. O TPM registra evidências do arranque e o kernel controla a confiança nos módulos. A Epic avalia a cadeia efetivamente usada na sessão. [Requisitos da Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) |

## Evidência local de leitura

`uname -srm` retornou `Linux 6.18.64 x86_64` e `systemd-detect-virt` retornou `container-other`. A sondagem de `/sys/firmware/efi`, `/sys/class/tpm/tpm0`, `/sys/kernel/security/lockdown`, `/sys/kernel/security/lsm` e `/proc/sys/kernel/kexec_load_disabled` encontrou esses caminhos indisponíveis. O diretório `/sys/kernel/iommu_groups` estava visível, o que informa a presença da interface no contêiner. A etapa de hardware inclui verificar se o remapeamento DMA está ativo no sistema instalado. A investigação foi documental e de leitura.
