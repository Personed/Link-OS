---
name: Relato de teste em VM
about: Registrar o resultado de um teste do Link-OS em máquina virtual
title: "[Teste VM] "
labels: ["teste", "vm"]
---

## Identificação do teste

- **Versão da ISO testada:**
- **Checksum SHA-256 da ISO confere?** ( ) Sim ( ) Não ( ) Não conferi
- **Data do teste:**
- **Testador (usuário do GitHub):**

## Ambiente de teste

- **Software de virtualização e versão:** (ex.: VirtualBox, GNOME Boxes, QEMU/KVM, VMware)
- **Sistema hospedeiro:**
- **CPU virtual (núcleos):**
- **Memória RAM alocada:**
- **Disco virtual (tamanho e tipo):**
- **Firmware:** ( ) UEFI ( ) BIOS legado
- **Aceleração gráfica ativada?** ( ) Sim ( ) Não
- **Resolução usada:**

## Roteiro do teste

Marque o resultado de cada etapa e anote observações curtas. Se uma etapa falhar, pare, registre a evidência e continue só se for seguro.

| Etapa | Resultado | Observações |
| --- | --- | --- |
| 1. Boot da ISO em modo UEFI | ( ) Passou ( ) Falhou ( ) Não testado | |
| 2. Instalação em disco virtual vazio | ( ) Passou ( ) Falhou ( ) Não testado | |
| 3. Primeiro boot do sistema instalado | ( ) Passou ( ) Falhou ( ) Não testado | |
| 4. Login e abertura da sessão Hyprland/Caelestia | ( ) Passou ( ) Falhou ( ) Não testado | |
| 5. Rede (cabeada e/ou Wi-Fi virtual) | ( ) Passou ( ) Falhou ( ) Não testado | |
| 6. Áudio (saída e volume) | ( ) Passou ( ) Falhou ( ) Não testado | |
| 7. Atualização do sistema | ( ) Passou ( ) Falhou ( ) Não testado | |
| 8. Reiniciar e desligar | ( ) Passou ( ) Falhou ( ) Não testado | |
| 9. Recuperação (snapshot, modo de recuperação ou reinstalação) | ( ) Passou ( ) Falhou ( ) Não testado | |

## Problemas encontrados

Para cada problema, preencha um bloco:

- **Etapa em que ocorreu:**
- **O que era esperado:**
- **O que aconteceu:**
- **Passos para reproduzir:**
  1.
  2.
  3.
- **Mensagem de erro ou log:**
- **Evidência anexada:** ( ) Print ( ) Log ( ) Vídeo ( ) Nenhuma
- **Issue específica aberta ou vinculada:**

## Resultado geral

- **Resultado:** ( ) Aprovado ( ) Aprovado com ressalvas ( ) Reprovado
- **Bloqueador encontrado?** ( ) Não ( ) Sim — qual:
- **Tempo total do teste:**
- **Recomendaria esta versão para outro testador em VM?** ( ) Sim ( ) Não
- **Comentários finais:**
