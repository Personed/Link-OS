# Falhas e repetição da instalação em VM

A [LOS-013](https://github.com/Personed/Link-OS/issues/13) exercita os
caminhos interrompidos do instalador em discos VirtIO descartáveis. A
imagem usada foi a alfa assinada construída de
`5ed5844a34958e0255043b486e73029e88669896`, SHA-256
`5aba53c0b9cf2f3df4f894b83d2ec2f8ad191ee0ca1a609ae8638fb08be1ef31`.
As assinaturas, os checksums, a tag interna e o commit foram conferidos
novamente. [Build da alfa](https://github.com/Personed/Link-OS/actions/runs/47443767187)

A VM usou QEMU 8.2.2 em TCG, Q35, OVMF de 4 MiB, quatro vCPUs e 6 GiB.
A mídia foi anexada em leitura. Os discos de teste foram dois QCOW2
vazios de 32 GiB, um QCOW2 vazio de 20 GiB e um disco gravável de
controle de 128 MiB com Ext4 e dois arquivos sintéticos. A interface
VirtIO usou rede de usuário do QEMU, um servidor SNTP local e um espelho
HTTP de teste com os bancos oficiais do snapshot de 3 de dezembro de
2026. O layout oferecido pelo instalador usa GPT, ESP FAT32 e Btrfs com
os subvolumes `@` e `@home`.

A interrupção após a escrita foi sincronizada com o primeiro pedido
de pacote do `pacstrap`. O espelho reteve as respostas de pacotes para
permitir o envio de Ctrl+C pelo PTY enquanto havia partições e montagens
no destino. O teste distingue a saída provocada pelo sinal de uma
eventual resposta HTTP de erro.

## Matriz observada na alfa

| Cenário | Resultado |
| --- | --- |
| Digitação explícita de `/dev/vdb` | O disco de controle gravável ficou fora da lista e foi recusado com código 1. |
| Disco de 20 GiB | O seletor recusou `/dev/vdc` com código 1. A verificação de assinaturas e de partições confirmou que continuou vazio. |
| Ctrl+C na confirmação | O instalador saiu com código 1 sem confirmação de sucesso. A versão da alfa exibiu o prefixo de erro sem texto. O disco permaneceu vazio. |
| Interface virtual desligada na confirmação | O pacman falhou ao conectar ao espelho. O instalador indicou a etapa anterior ao particionamento, saiu com código 1 e preservou o disco vazio. |
| Ctrl+C no primeiro download do `pacstrap` | `/dev/vda` ficou com GPT e Btrfs. O instalador saiu com código 1 antes da resposta HTTP retida, desmontou o destino e guardou o diagnóstico com modo `0600`. A checagem de processos após a saída não encontrou `archinstall`, `pacstrap` ou `pacman`. A mensagem de erro da alfa ficou sem texto e sem instrução para o disco parcial. |

## Correção local

O wrapper passa a exibir `interrompido` quando a exceção não tem texto.
Quando o wrapper já iniciou o Archinstall e a instalação falha, a mensagem
identifica o disco selecionado e orienta desligar a VM, desconectar esse
disco e usar um novo disco virtual vazio.
A correção incrementa a revisão do pacote do instalador para 4.
A verificação em VM carrega somente o wrapper renderizado da branch
por uma montagem em leitura sobre o arquivo da mídia. O restante
continua sendo o conteúdo da alfa assinada. O SHA-256 do wrapper
renderizado foi
`f04df5c73b7ed46647b6ac5a46aed983ceb09e0c0054f972ecf7644571229f3b`.

A nova seleção recusou o disco parcial `/dev/vda`. Em um segundo disco
vazio, `/dev/vdd`, o instalador avançou até o primeiro download do
`pacstrap`. O ensaio cancelou essa tentativa no mesmo ponto. O wrapper
exibiu `interrompido`, identificou `/dev/vdd`, orientou o uso de um novo
disco vazio e retornou código 1. A checagem confirmou a liberação das
montagens e da área temporária, a ausência de processos de instalação e
o modo `0600` do log. O ensaio de repetição termina nesse ponto do
download. A instalação integral da alfa está registrada no relatório
da [LOS-011](INSTALLER_VALIDATION.md).

## Integridade do disco de controle

Os SHA-256 antes e depois foram iguais. A leitura dos arquivos foi
feita em Ext4 com `ro,noload`. Após o desligamento, o host confirmou o
hash do disco inteiro e `qemu-img check` aprovou os três QCOW2.

| Objeto | SHA-256 antes e depois |
| --- | --- |
| Disco inteiro `/dev/vdb` | `9e2c4fb7afc5ee94f558ca126747eebc75a9aa8fa3b5884450dcc14a06a73a4e` |
| `controle.txt` | `9666798c6d6880c1dec6b22105f6fb4829217db75c9bcc9a04bab5e63a613204` |
| `dados.bin` | `30e14955ebf1352266dc2ff8067e68104607e750abb9d3b36582b8af909fcb58` |

O pacote local `LOS-013-evidencias.zip` reúne a matriz da VM, os
diagnósticos sanitizados, a verificação da alfa e os checksums.

## Aceite da candidata

A candidata registrada no catálogo tem outro SHA-256. A validação
da candidata e o gate G3 permanecem pendentes.
