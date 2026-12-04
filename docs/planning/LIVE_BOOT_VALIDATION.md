# Boot UEFI e sessão live em VM

O ensaio da [LOS-010](https://github.com/Personed/Link-OS/issues/10)
usou a ISO de referência da [LOS-009](ISO_BUILD_VALIDATION.md), com
1.957.957.632 bytes. A mídia foi construída a partir de
`b2aa7ace04f8673bef671209a3d8893ab5d08348` e conferida no host com
`sha256sum` antes do boot.

```text
35c3eed85daaa4326d2c4acc295fd2e039bb2b39b6d16e05804cfcc945e41e47  distro-0.1.0-x86_64.iso
```

## Configuração do ensaio

- QEMU 10.0.13 em TCG, máquina Q35, quatro vCPUs e OVMF 2025.02-8+deb13u1.
  Cada execução recebeu uma cópia nova das variáveis UEFI, sem chaves de
  Secure Boot, e um QCOW2 vazio de 32 GiB em VirtIO. O vídeo usou
  `virtio-vga` sem aceleração 3D e um monitor virtual. O áudio ficou
  desabilitado no host da VM.
- A ISO foi anexada como CD-ROM em leitura. O systemd-boot `262.2-1-arch`
  carregou a entrada `01-live.conf` com `7.3.6-zen1-2-zen`. Acrescentei
  `console=tty0 console=ttyS0,115200` à entrada de boot temporária para
  obter o log. O QMP enviou as teclas e capturou a saída do vídeo virtual.
- A rede usou `virtio-net-pci` e o modo de usuário do QEMU. As VMs rodaram
  em sequência com 4.096, 8.192 e 16.384 MiB. A matriz reaproveita os
  tamanhos de memória previstos na
  [LOS-018](https://github.com/Personed/Link-OS/issues/18).

## Diagnóstico de horário no primeiro boot

No primeiro ensaio, com 4 GiB e a rede padrão do QEMU, o OVMF iniciou o
DVD e os hooks `archiso` e `archiso_loop_mnt` montaram a mídia e o
SquashFS. O console live abriu em `Ctrl+Alt+F2`. O NetworkManager
recebeu `10.0.2.15` por DHCP com rota padrão via `10.0.2.2`.

O `greetd` iniciou o login automático e o UWSM exibiu
`graphical.target is queued for start, waiting for 60s`. No console,
`systemctl list-jobs` registrou `graphical.target` e `pacman-init.service`
aguardando `time-sync.target`. `timedatectl timesync-status` mostrou zero
pacotes NTP recebidos. O `pacman-init.service` da mídia depende da ordem
de `time-sync.target`, que o `systemd-time-wait-sync.service` mantinha
pendente. O desligamento ACPI terminou e o hash do QCOW2 permaneceu
igual ao arquivo vazio.

Para a matriz, o QEMU recebeu um servidor DNS local que apontou os
nomes de `arch.pool.ntp.org` para `10.0.2.2`. Um servidor SNTP no
loopback do contêiner respondeu com o horário do host. O `timesyncd`
passou a informar `NTPSynchronized=yes`, e o `pacman-init.service`
concluiu com `Result=success`. O servidor HTTP de controle no mesmo
endereço devolveu a resposta `link-os-los-010-live`. A sondagem HTTPS
ao Archive testa uma rota distinta e seu resultado é registrado na
matriz. A ISO e a configuração persistente do live não foram alteradas
entre as execuções.

O UWSM chegou ao limite de 60 s de espera por `graphical.target`
durante a inicialização em TCG e prosseguiu com o compositor. Essa
mensagem é distinta de uma falha em montar a mídia ou carregar o
kernel. A verificação da sessão aguardou `graphical-session.target`
e `caelestia-shell.service` ativos e um terminal utilizável.

## Roteiro da sessão

1. Conferir `/sys/firmware/efi`, `bootctl status`, `uname -r` e
   `findmnt /run/archiso/bootmnt`. O console serial registra a seleção
   da mídia, o kernel, os hooks do initramfs e o desligamento.
2. Aguardar Hyprland e Caelestia. Abrir Alacritty com `Super+Enter`.
   No terminal Wayland, registrar `hyprctl version`, `hyprctl configerrors`,
   monitores, camadas, clientes e o estado de
   `graphical-session.target` e `caelestia-shell.service`.
3. Conferir o DHCP com `nmcli device status` e `ip -4 route`. Usar
   `getent ahostsv4` para o DNS, `timedatectl` para o NTP e `curl`
   para a resposta HTTP do host virtual e a sondagem HTTPS externa.
4. Executar `sudo distro-install` no Alacritty. Registrar a versão
   de Archinstall, a verificação do banco assinado e a lista de
   discos. Cancelar com `Ctrl+C` no prompt de entrada, antes de
   escolher um dispositivo.
5. Enviar `Super+Shift+M`, que executa `uwsm stop`. Conferir a tela
   do `tuigreet` e a parada de `graphical-session.target` e
   `caelestia-shell.service`. Desligar a VM por ACPI via QMP e
   repetir o hash do QCOW2.

O instalador listou `/dev/zram0` junto de `/dev/vda` nos três ensaios.
O código só apresenta o tamanho mínimo e o estado do disco
depois que a pessoa escolhe um caminho. A filtragem da lista e a
instalação completa podem ser verificadas na
[LOS-011](https://github.com/Personed/Link-OS/issues/11).

## Resultados da matriz

| RAM da VM | `MemTotal` do live | Boot e terminal gráfico | DHCP, DNS e NTP locais, HTTP de controle | Instalador |
| ---: | ---: | --- | --- | --- |
| 4 GiB | 3.990.640 kB | UEFI, Hyprland, painel Caelestia e Alacritty em Wayland | Passou | Assinatura válida, `/dev/vda` de 32 GiB, cancelado no prompt |
| 8 GiB | 8.113.240 kB | UEFI, Hyprland, painel Caelestia e Alacritty em Wayland | Passou | Assinatura válida, `/dev/vda` de 32 GiB, cancelado no prompt |
| 16 GiB | 16.358.452 kB | UEFI, Hyprland e Alacritty em Wayland. Serviço Caelestia ativo | Passou | Assinatura válida, `/dev/vda` de 32 GiB, cancelado no prompt |

O live reportou Hyprland 0.57.2 e Archinstall 4.5-1. Em 16 GiB,
as primeiras consultas ao IPC do Hyprland expiraram durante o início
da sessão. A consulta à versão retornou código 0 na repetição. O
terminal gráfico e o prompt do instalador ficaram visíveis. O
serviço Caelestia reportou `NRestarts=0` nos três ensaios.

O DNS local respondeu para o serviço de horário. A resolução direta
do Archive falhou nas três VMs. Em 8 GiB a primeira tentativa via
proxy também falhou. Após resolver o endereço do proxy no host e
encaminhá-lo pela rede virtual, a VM de 16 GiB recebeu HTTP 200 via
HTTPS do snapshot `2026/12/03` do Arch Linux Archive. A sondagem usou
`curl --proxy` e `--cacert` na sessão descartável. O ensaio confirmou
esse acesso ao Archive. A rede para os mirrors do instalador ainda
será conferida na LOS-011.

Nas três VMs, `Super+Shift+M` devolveu a tela do `tuigreet`. O alvo
gráfico e o serviço Caelestia passaram a `inactive`. O systemd
alcançou `System Power Off` e o kernel registrou `Power down`. O
`sha256sum -c disk-before.sha256` aprovou o QCOW2 de cada ensaio
após o desligamento. O hash do disco vazio foi
`d540e67a60a1b940ac9dda21e516b9570e8db916d2fb1a12766d3d67453cc573`.

### Checklist e arquivos do ensaio

- [x] Boot UEFI e sessão utilizável, com diagnóstico do ensaio sem NTP.
- [x] Terminal, rede virtual, acesso ao instalador e saída limpa.
- [x] Matriz de 4, 8 e 16 GiB com recursos virtuais registrados.
- [x] Limites de hardware registrados abaixo.

Os arquivos estão sob `work/los-010/`. Cada diretório da matriz tem
`session.log`, `installer.log`, `host.log` e `greeter-final.png`.
As capturas do prompt são `ram4/installer-current.png`,
`ram8/installer-current.png` e `ram16/installer-current.png`.
O encerramento ficou em `ram4/serial-after.log`, `ram8/logout.log`
e `ram16/logout.log`. A repetição do IPC está em
`ram16/compositor-recheck.log`.

| Log serial | SHA-256 |
| --- | --- |
| `piloto/serial.log` | `cfa158dbf55916a2a709f98da78ece274d78c9a44f8a742186f354eb845843eb` |
| `ram4/serial.log` | `496bfa36fe6faac6a1c7c0497fd14a7f19c7d46dc2a0f3805d1919995823d56f` |
| `ram4/serial-after.log` | `438b07c53f1f70d3a5509149e36d18ac0a5b5e947f1d040f72e926cd2442e7b3` |
| `ram8/serial.log` | `b0615208a5fffb2a8589496ebc8512b8802235db8b3ecd7aad624737a7992e6f` |
| `ram16/serial.log` | `7823ae884fd577be319fdd6bca66c8409657d5e51351b607fbfca480715fcbc7` |

## Alcance da validação

A cobertura gráfica corresponde à GPU e ao monitor virtuais. A Radeon
RX 580 e o Ryzen 5 4600G do perfil físico, as saídas e escalas dos
monitores reais, os periféricos, o áudio, a suspensão, a retomada e a
cadeia Secure Boot permanecem para os ensaios correspondentes. O uso
diário e a execução de jogos têm critérios próprios.

A LOS-011 ainda precisa executar a instalação em disco vazio com
acesso aos mirrors exigidos pelo Archinstall. A LOS-012 cobre o
primeiro boot pelo disco. A evidência desta sessão cobre a LOS-010.
