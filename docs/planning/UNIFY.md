# Integração futura do Unify

## Papel no Link-OS

O [Unify](https://github.com/Personed/Unify) é o projeto independente do mantenedor destinado a centralizar o gerenciamento de aplicativos. O Link-OS deve aproveitar suas capacidades reais para oferecer uma experiência consistente entre origens de instalação.

A integração pertence ao marco M7 e às tarefas [LOS-036](https://github.com/Personed/Link-OS/issues?q=LOS-036), [LOS-037](https://github.com/Personed/Link-OS/issues?q=LOS-037) e [LOS-038](https://github.com/Personed/Link-OS/issues?q=LOS-038). Essas tarefas são opcionais para o aceite inicial da distro como sistema principal. Uma mudança dessa política precisa ser registrada como decisão de escopo.

## Referência examinada

Na documentação consultada nesta conversa, o Unify se apresentava como uma CLI Rust de inventário, com persistência SQLite e operações de leitura. O [README](https://github.com/Personed/Unify/blob/main/README.md) descrevia comandos de varredura, listagem, informação, busca, providers e diagnóstico do inventário.

A [arquitetura](https://github.com/Personed/Unify/blob/main/ARCHITECTURE.md) separava tipos, providers, inventário e CLI. O [plano mestre](https://github.com/Personed/Unify/blob/main/docs/MASTER_PLAN.md) previa operações de ciclo de vida, serviço privilegiado e interface GTK4/libadwaita.

Essas referências devem ser reavaliadas no commit escolhido para a integração. Capacidades planejadas não são consideradas implementadas por este documento. A entrega da distro já foi observada no remoto no commit 700c2130cb50c2fd8272983a82903339642649be e permanece em **published_awaiting_audit**. A presença, o alcance e os resultados de sua integração com o Unify devem ser confirmados pela auditoria. Veja [BASELINE.md](BASELINE.md).

## Responsabilidades

| Componente | Responsabilidade |
| --- | --- |
| Unify | Identidade e inventário dos aplicativos, contratos dos providers e operações efetivamente disponíveis |
| Gerenciadores nativos | Resolução de dependências, locks, estado das instalações e transações que cada backend oferece |
| Link-OS | Pacote da versão escolhida, configuração de origens, integração da sessão e testes da composição |
| distroctl | Diagnóstico do sistema operacional, sem duplicar o gerenciamento de aplicativos |
| Caelestia | Acesso à interface e apresentação integrada quando houver contratos reais para isso |

O inventário SQLite registra observações. Sua transação não transforma operações entre Pacman, Flatpak e AppImages em uma transação global.

## Ordem de integração

### Auditoria das capacidades

Identifique o commit e leia as instruções do repositório. Registre quais providers estão disponíveis, quais operações executam e quais evidências de sistema existem.

A revisão precisa distinguir descoberta, posse de instalação, identidade de aplicativo e capacidade de modificar o sistema. Um lançador desktop descoberto ou um arquivo AppImage encontrado não autoriza remoção ou atualização automática.

Confirme a interface pública existente. Se houver saída JSON, verifique o formato e a compatibilidade da revisão utilizada. APIs, subcomandos e interfaces D-Bus futuras devem permanecer tarefas explícitas até serem implementados.

### Empacotamento no Link-OS

Prepare um PKGBUILD para uma versão ou commit fixado, com dependências e fontes identificadas. Teste instalação, execução, atualização do pacote e remoção em ambiente descartável.

Preserve os dados pessoais do inventário e os aplicativos gerenciados ao atualizar ou remover o pacote Unify. A distribuição deve ter um responsável definido pela atualização dessa cópia do programa.

A referência consultada do plano mestre registrava uma decisão de licença ainda pendente. A revisão da integração deve verificar o estado atual e respeitar a decisão do mantenedor, sem selecionar uma licença por conveniência de empacotamento.

### Promoção à central padrão

A promoção exige operações reais, interface utilizável e tratamento de autorização, erros, locks e interrupções demonstrado no Link-OS.

A experiência pode reunir diferentes origens na mesma página de aplicativo quando a identidade estiver sustentada por evidências. Origem, versão, escopo e capacidades devem permanecer visíveis. Ambiguidades não são resolvidas por semelhança de nome.

O ciclo de atualizações deve coordenar notificações e resultados sem provocar execução concorrente da mesma operação. Falhas parciais entre backends ficam explícitas.

## Prioridades da composição Arch

O primeiro caminho a validar é o provider nativo correspondente à base instalada. Flatpak, AppImages e outras origens entram conforme a capacidade real do projeto.

O suporte ao AUR, caso desejado, precisa ser identificado e testado como integração específica. Ele não será inferido da presença de um provider Pacman.

Para aplicações e sistema, as políticas de atualização devem respeitar a consistência da base Arch. A distribuição não expõe botões de operação cujo backend ainda os classifique como indisponíveis.

## Evidências de aceite

O relatório de integração deve conter:

- Commit do Unify e commit da composição Link-OS.
- Versão do pacote e origem de suas fontes.
- Capacidades examinadas e limites conhecidos.
- Comandos, ambiente e resultados de instalação e execução.
- Preservação do inventário e dados pessoais após atualização e remoção.
- Resultado das operações de escrita, apenas quando estiverem implementadas.
- Integração visual, autorização e acessibilidade, quando a interface gráfica estiver disponível.
- Condições de distribuição e atualização confirmadas pelo mantenedor.

A integração pode ser entregue inicialmente como CLI. Esse estado deve ser descrito como tal, sem anunciar uma loja gráfica pronta.

## Relação com a prontidão da ISO

O Link-OS continua avançando em pacotes, instalação, desktop, atualização e recuperação enquanto o Unify evolui.

As tarefas de M7 aparecem no painel como evolução opcional e não alteram o denominador dos gates G1–G8. O uso de Unify como requisito indispensável do perfil pessoal dependerá de uma decisão posterior e rastreável.

