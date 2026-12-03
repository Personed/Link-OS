# Integração futura do Unify

## Papel no Link-OS

O [Unify](https://github.com/Personed/Unify) é o projeto independente do mantenedor destinado a centralizar o gerenciamento de aplicativos. O Link-OS deve aproveitar suas capacidades reais para oferecer uma experiência consistente entre origens de instalação.

A integração pertence ao marco M7 e às tarefas [LOS-036](https://github.com/Personed/Link-OS/issues?q=LOS-036), [LOS-037](https://github.com/Personed/Link-OS/issues?q=LOS-037) e [LOS-038](https://github.com/Personed/Link-OS/issues?q=LOS-038). Essas tarefas são opcionais para o aceite inicial da distro como sistema principal. Uma mudança dessa política precisa ser registrada como decisão de escopo.

## Revisão auditada · LOS-036

A auditoria revalidou `661f3eb252d4fff7c2e3d732d9470da0ca3768c3`, ponta de `main` do Unify na consulta de 3 de dezembro de 2026, contra a composição Link-OS `0c482b111fc793eaff53208d199e1115b90a763e`. O workspace Rust tem quatro crates, versão `0.1.0` e edição 2021. O Cargo declara Rust 1.85, e o CI upstream usa 1.85.1 e um compilador C para o SQLite embutido via `rusqlite`. O `Cargo.lock` fixa 74 dependências do crates.io com checksum, incluindo `clap`, `rusqlite` e `rustix`. [Revisão Unify](https://github.com/Personed/Unify/commit/661f3eb252d4fff7c2e3d732d9470da0ca3768c3) · [Workspace](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/Cargo.toml) · [Cargo.lock](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/Cargo.lock) · [CI em contêiner](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/ci/container.sh)

A [receita experimental](../../packages/experimental/unify-cli/PKGBUILD) fixa esse commit e produz `unify-cli 0.1.0.r16.g661f3eb-1` para x86_64, com `glibc` e `libgcc` em runtime. O tarball consultado teve SHA-256 `56b83168a9de236eed1594afa62f0914d6b7200df15ade6f6164183d29063742`, igual ao da receita. Ela instala `/usr/bin/unify` e fica fora dos manifests da ISO, do repositório padrão e da release. A licença de redistribuição continua pendente de decisão do mantenedor, conforme o registro upstream. [Estado do licenciamento](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/docs/BLOCKERS.md)

## Responsabilidades

| Componente | Responsabilidade |
| --- | --- |
| Unify | Identidade e inventário dos aplicativos, contratos dos providers e operações efetivamente disponíveis |
| Gerenciadores nativos | Resolução de dependências, locks, estado das instalações e transações que cada backend oferece |
| Link-OS | Pacote da versão escolhida, configuração de origens, integração da sessão e testes da composição |
| distroctl | Diagnóstico do sistema operacional, sem duplicar o gerenciamento de aplicativos |
| Caelestia | Acesso à interface e apresentação integrada quando houver contratos reais para isso |

O inventário SQLite registra observações. Sua transação não transforma operações entre Pacman, Flatpak e AppImages em uma transação global.

## Capacidades e interfaces verificadas

| Interface | Comportamento observado | Limite de integração |
| --- | --- | --- |
| `unify --json scan` | Consulta os provedores e atualiza o inventário SQLite. O relatório inclui `distribution`, `sources` e `warnings`, com status e último sucesso por fonte em segundos Unix ou `null`. | Trate `updated`, `failed` e `unavailable` separadamente. Uma falha de descoberta pode retornar JSON com código 1, preservando o último snapshot daquela fonte e atualizando as que responderam. |
| `unify --json list`, `search TERMO`, `info ID` | `list` e `search` retornam arrays, e `info` retorna o objeto do ID exato. As instalações mantêm fonte, localizador, versão e evidência de identidade. | Busca e informação são consultas ao inventário local. Ausência de ID em `info` gera erro. A CLI não promete um esquema JSON público estável entre revisões. |
| `unify --json providers` | Lista provedores, capacidades declaradas e presença do executável, ou `null` para os provedores integrados. | A presença do executável não comprova acesso ao daemon, permissão ou sucesso de um scan. Todos os provedores declaram descoberta. Instalação, consulta de atualizações, atualização, remoção, reparo e rollback permanecem `unsupported`. |
| `unify --json doctor` | Verifica integridade e contagens do inventário. `schema_version` identifica o esquema SQLite. | O resultado cobre o banco do Unify. O diagnóstico do SO continua em `distroctl doctor`. |

O scanner roda como usuário comum e consulta os gerenciadores sem alterar os aplicativos. Os comandos abrem o SQLite com capacidade de escrita para criação e migração. Use `--db CAMINHO` para escolher um inventário temporário ou explícito. Sem a opção, a CLI usa `$XDG_STATE_HOME/unify/inventory.sqlite3` ou `~/.local/state/unify/inventory.sqlite3`. Os indicadores de identidade são evidência de correspondência. Assinatura, posse e autorização exigem verificações próprias. [CLI](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/crates/unify-cli/src/main.rs) · [Persistência](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/crates/unify-inventory/src/lib.rs)

| Fonte | Descoberta implementada | Evidência e limite |
| --- | --- | --- |
| Pacman | Consulta o banco de instalações com `/usr/bin/pacman --query --color never`. | Smoke real no Arch. A saída nativa registra nome e versão e não distingue oficial de AUR. |
| dpkg, RPM e Zypper | Consultas de inventário conforme a distribuição. | O CI da revisão passou em Debian, Ubuntu, Fedora e openSUSE. |
| Flatpak e Snap | Flatpak nos escopos padrão de usuário e sistema, e Snap via consulta JSON. | O CI tem fixture Flatpak no Ubuntu. O daemon Snap tem cobertura de parser, sem ensaio real nesta revisão. |
| AppImages e lançadores XDG | Leitura passiva de cabeçalho de AppImage e metadados `.desktop`. | Testes upstream conferem a descoberta passiva e a preservação da identidade local. O inventário não estabelece propriedade para remoção. |

Ao integrar a CLI, conserve a chave de instalação `(provedor, escopo, localizador)`. Um manifesto usa o identificador nativo exato no escopo e provedor selecionados. AppStream pode agrupar um aplicativo quando existe um vínculo exato e único. Mantenha IDs locais e evidências separadas se o vínculo for ambíguo. [Resolução de identidade](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/crates/unify-core/src/identity.rs) · [Compatibilidade](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/docs/COMPATIBILITY.md) · [CI da revisão](https://github.com/Personed/Unify/actions/runs/47041897502)

## Escopo de integração e dependências

| Etapa | Trabalho upstream | Aceite no Link-OS |
| --- | --- | --- |
| CLI experimental | Manter a revisão auditada e a descoberta nativa verificáveis. A documentação upstream propõe expandir a descoberta de instalações manuais com relato de ambiguidades. | Consumir apenas inventário com usuário comum. A distro preserva `ID=arch` no os-release, que o Unify usa para selecionar o Pacman. Revalidar a CLI no live e instalado, o ciclo do pacote assinado e a licença antes da distribuição em LOS-037. |
| Operações por provedor | Implementar o plano tipado, a autorização e a execução real com locks, recuperação e preservação de dados. Os serviços D-Bus, Polkit e systemd constam do plano mestre. | Habilitar controles de instalação, atualização ou remoção somente depois da implementação e dos ensaios. A base Arch segue o ciclo completo do Pacman. Tratar AUR como integração separada. |
| Interface padrão | Estabilizar contratos de backend e entregar a interface GTK4/libadwaita com testes de fluxo. | Validar integração com Hyprland e Caelestia, Wayland, acessibilidade e apresentação de falhas parciais em LOS-038. |

Os itens de operações e interface são requisitos de trabalho futuro, registrados no plano e no roadmap do commit auditado. O upstream consultado não tinha issues ou PRs abertos que representassem essas entregas. O registro de funções planejadas permanece na documentação do projeto original. [Progresso](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/docs/PROGRESS.md) · [Roadmap](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/ROADMAP.md) · [Plano mestre](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/docs/MASTER_PLAN.md)

## Prioridades da composição Arch

O primeiro caminho a validar é o provider nativo correspondente à base instalada. Flatpak, AppImages e outras origens entram conforme a capacidade real do projeto.

O suporte ao AUR, caso desejado, precisa ser identificado e testado como integração específica. Ele não será inferido da presença de um provider Pacman.

Para aplicações e sistema, as políticas de atualização devem respeitar a consistência da base Arch. A distribuição não expõe botões de operação cujo backend ainda os classifique como indisponíveis.

## Evidências de aceite

O relatório de integração deve conter:

- Commit do Unify e commit da composição Link-OS.
- Versão do pacote e origem de suas fontes.
- Capacidades examinadas e limites conhecidos.
- Comandos, ambiente e resultados de instalação e execução.
- Preservação do inventário e dados pessoais após atualização e remoção.
- Resultado das operações de escrita, apenas quando estiverem implementadas.
- Integração visual, autorização e acessibilidade, quando a interface gráfica estiver disponível.
- Condições de distribuição e atualização confirmadas pelo mantenedor.

A integração pode ser entregue inicialmente como CLI. Esse estado deve ser descrito como tal, sem anunciar uma loja gráfica pronta.

## Ensaios da LOS-036

Em Debian 13, com Rust 1.100.1 e o compilador C do ambiente, passaram a formatação, o Clippy com avisos como erros, os 38 testes do workspace e o build de release com `Cargo.lock`. A primeira execução apontou o proprietário UID 65534 de `/tmp` como não confiável para o SQLite. A repetição com `TMPDIR` privado e pertencente ao usuário passou com os mesmos fontes. O smoke upstream encontrou 1.441 instalações dpkg e conferiu o Bash instalado.

```bash
cargo fmt --all -- --check
cargo fetch --locked --target x86_64-unknown-linux-gnu
cargo clippy --locked --offline --workspace --all-targets -- -D warnings
cargo test --locked --offline --workspace
cargo build --locked --offline --release -p unify-cli
bash ci/smoke.sh debian target/release/unify
```

Execute os comandos acima no checkout upstream da revisão auditada, como usuário comum. Em um sandbox com diretório temporário de proprietário incompatível, aponte `TMPDIR` para um diretório privado do usuário. O fetch prepara as dependências fixadas antes dos ensaios offline. [Instruções upstream](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/AGENTS.md) · [Smoke upstream](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/ci/smoke.sh)

O mesmo binário executou como usuário comum em `archlinux:base-devel` descartável, com a rede desligada. O smoke encontrou 171 entradas Pacman, incluindo o Bash `5.3.20-1`. Em execuções separadas de `providers`, `scan`, `list`, `search`, `info` e `doctor`, o teste conferiu os oito provedores declarados, os avisos de fontes indisponíveis, o vínculo AppStream de teste para Bash e a integridade do SQLite de esquema 2. O arquivo de inventário tinha permissão `0600` e o hash do banco de pacotes do Pacman permaneceu igual. A execução como root foi recusada, e `install`, `update` e `remove` retornaram código 2 como subcomandos desconhecidos.

O ensaio usou a imagem oficial Arch com digest `sha256:25f10772416c8021a1a6bbdc2598c76b71645cc405335b52c02d13bdf37059a3`. Os logs e o teste complementar estão em `work/los-036/` no checkout de auditoria. A etapa verificou um binário upstream em plataformas descartáveis. O ciclo do pacote da distro, incluindo a rejeição intermitente de assinatura encontrada em ensaio anterior, segue na LOS-037. [Auditoria do baseline](BASELINE_AUDIT.md) · [LOS-037](https://github.com/Personed/Link-OS/issues/37)

## Relação com a prontidão da ISO

O Link-OS continua avançando em pacotes, instalação, desktop, atualização e recuperação enquanto o Unify evolui.

As tarefas de M7 aparecem no painel como evolução opcional e não alteram o denominador dos gates G1–G8. O uso de Unify como requisito indispensável do perfil pessoal dependerá de uma decisão posterior e rastreável.

