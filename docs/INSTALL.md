# Instalação e atualização em VM

O MVP usa uma máquina virtual x86_64 em UEFI, um disco vazio de pelo menos 24 GiB e uma conexão do live com os mirrors do Arch e um servidor NTP. Use a ISO gerada por [BUILD.md](BUILD.md) com a chave e o repositório do mesmo build. Consulte [VALIDATION.md](VALIDATION.md) para saber quais etapas já foram executadas.

## Criar a VM descartável

Os comandos usam QEMU, `qemu-img` e OVMF. Aponte `OVMF_CODE` e `OVMF_VARS` para os arquivos UEFI correspondentes da distribuição do host, ambos da mesma família e tamanho. Use o firmware padrão sem chaves de Secure Boot para este ciclo. O exemplo usa áudio PulseAudio, compatível com o servidor `pipewire-pulse` do host. Defina o backend de áudio disponível caso seu QEMU tenha outra configuração.

```bash
source ./project.conf
: "${OVMF_CODE:?Defina o caminho do firmware OVMF de código}"
: "${OVMF_VARS:?Defina o caminho do modelo de variáveis OVMF}"
mkdir -p work
vm_dir=$(mktemp -d "$PWD/work/vm.XXXXXXXX")
qemu-img create -f qcow2 "$vm_dir/system.qcow2" 32G
cp "$OVMF_VARS" "$vm_dir/OVMF_VARS.fd"

qemu=(qemu-system-x86_64 -machine q35,accel=kvm:tcg -m 8192 -smp 4
  -drive "if=pflash,format=raw,readonly=on,file=$OVMF_CODE"
  -drive "if=pflash,format=raw,file=$vm_dir/OVMF_VARS.fd"
  -drive "if=virtio,format=qcow2,file=$vm_dir/system.qcow2"
  -netdev user,id=net0 -device virtio-net-pci,netdev=net0
  -device virtio-vga -display gtk
  -audiodev pa,id=sound -device ich9-intel-hda -device hda-duplex,audiodev=sound)

"${qemu[@]}" -boot order=d -cdrom "out/$DISTRO_ID-$DISTRO_VERSION-$DISTRO_ARCH.iso"
```

O arquivo `system.qcow2` é o único disco gravável da VM. O OVMF escreve variáveis de boot na cópia em `work/vm.*`. TCG funciona como alternativa à aceleração KVM, com desempenho menor. Para testar a aceleração 3D quando o host dispõe de virgl, use `-device virtio-vga-gl -display gtk,gl=on` no lugar das duas opções de vídeo do exemplo.

## Instalar pelo ambiente live

1. Aguarde a sessão Hyprland e a Caelestia. Use a sessão live para confirmar rede e abrir o terminal pelo menu de aplicações ou com `Super+Enter`. Se a sessão ficar em `graphical.target is queued for start`, abra o console live em `Ctrl+Alt+F2` e execute `nmcli device status`, `timedatectl timesync-status` e `systemctl list-jobs`. O live aguarda a sincronização NTP antes de inicializar o chaveiro do pacman. Com a rede e o horário disponíveis, volte à sessão em `Ctrl+Alt+F1`. [Ensaio do boot live](planning/LIVE_BOOT_VALIDATION.md)
2. Execute `sudo distro-install --dry-run` e selecione um dos discos vazios listados, normalmente `/dev/vda`. Preencha os dados do novo sistema. O comando usa o parser do Archinstall e confere a compatibilidade do bootloader sem particionar nem pedir a senha da conta.
3. Execute `sudo distro-install`. Selecione novamente o disco inteiro da VM e configure hostname, usuário, locale UTF-8, mapa do teclado e fuso. Confira a prévia de GPT, ESP e subvolumes e digite `APAGAR` seguido do caminho indicado, como `APAGAR /dev/vda`. Após a verificação dos mirrors e das dependências, escolha a senha da conta instalada.
4. Quando o instalador concluir, desligue a VM. Execute `"${qemu[@]}"` na mesma sessão de terminal, sem a ISO, preservando os arquivos `system.qcow2` e `OVMF_VARS.fd`.
5. Na tela do greetd, entre com o usuário e a senha criados durante a instalação.

O wrapper usa a versão do Archinstall fixada em `project.conf`. Seu perfil configura GPT, uma ESP FAT32 de 1 GiB em `/boot`, systemd-boot e `linux-zen`, além de Btrfs para o restante do disco. O subvolume `@` serve `/` e `@home` serve `/home`, ambos com `compress=zstd:1`. O instalador configura o NetworkManager e a conta com acesso administrativo via `sudo`. O zram vem do pacote da distro e as entradas do kernel desabilitam zswap com `zswap.enabled=0`.

### Selecionar o perfil gráfico

A mídia live inclui o driver Vulkan VirtIO. Para o disco instalado, `--graphics auto` analisa os controladores PCI de vídeo uma vez e mostra o perfil escolhido e os pacotes antes da confirmação de escrita. Se nenhum controlador for identificado ou se os controladores apontarem para perfis diferentes, o instalador escolhe `generic`. Use `--graphics` para selecionar explicitamente um perfil, inclusive no `--dry-run`.

| Perfil | Driver Vulkan | Uso previsto |
| --- | --- | --- |
| `virtio` | `vulkan-virtio` | GPU VirtIO da VM |
| `amd` | `vulkan-radeon` | Radeon com AMDGPU e Mesa RADV, incluindo o perfil planejado da RX 580 |
| `intel` | `vulkan-intel` | GPU Intel com driver Mesa compatível |
| `nvidia` | `vulkan-nouveau` | GPU NVIDIA com driver Nouveau e Vulkan NVK compatíveis |
| `generic` | `vulkan-swrast` | Vulkan por software para seleção incerta ou recuperação |

Todos os perfis usam Mesa e o carregador Vulkan. `--multilib` adiciona `lib32-mesa`, `lib32-vulkan-icd-loader` e o driver Vulkan de 32 bits correspondente. O instalador verifica as dependências de `multilib` antes do particionamento e mantém o repositório ativo no sistema instalado para atualizações. O `--dry-run` mostra a seleção e valida o perfil do Archinstall sem consultar os bancos.

```sh
sudo distro-install --dry-run --graphics amd --multilib
```

O pacote `linux-firmware` da base já traz as dependências de firmware dos fornecedores. O Archinstall trata microcode conforme o fabricante da CPU fora de VM. A seleção de vídeo do instalador usa o controlador gráfico PCI. A compatibilidade e a aceleração dos perfis físicos serão verificadas nos ensaios de hardware. [LOS-029](https://github.com/Personed/Link-OS/issues/29)

Nas VMs que receberam `vulkan-virtio` como dependência da versão antiga de `distro-desktop`, preserve o driver antes de limpar pacotes órfãos com `sudo pacman -D --asexplicit vulkan-virtio`. O instalador atual já pede o driver pelo nome e o pacman o registra como instalação explícita.

Se a sessão gráfica não abrir numa VM que ainda inicializa, entre em um console e use `sudo pacman -Syu vulkan-icd-loader vulkan-virtio` para restaurar os pacotes do perfil VirtIO. Para diagnosticar um aplicativo Vulkan de 64 bits por software, instale `vulkan-swrast` na transação de atualização completa e aponte `VK_DRIVER_FILES` para `/usr/share/vulkan/icd.d/lvp_icd.json` no processo em teste. Quando houver clientes de 32 bits, use também os pacotes correspondentes de `multilib`. Em uma instalação interrompida após particionar, siga a orientação do instalador e use um disco virtual vazio ao tentar de novo. [Relatório dos perfis gráficos](planning/GRAPHICS_PROFILE_VALIDATION.md)

### Repositórios e falhas de instalação

A primeira transação usa os mirrors do Arch. A segunda importa a chave pública da distro da mídia live na base de confiança do destino e instala os pacotes a partir do repositório assinado contido na ISO. O pacman instalado lê o endpoint do pacote `distro-repo`. A configuração de login, o usuário e a ferramenta de instalação da mídia live ficam restritos à ISO. Em caso de falha, consulte a mensagem do instalador e, quando indicado, o arquivo de diagnóstico com acesso de root em `/var/log/archinstall/`. Ao registrar evidências, extraia a etapa, o erro e o layout sem incluir senhas, hashes de senha, chaves privadas, números de série ou dados pessoais. Se o instalador indicar possível instalação parcial, desligue a VM, desconecte o disco identificado na mensagem e anexe um novo `qcow2` vazio de pelo menos 24 GiB antes de repetir. O seletor rejeita discos com partições ou assinaturas reconhecidas.

Antes de particionar, o instalador consulta os bancos dos mirrors configurados no live e o banco assinado da distro na ISO. O pacman resolve as dependências da base e do desktop em um banco temporário. Se faltar uma dependência, como a versão de Qt exigida pelo `quickshell-link-os`, consulte a mensagem do pacman e configure no live um espelho completo compatível com a ISO ou use uma imagem mais recente. O teste consulta os bancos naquele momento. Alterações nos mirrors e falhas durante o download dos pacotes ainda podem interromper a instalação. [Relatório da LOS-007](planning/DESKTOP_STACK_VALIDATION.md)

A alfa assinada com `distro-installer 0.1.0-3` passou pelo boot UEFI e pela instalação em QEMU. O ensaio verificou o perfil no Archinstall 4.5, o cancelamento com o disco vazio, a rejeição de bancos indisponíveis antes de particionar e a limpeza após falha no download. O aceite da candidata registrada permanece pendente. [LOS-011](planning/INSTALLER_VALIDATION.md)

## Verificar após reiniciar

```bash
cat /etc/os-release
cat /usr/lib/distro/identity
uname -r
loginctl session-status
systemctl is-active NetworkManager greetd
nmcli device status
wpctl status
qs --version -v
qs --private-check-compat
journalctl --user -b -u caelestia-shell.service
systemctl --user is-active pipewire pipewire-pulse wireplumber
systemctl --user is-active xdg-desktop-portal xdg-desktop-portal-hyprland
zramctl
swapon --show
cat /sys/block/zram0/comp_algorithm
cat /sys/module/zswap/parameters/enabled
findmnt -no SOURCE,FSTYPE,OPTIONS /
findmnt -no SOURCE,FSTYPE,OPTIONS /home
bootctl status
pacman-conf --repo-list
distroctl doctor
distroctl doctor --json
```

Verifique em uma sessão gráfica se a Caelestia responde, se a VM navega na rede e se um arquivo de áudio toca na saída correta. O algoritmo ativo em `comp_algorithm` aparece entre colchetes e deve ser `[zstd]`. Confirme `/dev/zram0` como swap com prioridade `100` e `N` em `zswap`.

Abra um arquivo no COSMIC Files e confira o aplicativo escolhido, a lixeira, o aviso de permissões de um arquivo protegido e a escala do aplicativo. Para testar dispositivos removíveis, anexe à VM apenas uma imagem USB descartável adicional, depois confirme montagem, acesso e ejeção pelo aplicativo. No Yazi aberto pelo Alacritty, verifique as prévias de texto, imagem e PDF. Se um preview falhar, registre o tipo do arquivo e a saída de `yazi --debug` para identificar o provider presente.

## Exercitar uma atualização assinada

Na VM instalada, registre a versão atual com `pacman -Q distroctl` e confirme que `pacman-conf --repo-list` contém `distro`. No checkout que gerou a ISO de desenvolvimento, use o mesmo `work/signing/development` para manter a chave. Incremente `DISTRO_CTL_PKGREL` em `project.conf` e reconstrua:

```bash
scripts/build-packages
scripts/build-repo
python3 -m http.server 8080 --bind 127.0.0.1 --directory "$PWD/work/repo"
```

O servidor usa o host de desenvolvimento como origem da atualização. A rede de usuário do QEMU do exemplo disponibiliza o host como `10.0.2.2`. O endpoint de desenvolvimento padrão na VM é `http://10.0.2.2:8080/x86_64`. Se a ISO foi construída com outro endereço, sirva o repositório no endpoint correspondente.

Na VM, execute:

```bash
before=$(pacman -Q distroctl)
pacman-conf --repo distro Server
sudo pacman -Syu
after=$(pacman -Q distroctl)
printf 'Antes %s\nDepois %s\n' "$before" "$after"
test "$(vercmp "${after#* }" "${before#* }")" -gt 0
distroctl doctor --json
```

O teste deve mostrar uma versão maior do pacote próprio e uma transação concluída com a validação padrão de banco e pacotes. Uma assinatura rejeitada exige conferir o fingerprint e os artefatos do mesmo build. A atualização normal da base Arch e dos pacotes da distro usa a mesma transação `pacman -Syu`.
