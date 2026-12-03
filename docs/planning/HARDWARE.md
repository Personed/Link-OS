# Hardware e ambientes de validação

## Restrição atual

O mantenedor informou que o PC principal **não será utilizado nesta etapa**. A publicação do planejamento, das issues e do painel não autoriza instalação, particionamento, testes destrutivos, mudanças de firmware ou alteração de chaves nesse computador.

Os próximos ensaios de boot e instalação ocorrerão em ambientes virtuais descartáveis, após a auditoria do código publicado e a geração dos artefatos necessários. A implementação está em **published_awaiting_audit**, conforme [BASELINE.md](BASELINE.md); os testes locais descritos pelo código não substituem essa validação.

## Perfil físico futuro

Informações fornecidas pelo mantenedor em 3 de dezembro de 2026:

| Item | Informação |
| --- | --- |
| Processador | AMD Ryzen 5 4600G |
| Memória RAM | 16 GB |
| GPU dedicada | AMD Radeon RX 580 |
| Memória da GPU | 8 GB |
| Uso nesta etapa | Nenhum acesso ou teste físico solicitado |

Ainda não foram informados:

- Placa-mãe e versão do firmware.
- Discos, capacidade, layout e sistema atualmente instalado.
- Monitores, resolução, frequência e conexão.
- Controladores de rede e áudio.
- Periféricos indispensáveis.
- Necessidade de criptografia, dual boot ou suspensão.
- Aplicativos e jogos essenciais além do Fortnite.

Esses campos podem ser coletados quando a validação física for escolhida. Não impedem o planejamento ou os ensaios em VM.

## Ambientes previstos

| Ambiente | Objetivo | Limite da evidência |
| --- | --- | --- |
| Verificações de código | Schemas, parsing, configuração e lógica | Não comprovam boot ou instalação |
| Build limpo | Pacotes, manifests e ISO | Não comprova a experiência do sistema instalado |
| VM UEFI descartável | Live, instalação, boot, atualização e recuperação | Não valida RX 580, periféricos ou anticheat no PC |
| PC de referência futuro | Compatibilidade da composição com o hardware real | Resultado restrito às versões e dispositivos identificados |
| Uso controlado futuro | Aplicativos essenciais, estabilidade e rotina | Resultado restrito ao perfil e período documentados |

A configuração exata de cada VM deve acompanhar o relatório. Informe hipervisor, firmware, CPUs virtuais, RAM, disco e dispositivos. Não invente suporte a dispositivos físicos com base em uma emulação.

## Política para a validação física futura

A decisão de iniciar testes no PC pertence ao mantenedor. Quando essa fase começar, o plano deve definir mídia, armazenamento de destino, preservação dos dados existentes e forma de recuperação.

O primeiro relatório registra o candidato testado, a GPU efetivamente usada pelo compositor e os recursos necessários ao usuário. Dados como números de série, endereços de rede pessoais e credenciais não precisam ser publicados.

Os gates G7 e G8 permanecem pendentes até existirem evidências adequadas. O painel pode mostrar a evolução da ISO em VM antes disso, sem classificar a distribuição como pronta para substituir o sistema principal.

## Integração com os demais documentos

- [PRD](PRD.md): escopo e requisitos do produto.
- [SDD](SDD.md): arquitetura e limites dos componentes.
- [Roadmap](ROADMAP.md): ordem dos marcos.
- [Critérios de prontidão](READINESS.md): ensaios e evidências exigidos.
- [Issues](https://github.com/Personed/Link-OS/issues): decisões, tarefas e bloqueios operacionais.

