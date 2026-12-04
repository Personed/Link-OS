# Link OS

Distribuição Arch Linux para desktop e jogos, com Hyprland, Caelestia, zram Zstd e preferência por aplicativos em Rust. A evolução é acompanhada por tarefas e evidências até a aceitação como sistema principal.

**[Abrir painel de evolução](https://personed.github.io/Link-OS/)** · **[Ver tarefas](https://github.com/Personed/Link-OS/issues)** · **[Ver marcos](https://github.com/Personed/Link-OS/milestones)**

## Estado do projeto

O código da distro e a integração experimental do Unify estão publicados no [commit inicial](https://github.com/Personed/Link-OS/commit/700c2130cb50c2fd8272983a82903339642649be). O planejamento registra essa entrega como **publicada, aguardando auditoria**. As issues e o site relacionam os próximos passos às evidências que ainda precisam ser produzidas ou revisadas.

A primeira ISO de desenvolvimento foi construída em ambiente descartável. O painel acompanha os critérios de boot, instalação e uso diário. [Relatório da LOS-009](docs/planning/ISO_BUILD_VALIDATION.md)

Os testes iniciais da distro serão em máquinas virtuais. O hardware previsto para uma fase futura é **Ryzen 5 4600G, 16 GB de RAM e Radeon RX 580 de 8 GB**. A máquina principal não participa da etapa atual.

## Documentação

| Documento | Conteúdo |
| --- | --- |
| [PRD](docs/planning/PRD.md) | Objetivos, requisitos e critérios do produto |
| [SDD](docs/planning/SDD.md) | Arquitetura de referência e decisões técnicas |
| [Roadmap](docs/planning/ROADMAP.md) | Nove marcos, dependências e critérios de saída |
| [Prontidão](docs/planning/READINESS.md) | Oito critérios obrigatórios para aceitar uma candidata |
| [Estado observado](docs/planning/BASELINE.md) | O que foi relatado, inspecionado e ainda não validado |
| [Hardware](docs/planning/HARDWARE.md) | Matriz futura da máquina de referência |
| [Unify](docs/planning/UNIFY.md) | Integração progressiva da central de aplicativos |
| [Desempenho](docs/planning/PERFORMANCE.md) | M8: benchmarks, otimizações nativas e preservação de design e funcionalidades |
| [Operação do projeto](docs/planning/PROJECT_OPERATIONS.md) | Como usar issues, evidências e automação do painel |

## Como acompanhar

As issues são a lista operacional de tarefas. Cada item inicial tem um ID `LOS-XXX`, fase, prioridade, dependências, critérios de aceite e evidências esperadas. Os marcos vão da auditoria da implementação até a validação em hardware e uso diário; a evolução futura do Unify e a otimização nativa de desempenho têm marcos paralelos opcionais.

O painel é atualizado por GitHub Actions após alterações relevantes nas issues, commits em `main`, eventos de release, execução manual e coleta periódica. A data da coleta fica visível. Fechar uma issue sem registrar e revisar sua evidência não aprova um critério de prontidão.

## Estrutura desta entrega

```text
.github/            Workflows e modelos de issues
docs/planning/      Documentos de produto, projeto e operação
project/            Catálogo, configuração e evidências versionadas
scripts/project.py  Sincronização das tarefas e geração do site
site/               Interface estática do painel
tests/project/      Verificação das regras de prontidão
```

A entrega existente foi preservada no histórico. Antes de enviar novas alterações do ambiente do Codex, faça `fetch`, inspecione o histórico remoto e concilie o planejamento. Não use `force push` para substituir o trabalho publicado.

## Construir e testar a distribuição

A identidade e as versões de integração ficam em [project.conf](project.conf). O código existente usa pacman para instalar e atualizar a base Arch e os pacotes próprios. O [relatório da implementação](docs/VALIDATION.md) descreve testes locais e em contêiner, além das limitações que impediram a geração completa da ISO naquele ambiente. Esses resultados relatados devem ser revisados na auditoria do baseline.

Em um builder Arch descartável, seguindo os requisitos de [BUILD.md](docs/BUILD.md):

```bash
scripts/check
scripts/build-packages
scripts/build-repo
scripts/build-iso
```

Use [INSTALL.md](docs/INSTALL.md) para testar UEFI e instalação em disco virtual vazio. A documentação original também inclui [arquitetura da implementação](docs/SDD.md), [roadmap da implementação](docs/ROADMAP.md), [release](docs/RELEASE.md), [EAC](docs/EAC.md) e [Unify](docs/UNIFY.md). Os documentos em `docs/planning/` relacionam esse trabalho ao acompanhamento por issues.

## Verificação local do painel

Requisitos: Python 3.10 ou superior e Node.js para a verificação sintática do JavaScript. O site usa HTML, CSS e JavaScript sem dependências externas de runtime.

```bash
python3 scripts/project.py validate
python3 -m unittest discover -s tests/project -v
node --check site/app.js
python3 scripts/project.py build --offline --output dist
```

O modo offline gera uma prévia identificada como sem sincronização. Para uma coleta real de dados públicos, use `build --github`. O token do GitHub fica exclusivamente na automação; ele não é incluído no site.

O workflow **Project dashboard** sincroniza de forma idempotente labels, milestones e tarefas ausentes e publica somente `dist/` no GitHub Pages. **Project checks** verifica propostas de alteração sem credenciais de escrita.

Para configurar outro repositório ou importar a implementação existente, consulte [PROJECT_OPERATIONS.md](docs/planning/PROJECT_OPERATIONS.md).
