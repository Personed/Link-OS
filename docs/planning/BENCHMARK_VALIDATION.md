# Verificação da suíte de benchmarks

A [LOS-039](https://github.com/Personed/Link-OS/issues/53) entrega o [protocolo de medição](BENCHMARK_PROTOCOL.md) e o coletor `scripts/benchmark`. Os testes desta rodada verificam a coleta e o cálculo dos resumos. A baseline da sessão instalada pertence à [LOS-040](https://github.com/Personed/Link-OS/issues/54).

## Verificação automatizada da CLI

Em Debian 13, com Python 3.12.14, exercitamos os três subcomandos. O ensaio de repouso escreveu quatro amostras em duas janelas de três segundos, com intervalo nominal de dois segundos e uma amostra final no fim de cada janela. Asserções conferiram o SHA-256 do coletor gravado no manifesto, os campos de CPU e memória, o PSS ausente como `null` e a recusa de sobrescrever uma execução anterior. Uma execução adicional confirmou a leitura de PSS do próprio coletor antes e depois da janela. O comando também recusou intervalo maior que a duração, zero repetições e mais de uma repetição `cold` por invocação.

Os resumos processaram uma série de referência de 1 a 100 ms. O resultado foi mediana de 50,5 ms, p95 de 95 ms, p99 de 99 ms, FPS médio de aproximadamente 19,802 e 1% low de 10 FPS. A série de 1 a 101 ms manteve os dois quadros mais lentos no cálculo do 1% low. As duas operações recusaram séries vazias, zero, valores negativos, valores não finitos e texto inválido.

```sh
mkdir -p work/benchmark
seq 1 100 > work/benchmark/controle.ms
python3 scripts/benchmark summarize-latency work/benchmark/controle.ms
python3 scripts/benchmark summarize-frames work/benchmark/controle.ms
```

## Amostra em VM Arch

O ensaio usou uma imagem Arch Cloud `20261201.633489` com SHA-256
`5f4797b16fa8a3eb8a0fcb1bb14ba779e5f229122a23c605715ad43a4d57f361`,
conferido com o arquivo publicado pelo espelho oficial. O QEMU 10.0.13
usou Q35, TCG, OVMF, duas vCPUs, 3 GiB de RAM e um overlay descartável.
A VM foi iniciada em modo texto e o coletor foi copiado pelo cloud-init.
O ensaio executou a CLI como usuário comum, com rede virtual restrita.
[Imagem Arch](https://geo.mirror.pkgbuild.com/images/latest/)

O comando abaixo repete a coleta curta em uma VM Linux de teste com o código no diretório atual.

```sh
sh -c 'exec python3 scripts/benchmark idle \
  --output work/benchmark/arch-cloud-smoke --duration 10 --interval 2 \
  --repetitions 5 --condition warm --environment vm --label arch-cloud-smoke \
  --pid "$$" --pid 2147483647'
```

O primeiro PID identifica o próprio coletor. O segundo exercita a leitura indisponível.

Em Arch Linux com kernel `7.3.6-arch1-2`, a coleta produziu 25 amostras,
em cinco janelas de dez segundos. Foram conferidos os valores de CPU e memória,
os contadores monotônicos de PSI para CPU, memória e I/O, e o PSS do coletor antes
e depois de cada janela. Na primeira janela, o PSS passou de 14.502 para 14.702 KiB.
O PID inexistente ficou como `null` nas dez leituras. A série de referência de
10, 14, 20 e 33 ms produziu mediana de 17 ms, p95 e p99 de 33 ms, FPS médio de
51,948 e 1% low de 30,303 FPS.

O primeiro boot de teste ficou aguardando sincronização de horário. Na repetição,
o cloud-init cancelou essa espera antes de iniciar a coleta. A interface virtual
ficou sem endereço e a espera pela rede expirou, após o que o ensaio local prosseguiu.
O convidado exportou os resultados completos pelo console antes do desligamento.
O cloud-init registrou `BrokenPipeError` após a solicitação de desligamento.
O `qemu-img check` passou no overlay e o SHA-256 da imagem de origem foi reconferido.

Os arquivos foram preservados em `work/los-039/vm/`. O manifesto confirma o SHA-256
`25cbd67a62a68af69dbc48f274a20e021c7c194c2db56a971eeb830c6ad290a9` do coletor.

| Arquivo | SHA-256 |
| --- | --- |
| `arch-cloud-smoke.tgz` | `01a57a4af2a178f35054b078408ef4b760c9d4df654f5f8685783bacb0608863` |
| `manifest.json` | `11fd10e06191fe5c55d28a7f8e966603fe0fcfe6878ad08b849863fd6525bf1d` |
| `samples.jsonl` | `13a166da0aa208d22920584de7e440efd4fa8c8872e8e7c5e026e015bf18ec7d` |
| `summary.json` | `aa15e03deebea584f33a4bd9f6132a081fd1166bacbb1262d1127650064cd033` |

## Verificações do repositório

- `scripts/check` executou sintaxe, testes do instalador e do repositório, formatação Rust, Clippy, sete testes Rust e build de release do `distroctl`. Um teste do instalador requer o ambiente Archinstall.
- `python3 scripts/project.py validate`, os 28 testes de `tests/project`, `node --check site/app.js` e `python3 scripts/project.py sync --dry-run` passaram. O dry-run encontrou 51 issues associadas e nenhuma a criar.
- `python3 scripts/project.py build --offline --output work/los-039/painel` gerou a prévia do painel sem sincronização.

## Alcance

O protocolo de boot, aplicativos, CPU, I/O, pressão de memória, desktop animado e jogos passou por revisão documental. As receitas ficam disponíveis para execução em instalações de teste. Esta rodada exercitou o código de coleta de repouso e os resumos sobre séries de referência. O uso em hardware físico, os números do Link-OS instalado e as aprovações da candidata exigem ensaios próprios. [Critérios de prontidão](READINESS.md)
