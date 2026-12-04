# Roadmap do Link-OS

O roadmap organiza a passagem da implementação relatada pelo Codex a uma release adequada ao uso diário. As [issues do GitHub](https://github.com/Personed/Link-OS/issues) são a lista operacional. Este documento estabelece a ordem, as dependências e os critérios de saída.

Não há datas de conclusão assumidas. Um marco avança quando suas evidências existem. O status apresentado no painel deve ser calculado a partir das fontes do projeto.

## Estado inicial

O mantenedor informou inicialmente que os prompts estavam concluídos no ambiente do Codex e que não havia autorizado o envio. Durante esta etapa, o remoto passou a conter o commit 700c2130cb50c2fd8272983a82903339642649be. O estado atual é **published_awaiting_audit**; a origem dessa mudança e seus limites estão em [BASELINE.md](BASELINE.md). A primeira ação é auditar a implementação publicada e preservar o trabalho existente.

A estrutura de gestão deve ser reconciliada com esse commit. Sua conclusão organiza o acompanhamento, mas não aprova a distribuição.

## Marcos

| Marco | Objetivo | Critério de saída | Dependência principal |
| --- | --- | --- | --- |
| M0 — Base e governança | Auditar o código publicado, reconciliar a arquitetura e estabelecer rastreabilidade | Commit auditável, inventário real, CI classificado e tarefas reconciliadas | Entrega do Codex observada no remoto |
| M1 — Build e artefatos | Construir pacotes, repositório e ISO reais | Build limpo, manifests, digests e logs reproduzíveis | M0 |
| M2 — Instalação | Validar mídia live e sistema persistente | Boot UEFI, instalação em disco virtual vazio e reboot sem a ISO | M1 |
| M3 — Desktop | Validar a experiência Hyprland/Caelestia e aplicativos | Cenários de sessão, áudio, rede, portais, arquivos e memória aprovados | M2 |
| M4 — Atualização e recuperação | Manter o sistema utilizável após mudanças e falhas | Atualização real e recuperação controlada ensaiadas em VM | M2; regressões de M3 avaliadas |
| M5 — Release e integridade | Preparar entrega pública verificável | Assinaturas, fontes, publicação, instruções e limitações coerentes com os artefatos | M1–M4 |
| M6 — Hardware e uso diário | Validar o perfil pessoal e a estabilidade continuada | Gates G7 e G8 aprovados no candidato identificado | M5 e decisão futura do mantenedor |
| M7 — Unify | Integrar progressivamente a central de aplicativos | Capacidades reais, pacote e experiência aprovados | M0; evolução independente do Unify |
| M8 — Desempenho e otimização nativa | Medir e otimizar kernel, binários, gráficos, memória, I/O e jogos sem nova camada obrigatória | A/B reproduzível, equivalência visual/funcional, regressões avaliadas, ganhos comprovados ou hipóteses rejeitadas com evidência | M0 para protocolo; M2/M3 para baseline instalado; M6 e autorização para validação física |

M7 e M8 são evoluções paralelas. Não bloqueiam os marcos básicos nem alteram G1–G8. Defeitos reais impeditivos continuam sujeitos às regras de bloqueio existentes. A promoção de otimizações exige revalidação dos gates afetados.

## Critérios por marco

### M0 — Publicação e auditoria

O código do Codex deve ser preservado e identificado por commit. A auditoria classifica cada capacidade como implementada, executada, validada ou ainda desconhecida.

As issues de trabalho precisam ser ajustadas à implementação encontrada. Uma funcionalidade já presente passa por verificação; não deve ser reimplementada apenas para cumprir a redação inicial de uma tarefa.

### M1 — ISO real

A saída é um arquivo ISO verificável construído a partir do conjunto declarado. Pacotes próprios, pacotes externos e dependências da base devem ter origem rastreável.

Uma pipeline que prepara configuração ou testa scripts, mas não produz a imagem, não encerra este marco.

### M2 — Instalação em VM

O cenário mínimo inclui boot da mídia, uso do instalador, instalação em disco descartável, retirada da mídia e novo boot no sistema instalado.

O teste verifica conta, identidade, armazenamento, rede, kernel, serviços e ausência das permissões especiais do live no destino.

### M3 — Experiência de desktop

A aceitação cobre ações do usuário, como abrir arquivos, escolher aplicativos, reproduzir áudio, bloquear e retornar à sessão. Inclui portais e comportamento de memória.

Testes virtuais registram seus limites. A validação da GPU e dos periféricos reais permanece em M6.

### M4 — Continuidade e recuperação

O sistema deve receber uma atualização real e preservar configurações pessoais. Uma falha controlada deve ter uma rota de recuperação ensaiada.

A recuperação precisa manter os arquivos do sistema e a inicialização consistentes. Preservar dados é parte do resultado.

### M5 — Candidato distribuível

A publicação contém os artefatos reais, digests, assinaturas aplicáveis, versões, instruções de instalação e limitações verificadas. A custódia das chaves e o caminho de atualização estão definidos.

O projeto pode disponibilizar uma ISO de teste ou um release candidate antes do aceite de uso diário, desde que o estágio fique explícito.

### M6 — Perfil pessoal

O hardware futuro informado é Ryzen 5 4600G, 16 GB de RAM e Radeon RX 580 de 8 GB. A máquina não será usada nesta etapa de planejamento e validação inicial.

O detalhamento, a preparação do teste físico e a migração só começam quando o mantenedor decidir. Após a aprovação técnica do hardware, o aceite exige pelo menos 14 dias de uso controlado, dois ciclos completos de atualização, aplicações essenciais e recuperação avaliadas, além da aceitação explícita do mantenedor registrada em G8.

Fortnite permanece no escopo pessoal solicitado. Seu aceite exige evidência no ambiente final.

### M7 — Unify

A integração começa pela revisão do estado real de [Personed/Unify](https://github.com/Personed/Unify), seguida de empacotamento e testes das capacidades existentes.

A promoção à central padrão depende da maturidade dos backends, da interface e do tratamento de falhas. O Link-OS não assumirá funcionalidades apenas porque estão previstas no plano do Unify.

### M8 — Desempenho e otimização nativa

Começar por LOS-039 (protocolo de benchmarks), seguido de baseline instalado e experimentos isolados. Avaliar drivers por hardware, kernel linux-link experimental, builds seletivas, ZRAM/reclaim, Hyprland, Caelestia/Quickshell, boot/I/O, jogos e migração seletiva para Rust. Não reescrever o Linux, adicionar um intermediário obrigatório ou reduzir o design. Validar comparativamente em hardware apenas após autorização. Ver [plano de desempenho](PERFORMANCE.md).

## Estados de entrega

| Estado | Significado |
| --- | --- |
| Planejamento e auditoria | Código ou evidências ainda estão sendo reconciliados |
| Alfa | Existe uma ISO para testar o caminho inicial; limitações são esperadas e listadas |
| Beta | Instalação e funções principais têm evidências; validações e correções continuam |
| Release candidate | Artefato fixado para testes finais; qualquer alteração material exige reavaliação |
| Pronto para o perfil pessoal | G1–G8 aprovados para a versão e o hardware declarados |
| Manutenção | Correções, atualizações, revalidações e expansão da matriz |

## Regra de continuidade

Bloqueios externos são registrados nas issues com a próxima ação verificável. O trabalho independente continua quando possível.

Reabrir uma falha relevante pode rebaixar a prontidão do candidato. Uma tarefa cancelada permanece no histórico, mas não acrescenta crédito de entrega.

As regras e evidências exigidas estão em [READINESS.md](READINESS.md). O perfil físico está em [HARDWARE.md](HARDWARE.md).

