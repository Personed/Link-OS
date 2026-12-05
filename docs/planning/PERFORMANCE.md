# Plano de desempenho do Link-OS — M8

Data: 4 de dezembro de 2026. Referência observada: [e19705b](https://github.com/Personed/Link-OS/commit/e19705b2698e0be167108395f77798ea095a2d59). Estado: planejamento, não implementação nem resultado de benchmark.

## Princípio de arquitetura

**Otimizar por integração, não por sobreposição.** O caminho crítico continua aplicação → interfaces nativas → kernel/driver → hardware. Otimizações pertencem ao componente responsável: scheduler/reclaim/I/O no Linux; GPU em AMDGPU/Mesa; composição em Hyprland; shell e widgets em Caelestia/Quickshell; serviços e inicialização em systemd. Não criar Link Performance Engine residente, daemon intermediário obrigatório, polling contínuo ou uma nova camada de IPC para cada operação. Configuração e diagnóstico pontuais podem usar ferramentas existentes (inclusive distroctl); instrumentação de benchmark não permanece ativa por padrão.

Não reescrever o Linux em Rust. Rust é prioritário para componentes próprios e substituições justificadas por segurança, manutenção ou ganho medido, com equivalência funcional. Preferir patches upstream e variantes experimentais reversíveis. Preservar pacman, systemd, Mesa e desktop existente enquanto não houver decisão fundamentada em contrário.

## Baseline observado

- Arch x86_64, linux-zen em project.conf; Hyprland com blur (uma passagem) e animações habilitadas, Caelestia/Quickshell, UWSM e greetd.
- ZRAM Zstd, tamanho lógico min(ram/2,8192), prioridade 100, swappiness 100, zswap desabilitado; Btrfs com compress=zstd:1 previsto pelo instalador.
- Mesa integra o metapacote de desktop. O instalador seleciona o driver Vulkan para o destino e oferece `multilib` sob demanda. A mídia live inclui o perfil VirtIO. [Perfis gráficos](../INSTALL.md#selecionar-o-perfil-gráfico)
- LOS-010 registra boot live UEFI e sessão em QEMU/TCG com 4, 8 e 16 GiB; não comprova latência, FPS, consumo em repouso ou desempenho no hardware físico. Instalação e primeiro boot persistente ainda têm tarefas próprias.
- Hardware de referência futuro: Ryzen 5 4600G, 16 GB de RAM, RX 580 8 GB. Nenhum teste ou alteração no PC principal autorizado nesta etapa.

Fontes: [arquitetura atual](../SDD.md), [manifesto desktop](../../manifests/desktop-packages.txt), [memória](../../configs/memory/usr/lib/systemd/zram-generator.conf.d/50-distro.conf), [Hyprland](../../configs/desktop/usr/share/distro/hyprland.lua), [relatório LOS-010](LIVE_BOOT_VALIDATION.md).

## Escopo e sequência

M8 é uma frente paralela, opcional para a primeira aceitação G1–G8. O trabalho básico de instalação, estabilidade, integridade e jogos já obrigatório continua. Investigações podem começar em VM; promoção de afirmações sobre hardware e jogos depende de ensaio físico autorizado. Se um defeito impedir a release, registrá-lo conforme regras existentes de bloqueio, independentemente de M8.

| ID | Trabalho | Entrega |
| --- | --- | --- |
| LOS-039 | Definir protocolo e suíte reproduzível de benchmarks do Link-OS | Código/roteiro versionado, formato de resultados, amostra de execução e instruções de reprodução. |
| LOS-040 | Medir baseline instalado em VM e inventariar serviços e custos | Resultados brutos, gráficos/percentis, inventário de processos e hipóteses priorizadas por evidência. |
| LOS-041 | Preparar seleção de drivers e dependências gráficas conforme hardware | Diff de manifests/instalador, inventário de pacotes e testes de seleção/fallback; registro explícito dos testes físicos pendentes. |
| LOS-042 | Comparar kernels e prototipar linux-link sem reescrita do Linux | Config diffs, fontes/patches, logs de build/boot/rollback e medidas A/B disponíveis; validação de jogos em hardware separada. |
| LOS-043 | Avaliar builds otimizadas seletivas para CPU e binários críticos | PKGBUILDs/configuração experimental, matriz de compatibilidade, perfis e resultados A/B. |
| LOS-044 | Otimizar ZRAM, reclaim e prioridade de memória sem congelar apps | Configuração efetiva, séries temporais, PSS, PSI e resultados de testes sob pressão e recuperação. |
| LOS-045 | Perfilar e otimizar renderização Hyprland e stack gráfica | Perfis CPU/GPU, patches mínimos, comparação visual e funcional, métricas de frametime quando o ambiente permitir. |
| LOS-046 | Reduzir processamento redundante em Caelestia e Quickshell | Perfis e diffs, testes de fluxo/visual e resultados A/B. |
| LOS-047 | Otimizar boot, serviços existentes, I/O e Btrfs | Logs de boot, testes de I/O e latência, verificação funcional e recuperação documentada. |
| LOS-048 | Preparar perfil de jogos nativo e medir concorrência por recursos | Manifesto e testes de instalação, protocolo de jogos, resultados brutos disponíveis e limitações. |
| LOS-049 | Avaliar migração seletiva de componentes próprios para Rust | ADR por candidato, perfis, matriz de equivalência e testes A/B; decisão fundamentada inclusive se não migrar. |
| LOS-050 | Estabelecer baseline físico comparável após autorização do mantenedor | Autorização registrada, manifesto, logs brutos, relatório comparativo e condições de teste. |
| LOS-051 | Validar e promover otimizações aprovadas em hardware e por regressão | Relatório A/B consolidado, hashes/versões, capturas comparáveis, resultados de regressão e decisão de promoção. |

As dependências operacionais estão em [project/tasks.json](../../project/tasks.json). Use o [protocolo e a suíte da LOS-039](BENCHMARK_PROTOCOL.md) para preparar as medições da baseline instalada da LOS-040.

## Matriz de medição e metas propostas

As metas são hipóteses de engenharia a ratificar após baseline real, não garantias nem novos gates obrigatórios. Se uma meta exigir sacrificar funcionalidade, qualidade visual, segurança ou estabilidade, rejeitar a mudança e revisar a meta.

| Métrica | Alvo proposto | Método |
| --- | --- | --- |
| RAM idle | 700–900 MiB como alvo exploratório | Sessão instalada e estabilizada, todos os serviços e efeitos normais; publicar PSS agregado, MemAvailable, memória usada/não recuperável e swap, sem confundir cache recuperável com custo fixo |
| CPU idle | média abaixo de 1% do total da máquina | Janela estável definida e mesma frequência de atualização; registrar wakeups e picos |
| Boot SSD | abaixo de 15 s, se viável | Medir separadamente firmware e kernel até desktop realmente interativo; fixar armazenamento e cenário |
| Desktop | frame pacing na frequência nativa e menor p95/p99 de latência | Mesmos efeitos, escala, resolução, frequência e cargas de fundo |
| Jogos | paridade ou melhora de FPS médio e 1% lows frente a CachyOS em cenários medidos | Mesma GPU, drivers/versões comparáveis, jogo, resolução, qualidade, runtime e estado de cache; registrar p95/p99 frametime |
| Sob pressão | menor latência e PSI sem congelamento artificial | Cargas reprodutíveis de compilação, memória, multitarefa e I/O |
| Equivalência | nenhuma perda funcional/visual; sem regressão material de segurança, estabilidade ou energia | Comparações de fluxos, capturas e regressões; testar recuperação |

Registrar protocolo antes de executar: condições térmicas, clocks, versão, commit, manifesto/digest, parâmetros, monitor, armazenamento, dados, drivers e ambiente. Usar A/B intercalado, pelo menos cinco repetições por cenário quando viável, mediana e dispersão/intervalos; separar inicializações frias e quentes e declarar margem de ruído. Mudança com efeito inferior à variabilidade não conta como melhoria. Ferramentas possíveis: perf, systemd-analyze, PSI, smaps_rollup, MangoHud e ferramentas nativas de GPU; verificar suporte no ambiente. Evitar coleta intrusiva na execução principal e medir o custo da instrumentação.

Comparar primeiro baseline Link-OS e alterações isoladas; depois Arch+Hyprland e CachyOS sob condições equivalentes (Fedora como referência adicional, se útil). Separar comparação controlada de kernel/binários da comparação de distribuições completas. Não publicar percentuais inventados nem ranking geral a partir de um jogo.

## Regras de experimentação e promoção

- Não desabilitar blur, transparência, animações, widgets, portais, áudio, atualizações ou proteções para atingir números. Não congelar apps/abas nem matar processos como estratégia de otimização. Ativação sob demanda somente com equivalência funcional.
- Preservar uma variante genérica x86_64, kernel estável, suporte a drivers/módulos e recuperação; variantes ISA específicas precisam de seleção segura e fallback.
- Linux-link, sched_ext, MGLRU, LTO, PGO/AutoFDO, BOLT, políticas ZRAM e I/O são hipóteses, não tecnologias a acumular indiscriminadamente. Verificar disponibilidade, custos, compatibilidade e ganhos isolados.
- Não substituir cadeia de confiança ou componentes assinados do perfil EAC; manter seu caminho separado e cumprir validação própria. Nenhuma mudança de segurança/firmware no hardware sem autorização.
- Cada lote tem hipótese, perfis, diff, evidência A/B, teste funcional/visual, decisão e rollback. Rejeitar alterações sem ganho justificável ou com regressão material. Uma investigação rejeitada com evidência é trabalho de pesquisa concluído, não melhoria funcional.
- Registrar evidências das tarefas M8 em project/evidence.json pelos mecanismos existentes. Para ensaios em ISO, identificar commit e digest no relatório; para comparação física, registrar hardware e autorização. Nenhum registro passado é inferido.
- Após promoção, revalidar os gates afetados para a candidata real conforme [READINESS.md](READINESS.md). O painel deve distinguir planejamento, implementação e validação; não contar o novo marco como prova de prontidão.

## Referências técnicas a consultar na execução

- https://docs.kernel.org/scheduler/sched-ext.html
- https://docs.kernel.org/accounting/psi.html
- https://docs.kernel.org/admin-guide/cgroup-v2.html
- https://docs.kernel.org/admin-guide/blockdev/zram.html
- https://docs.kernel.org/rust/
- https://wiki.archlinux.org/title/Vulkan

A baseline de desempenho do sistema instalado será medida na LOS-040. Consulte a [verificação da suíte](BENCHMARK_VALIDATION.md) para conhecer o ambiente e o alcance da amostra da LOS-039.
