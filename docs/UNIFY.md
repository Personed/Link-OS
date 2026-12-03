# Unify na distro

O Unify é a futura central da distro para descobrir, consultar, instalar, atualizar e remover aplicativos. O projeto original mantém o código, as operações por provedor e a futura interface. O Link-OS mantém o pacote, os repositórios, as configurações de integração e os testes que dependem da distro. `distroctl` fica dedicado ao diagnóstico e às configurações próprias do sistema.

## Revisão examinada

A revisão examinada em 3 de dezembro de 2026 é `661f3eb252d4fff7c2e3d732d9470da0ca3768c3`, então na ponta de `main`. O workspace declara `0.1.0` e o histórico está em *Unreleased*. A revisão deve ser identificada pelo commit nas comparações de comportamento. [Commit](https://github.com/Personed/Unify/commit/661f3eb252d4fff7c2e3d732d9470da0ca3768c3) · [README](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/README.md) · [Arquitetura](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/ARCHITECTURE.md) · [Roadmap](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/ROADMAP.md) · [Plano mestre](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/docs/MASTER_PLAN.md)

## Capacidades e interfaces

| Estado | Comportamento |
| --- | --- |
| Implementado | `scan`, `list`, `search`, `info`, `providers` e `doctor`, com saída humana ou JSON. O scanner atualiza snapshots SQLite por fonte. Uma leitura que falha mantém o último snapshot daquela fonte e o relatório identifica a falha. |
| Descoberta implementada | Pacman no Arch, dpkg em derivados Debian, RPM em Fedora, Zypper em openSUSE, Snap se a ferramenta e o daemon responderem, Flatpak nos escopos padrão, AppImages por leitura passiva de cabeçalhos e lançadores XDG por leitura de `.desktop`. |
| Declarado e indisponível no contrato dos provedores | Busca e informação no provedor, consulta de atualizações, instalação, atualização, remoção, diagnóstico, reparo, rollback e integridade nas instalações. A busca e a informação que a CLI oferece consultam o inventário salvo. `unify doctor` verifica o SQLite. |
| Planejado no upstream | Registro assinado de origens, operações tipadas, serviço D-Bus com Polkit, manutenção em segundo plano, interface GTK4/libadwaita, importação e AppImages gerenciadas. |

Execute o scanner como usuário comum. A interface de integração disponível é o binário `/usr/bin/unify`, incluindo `unify --json providers` para capacidades, `unify --json scan` para consultar as fontes e `unify --json list`, `search TERMO` e `info ID` para consumir o inventário. `--db CAMINHO` seleciona um banco privado. O padrão é `$XDG_STATE_HOME/unify/inventory.sqlite3` ou `~/.local/state/unify/inventory.sqlite3`. A CLI também aceita catálogos locais com `scan --appstream` e mapeamentos TOML exatos com `scan --manifest`. Fixe a revisão e verifique o JSON antes de criar um consumidor persistente. [Código da CLI](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/crates/unify-cli/src/main.rs) · [Contrato e tipos](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/crates/unify-core/src/lib.rs)

### Evidência em Arch

O upstream executa um smoke de inventário em contêiner Arch com o Pacman real. O teste lê a versão instalada de `bash`, faz o scan e confere a versão e o vínculo exato a um componente AppStream de teste. O job Arch da revisão examinada terminou com sucesso, assim como os demais jobs da matriz. As operações de gerenciamento permanecem fora dessa cobertura. O Flatpak de ponta a ponta foi verificado no Ubuntu pelo upstream, e a consulta real do daemon Snap continua pendente. [Job Arch upstream](https://github.com/Personed/Unify/actions/runs/47041897502/job/144032034530) · [Smoke upstream](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/ci/smoke.sh) · [Compatibilidade](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/docs/COMPATIBILITY.md)

A distro mantém `ID=arch` em `os-release` e publica sua identidade separadamente. O detector de distribuição do Unify usa `ID` e `ID_LIKE` para selecionar o provider nativo. A seleção deve ser conferida novamente no live e no sistema instalado. [Detector upstream](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/crates/unify-providers/src/distro.rs)

## Empacotamento experimental

A receita `packages/experimental/unify-cli/PKGBUILD` produz apenas a CLI x86_64. Ela fixa o commit, a versão de pacote `0.1.0.r16.g661f3eb-1` e o SHA-256 do tarball. Requer o toolchain Rust com Cargo e a toolchain C de `base-devel` para o SQLite incluído. O upstream documenta Rust 1.85.1 ou posterior. A etapa de preparo baixa as crates declaradas no `Cargo.lock`. O build de release e os testes usam `--frozen`. O pacote depende de `glibc` e `libgcc`. O Pacman é parte da base, e os executáveis de outras origens habilitam suas respectivas consultas quando presentes. [Dependências upstream](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/Cargo.toml)

Em um builder Arch descartável com Rust e `base-devel` instalados, prepare a árvore de trabalho local e execute a receita como usuário comum.

```bash
mkdir -p work/unify-package/current
cp packages/experimental/unify-cli/PKGBUILD work/unify-package/current/
(cd work/unify-package/current && makepkg --syncdeps)
```

A licença de redistribuição permanece pendente de decisão do mantenedor. A avaliação local usa a fonte publicada, sem atribuir uma licença. O pacote experimental fica fora dos manifests de build e de ISO e dos fluxos de publicação. Revise os termos e os avisos das dependências antes de colocar os artefatos em um repositório público ou distribuí-los numa ISO. Proponha melhorias gerais no repositório original do Unify. [Decisão upstream sobre licença](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/docs/BLOCKERS.md)

### Testar o pacote

Construa uma versão anterior em outra cópia da receita. A comparação desta etapa usa o commit `d17a3ad14414da556520cb6c9734d6f817dd01c3`, `pkgver=0.1.0.r15.gd17a3ad` e o SHA-256 `29f238e68c90ce1bc9dec959644c831a3d7a5d8cf5c9f796fb2c1c92e3ee0891` para o tarball desse commit. Passe os dois arquivos `.pkg.tar.zst` ao teste em um contêiner Arch novo com GnuPG, Python e pacman.

```bash
scripts/test-unify-package /caminho/pacote-anterior.pkg.tar.zst /caminho/pacote-atual.pkg.tar.zst
```

O teste roda como root no contêiner descartável. Ele cria um repositório temporário assinado, instala o pacote antigo, executa a CLI como usuário sem privilégios, atualiza com `pacman -Syu` e remove com `pacman -R`. Confere o inventário do Pacman, o vínculo AppStream de teste, a indisponibilidade das capacidades de escrita e a preservação do banco do usuário. As transações verificadas são do pacote da CLI, realizadas pelo pacman.

### Resultado observado

O `makepkg` verificou o SHA-256 da fonte e construiu o pacote atual em
`archlinux:base-devel` (`20261129.0.632636`). A revisão atual passou nos
38 testes do workspace, na checagem de formatação e no Clippy. Os espelhos
do Arch retornaram HTTP 403. Neste teste, Rust/Cargo 1.100.1 e o compilador
C já estavam disponíveis no contêiner. Foi usado `makepkg --nodeps`
apenas para dispensar o registro do Cargo na base de pacotes do builder,
com `glibc` e `libgcc` conferidos pelo pacman. A receita normal mantém
as dependências declaradas. O empacotador registrou referências ao diretório
de build nos binários. Houve um aviso de `fakeroot` durante a construção da
versão anterior. Ambas as versões produziram arquivos instaláveis.

Em outro contêiner Arch descartável, com rede desabilitada,
`scripts/test-unify-package` instalou `0.1.0.r15.gd17a3ad-1`, atualizou para
`0.1.0.r16.g661f3eb-1` pelo repositório de teste assinado e removeu o pacote.
A CLI registrou 172 entradas Pacman e um inventário íntegro em ambas as
versões. O arquivo SQLite manteve o mesmo SHA-256 após a atualização e
após a remoção, comparado antes e depois de cada transação. Os pacotes
locais e os logs estão em `work/unify-validation/`. O teste ainda precisa
ser repetido com a mídia e a sessão gráfica da distro para o aceite de ISO.

## Experiência planejada

- Exibir um aplicativo lógico com suas instalações e opções de origem. Por instalação, mostrar provedor, escopo, versão, identificador nativo e origem quando informada. Separar os resultados do inventário salvo de futuros resultados de catálogos de descoberta.
- Agrupar somente a partir de vínculos exatos aceitos pelo Unify, como um ID AppStream associado por catálogo, um identificador declarado pelo provedor ou um mapeamento explícito. Preservar cada provedor, escopo e localizador da instalação. Registros ambíguos mantêm IDs `native:` separados. As classes de confiança descrevem a evidência da identidade. Distribuição autenticada, propriedade da instalação e autorização de alteração exigem validações próprias. [Resolução de identidade](https://github.com/Personed/Unify/blob/661f3eb252d4fff7c2e3d732d9470da0ca3768c3/crates/unify-core/src/identity.rs)
- Exibir ações conforme a implementação efetiva e a disponibilidade do provedor. Tratar ausência da ferramenta, escopo indisponível e ação sem suporte como estados distintos. Priorizar Pacman na distro. Flatpak, AppImages gerenciadas e outras origens ganham operações conforme seus provedores amadurecerem. A descoberta de pacotes locais e de AppImages não comprova suporte de gerenciamento. AUR exige integração própria e testes de origem, construção e autorização.
- Usar um painel para atualizações, progresso e resultados. Representar espera por autorização, espera por lock, execução e resultado por operação e provedor. Mostrar fases quando o gerenciador não oferecer progresso mensurável. Um lote pode conter êxitos e falhas parciais. Apresentar quais instalações mudaram após nova leitura.
- Delegar a resolução de dependências, os locks e as transações ao gerenciador. No Arch, atualizar a base em uma transação completa equivalente a `pacman -Syu`. Uma interação iniciada sobre um único pacote deve revelar o plano completo antes da confirmação se acionar a atualização da base. Evitar atualizar o banco de repositórios para uma atualização seletiva.
- Permitir interrupção antes do início. Durante uma transação, oferecer cancelamento apenas onde o provedor tiver um mecanismo suportado e testado, com o alcance visível. Após conclusão ou falha parcial, reler o estado pelo gerenciador e indicar a recuperação que ele permite. A transação do SQLite cobre o inventário. Rollback de aplicativos depende da operação nativa e não é atômico entre provedores.
- Atualizar a cópia distribuída do Unify pelo pacman. A manutenção da distro escolhe a revisão upstream, atualiza a receita e valida o pacote antes da publicação no repositório assinado. A CLI e a futura interface compartilham esse mecanismo, preservando o inventário e os dados do usuário na atualização ou remoção.

## Aceite para ISO e central padrão

1. Resolver os termos de redistribuição, fixar uma revisão e validar fontes, dependências, instalação, atualização e remoção do pacote. Conferir as transações em VM descartável, a preservação do estado do usuário, a integridade das assinaturas e o inventário antes e depois da transação.
2. Antes de incluir a CLI na ISO, validar o boot live e o primeiro login instalado, a descoberta Pacman como usuário comum e as respostas para provedores ausentes. Confirmar que a inclusão mantém o ciclo de construção, instalação e atualização e a documentação identifica a entrega como CLI de inventário.
3. Para adoção gráfica, validar a interface Wayland na sessão Hyprland, o lançador na Caelestia, a autorização em sessões de usuário e a operação com locks concorrentes, falhas, cancelamento e resultados parciais. Conferir que o usuário mantém suas escolhas de origem, configurações e dados.
4. Anunciar só o que foi testado na versão distribuída. A adoção como central padrão depende de operações reais pelo caminho Pacman, tratamento de autorização e falhas, documentação compatível e evidência em instalações descartáveis. O ciclo de pacotes, ISO, instalação e atualização de Link-OS segue como prioridade.
