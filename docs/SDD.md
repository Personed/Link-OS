# Arquitetura do MVP

| Camada | Decisão |
| --- | --- |
| Base | Arch tradicional x86_64, pacman, UEFI e linux-zen |
| Mídia | Perfil releng do archiso fixado por commit e SHA-256, adaptado para desktop e boot UEFI |
| Instalação | Archinstall com versão fixada e wrapper para disco virtual vazio, GPT e systemd-boot |
| Armazenamento | ESP FAT32 em `/boot`, Btrfs com `compress=zstd:1` em `@` e `@home` |
| Desktop | Hyprland com configuração Lua, Caelestia/Quickshell, UWSM, greetd e tuigreet |
| Serviços | NetworkManager, PipeWire, WirePlumber, polkit e portais Hyprland e GTK |
| Memória | zram-generator com Zstd, swap prioritário em RAM e zswap desabilitado |
| Diagnóstico | `distroctl doctor` somente leitura, saída humana e JSON |

## Configuração e empacotamento

`project.conf` concentra identidade, versão e versões de integração. Os manifests em `manifests/` enumeram dependências. Os PKGBUILDs externos são a fonte dos URLs, releases, commits e SHA-256. O build materializa os PKGBUILDs próprios, a identidade em `/usr/lib/distro/identity` e os manifests gerados, sem substituir o `os-release` que identifica a base Arch.

| Pacote | Responsabilidade |
| --- | --- |
| `distro-keyring` | Chave pública e configuração de confiança do pacman |
| `distro-repo` | Endpoint configurável, com preservação das alterações locais ao arquivo de repositório |
| `distro-base` | Base Arch, linux-zen, memória, rede e diagnóstico |
| `distro-desktop` | Seleção de sessão, serviços, fontes e aplicativos |
| `distro-desktop-config` | Defaults, integração de sessão, tema, atalhos e associações |
| `distro-memory-config` | zram-generator, sysctl e política de zswap |
| `distro-installer` | Entrypoint e perfil de instalação usados pela mídia live |
| `distroctl` | Ferramenta Rust sem dependências de crates externas |

## Sessão

greetd abre a sessão usando `distro-session`, que chama UWSM com o launcher oficial do Hyprland. O gerenciamento dos processos de sessão fica com systemd de usuário e UWSM. O PipeWire e os portais usam ativação padrão do Arch. A Caelestia controla o bloqueio e o DPMS, com bloqueio após cinco minutos e desligamento de tela após dez, e usa seu atalho nativo para `Super+L`. O perfil inicial usa animações habilitadas e blur com uma passagem.

O pacote fornece padrões de Hyprland sob `/usr/share/distro`. A sessão aceita um arquivo pessoal `~/.config/hypr/hyprland.lua` ou complementos em `~/.config/hypr/local.lua`. A configuração inicial da Caelestia só é criada quando o arquivo pessoal está ausente. Arquivos pessoais sobrevivem a atualizações. COSMIC Files, COSMIC Text Editor, Alacritty, Yazi, ripgrep, fd, bat, eza, zoxide e bottom estão no manifesto. O build usa pacotes oficiais para o compositor, Quickshell e Qt; seis receitas versionadas fornecem componentes adicionais da Caelestia. O conjunto exige verificação de ABI do Qt em execução e uma sessão gráfica real antes de ser declarado compatível.

A mídia usa a conta local `live`, com senha pública `live`. O tty2 é o console de recuperação. A conta e as permissões da mídia ficam no `airootfs`. O instalador cria a nova conta e instala as configurações duráveis pelos pacotes.

## Central de aplicativos

O Unify é a futura central de aplicativos da distro. O upstream desenvolve o inventário, a interface e as operações por provedor. A distro mantém o empacotamento, os repositórios, a configuração local e a integração com Hyprland e Caelestia. `distroctl` continua voltado ao diagnóstico e às configurações próprias do sistema. Os gerenciadores nativos mantêm a autoridade sobre dependências, locks e transações. No Arch, o caminho de atualização da base é uma transação completa do pacman.

A revisão atual oferece uma CLI de inventário. A receita experimental permite testá-la isoladamente enquanto o ciclo de pacotes, ISO, instalação e atualização da distro segue como prioridade. A adoção como central padrão depende de licenciamento, empacotamento, operações auditadas e integração gráfica verificada. [Integração com o Unify](UNIFY.md)

## Memória e disco

`/usr/lib/systemd/zram-generator.conf.d/50-distro.conf` configura `min(ram / 2, 8192)`, `zstd` e prioridade `100`. A configuração inicial `vm.swappiness=100` precisa de medição sob carga. A mídia e as entradas instaladas passam `zswap.enabled=0`; o pacote também ordena a desativação de zswap antes do serviço que configura `zram0` quando o parâmetro está disponível. A validação do valor efetivo usa o estado do kernel e `swapon`. [zram-generator](https://github.com/systemd/zram-generator)

O subvolume `@` pode ser restaurado independentemente de `@home`. A ESP fica fora do Btrfs. Uma futura restauração completa deve coordenar Btrfs, o kernel, os módulos em `/usr/lib/modules`, os initramfs e os arquivos de boot da ESP.

## Instalação e confiança

O live embarca uma cópia assinada do repositório no airootfs. O wrapper faz a instalação Arch pelo Archinstall, valida o disco e os pontos de montagem, importa a chave pública da mídia no destino, instala os metapacotes pelo repositório local e configura a origem de atualização. O repositório da distro exige assinaturas do banco e dos pacotes. O bootstrap de confiança depende da origem da chave pública e, na distribuição pública, da verificação da imagem com o fingerprint anunciado.

O workflow de produção usa jobs distintos para construir, assinar, gerar a ISO, verificá-la e publicar. As assinaturas OpenPGP dos pacotes, da ISO e do manifesto são independentes da cadeia de confiança de Secure Boot. O perfil EAC tem arquitetura e aceite separados em [EAC.md](EAC.md).

## Códigos de saída do diagnóstico

| Código | Resultado |
| --- | --- |
| `0` | Checagens aplicáveis saudáveis |
| `1` | Pelo menos um problema detectado |
| `2` | Argumentos inválidos |
| `3` | Informação indisponível e nenhum problema detectado |
| `74` | Falha ao escrever a saída |

O JSON usa `schema_version = 1` e os estados `healthy`, `problem`, `unavailable` e `not_applicable`. Checagens de serviços e sessão usam o contexto do processo e podem ser não aplicáveis em contêiner.
