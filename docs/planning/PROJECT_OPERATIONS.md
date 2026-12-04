# Operação do acompanhamento do Link-OS

Este guia descreve a gestão de tarefas, evidências e publicação do painel. A ferramenta **scripts/project.py** usa a biblioteca padrão do Python e não constrói nem valida uma ISO.

Execute os comandos a partir da raiz do checkout. O ambiente deve ter uma versão do Python compatível com o script; a automação do projeto prepara seu próprio ambiente.

## Arquivos e fontes de verdade

| Arquivo ou serviço | Conteúdo |
| --- | --- |
| project/config.json | Identidade, hardware informado, marcos, gates, documentos e workflows de ISO reconhecidos |
| project/tasks.json | Catálogo com schemaVersion e lista tasks, IDs estáveis, critérios, dependências e evidências esperadas |
| project/evidence.json | Candidato, evidências de tarefas e evidências dos gates |
| GitHub Issues | Estado operacional, discussão, bloqueios e decisões |
| scripts/project.py | Validação, sincronização de tarefas e geração do snapshot |
| tests/project/test_status.py | Testes da classificação de estados e regras de prontidão |
| site/ | Fontes estáticas da interface |
| dist/ | Saída local padrão do build do painel |
| .github/workflows/project-checks.yml | Verificação dos dados e código de acompanhamento |
| .github/workflows/project-pages.yml | Sincronização aplicável, coleta e publicação do site |

Os documentos canônicos desta etapa ficam em **docs/planning/**. O código do Codex foi observado no remoto e está em **published_awaiting_audit**. A integração desta estrutura e de eventuais entregas posteriores deve reconciliar o planejamento com os arquivos existentes, conforme [BASELINE.md](BASELINE.md).

## Comandos

### Validar o catálogo e as evidências

~~~sh
python3 scripts/project.py validate
~~~

A validação verifica a estrutura esperada, IDs, referências de fases e gates, dependências e ciclos, além dos metadados necessários às aprovações.

Uma aprovação estruturalmente válida ainda precisa corresponder a resultados reais revisados. O script não autentica o conteúdo de cada relatório externo nem substitui o teste da distro.

### Executar os testes

~~~sh
python3 -m unittest discover -s tests/project -p 'test_*.py' -v
~~~

Os testes incluem cenários como fechamento sem evidência, issue cancelada, mudança de candidato, gates físicos, janela de uso diário, bloqueios de release e exclusão de workflows do painel da classificação de build da ISO.

As fixtures desses testes são dados sintéticos exclusivos da suíte. Elas nunca devem ser copiadas para project/evidence.json.

### Consultar a sincronização sem escrever no GitHub

~~~sh
python3 scripts/project.py sync --dry-run
~~~

Esse comando consulta as issues e informa as tarefas que seriam criadas. Requer acesso de rede. Para um repositório público, a consulta pode usar acesso público sujeito aos limites da API.

### Sincronizar tarefas

~~~sh
python3 scripts/project.py sync
~~~

O comando de escrita precisa de **GH_TOKEN** ou **GITHUB_TOKEN** no ambiente, com permissão de escrita de issues para o repositório. No GitHub Actions, use o token fornecido ao job com as permissões declaradas pelo workflow. Não grave tokens nos fontes, snapshots, comandos versionados ou logs.

A sincronização cria labels e milestones ausentes e cria as issues do catálogo que ainda não existem. Ela reaproveita as issues identificadas e preserva o conteúdo humano das já existentes.

Uma alteração posterior de título, corpo, fase ou prioridade no catálogo precisa ser reconciliada com a issue correspondente. A sincronização inicial não deve ser tratada como um mecanismo de sobrescrita automática dos registros existentes.

### Gerar uma prévia sem acessar o GitHub

~~~sh
python3 scripts/project.py build --offline --output dist
~~~

Esse modo verifica as fontes locais e gera a interface, indicando que os estados das issues não foram sincronizados. Ele não pode certificar a prontidão atual.

Para visualizar localmente:

~~~sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
~~~

Abra o endereço local exibido pelo servidor. Essa prévia não publica o site.

### Gerar o painel com dados atuais

~~~sh
python3 scripts/project.py build --github --output dist
~~~

A coleta lê issues, releases e os workflows de ISO explicitamente cadastrados em config.json. Credenciais de leitura podem ser fornecidas por ambiente; o token não é incorporado ao site.

Uma falha de coleta interrompe a geração em vez de publicar uma resposta parcial como atual. A última publicação pode continuar disponível com seu horário de coleta anterior.

### Guardar e reproduzir um snapshot

~~~sh
python3 scripts/project.py build --github --output dist --save-snapshot /tmp/link-os-project-snapshot.json
python3 scripts/project.py build --snapshot /tmp/link-os-project-snapshot.json --output dist-preview
~~~

O snapshot precisa declarar o mesmo repositório configurado. A reprodução o classifica como snapshot armazenado, e não como sincronização atual. Mesmo com aprovações antigas, esse modo não certifica a situação atual do projeto.

Para usar outra raiz, o argumento global vem antes do subcomando:

~~~sh
python3 scripts/project.py --root /caminho/Link-OS validate
~~~

## Identidade e estado das issues

Cada tarefa recebe um ID estável, como LOS-001. A issue é identificada pelo seguinte marcador no corpo:

~~~html
<!-- link-os-task: LOS-001 -->
~~~

Preserve esse marcador ao editar a issue. O título sozinho não é a chave de associação. Marcadores duplicados provocam erro para impedir uma associação ambígua. Pull requests retornados pela API de issues são excluídos da lista de tarefas.

| Estado ou label | Efeito |
| --- | --- |
| Issue aberta sem label de andamento | A fazer; dependências ainda não verificadas podem indicar bloqueio |
| status:in-progress | Em andamento |
| status:blocked | Bloqueio explicitamente registrado |
| Issue fechada como completed | Entrega encerrada; aguarda evidência para ser validada |
| Issue fechada como not_planned | Cancelada; não conta como funcionalidade concluída |
| priority:P0 ou release:blocker em issue aberta | Bloqueia a aprovação da release enquanto permanecer aberta |
| readiness:required | Escopo obrigatório do planejamento |
| readiness:optional | Evolução fora do aceite obrigatório |
| phase:M0 a phase:M8 | Marco correspondente |
| area:* e kind:* | Classificação temática e tipo de trabalho |

Ao resolver um bloqueio, remova status:blocked e registre o resultado. Checkboxes no corpo ajudam o trabalho humano, mas não substituem o registro de evidência.

Novas issues fora do catálogo continuam visíveis no acompanhamento. Um defeito impeditivo deve receber priority:P0 ou release:blocker, mesmo que não tenha um ID LOS.

## Atualizar ou acrescentar tarefas

Edite project/tasks.json para alterar o escopo estruturado. Use um ID novo e único para uma nova tarefa; preserve IDs já usados para continuidade histórica.

Cada tarefa precisa declarar fase, prioridade, obrigatoriedade, gates relacionados, dependências, objetivo, critérios de aceite e evidências esperadas. Se a tarefa integrar um gate, mantenha o vínculo recíproco em project/config.json.

Execute validate e os testes antes de publicar a alteração. Depois, revise a sincronização e as issues afetadas. Uma mudança de catálogo não deve apagar decisões, comentários ou histórico.

## Evidências e candidato

O arquivo project/evidence.json tem quatro áreas principais:

| Campo | Papel |
| --- | --- |
| schemaVersion | Versão do contrato |
| candidate | Identidade da candidata examinada |
| taskEvidence | Registros associados aos IDs LOS |
| gateEvidence | Registros associados a G1–G8 |

O candidato usa **version**, **commit**, **sha256** e **releaseUrl**. O commit é um SHA Git completo com 40 caracteres hexadecimais minúsculos; sha256 tem 64. releaseUrl deve apontar para a release pública real correspondente.

### Exemplo de estrutura pendente

O trecho abaixo é uma ilustração documental sem aprovação e sem candidato. Não substitua o arquivo real nem preencha hashes fictícios para satisfazer o validador.

~~~json
{
  "schemaVersion": 1,
  "candidate": {
    "version": null,
    "sha256": null,
    "commit": null,
    "releaseUrl": null
  },
  "taskEvidence": {
    "LOS-001": {
      "status": "pending",
      "summary": "Exemplo documental: baseline publicada ainda não auditada."
    }
  },
  "gateEvidence": {
    "G8": {
      "status": "pending",
      "durationDays": 0,
      "successfulUpdateCycles": 0,
      "ownerAccepted": false,
      "summary": "Exemplo documental: uso no hardware principal ainda não iniciado."
    }
  }
}
~~~

### Registrar um resultado real

Os estados admitidos são **pending**, **passed** e **failed**. Um resultado aprovado precisa conter:

- **commit:** referência completa do código examinado.
- **environment:** contexto real, como review, vm ou hardware.
- **validatedAt:** data ISO 8601 com fuso horário.
- **links:** lista de URLs HTTPS para relatórios ou execuções verificáveis.
- **summary:** descrição concreta do ensaio e do resultado.
- **artifactSha256:** digest da ISO quando o requisito pertence ao candidato.

LOS-009 e as tarefas M2–M6 exigem commit e digest correspondentes ao candidato. Os pré-requisitos LOS-004–008 podem ser verificados por commit e evidências dos componentes antes da primeira ISO; o gate G2 revisa sua integração na candidata. Isso permite concluir a preparação do build antes de construir a imagem. As tarefas documentais de M0 e as evoluções opcionais de M7 e M8 podem ter evidência sem uma ISO, conforme seu escopo. Em M8, ensaios em uma ISO registram o digest correspondente no relatório, e ensaios físicos registram hardware e autorização do mantenedor; resultados virtuais não validam hardware real. Consultar [PERFORMANCE.md](PERFORMANCE.md).

Preencha somente valores observados. Resultados inválidos ou sem metadados suficientes devem ser corrigidos na evidência; a regra do validador não deve ser enfraquecida para forçar uma aprovação.

Uma issue só aparece como validada quando está concluída e possui evidência compatível. Uma tarefa reaberta deixa de atender ao aceite correspondente.

## Aprovação dos gates

Um gate precisa de sua própria evidência e de todas as tarefas associadas verificadas.

- **G1:** aprova a base auditada, com referências documentais e de código.
- **G2–G8:** exigem vínculo com o commit e SHA-256 do candidato.
- **G3:** exige ambiente vm.
- **G7 e G8:** exigem ambiente hardware.
- **G6:** exige releaseUrl correspondente a uma release publicada no GitHub contendo um asset ISO; issues abertas priority:P0 ou release:blocker impedem a aprovação.
- **G8:** exige durationDays de pelo menos 14, successfulUpdateCycles de pelo menos 2 e ownerAccepted igual a true.

A aceitação do mantenedor em G8 deve ter uma referência verificável no relatório ou na discussão correspondente. O campo não autoriza iniciar testes físicos por conta própria.

A prontidão é o número de gates obrigatórios aprovados dividido pelo total de gates obrigatórios. Com os oito gates atuais, o painel exibe também o numerador e denominador.

A situação final pronta exige dados atuais, os gates completos e nenhuma condição impeditiva. A mudança do candidato invalida as aprovações ligadas ao artefato anterior até a revalidação adequada.

Veja [READINESS.md](READINESS.md) para os cenários e resultados exigidos além da estrutura dos dados.

## Workflows do projeto

**project-checks.yml** verifica o catálogo, as evidências e o código de acompanhamento.

**project-pages.yml** atualiza o painel em commits no main, eventos de issues e releases, conclusão do workflow Release, execução manual e uma coleta periódica a cada seis horas. A etapa que cria labels, milestones e issues é restrita aos eventos de push ou à execução manual previstos no workflow.

O build lê as evidências versionadas junto ao snapshot do GitHub. O resultado estático é publicado no GitHub Pages. Credenciais permanecem no ambiente do job.

Os arquivos JavaScript e CSS recebem nomes derivados de seu conteúdo no build. Cada HTML publicado referencia os arquivos da mesma versão, evitando misturar uma interface antiga em cache com uma publicação nova.

A habilitação do GitHub Pages é uma configuração do repositório. Uma execução bem-sucedida do painel não deve ser cadastrada como build da ISO.

O campo **isoWorkflowFiles** em config.json identifica `.github/workflows/release.yml`, presente na implementação publicada, como pipeline da ISO. Nenhuma execução desse workflow foi encontrada na primeira publicação do painel. Mantenha nesse campo somente workflows que realmente constroem a ISO. O painel também exige um asset com extensão .iso para apresentar uma release como entrega de ISO.

## Tratamento de falhas

| Situação | Ação |
| --- | --- |
| Marcador de tarefa duplicado | Revisar as issues e manter um único vínculo por ID |
| Dependência desconhecida ou ciclo | Corrigir o catálogo e repetir validate |
| Evidência com commit ou digest diferente | Registrar o ensaio aplicável à candidata ou manter o resultado pendente |
| Issue encerrada sem comprovação | Acrescentar o relatório real e a evidência revisada |
| Consulta ao GitHub indisponível | Corrigir acesso ou aguardar recuperação; manter explícita a idade do snapshot |
| Publicação Pages falhou | Inspecionar a execução e a configuração do repositório, sem alterar a prontidão da ISO |
| Regressão em um candidato aprovado | Abrir/reabrir a issue, registrar a falha e reavaliar os gates afetados |
| Código publicado ainda não auditado | Registrar o commit em LOS-001 e executar a auditoria de LOS-002 |

O registro de gestão evolui com o projeto. Evidências antigas devem permanecer rastreáveis, mas somente as aplicáveis ao candidato atual sustentam sua aprovação.

