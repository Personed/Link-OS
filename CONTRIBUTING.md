# Como contribuir com o Link-OS

Obrigado pelo interesse em ajudar. O Link-OS é uma distribuição Arch Linux para desktop e jogos, com Hyprland e Caelestia, feita para construir comunidade — não é um produto comercial. Toda ajuda conta, inclusive de quem nunca programou.

## Antes de começar: o estado real do projeto

O Link-OS está em fase inicial. Ainda não há uma ISO validada para uso diário, e os testes atuais são feitos em máquina virtual (VM). Não prometa nem espere mais do que isso: a regra do projeto é só afirmar o que já foi testado e tem evidência registrada.

Teste sempre em VM ou em uma máquina separada. Não instale uma versão alfa como seu sistema principal.

## Formas de contribuir

- **Testador:** instala a versão alfa em VM, segue o roteiro de teste e publica o relato usando o modelo de relato de teste do projeto. É a ajuda mais valiosa nesta fase.
- **Documentador:** corrige, completa e traduz a documentação, os guias de instalação e as páginas do painel do projeto.
- **Empacotador:** ajuda a revisar, empacotar e validar os pacotes e os aplicativos que fazem parte da distribuição, incluindo a integração do Unify como central de apps.
- **Revisor de evidências:** confere relatos de teste e resultados de tarefas, verifica se a evidência anexada sustenta a conclusão e aponta o que falta.

## Por onde começar

1. Leia as issues abertas e procure o selo `good first issue`. Essas tarefas são pequenas, têm critério claro e não exigem conhecer a arquitetura inteira.
2. Comece por documentação, testes e empacotamento. Mudanças de arquitetura ficam para quem já conhece o projeto.
3. Comente na issue dizendo que você vai trabalhar nela, para duas pessoas não fazerem o mesmo trabalho.
4. Se tiver dúvida, pergunte na própria issue ou nas Discussions do GitHub. Pergunta nenhuma é boba.

## Como reportar um problema

- Para um teste completo em VM, use o modelo de relato de teste.
- Para um problema específico, abra uma issue com: o que era esperado, o que aconteceu, os passos para reproduzir, a versão testada e a evidência (print, log ou mensagem de erro).
- Um problema por issue. Se o problema bloquear a instalação ou o boot, diga isso já no título.
- Falha de segurança não vai para issue pública: siga o arquivo `SECURITY.md` do projeto.

## Como enviar uma contribuição

1. Faça um fork do repositório e crie uma branch a partir da branch principal, com um nome curto que descreva a mudança.
2. Faça uma mudança por pull request (PR). PR pequeno é revisado mais rápido e com menos atrito.
3. Escreva no PR: o que mudou, por quê, como você testou e qual evidência comprova o resultado (print, log, relato de teste ou saída de comando).
4. Mantenha o PR atualizado quando pedirem ajustes. Se você não puder continuar, avise no PR para outra pessoa assumir.
5. Não inclua no PR arquivos gerados, ISOs, logs enormes ou dados pessoais. Evidência vai anexada à issue ou ao PR, não dentro do código.

## Critérios para uma tarefa ser considerada pronta

- O resultado pode ser repetido por outra pessoa seguindo a descrição da tarefa.
- Existe evidência anexada: relato de teste, print, log ou saída de comando.
- A documentação afetada foi atualizada na mesma contribuição.
- Nada além do escopo da tarefa foi alterado.

## Conduta e reconhecimento

Trate todo mundo com respeito, critique o trabalho e nunca a pessoa, e siga o código de conduta do projeto (`CODE_OF_CONDUCT.md`). Quem ajuda aparece nos créditos do changelog e na lista de contribuidores de cada versão — em um projeto de comunidade, esse reconhecimento é parte do trabalho, não um detalhe.

## Licença

Ao contribuir, você concorda que sua contribuição será distribuída sob a mesma licença do projeto, indicada no arquivo `LICENSE` do repositório.
