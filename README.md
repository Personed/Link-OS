# Link OS

Distribuição Arch Linux para desktop e jogos, com Hyprland, Caelestia, zram com Zstd e preferência por aplicativos em Rust. O projeto mantém os scripts da distro e um painel público com as evidências de cada etapa.

**[Painel do projeto](https://personed.github.io/Link-OS/)** · [Issues](https://github.com/Personed/Link-OS/issues) · [Marcos](https://github.com/Personed/Link-OS/milestones)

## Estado do projeto

O projeto registra uma ISO de desenvolvimento e ensaios de boot UEFI, instalação e primeiro boot em máquinas virtuais. Consulte o [registro de evidências](project/evidence.json) para identificar a candidata, o commit e o SHA-256 associados a esses resultados. A [matriz de prontidão](docs/planning/READINESS.md) define os critérios para avançar até o uso diário.

A referência para a fase de hardware é um **Ryzen 5 4600G, 16 GB de RAM e Radeon RX 580 de 8 GB**. Veja o [plano de hardware](docs/planning/HARDWARE.md) para os testes previstos nessa etapa.

## Construir e testar em VM

Prepare uma VM Arch Linux **x86_64** descartável conforme o [guia de build](docs/BUILD.md). A identidade e as versões de integração ficam em [project.conf](project.conf).

```sh
scripts/check
scripts/build-packages
scripts/build-repo
scripts/build-iso
```

Siga o [guia de instalação](docs/INSTALL.md) em outra VM, com firmware UEFI e disco virtual vazio de pelo menos 24 GiB. Consulte a [validação da ISO](docs/planning/ISO_BUILD_VALIDATION.md), o [relatório de boot live](docs/planning/LIVE_BOOT_VALIDATION.md) e a [revalidação do instalador](docs/planning/INSTALLER_REVALIDATION.md) antes de interpretar os resultados.

## Documentação

| Assunto | Referência |
| --- | --- |
| Objetivos e requisitos | [PRD](docs/planning/PRD.md) |
| Arquitetura | [SDD](docs/planning/SDD.md) e [implementação](docs/SDD.md) |
| Entregas e critérios de aceitação | [Roadmap](docs/planning/ROADMAP.md) e [prontidão](docs/planning/READINESS.md) |
| Empacotamento e publicação | [Release](docs/RELEASE.md) e [repositório assinado](docs/planning/REPOSITORY_TRUST_VALIDATION.md) |
| Desempenho | [Protocolo de benchmarks](docs/planning/BENCHMARK_PROTOCOL.md) e [plano de otimização](docs/planning/PERFORMANCE.md) |
| Compatibilidade em jogos | [EAC](docs/EAC.md) |
| Central de aplicativos | [Planejamento da integração com Unify](docs/planning/UNIFY.md) |
| Contribuição | [Guia de contribuição](CONTRIBUTING.md) e [operação do projeto](docs/planning/PROJECT_OPERATIONS.md) |

## Acompanhar e verificar o painel

As issues `LOS-XXX` registram dependências, critérios de aceitação e evidências esperadas. O painel reúne esses dados com a candidata e a data da coleta. A aprovação de cada critério depende da revisão da evidência correspondente.

Para gerar uma prévia local, use Python 3.10+ e Node.js:

```sh
python3 scripts/project.py validate
python3 -m unittest discover -s tests/project -v
node --check site/app.js
python3 scripts/project.py build --offline --output dist
```

O [workflow Project dashboard](.github/workflows/project-pages.yml) publica o painel estático no GitHub Pages. O [guia de operação](docs/planning/PROJECT_OPERATIONS.md) detalha a coleta, a estrutura de `project/` e a relação entre issues e evidências.
