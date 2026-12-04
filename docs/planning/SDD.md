# SDD do Link-OS

Versão do documento: 0.1. Data de referência: 3 de dezembro de 2026.

## Estado e finalidade

Este documento especifica a arquitetura de referência do Link-OS e do seu acompanhamento público. O remoto contém o commit 700c2130cb50c2fd8272983a82903339642649be, observado durante esta etapa. Seu estado é **published_awaiting_audit**. A arquitetura abaixo é um contrato a reconciliar com esse código; presença de arquivos e resultados descritos não demonstram funcionalidades validadas. A cronologia está em [BASELINE.md](BASELINE.md).

A importação posterior deve preservar o histórico de planejamento e comparar a implementação com este contrato. Desvios aceitáveis viram decisões documentadas; lacunas comprovadas viram issues.

## Fronteiras do sistema

| Componente | Responsabilidade |
| --- | --- |
| Fontes da distro | Composição, configurações, empacotamento, instalador e automação |
| Pacotes da base | Kernel geral, bibliotecas e ferramentas provenientes dos repositórios selecionados |
| Pacotes próprios | Defaults, identidade, integrações e ferramentas do Link-OS |
| Repositório pacman | Distribuição de pacotes e metadados assinados |
| ISO live | Inicialização, diagnóstico e instalação |
| Sistema instalado | Ambiente persistente do usuário, atualizado pelos gerenciadores escolhidos |
| Unify | Inventário e capacidades de gerenciamento de aplicativos efetivamente implementadas no projeto independente |
| GitHub Issues | Registro operacional de trabalho, decisões e bloqueios |
| Evidências versionadas | Resultados que sustentam o aceite de uma versão |
| GitHub Pages | Visualização pública das tarefas, marcos e prontidão |

O site de acompanhamento não possui credenciais do usuário e não executa instalação, atualização ou alteração do computador visitante.

## Arquitetura da distro

### Plataforma e kernel

A composição inicial é x86_64/UEFI com linux-zen. A seleção final de versões deve ser fixada no conjunto usado para construir cada ISO. O perfil archiso precisa manter coerência entre kernel, módulos, presets de initramfs e configuração de boot.

O marco M8 avaliará kernel upstream/Zen/CachyOS, sched_ext, MGLRU, PSI, cgroups v2 e variantes de build por evidência. Uma variante linux-link é experimental, não substitui o kernel estável sem ensaios e mantém recuperação e módulos compatíveis. O Linux não será reescrito em Rust; usar Rust for Linux apenas em novos componentes justificados. O caminho crítico não terá daemon intermediário obrigatório: otimizar diretamente kernel, drivers, compositor e serviços existentes. O perfil EAC fica separado e não recebe alterações incompatíveis com sua cadeia de confiança. Consultar [PERFORMANCE.md](PERFORMANCE.md).

Liquorix e LTS são extensões posteriores. O caminho EAC é um perfil de inicialização próprio, quando integrado, e preserva as condições de confiança exigidas pela implementação escolhida.

Flags de compilação específicas da máquina de build não devem ser impostas a binários distribuídos sem uma definição explícita do conjunto mínimo de instruções suportado.

### Composição e dependências

O conjunto de dependências deverá ser registrado com versões de pacotes, commits de fontes externas, checksums e versão das ferramentas. Dependências da Caelestia e do Quickshell precisam ser avaliadas em conjunto com Hyprland e Qt.

PKGBUILDs externos usados na distribuição passam por revisão e construção em ambiente limpo. A instalação da ISO consome os binários aprovados. O estado de branches externas no momento de uma reconstrução não deve alterar silenciosamente o conteúdo da release.

Usar um snapshot da base pode ajudar a reconstruir o conjunto. Pacotes externos também precisam ser preservados ou ter fontes suficientes para reconstrução. Rastreabilidade não equivale, sem verificações adicionais, a identidade byte por byte.

### Configurações como pacotes

Os pacotes próprios representam dependências básicas, desktop, memória, instalador, identidade, acesso ao repositório e ferramentas da distro.

Defaults do fornecedor ficam separados das preferências locais. Quando uma atualização exigir migração, ela precisa ser idempotente, documentada e testada com um usuário já existente. A restauração de defaults não deve ocorrer silenciosamente a cada login.

O overlay airootfs contém apenas o que pertence ao ambiente live. O destino recebe suas configurações pelos pacotes ou por uma implantação cuja equivalência tenha sido verificada.

### Desktop

Hyprland fornece a composição; Caelestia e Quickshell fornecem a experiência visual. Uma estratégia única de sessão deve coordenar variáveis de ambiente, autostart e ciclo de vida dos serviços.

A integração abrange PipeWire, gerenciamento de áudio, rede, autenticação gráfica, portais, associações MIME, bloqueio, energia e dispositivos removíveis.

COSMIC Files e COSMIC Text Editor serão tratados como aplicativos da sessão Hyprland. Seus recursos precisam ser testados nessa composição. O suporte a prévias do Yazi depende do terminal e dos componentes efetivamente incluídos.

A seleção Rust não altera a semântica dos comandos utilizados pelos scripts de instalação e manutenção.

### Memória e armazenamento

O ponto de partida proposto para zram-generator é:

| Chave | Valor inicial |
| --- | --- |
| Seção | zram0 |
| zram-size | min(ram / 2, 8192) |
| compression-algorithm | zstd |
| swap-priority | 100 |
| vm.swappiness | 100, sujeito ao ensaio de memória |

A configuração é distribuída por pacote. O teste observa o dispositivo criado, o algoritmo ativo, o uso real de memória, a responsividade sob pressão e a política de zswap.

O sistema instalado terá Btrfs com compressão Zstd em nível baixo como escolha inicial. A configuração de subvolumes, dados pessoais, cache, logs e snapshots precisa ser documentada no instalador real.

Uma operação de recuperação deve restaurar uma combinação coerente de sistema, kernel, módulos, initramfs e boot. A existência de snapshots, isoladamente, não prova que essa recuperação funciona.

### Instalação e identidade

Archinstall é o instalador inicial proposto. A versão distribuída e o schema de configuração precisam ser verificados juntos.

Os testes usam discos virtuais descartáveis e seleção explícita do alvo. O sistema instalado deve gerar sua própria identidade, usuário e configuração de boot, sem herdar credenciais, autologin ou permissões especiais da sessão live.

Os cenários de instalação precisam distinguir conexão disponível, falha de download, interrupção e nova tentativa. A interface deve indicar quais cenários são suportados.

## Atualização e entrega

O repositório de pacotes fornece banco, assinaturas e binários. As chaves públicas e a configuração de acesso chegam pelo processo de instalação. Chaves de desenvolvimento devem ser identificadas; chaves privadas ficam fora dos fontes e dos artefatos públicos.

O caminho de atualização é uma operação completa e coerente da base selecionada. Atualizações de Qt, Hyprland ou bibliotecas que afetem pacotes próprios exigem ensaios e, quando necessário, reconstrução.

Uma release deve ligar:

1. Commit da composição.
2. Versões e fontes dos pacotes.
3. Identidade do ambiente de build.
4. Arquivo ISO e seu digest.
5. Checksums e assinaturas.
6. Logs e evidências de instalação.
7. Limitações conhecidas e instruções de recuperação.

O CI deve bloquear uma publicação que declare sucesso sem os artefatos exigidos. Um job que apenas verifica documentos não é um build da ISO.

## Unify e distroctl

O Unify permanece em [Personed/Unify](https://github.com/Personed/Unify). A integração fixa uma revisão, declara dependências e testa o pacote no Link-OS. Melhorias gerais pertencem ao projeto Unify.

A referência examinada nesta conversa descreve uma CLI de inventário somente leitura. Sua [arquitetura](https://github.com/Personed/Unify/blob/main/ARCHITECTURE.md) mantém os gerenciadores nativos como responsáveis pelas instalações e não oferece atomicidade global entre provedores. O [plano mestre](https://github.com/Personed/Unify/blob/main/docs/MASTER_PLAN.md) prevê expansão de capacidades e interface gráfica; a revisão utilizada na integração deve ser reavaliada.

A distroctl será uma ferramenta de diagnóstico do sistema. Sua saída humana e JSON deve distinguir saudável, falha, indisponível e não aplicável. Ela não se transforma em um segundo gerenciador de aplicativos.

Quando a integração permitir notificações e operações gráficas, haverá um ponto de apresentação coordenado. Capacidades inexistentes continuam indisponíveis. Identidades ambíguas não são unificadas pelo nome de exibição.

## Perfil EAC

A integração deverá confirmar os requisitos atuais nas fontes oficiais, incluindo a cadeia assinada, Secure Boot, measured boot, TPM, IOMMU, lockdown, kexec e BPF LSM.

Os binários, módulos e boot manager escolhidos devem conservar a cadeia de confiança exigida. A assinatura de um pacote pacman ou do download da ISO não substitui a assinatura de boot.

As ferramentas de diagnóstico fornecem evidência técnica parcial. O aceite de Fortnite requer uma sessão real no ambiente final e a identificação da versão testada. Mudanças no kernel, runtime, firmware ou política do jogo podem exigir revalidação.

Fontes de referência:

- [Epic — EAC Linux v2](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2).
- [Epic — Fortnite no Linux em beta](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta).
- [CachyOS — integração EAC](https://wiki.cachyos.org/configuration/easy_anti_cheat/).

Esta fase não modifica firmware ou chaves na máquina principal.

## Arquitetura do acompanhamento

### Fontes de verdade

| Informação | Fonte |
| --- | --- |
| Trabalho operacional e discussão | Issues do GitHub |
| Escopo, prioridade, dependências e marcos | Catálogo versionado do projeto, reconciliado com as issues |
| Critérios de aceite | PRD, READINESS e corpos das issues |
| Comprovação de funcionamento | Registros versionados em project/evidence.json e seus artefatos |
| Publicação de arquivos de distribuição | Releases e seus assets |
| Resultado de automação | Execuções reais do GitHub Actions |
| Visualização | Snapshot gerado para o site |

O catálogo permite identificar tarefas por um ID estável. O número da issue e o ID estável têm funções diferentes: o primeiro endereça a discussão; o segundo preserva o vínculo do planejamento.

A sincronização deve ser idempotente, reaproveitar issues existentes e preservar comentários e decisões humanas. O painel não mantém uma lista independente de tarefas editável no navegador.

### Estados operacionais e evidências

Estados de trabalho podem incluir a fazer, em andamento, bloqueado, aguardando validação, validado e cancelado. Uma issue encerrada como concluída sem evidência adequada permanece sem crédito no gate correspondente. Uma issue encerrada como não planejada não representa uma entrega.

Um registro de evidência deve permitir identificar requisito ou gate, resultado, commit, artefato quando aplicável, ambiente, momento da execução, método e relatório. Os nomes exatos dos campos são definidos no schema implementado e validados pela automação.

Uma evidência só pode sustentar o escopo que mediu. Teste em VM não comprova um dispositivo físico. Um diagnóstico de configuração EAC não comprova uma partida. A aprovação de uma versão não é automaticamente herdada por outra combinação de componentes.

### Geração do site

O site é estático, em português, responsivo e acessível. Seu build coleta dados permitidos do GitHub e produz um snapshot com horário de coleta e situação da sincronização.

O browser recebe dados públicos preparados para exibição. Tokens, secrets, logs com dados pessoais e chaves não são incorporados ao site. O conteúdo de issues é tratado como entrada não confiável e exibido de forma segura.

Falhas de coleta devem produzir um estado indisponível ou desatualizado, com explicação. Elas não devem transformar tarefas desconhecidas em concluídas.

A publicação no GitHub Pages precisa ser habilitada no repositório. A automação utiliza permissões delimitadas e publica somente o artefato estático construído. O fluxo de status é independente do fluxo que produzirá a ISO.

### Informações visíveis

A página inicial apresenta prontidão comprovada, estágio atual, próximo passo, bloqueios e data da atualização. O roadmap mostra os marcos M0–M7. A lista de tarefas permite filtros relevantes e leva às issues. Os documentos e evidências permanecem acessíveis por links claros.

“Sem ISO publicada”, “sem build verificado” e “aguarda auditoria” são estados válidos do produto. Não serão substituídos por contagens, versões ou badges fictícios.

## Observabilidade e testes

A validação da gestão cobre schema de dados, vínculos de tarefas, cálculo de prontidão, classificação de encerramentos, falha da API e geração estática. A revisão visual verifica desktop, celular, teclado e legibilidade.

A validação da distro segue [READINESS.md](READINESS.md). Logs públicos devem remover dados pessoais e segredos antes da publicação.

## Decisões pendentes

A auditoria do código existente, a forma de hospedagem dos pacotes, a gestão das chaves de produção, o layout real de instalação, a versão candidata e a matriz completa do hardware continuam pendentes de evidência.

Essas decisões pertencem às issues dos marcos correspondentes. A documentação será reconciliada com a implementação publicada, preservando a distinção entre proposta, código observado, resultado documentado e comportamento verificado.

## Referências técnicas

- [Archiso](https://gitlab.archlinux.org/archlinux/archiso) e [manual mkarchiso](https://man.archlinux.org/man/archiso/mkarchiso.1).
- [Archinstall](https://github.com/archlinux/archinstall).
- [Hyprland](https://wiki.hypr.land/) e [Caelestia](https://github.com/caelestia-dots/shell).
- [Zram Generator](https://github.com/systemd/zram-generator).
- [GitHub Pages](https://docs.github.com/en/pages).

