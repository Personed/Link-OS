# Repositório assinado e inicialização da confiança

A LOS-008 valida o repositório pacman que a mídia e o destino usam
para instalar os pacotes da distribuição. O ensaio usa os componentes
do snapshot Arch de 3 de dezembro de 2026.
[Issue #8](https://github.com/Personed/Link-OS/issues/8) ·
[Snapshot Arch](https://archive.archlinux.org/repos/2026/12/03/)

## Artefatos e chaves

`scripts/build-repo` foi executado em Arch x86_64 no Docker 29.9.2
rootless. Os 20 arquivos de pacote vieram do
[build da LOS-007](DESKTOP_STACK_VALIDATION.md). A revisão
`367a8f81cbf4d1fbc9553c7767bd9114227b2e3a` gerou novas assinaturas dos
pacotes e dos bancos `.db` e `.files` com a chave de desenvolvimento
`95AAFA129E3D6FEB97C1E34D6125A76B01BBCC9A`.
`scripts/build-repo --mode production` recusou a entrada marcada como
desenvolvimento, e `scripts/build-packages --mode production` recusou
uma URL HTTP. Os logs estão em `work/los-008/build-repo.log` e
`production-url.log` no mesmo diretório.

O arquivo local `work/los-008/componentes-assinados.tar` contém os
bancos e seus aliases, as assinaturas, a chave pública, os pacotes e
o manifesto de fontes. Tem 123.269.120 bytes e SHA-256
`5d58519c4f8bba8ab09c506be8e2576ad8fe3cc6692bace88957fd42e1941190`.
`scripts/build-iso --profile-only` conferiu os 20 pacotes, os dois
bancos e o tarball fixado do Archiso 92. O perfil contém os mesmos
bytes do repositório embarcado. O log está em
`work/los-008/iso-profile.log`.

O filtro de chave pública agora recusa registros OpenPGP de chave ou
subchave privada antes do empacotamento e da preparação da release.
Quatro testes com chaves descartáveis confirmaram a aceitação de um
certificado público com subchave e a rejeição de um arquivo que contém
material privado. Rode `python3 -m unittest discover -s tests/repository -v`
para repetir essa verificação.

## Instalação e controles negativos por HTTP

Em uma raiz de teste dentro de um contêiner Arch descartável, o pacman
sincronizou o banco e instalou `distro-keyring 0.1.0-1` por HTTP no
loopback após importar a chave pública de desenvolvimento. O pacote
baixado coincidiu com o artefato assinado e `pacman -Qkk` verificou
sete entradas sem alterações. O keyring instalado coincidiu com o
arquivo extraído do pacote. Sem a chave confiável, o banco foi
recusado com saída 1. Em outro banco de teste, o pacman também recusou
a assinatura inválida do banco e retornou 1.

Um ensaio separado usou o banco válido, um cache vazio e uma cópia
alterada de `distro-keyring`. O servidor registrou HTTP 200 para a
cópia. O pacman detectou a assinatura inválida e retornou 1. Os logs
`work/los-008/native-pacman.log` e `native-corrupt.log` registram as
transações. O segundo inclui os hashes distintos da cópia alterada
e do artefato original.

## Bootstrap em VM descartável

O ensaio usou QEMU 10.0.13 em TCG, três vCPUs, 6 GiB de RAM,
dispositivos VirtIO e rede externa desativada. A VM iniciou o kernel
Arch `7.3.6-arch1-2` em uma cópia descartável do disco da LOS-007.
Um disco somente leitura trouxe o perfil, o repositório e os bancos
oficiais conferidos. O servidor HTTP ficou no loopback da VM com o
endereço `http://10.0.2.2:8080/x86_64` do pacote `distro-repo`. O
ensaio aponta os mirrors oficiais para o snapshot servido localmente.

O live usou o arquivo gerado por `prepare-profile`, o chaveiro
extraído do pacote assinado `distro-keyring` e as unidades
`etc-pacman.d-gnupg.mount` e `pacman-init.service` do Archiso.
O serviço inicializou o keyring em tmpfs e importou as chaves do Arch
e da distro. `pacman-conf` confirmou o repositório embarcado em
`file:///usr/share/distro/live-repo` e exigência de confiança e
assinatura tanto para pacotes quanto para o banco. O pacman conferiu
os pacotes `distro-keyring` e `distro-repo` lidos da mídia de teste.

No destino, a raiz Arch foi preparada em um overlay descartável. Seu
keyring inicial tinha chaves Arch e uma chave mestra local distinta
da chave mestra do live. O pacman recusou o banco da distribuição
antes da inicialização da confiança. O ensaio então chamou
`install_distribution` do pacote `distro-installer` com o destino
já montado. A função importou a chave da mídia no destino e usou
uma montagem temporária somente leitura do repositório da mídia
para executar `arch-chroot` e `pacman -Syu`.

`pacman -Dk` passou no destino. Os arquivos de chave e configuração
pertenciam a `distro-keyring` e `distro-repo`. A configuração
persistente passou a consultar o endpoint HTTP com a exigência de
assinaturas. O destino reinstalou `distroctl` com cache vazio, e o
servidor registrou a transferência pelo endpoint persistente. Os
arquivos de configuração exclusivos do live e o diretório de
montagem temporária estavam ausentes no destino após a transação.

Em três casos de controle na VM, o pacman retornou 1 para a chave
desconhecida, a assinatura inválida do banco e o pacote alterado.
O teste completo retornou 0 e a VM desligou normalmente. O log
`work/los-008/vm-session.log` tem SHA-256
`0d8ae997d3dcb48e322951dcd10551c9259aa2f0959819b1f980d152b914ad8a`.
O `mkinitcpio` registrou um aviso de detecção de filesystem para a raiz
em overlay. O ensaio cobre o bootstrap e a transação de pacotes. O
particionamento pelo instalador e o boot do destino pertencem às
[LOS-011](https://github.com/Personed/Link-OS/issues/11) e
[LOS-012](https://github.com/Personed/Link-OS/issues/12).

## Publicação dos bancos

A sequência de publicação, verificação HTTPS e recuperação está em
[RELEASE.md](../RELEASE.md#ordem-e-recuperação). Um teste em processo
exercitou a ativação com S3 e leituras HTTPS simulados. Os aliases foram
conferidos antes de gravar `release.json`. Com uma versão anterior
presente, uma falha de leitura restaurou os cinco aliases e preservou
o marcador anterior. No primeiro deploy simulado, uma falha deixou
os aliases já gravados e o marcador ausente. A repetição com os mesmos
bytes concluiu a ativação. O log está em
`work/los-008/publication-order.log`. A infraestrutura de produção
tem validação própria na [LOS-024](https://github.com/Personed/Link-OS/issues/24).
