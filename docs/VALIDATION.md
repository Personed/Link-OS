# Validação

O [ensaio de backup e restauração](planning/BACKUP_RESTORE_VALIDATION.md) documenta a cópia e a conferência de dados antes da migração.

A primeira rodada local ocorreu em 3 de dezembro de 2026 em Debian 13 x86_64, com kernel `6.18.64`. Os testes de pacman usaram um contêiner Arch oficial e descartável. As verificações posteriores em VM têm seus próprios relatórios.

A primeira ISO de desenvolvimento é registrada no [relatório da LOS-009](planning/ISO_BUILD_VALIDATION.md).

## Nível 1 · Local

| Verificação | Resultado observado |
| --- | --- |
| `scripts/check` | Sintaxe e configuração verificadas. Rust 1.100.1, formatação e Clippy aprovados, 7 testes aprovados e build de release offline concluído. |
| `distroctl doctor --json` no Debian e no Arch descartável | JSON no esquema 1 com 18 checagens. O contêiner permitiu exercitar a ausência de sessão gráfica e de componentes do boot, classificados conforme o contexto. A CLI inválida retornou 2. |
| `scripts/build-packages --own-only` | O makepkg gerou os oito pacotes próprios na imagem `archlinux:base-devel`, digest `sha256:25f10772416c8021a1a6bbdc2598c76b71645cc405335b52c02d13bdf37059a3`, com pacman 7.1.0.r9.g54d9411-4. As dependências de runtime do metapacote de desktop continuam sujeitas ao build completo. |
| `makepkg --verifysource` para as seis receitas externas | Todos os hashes SHA-256 conferiram em Arch. `makepkg --clean` produziu `ttf-rubik-vf 2.3.0-3`. A compilação das outras cinco receitas com dependências oficiais ficou pendente. |
| `scripts/build-repo` e pacman por HTTP local | Bancos `.db` e `.files` e os oito pacotes foram assinados com uma chave temporária de desenvolvimento. O pacman recusou a chave desconhecida. Após importar a chave, instalou `distroctl 0.1.0-1`, `distro-keyring` e `distro-repo`. `pacman-key --populate distro` também aceitou o keyring instalado em uma base de confiança nova. |
| `pacman -Syyu` no contêiner Arch | Após incrementar só `DISTRO_CTL_PKGREL` na cópia de teste e gerar novamente o repositório, o pacman baixou, verificou e atualizou para `distroctl 0.1.0-2`. A transação usou o endpoint HTTP local configurado pelo pacote instalado `distro-repo`. A base Arch do contêiner ficou na versão da imagem usada no teste. |
| `scripts/build-iso --profile-only work/local-validation/initial/x86_64` | Verificou as assinaturas do repositório e materializou o releng do archiso 92 com entradas UEFI para linux-zen. A assinatura OpenPGP da tag upstream e a igualdade do conteúdo com o tarball fixado também foram verificadas. Um pacote alterado foi rejeitado. Em contêiner Arch, a configuração gerada do live leu os oito pacotes do repositório embarcado, `systemd-sysusers` criou o grupo live e `visudo` aceitou a regra do instalador. |
| Archinstall 4.5 `guided --dry-run --offline` | Exercitou o parser e a serialização reais com setores de 512 e 4096 bytes em CPython 3.14.10 e Pyparted. As sondagens de disco e UEFI foram simuladas. A configuração normalizada correspondeu ao layout e a etapa de escrita em disco esteve protegida por uma asserção. |
| `systemd-analyze verify` no Arch e Lua com API simulada | As unidades de sessão e de swap passaram na análise estática. O Lua foi exercitado com mapas de teclado us, br-abnt2, fr e desconhecido. A ativação gráfica e o swap real requerem boot. |
| `actionlint -color=false` e ShellCheck | Workflows aprovados pela análise. O fluxo de release verificou arquivos assinados com GnuPG e uma imagem sintética com catálogo UEFI do xorriso. Com S3/HTTPS simulados, rejeitou metadados adulterados, bloqueou versão regressiva e restaurou aliases após uma falha parcial. |

Os artefatos de teste estão em `work/local-validation/`. `initial/x86_64/` e `updated/x86_64/` contêm os pacotes e bancos assinados das duas versões testadas. `external/` contém o pacote Rubik. `update.log`, `external-sources.log` e `doctor-arch.json` registram os resultados. O perfil UEFI da rodada final está em `work/iso/build.4PLctgfA/desktop/`. Esses arquivos são gerados de desenvolvimento e estão fora do controle de versão.

A rodada local da LOS-019 de 7 de dezembro de 2026 comparou as saídas humana e JSON do `distroctl doctor` em Debian 13 x86_64 com as leituras de `/etc/os-release` e do kernel. As duas saídas apresentaram as mesmas 18 checagens. O esquema JSON 1 reportou duas saudáveis e 16 não aplicáveis, incluindo a sessão gráfica no contêiner. O diagnóstico saiu com código 0 e os argumentos inválidos com código 2. [Exemplo JSON](../project/evidence/los019/doctor-debian13.json)

Os oito testes Rust passaram. A regressão cobre X11 e TTY com variáveis de tela herdadas e a detecção de Wayland quando o tipo de sessão está ausente. Os testes também cobrem fontes ausentes e permissão insuficiente. Um relatório com informação indisponível retorna 3 e um relatório com problemas retorna 1. A comparação com as leituras diretas do sistema instalado em VM segue pendente. [LOS-019](https://github.com/Personed/Link-OS/issues/19)

O `scripts/check` executa o binário de release nos modos humano e JSON. A checagem compara os rótulos dos dois modos, verifica o esquema e o código de saída e confronta a identidade do sistema e a versão do kernel com leituras locais. O teste também exige código 2 para um argumento inválido. [LOS-019](https://github.com/Personed/Link-OS/issues/19)

## Nível 2 · VM

A candidata da LOS-009 iniciou por UEFI em QEMU com OVMF e TCG. O ensaio live verificou terminal Wayland, rede virtual, abertura do instalador e saída da sessão. O relatório registra os resultados por memória, o diagnóstico de horário e o alcance dos testes de rede. [LOS-010](planning/LIVE_BOOT_VALIDATION.md)

A LOS-011 confirmou o boot UEFI padrão e a instalação em disco descartável com a alfa assinada que inclui `distro-installer 0.1.0-3`. O relatório identifica o digest da imagem, o cancelamento, a liberação das montagens e os ensaios com falhas controladas nos bancos e no `pacstrap`. [LOS-011](planning/INSTALLER_VALIDATION.md)

A ISO de desenvolvimento `2d3738c3…` contém `distro-installer 0.1.0-5` e completou a instalação em outro ensaio UEFI em VM. O relatório registra o perfil VirtIO, as falhas controladas, o log privado e a inspeção em leitura. O aceite da candidata registrada continua pendente. [Revalidação da LOS-011](planning/INSTALLER_REVALIDATION.md)

A alfa assinada iniciou pelo disco virtual sem a ISO. A LOS-012 conferiu o login manual, a rede, a sessão Hyprland com Caelestia e o isolamento da mídia live. [Relatório do primeiro boot](planning/FIRST_BOOT_VALIDATION.md)

A LOS-013 exercitou disco abaixo do mínimo, perda de rede, interrupções e repetição em disco vazio. O disco de controle manteve o mesmo SHA-256 e a correção da orientação após uma instalação parcial foi exercitada com o wrapper local sobre a alfa. [Relatório de falhas de instalação](planning/INSTALLER_FAILURE_VALIDATION.md)

A instalação e o primeiro boot na candidata registrada continuam pendentes. A atualização do sistema instalado em VM também aguarda ensaio. Use a candidata e siga o procedimento de instalação em VM com acesso aos mirrors do Arch. Registre as saídas do diagnóstico, do `zramctl`, do `swapon`, dos testes de rede, de áudio e aplicativos e da atualização do pacote próprio no sistema instalado. [Guia de instalação](INSTALL.md)

## Nível 3 · Hardware

Pendente. A validação deve incluir GPU, suspensão e retomada, monitores, escalas, periféricos e consumo. O perfil EAC, a cadeia de Secure Boot reconhecida e a execução do Fortnite têm aceite próprio em hardware. [EAC.md](EAC.md)

## Publicação

As proteções, a assinatura e a inspeção de artefatos foram exercitadas localmente. Os jobs de produção dependem do runner Arch, do endpoint HTTPS, do armazenamento e das credenciais descritos em [RELEASE.md](RELEASE.md). A validação com esses serviços, a tag pública e a release permanecem pendentes.
