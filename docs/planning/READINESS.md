# Critérios de prontidão do Link-OS

Este documento define quando uma release pode ser considerada pronta para ser o sistema principal do mantenedor. O aceite pertence a uma versão, a um artefato e a um perfil de uso identificados.

A validação atual será em ambientes descartáveis. O PC principal não será utilizado nesta etapa. A prontidão pessoal permanece pendente até que o mantenedor escolha iniciar as fases físicas e de uso continuado.

## Regras gerais

1. Cada resultado precisa indicar o que foi testado, onde, como e em qual versão.
2. Fechar uma issue não aprova um gate automaticamente.
3. Implementação relatada, teste executado e comportamento validado são informações distintas.
4. Ausência de evidência mantém o resultado como pendente ou desconhecido.
5. Um teste em VM não valida o hardware físico.
6. Uma falha impeditiva aberta invalida o aceite correspondente.
7. Tarefas canceladas não contam como funcionalidades entregues.
8. Gates obrigatórios não podem ser removidos do cálculo sem uma decisão de escopo registrada.

## Gates obrigatórios

| Gate | Área | Evidência mínima | Saída |
| --- | --- | --- | --- |
| G1 | Base auditada | Commit da implementação, inventário real, resultados de auditoria e tarefas reconciliadas | Escopo e estado inicial confiáveis |
| G2 | Build e ISO | Build limpo, origem dos pacotes, ISO real, digest, manifests e logs | Artefato reconstruível a partir das entradas registradas |
| G3 | Instalação e boot | Boot live UEFI, instalação em disco virtual vazio, retirada da mídia e reinicialização | Sistema persistente inicializa e mantém sua identidade |
| G4 | Desktop e recursos | Cenários de sessão, aplicativos, áudio, rede, portais, arquivos e memória | Experiência principal aprovada no ambiente declarado |
| G5 | Atualização e recuperação | Atualização real e falha controlada com recuperação ensaiada | Continuidade de uso e preservação de dados verificadas |
| G6 | Integridade da release | Fontes, assinaturas, checksums, CI, notas e instruções conferidos | Entrega verificável e limites comunicados |
| G7 | Hardware pessoal | Relatório futuro no PC de referência e periféricos definidos | Perfil físico aprovado |
| G8 | Uso diário e aplicações | Janela de 14 dias, dois ciclos de atualização, essenciais e Fortnite avaliados | Candidato aceito para o uso pessoal declarado |

Uma aprovação pode reutilizar resultados anteriores apenas quando uma análise de impacto documentada demonstrar que continuam aplicáveis ao candidato. Mudanças materiais na base, kernel, drivers, instalador, boot ou gerenciadores exigem reavaliação.

## G1 — Auditoria da entrega do Codex

O commit 700c2130cb50c2fd8272983a82903339642649be já está disponível. O estado atual é **published_awaiting_audit**, conforme [BASELINE.md](BASELINE.md); nenhum gate é aprovado somente por essa publicação. A auditoria deve:

- Identificar commit, branch e fontes recebidas.
- Reconhecer os componentes já implementados.
- Registrar os comandos que realmente podem ser executados.
- Separar testes de lógica, testes de sistema e resultados apenas descritos.
- Atualizar as issues para corrigir lacunas verificadas.
- Preservar instruções e alterações do mantenedor.

Não é necessário reescrever o que estiver correto.

## G2 — Artefato de instalação

O relatório deve conter referência do build, commit, ambiente, conjunto de pacotes, arquivo ISO, digest e local de download verificável.

O build deve ser executado em ambiente limpo ou preparado de maneira reproduzível. A presença de uma configuração archiso não é evidência de geração da ISO.

A identidade byte por byte só será anunciada se duas construções comparáveis a demonstrarem. Antes disso, a meta é rastrear e reconstruir as entradas e a composição.

## G3 — Instalação persistente

O cenário obrigatório usa uma VM UEFI e um disco descartável vazio. Registre o tamanho do disco, memória, CPUs virtuais, firmware e configuração de dispositivos.

O resultado deve comprovar que a mídia inicializa, o instalador termina, a VM reinicia sem a ISO e o sistema de destino possui usuário, identidade, pacotes, armazenamento e serviços corretos.

Falhas de download ou interrupção devem produzir uma mensagem útil e um caminho de nova tentativa documentado para os cenários suportados.

## G4 — Desktop e memória

A matriz deve cobrir:

- Login, logout, bloqueio e retorno.
- Hyprland e Caelestia iniciados sem serviços duplicados.
- Rede e reprodução de áudio.
- Portais e seleção de arquivos.
- COSMIC Files e aplicativos padrão.
- Operações de arquivos com permissões e conflitos.
- Zram ativo com o algoritmo esperado.
- Pressão de memória sem congelamento permanente.
- Reinicialização e preservação das escolhas do usuário.

Recursos não disponíveis na VM são declarados como não testados nesse ambiente e transferidos para G7, sem aprovação fictícia.

## G5 — Atualizações e recuperação

Execute uma atualização real da base e de pelo menos um pacote próprio. Reinicie e repita os cenários essenciais.

Em ambiente descartável, provoque uma falha controlada e recupere a instalação. O relatório descreve a falha, o procedimento, o tempo observado e os dados preservados.

A recuperação deve contemplar a coerência entre sistema, kernel, módulos, initramfs e arquivos de boot. A existência de um snapshot ou script sem execução não encerra o gate.

## G6 — Release verificável

Confirme a correspondência entre fontes, artefatos e notas. Registre a política de assinatura, o mecanismo de verificação e a origem dos pacotes.

Verifique que nenhum segredo, credencial live reutilizável ou chave privada foi distribuído. A configuração de atualização precisa corresponder a um endpoint real e à política de confiança documentada.

A página de download deve mostrar estágio, limitações conhecidas e instruções de instalação e recuperação. Uma ISO experimental não recebe a classificação de sistema principal.

O campo candidate.releaseUrl precisa corresponder a uma release real publicada no GitHub com um asset .iso. Qualquer issue aberta com priority:P0 ou release:blocker impede a aprovação, inclusive fora do catálogo.

## G7 — Hardware futuro

O perfil informado está em [HARDWARE.md](HARDWARE.md). A fase física começa somente depois da decisão do mantenedor.

Antes do ensaio, o perfil deve identificar GPU usada pela sessão, firmware, discos, monitores, rede, áudio e periféricos relevantes. Dados sensíveis e números de série não são necessários no painel público.

Registre boot, sessão gráfica, monitores, áudio, rede, USB, temperatura e comportamento de energia. Suspensão e retomada entram quando forem aplicáveis ao uso e suportadas pelo hardware.

Use pelo menos três inicializações a frio. Para cenários de suspensão aplicáveis, realize dez ciclos consecutivos ou registre uma decisão justificada de alteração do ensaio.

## G8 — Uso continuado e jogos

A política inicial exige pelo menos 14 dias de uso controlado do candidato, após G7, incluindo dois ciclos completos de atualização e um ensaio de recuperação em ambiente apropriado. A evidência registra durationDays, successfulUpdateCycles e o aceite explícito do mantenedor, ownerAccepted: true, sustentado por uma referência verificável. Esse registro só é preenchido após o aceite real.

Registre data, versão, atividades essenciais, incidentes, correções e resultados. Falhas que impeçam o trabalho, provoquem perda de dados ou exijam reinstalação devem ser resolvidas e reavaliadas antes do aceite.

Os aplicativos essenciais além do Fortnite ainda não foram informados. A lista será definida antes de iniciar este gate.

O Fortnite exige um relatório separado com versão testada, runtime, kernel, módulos e condições EAC. Diagnóstico positivo de configuração e teste em VM não substituem execução do jogo no perfil final. O resultado não deve extrapolar para torneios ou outros títulos.

A retirada do Fortnite desse requisito exige uma decisão explícita do mantenedor registrada nas issues.

## Registro de evidências

O registro versionado do projeto é **project/evidence.json**, acompanhado dos relatórios ou artefatos referenciados. O schema implementado deve validar os campos necessários ao resultado.

Cada evidência precisa responder:

| Informação | Finalidade |
| --- | --- |
| Gate ou requisito | Identificar o aceite sustentado |
| Resultado | Aprovado, reprovado ou ainda não verificado |
| Commit e candidato | Fixar o código e a composição examinados |
| Artefato e digest, quando aplicável | Identificar a ISO ou pacote realmente testado |
| Ambiente | Distinguir lógica, contêiner, VM e máquina física |
| Data e método | Permitir entender e reproduzir o ensaio |
| Relatório ou execução | Permitir revisão da evidência |
| Limitações | Delimitar o que o resultado comprova |

As evidências aprovadas da construção da ISO (LOS-009), das tarefas M2–M6 e dos gates G2–G8 precisam corresponder ao commit e ao SHA-256 da candidata atual. Os pré-requisitos de build LOS-004–008 podem ser verificados por commit e evidências dos componentes antes de existir a primeira ISO; G2 revisa sua integração na candidata. M0 e M7 podem usar evidência documental sem ISO conforme seu escopo. O schema e os comandos estão em [PROJECT_OPERATIONS.md](PROJECT_OPERATIONS.md).

O armazenamento público de logs exige revisão para remover tokens e dados pessoais.

## Métricas do painel

**Prontidão comprovada** é a proporção dos gates obrigatórios aprovados. O painel deve mostrar também o numerador e denominador, como “0 de 8 gates validados”, para que o percentual seja interpretável.

Essa métrica não mede esforço gasto, quantidade de código nem prazo restante. O projeto pode conter implementação substancial e ainda ter poucos gates verificados.

**Andamento das tarefas** usa o estado das issues rastreadas e deve distinguir concluída, aguardando validação, bloqueada e cancelada. Tarefas opcionais de evolução ficam identificadas e não alteram silenciosamente o escopo de prontidão.

O status final “pronto para o perfil pessoal” exige todos os gates obrigatórios aprovados, evidências compatíveis com o candidato e nenhuma falha impeditiva pendente. A atualização dos dados e qualquer erro de sincronização devem ficar visíveis.

## Reavaliação

Uma regressão relevante pode reabrir o aceite. A análise registra os gates afetados e as verificações necessárias.

Ao publicar uma nova ISO, identifique se ela conserva o escopo validado ou requer nova avaliação. O histórico de uma versão permanece disponível, mas não é usado para encobrir o estado de outra.

