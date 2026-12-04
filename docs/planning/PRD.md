# PRD do Link-OS

Versão do documento: 0.1. Data de referência: 3 de dezembro de 2026.

## Objetivo

O Link-OS será uma distribuição baseada em Arch Linux para desktop e jogos, com Hyprland, Caelestia, zram com Zstd e preferência por aplicativos em Rust. O produto deve chegar a uma ISO instalável, atualizável e recuperável, com evidências suficientes para o mantenedor decidir quando adotá-lo como sistema principal.

A evolução será acompanhada pelas [issues do projeto](https://github.com/Personed/Link-OS/issues) e pelo painel publicado no GitHub Pages. A primeira entrega de gestão organiza requisitos, arquitetura, tarefas e evidências. Ela não representa, por si só, uma ISO validada.

## Situação de partida

| Informação | Classificação |
| --- | --- |
| O mantenedor informou que o Codex concluiu os dois prompts de implementação | Implementação relatada |
| O mantenedor informou inicialmente que não havia autorizado o envio dos arquivos | Declaração histórica; nenhuma autorização posterior é inferida |
| O repositório remoto não continha commits no levantamento inicial | Observação histórica em 03/12/2026 |
| O remoto passou a conter o commit 700c2130cb50c2fd8272983a82903339642649be, “Implementa a base do Link-OS” | Código publicado, aguardando auditoria |
| O relatório de validação publicado descreve testes locais e de contêiner, e declara a ISO completa, VM e hardware pendentes | Relato versionado, ainda sem auditoria desta etapa |
| Ryzen 5 4600G, 16 GB de RAM e Radeon RX 580 de 8 GB | Hardware futuro informado pelo mantenedor |
| A máquina principal não será usada nesta etapa | Restrição explícita |

O estado atual é **published_awaiting_audit**. A auditoria deve reconhecer o código já publicado e confrontar suas evidências com os requisitos. As tarefas de implementação poderão se transformar em tarefas de verificação ou correção. A cronologia e a referência do commit estão em [BASELINE.md](BASELINE.md).

## Público e uso

O usuário principal é o mantenedor que deseja acompanhar o trabalho do Codex, testar a distribuição e, posteriormente, migrar seu uso diário. Implementadores precisam encontrar requisitos e critérios de aceite inequívocos. Validadores precisam reproduzir os testes e identificar a versão efetivamente examinada.

O painel deve responder, em linguagem simples:

1. Em que estágio o projeto está?
2. Qual é a próxima tarefa útil?
3. O que bloqueia uma ISO de teste ou uma release estável?
4. Quais funcionalidades estão implementadas e quais foram verificadas?
5. O que ainda falta para a adoção como sistema principal?

## Escopo do produto

### Base inicial

A composição proposta é Arch Linux x86_64 com UEFI, linux-zen, Hyprland e Caelestia. O sistema instalado usará pacman e pacotes próprios de configuração. O armazenamento inicial proposto é Btrfs com compressão Zstd. A configuração de memória será distribuída como pacote, usando zram-generator e Zstd.

A seleção inicial de aplicativos inclui COSMIC Files, COSMIC Text Editor, Alacritty e Yazi, além de ferramentas Rust de terminal. As versões e dependências devem ser confirmadas na auditoria do código existente.

A preferência por Rust orienta escolhas de implementação. O aceite de desempenho dependerá de medições, estabilidade e integração. O marco M8 — Desempenho e otimização nativa — acrescenta uma frente paralela de pesquisa, implementação seletiva e validação, sem alterar os gates obrigatórios da primeira aceitação.

O produto preserva integralmente o design e funcionalidades: blur, animações, transparências, widgets, integração da sessão e serviços essenciais. Não congelar aplicativos/abas, retirar funções ou diminuir qualidade visual para atingir metas. Otimizações devem ocorrer nos componentes existentes, sem um daemon obrigatório que intermedeie operações das aplicações. O kernel Linux não será reescrito em Rust; Rust for Linux e migrações de componentes próprios são avaliados seletivamente. Metas exploratórias e metodologia A/B estão no [plano de desempenho](PERFORMANCE.md).

### Unify

O [Unify](https://github.com/Personed/Unify) permanece um projeto independente e é a futura central de aplicativos do Link-OS. A distro terá responsabilidades de empacotamento, configuração e teste da versão escolhida.

A interface gráfica completa do Unify e capacidades ainda não validadas não bloqueiam a primeira ISO instalável. A promoção do Unify a central padrão depende de suas operações reais, das condições de distribuição definidas pelo mantenedor e dos testes no Link-OS.

### Jogos e EAC

Fortnite integra o objetivo de uso solicitado. Sua validação permanece requisito para declarar o perfil pessoal pronto, salvo mudança explícita de escopo registrada pelo mantenedor.

A compatibilidade deve ser verificada para uma combinação identificada de hardware, firmware, kernel, módulos, boot, runtime e versão do jogo. Instalar um pacote com nome EAC não constitui aceite. A implementação assinada do CachyOS é uma alternativa a investigar; não existe decisão de recompilar ou reassinar esses componentes nesta etapa.

### Evoluções posteriores

Liquorix, kernel LTS adicional, instalador Calamares e configurações extras de desktop serão avaliados após a consolidação do caminho principal. Expansões não devem impedir a entrega e validação da composição escolhida.

## Requisitos funcionais

| ID | Requisito | Critério de aceite | Gate |
| --- | --- | --- | --- |
| RF-01 | Registrar e auditar a implementação existente | Commit acessível; inventário de arquivos; comandos e resultados classificados; decisões reconciliadas | G1 |
| RF-02 | Construir pacotes próprios e ISO | Build limpo bem-sucedido; fontes registradas; ISO real com digest, manifesto e log | G2 |
| RF-03 | Iniciar o ambiente live | Boot UEFI em VM; sessão gráfica acessível; instalador disponível | G3 |
| RF-04 | Instalar e reiniciar | Instalação em disco virtual vazio; boot sem a mídia; usuário e serviços do destino válidos | G3 |
| RF-05 | Entregar desktop utilizável | Sessão, áudio, rede, portais, bloqueio e aplicativos aprovados nos cenários definidos | G4 |
| RF-06 | Ativar a política de memória | Dispositivo zram e algoritmo efetivos verificados; ensaio de pressão registrado | G4 |
| RF-07 | Atualizar o sistema | Atualização completa e coerente; pacote próprio atualizado; preferências preservadas; reboot aprovado | G5 |
| RF-08 | Recuperar uma instalação | Falha controlada e recuperação reproduzidas em VM; kernel, módulos, initramfs e boot coerentes | G5 |
| RF-09 | Publicar artefatos verificáveis | Origem, versão, checksums, assinaturas e instruções correspondentes ao artefato | G6 |
| RF-10 | Validar a máquina de referência | Evidência futura no perfil informado, com detalhes de firmware, drivers e periféricos | G7 |
| RF-11 | Sustentar uso diário controlado | Pelo menos 14 dias, dois ciclos de atualização, aplicações essenciais aprovadas e aceite explícito do mantenedor | G8 |
| RF-12 | Validar Fortnite no perfil de jogos | Teste real autorizado e relatório da cadeia EAC, sem extrapolar para torneios ou outros jogos | G8 |
| RF-13 | Integrar progressivamente o Unify | Versão fixada; capacidades inspecionadas; pacote testado; limites claros | M7 |
| RF-14 | Publicar um painel fiel ao projeto | Issues e evidências rastreáveis; indicação de atualização dos dados; estados desconhecidos explícitos | G1 |

## Requisitos de qualidade

**Confiabilidade.** Falhas de teste, ausência de evidência e limitações de acesso devem permanecer visíveis. Um pipeline verde de documentação não comprova boot ou estabilidade da distro.

**Recuperabilidade.** A distribuição deve possuir uma rota documentada e ensaiada para voltar a um estado utilizável. Snapshot sem ensaio de restauração não satisfaz esse requisito.

**Desempenho.** Registrar consumo em repouso, tempo de abertura, pressão de memória, frametimes quando relevantes e estabilidade. Comparações usam o mesmo hardware, carga, versão e condições. Metas numéricas serão aprovadas após uma linha de base real.

**Manutenibilidade.** Configurações duráveis são pacotes; preferências do usuário ficam separadas; atualizações têm trilha de versões. Alterações gerais no Unify pertencem ao projeto original.

**Segurança operacional.** A interface de usuário opera sem privilégios permanentes. Ações administrativas têm escopo definido. Segredos e chaves privadas não fazem parte do site nem dos artefatos públicos.

**Acessibilidade do painel.** Layout utilizável em desktop e celular; navegação por teclado; contraste suficiente; estados explicados por texto; links claros para evidências e issues.

## O que significa 100%

“100%” será usado apenas para a **prontidão comprovada do escopo definido**, com todos os gates obrigatórios G1–G8 aprovados e nenhuma falha impeditiva aberta. Isso descreve uma release e um perfil de uso determinados. Atualizações futuras continuam exigindo manutenção e nova avaliação de impacto.

O painel separará duas medidas:

- **Andamento das tarefas:** estado das issues rastreadas. Itens cancelados e expansões opcionais não representam funcionalidade entregue.
- **Prontidão comprovada:** gates aprovados mediante evidências. Uma issue fechada sem evidência não aprova um gate.

As regras completas estão em [READINESS.md](READINESS.md). O teste no PC principal é uma fase futura, iniciada somente por decisão do mantenedor.

## Política de priorização

| Prioridade | Uso |
| --- | --- |
| P0 | Bloqueia o próximo marco ou ameaça instalação, dados, atualização, recuperação ou integridade da release |
| P1 | Necessário para a experiência prevista e o aceite do marco |
| P2 | Melhoria ou expansão que pode ser entregue depois, conforme dependências |

A próxima ação é auditar o commit publicado, reconciliar os requisitos e revisar os resultados documentados. As issues devem refletir lacunas comprovadas, evitando repetir trabalho.

## Exclusões desta etapa

Esta etapa produz a estrutura de gestão e reconcilia o planejamento com o código observado no remoto. Instalação na máquina principal e alterações de firmware ou chaves de Secure Boot permanecem fora do escopo atual. A observação do commit publicado não constitui autorização para publicar outros trabalhos locais.

O projeto não assume compatibilidade universal de hardware, desempenho baseado somente na linguagem, suporte a todo jogo com anticheat, nem que o Unify já execute todas as operações previstas.

## Aprovação e mudanças

Mudanças de escopo, inclusive retirar Fortnite do perfil pessoal ou transformar um recurso opcional em obrigatório, devem ser registradas em uma issue de decisão e refletidas nos documentos e gates. O histórico deve preservar o motivo da alteração.

A lista operacional permanece nas [issues](https://github.com/Personed/Link-OS/issues); o [roadmap](ROADMAP.md) descreve a ordem dos marcos e seus critérios de saída.

