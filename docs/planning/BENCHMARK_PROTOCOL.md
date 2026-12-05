# Protocolo de benchmarks do Link-OS

A [LOS-039](https://github.com/Personed/Link-OS/issues/53) define como coletar, comparar e reproduzir medições do [plano de desempenho](PERFORMANCE.md). Execute o coletor manualmente com Python 3.10 ou posterior em Linux, em um ambiente descartável ou no equipamento autorizado para o ensaio. As ferramentas de carga e gravação são dependências de teste dos respectivos cenários. [Verificação da suíte](BENCHMARK_VALIDATION.md)

## Preparação

1. Fixe o commit do Link-OS, o SHA-256 da ISO usada na instalação, o manifesto instalado (`pacman -Q`), o commit da suíte e as versões das ferramentas de benchmark. Registre também `uname -r`, os parâmetros do kernel, o filesystem e as condições de armazenamento. Uma medição em outro sistema pode servir como amostra da ferramenta, identificada pelo ambiente real.
2. Registre o modelo da CPU, vCPUs, RAM, swap, GPU, driver, API e renderizador em uso. Use `lscpu`, `lspci -nnk` e `hyprctl systeminfo`. Para Vulkan, guarde `vulkaninfo --summary` e o dispositivo selecionado no log da aplicação. Para OpenGL, use a identificação informada pela aplicação ou pelo contexto gráfico sob teste. A enumeração dos dispositivos disponíveis precisa ser acompanhada de evidência de qual dispositivo renderizou. Em VM, registre hipervisor, aceleração (TCG ou KVM), GPU virtual, backend gráfico do host e se houve renderização por software.
3. Fixe resolução, escala, frequência de atualização, VSync/VRR, limitador de FPS, qualidade gráfica, efeitos do desktop, plano de energia e serviços em execução. Guarde a configuração inicial e as saídas de `hyprctl -j monitors`, `zramctl` e `swapon --show` no Link-OS. Em hardware, fixe alimentação, refrigeração e faixa de temperatura inicial. Em VM, use o mesmo host e evite cargas concorrentes, especialmente outras VMs.
4. Prepare um perfil descartável, os dados de teste e os arquivos de configuração. Guarde seus hashes ou registre como gerá-los. Para A/B, use a mesma imagem ou restaure o mesmo snapshot inicial para cada variante e aplique apenas a alteração avaliada. Preserve os serviços e os efeitos da sessão previstos pelo projeto.
5. Antes da coleta, registre o cenário, o ponto de início e de término, as métricas, a duração, a temperatura inicial admissível, a ordem das variantes e os motivos de invalidação. Faça um piloto para ajustar carga e instrumentação. Registre o piloto à parte da série usada na comparação.

Use uma série própria para cada condição. Em **cold**, reinicie o convidado ou a máquina e faça a primeira execução após o ponto de partida predefinido. Declare se o cache do host permaneceu quente e se o reinício foi por desligamento ou reboot. Em **warm**, faça uma execução de preparação e repita mantendo o cache no mesmo estado previsto. Quando o cenário exigir shaders compilados ou dados em disco, restaure ou aqueça o mesmo estado nas duas variantes. Evite limpar caches do host compartilhado.

## Cenários

### Sessão ociosa

Inicie a sessão instalada com as configurações usuais. Aguarde 120 segundos após o desktop ficar interativo e mantenha a VM ou estação sem interação durante a coleta. Use uma janela de 60 segundos com intervalo de um segundo por repetição. A execução `cold` usa uma janela após cada boot separado. Em `warm`, faça cinco janelas após a estabilização. Defina o diretório de trabalho antes de iniciar a coleta e mantenha-o fora dos arquivos usados pela carga.

```sh
python3 scripts/benchmark idle \
  --output work/benchmark/idle-a-warm --duration 60 --interval 1 \
  --repetitions 5 --condition warm --environment vm --label baseline
```

Para medir PSS de componentes, acrescente um `--pid PID` por processo selecionado, como o Hyprland e o `MainPID` de `caelestia-shell.service`. Registre a lista dos processos, a cobertura da coleta e eventuais falhas de leitura. O coletor lê `/proc/PID/smaps_rollup` antes e depois de cada janela. Atualize os PIDs a cada nova sessão. Para `cold`, use `--repetitions 1`, rode após cada reinício e informe um diretório diferente. Para uma comparação, alterne as variantes entre invocações independentes. As cinco janelas contíguas do exemplo pertencem à mesma sessão. Escolha uma duração múltipla do intervalo para obter janelas de amostragem iguais.

### Boot até o desktop

Inicie pelo disco instalado com o mesmo firmware, ordem de boot, armazenamento e fluxo de login. Registre a sequência desde o comando de ligar até o desktop aceitar uma interação. Use uma gravação com carimbo de tempo para marcar a aparição do greeter, o envio do login e a resposta à abertura do launcher. Mantenha as credenciais fora da gravação e dos logs. Informe o tempo total, o tempo gasto esperando o login e o intervalo do envio do login até a interação. Colete `systemd-analyze time`, `systemd-analyze critical-chain`, `systemd-analyze --user critical-chain` e o journal de boot correspondente. Use os marcos de systemd para analisar serviços e a interação gravada para medir a disponibilidade do desktop. Em VM, o tempo de firmware e de disco inclui o efeito da configuração do host.

### Abertura de aplicativos

Abra Alacritty com `Super+Enter` e COSMIC Files com `Super+E`, em séries próprias. Use um perfil descartável, o mesmo diretório inicial e a mesma sessão. Para Alacritty, encerre a medição quando o prompt estiver renderizado. Para COSMIC Files, use um diretório fixo e encerre quando a lista estiver visível e responder à seleção. Meça do atalho à resposta com o mesmo método de captura em cada variante. Feche o aplicativo entre tentativas. Verifique se a nova abertura reutilizou um processo e registre esse fato. Em `cold`, é a primeira abertura daquele aplicativo após um novo boot. Em `warm`, faça uma abertura de preparação antes das tentativas válidas. Guarde os tempos individuais e a resolução temporal da captura.

### Cargas isoladas de CPU, I/O e memória

Use um ambiente descartável e dimensione as cargas nos pilotos. Execute CPU, I/O e memória em séries separadas com o mesmo conjunto de métricas e, quando for medir responsividade, o mesmo fluxo de abertura de app durante a carga. Sincronize amostras e marcos de cada carga. Registre o throughput e as latências observadas, a pressão e a recuperação depois do término. Com `stress-ng` e `fio` instalados no ambiente de teste, estes comandos são pontos de partida para a matriz.

```sh
# CPU, com dois workers e método fixo.
stress-ng --cpu 2 --cpu-method matrixprod --timeout 60s --metrics-brief

# I/O, apenas em arquivo de dados exclusivo do ensaio e com espaço livre.
mkdir -p work/benchmark/io
fio --name=prepare --filename=work/benchmark/io/data.bin --size=256m \
  --rw=write --bs=1m --direct=1 --refill_buffers --randseed=20261204 --end_fsync=1
fio --readonly --name=read --filename=work/benchmark/io/data.bin --size=256m \
  --rw=randread --bs=4k --direct=1 --iodepth=1 --ioengine=psync \
  --randseed=20261204 --time_based --runtime=60 --output-format=json \
  --output=work/benchmark/io/read.json

# Memória, com um worker e 1 GiB no piloto de uma VM de 4 GiB.
stress-ng --vm 1 --vm-bytes 1G --vm-keep --vm-method write64 \
  --timeout 60s --metrics-brief
```

Conserve o comando, logs, códigos de saída e opções efetivas por repetição. Para I/O, fixe o tamanho, a preparação do arquivo, a semente, a montagem Btrfs e o caminho de armazenamento do host. Guarde o JSON do `fio` e identifique a modalidade de latência usada, como `clat_ns`. A leitura direta e o cache do armazenamento continuam sendo características do cenário. Em memória, fixe os bytes alocados por tamanho de VM após o piloto. Aumente a carga só nos convidados reservados ao ensaio, preservando margem para recuperação. Faça a matriz com 4, 8 e 16 GiB quando o host comportar cada configuração. Registre `MemAvailable`, PSI, swap/zram, OOM no journal e retorno da interação. Uma série em que a pressão esperada deixou de ocorrer precisa registrar a carga efetivamente alcançada.

### Desktop animado

Use um monitor virtual ou físico fixo, com as animações e o blur empacotados. Prepare um terminal visível no primeiro workspace e outro no segundo. Durante 30 segundos, execute a sequência `Super+2`, `Super+Space`, `Super+Space`, `Super+1` três vezes, com intervalo de dois segundos entre entradas, e grave a janela inteira. Mantenha a mesma posição do ponteiro, foco e conteúdo inicial. Use marcação de entrada e primeiro quadro visual para medir a latência de transição. Para obter frametimes, use uma fonte que observe cada apresentação do compositor, como instrumentação da saída de vídeo com timestamps ou eventos de apresentação expostos pela pilha. Verifique se a fonte corresponde à saída e à janela avaliadas. Com vídeo de taxa fixa, a medida quantiza a latência pela duração de um quadro e a sequência de imagens por si só fornece evidência visual e latência aproximada. Se a fonte não observar cada apresentação, marque o frametime do compositor como indisponível.

### Jogos

Use um replay offline fixado em um jogo com modo de benchmark. Em uma versão de SuperTuxKart que inclua `benchmark_black_forest.replay`, por exemplo, execute `supertuxkart --benchmark --benchmark-file=benchmark_black_forest.replay`. Registre versão do jogo, hash do replay, circuito, predefinição visual, resolução, runtime, API, hardware ativo e estado do cache de shaders. Use a mesma janela do replay em todas as variantes e guarde o log do benchmark. Para p95/p99 e 1% low, exporte tempos de quadros individuais de um coletor compatível, em milissegundos. Uma opção é MangoHud com registro por quadro (`log_interval=0` em versões compatíveis). Confira na versão instalada se cada linha corresponde a um quadro e guarde o CSV original, a janela recortada e o comando de conversão usado.

Uma execução com GPU virtual ou llvmpipe serve para verificar o roteiro ou comparar variantes dentro da mesma VM. Métricas da RX 580, energia do sistema e desempenho no PC principal exigem o equipamento físico e a autorização do mantenedor. Fortnite tem protocolo específico de compatibilidade, EAC e hardware. O replay de outro jogo fornece uma carga reproduzível para esta suíte. [Validação da candidata](READINESS.md) · [Perfil EAC](../EAC.md)

## Métricas e unidades

| Métrica | Definição e fonte |
| --- | --- |
| PSS | Memória residente com páginas compartilhadas rateadas entre os processos que as mapeiam. Use `Pss` em `/proc/PID/smaps_rollup`, em KiB. Some apenas processos abrangidos pela coleta e informe os PIDs sem acesso. |
| `MemAvailable` | Estimativa do kernel da RAM disponível para novas aplicações sem swapping, em KiB. `MemTotal - MemAvailable` é uma estimativa de uso corrente, sujeita às políticas de reclaim. |
| Memória de difícil recuperação | Reporte `SUnreclaim` (slab não recuperável) e `Unevictable` (páginas não elegíveis a despejo) como indicadores parciais separados. O total exato de RAM irrecuperável não é observável pelos campos coletados. Registre também swap usada (`SwapTotal - SwapFree`), RAM comprimida de zram e, quando disponível, a memória do kernel necessária para explicar deltas. |
| PSI | Use `/proc/pressure/{cpu,io,memory}`. `some` indica tempo em que alguma tarefa ficou bloqueada pelo recurso, e `full`, tempo em que todas as tarefas não ociosas do domínio estiveram bloqueadas. Para CPU no sistema inteiro, `full` é indefinido e aparece como zero por compatibilidade. O coletor registra `total` em microssegundos. Calcule deltas entre amostras com a duração da janela ou guarde `avg10`, `avg60` e `avg300` em porcentagem ao coletar diretamente de `/proc`. |
| CPU | Fração dos contadores de `/proc/stat` ocupada entre amostras, agregada na máquina. O percentual ocupado exclui `idle`, `iowait` e `steal`. Em VM, registre o backend e consulte o percentual de `steal` exportado separadamente. |
| Latência p95/p99 | Ordene os tempos em milissegundos e use a observação na posição `ceil(p × n)`, contando a partir de 1. Mostre `n` e a granularidade da medida. Em séries curtas, percentis altos podem coincidir com a observação máxima. |
| Frametime, FPS médio, 1% low | Frametime é o intervalo entre quadros consecutivos, em milissegundos. O FPS médio é `1000 × n / soma_dos_tempos_ms`. O 1% low é `1000 / média_dos_maiores_ceil(n/100)_tempos_ms`. Registre a API ou os pontos observados pelo coletor. |
| Energia e temperatura | Informe o sensor e o domínio. Se a máquina expuser Powercap, converta o delta de `energy_uj` em joules e use `max_energy_range_uj` para tratar uma volta do contador, com amostragem curta o bastante para limitar a uma volta por intervalo. Potência média é `joules / duração_em_segundos`, em watts. Para temperatura, guarde a série, o valor inicial e o pico em °C a partir de `sensors -j` ou da telemetria disponível. Registro de placa, pacote da CPU e tomada correspondem a domínios diferentes. |
| VRAM e RAM | Registre VRAM dedicada pela API ou pelo driver do dispositivo selecionado, incluindo unidade e nome da métrica. Em AMDGPU, `mem_info_vram_used` e `mem_info_vram_total` fornecem os valores em bytes quando expostos pelo dispositivo DRM. Memória compartilhada de iGPU ou GPU virtual precisa de identificação própria. Registre RAM do sistema pela mesma fonte Linux usada para a série de memória. |

O coletor de idle lê os contadores de CPU, memória e PSI disponíveis. Leituras indisponíveis ficam como `null`. Use as fontes indicadas para as outras etapas. Grave um valor positivo por linha em milissegundos, com ponto decimal e sem unidade. Para boot e abertura de aplicativo, reúna uma medição por tentativa válida em um arquivo de série. Para quadros ou sequências de transições, preserve uma série por tentativa e resuma cada uma antes da comparação. Os comandos geram resumos JSON para cada arquivo.

```sh
python3 scripts/benchmark summarize-latency work/benchmark/latencies.ms \
  > work/benchmark/latencies.json
python3 scripts/benchmark summarize-frames work/benchmark/frametimes.ms \
  > work/benchmark/frametimes.json
```

## Repetições, análise e evidências

- Faça pelo menos cinco repetições válidas por cenário, variante e condição quando viável. Registre o motivo e o tamanho da amostra se o total ficar abaixo disso. Se for possível alternar as variantes, use blocos intercalados de ordem `A/B` e `B/A`, com o mesmo intervalo de recuperação e a mesma preparação. Na comparação de boot, alterne também a ordem dos boots.
- Meça e resuma cada tentativa antes de comparar variantes. Publique o número de tentativas válidas, a mediana e o intervalo entre Q1 e Q3 dos resultados por tentativa. Calcule os quartis por interpolação linear na posição `p × (n − 1)` da série ordenada, com índice inicial zero. Informe `B − A` e, se `A` for diferente de zero, `(B − A) / A`, usando as medianas das variantes. Em séries pareadas, inclua o delta de cada par. Separe as condições `cold` e `warm` e as séries de VM e hardware. Trate diferenças dentro da dispersão ou da resolução do instrumento como inconclusivas.
- Registre todas as tentativas em `runs.tsv` com `scenario`, `variant`, `condition`, `run`, `environment`, `started_at`, `status`, `reason` e `artifact`. Use estados `valid`, `invalid` ou `unavailable`. Guarde os brutos das tentativas inválidas e o motivo, como checklist incompleto, falha do coletor, carga concorrente indevida, resolução diferente ou frame capture truncurada. Um OOM ou congelamento causado pela carga é resultado do cenário, registrado como tal. Substitua somente tentativas invalidadas por uma condição prevista e preserve a ordem registrada.
- Para idle, preserve `manifest.json` com a identificação da execução e o SHA-256 do coletor, `samples.jsonl` com um registro por amostra e `summary.json` com as medianas de CPU e leituras de PSS por janela. Se o resumo estiver ausente ou incompleto, registre a coleta como interrompida. Para as demais séries, preserve configurações, comandos, dados brutos, dados convertidos e resumos. Identifique a captura e o hash dos dados de entrada no relatório. Antes de compartilhar, remova credenciais, dados pessoais e identificadores desnecessários.
- Vincule o relatório e os hashes no acompanhamento de acordo com a [operação do projeto](PROJECT_OPERATIONS.md). As evidências da suíte comprovam a execução descrita no respectivo ambiente. A baseline da instalação, a comparação física e a prontidão têm seus próprios critérios e ensaios. [LOS-040](https://github.com/Personed/Link-OS/issues/54) · [Critérios de prontidão](READINESS.md)

Referências de instrumentação e formato. [Linux PSI](https://docs.kernel.org/accounting/psi.html) · [Interfaces `/proc`](https://docs.kernel.org/filesystems/proc.html) · [fio](https://fio.readthedocs.io/en/latest/fio_doc.html) · [MangoHud](https://github.com/flightlessmango/MangoHud#fps-logging) · [Cenário de benchmark SuperTuxKart](https://github.com/supertuxkart/stk-code/blob/master/data/stk_config.xml)
