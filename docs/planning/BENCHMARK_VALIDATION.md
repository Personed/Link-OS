# Verificação da suíte de benchmarks

A [LOS-039](https://github.com/Personed/Link-OS/issues/53) entrega o [protocolo de medição](BENCHMARK_PROTOCOL.md) e o coletor `scripts/benchmark`. Os testes desta rodada verificam a coleta e o cálculo dos resumos. A baseline da sessão instalada pertence à [LOS-040](https://github.com/Personed/Link-OS/issues/54).

## Verificação automatizada da CLI

Em Debian 13, com Python 3.12.14, exercitamos os três subcomandos. O ensaio de repouso escreveu quatro amostras em duas janelas de três segundos, com intervalo nominal de dois segundos e uma amostra final no fim de cada janela. Asserções conferiram o SHA-256 do coletor gravado no manifesto, os campos de CPU e memória, o PSS ausente como `null` e a recusa de sobrescrever uma execução anterior. O comando também recusou intervalo maior que a duração, zero repetições e mais de uma repetição `cold` por invocação.

Os resumos processaram uma série de referência de 1 a 100 ms. O resultado foi mediana de 50,5 ms, p95 de 95 ms, p99 de 99 ms, FPS médio de aproximadamente 19,802 e 1% low de 10 FPS. A série de 1 a 101 ms manteve os dois quadros mais lentos no cálculo do 1% low. As duas operações recusaram séries vazias, zero, valores negativos, valores não finitos e texto inválido.

```sh
mkdir -p work/benchmark
seq 1 100 > work/benchmark/controle.ms
python3 scripts/benchmark summarize-latency work/benchmark/controle.ms
python3 scripts/benchmark summarize-frames work/benchmark/controle.ms
```

## Verificações do repositório

- `scripts/check` executou sintaxe, testes do instalador e do repositório, formatação Rust, Clippy, sete testes Rust e build de release do `distroctl`. Um teste do instalador requer o ambiente Archinstall.
- `python3 scripts/project.py validate`, os 28 testes de `tests/project`, `node --check site/app.js` e `python3 scripts/project.py sync --dry-run` passaram. O dry-run encontrou 51 issues associadas e nenhuma a criar.
- `python3 scripts/project.py build --offline --output work/los-039/painel` gerou a prévia do painel sem sincronização.

## Alcance

O protocolo de boot, aplicativos, CPU, I/O, pressão de memória, desktop animado e jogos passou por revisão documental. As receitas ficam disponíveis para execução em instalações de teste. Esta rodada exercitou o código de coleta de repouso e os resumos sobre séries de referência. O uso em hardware físico, os números do Link-OS instalado e as aprovações da candidata exigem ensaios próprios. [Critérios de prontidão](READINESS.md)
