# Construção

A construção completa usa um ambiente Arch Linux x86_64 limpo e descartável. O script de pacotes instala dependências de compilação no builder. Use uma VM recém-criada ou restaure uma imagem limpa entre builds completos. O passo de ISO precisa de um namespace privado de montagem capaz de executar `pacstrap`, preparar o airootfs e rodar o archiso.

## Preparar o ambiente Arch

Atualize a VM e instale as ferramentas como administrador:

```bash
sudo pacman -Syu --needed base-devel rust git curl gnupg python   arch-install-scripts dosfstools libisoburn squashfs-tools mtools libarchive openssl
```

Use uma conta normal para executar `makepkg`, `repo-add` e GnuPG. O build completo usa `sudo -n` nessa VM para as transações de dependências oficiais e para instalar os pacotes externos intermediários. A chave temporária dessas transações fica em um keyring separado que exige assinaturas para arquivos locais. O script usa os pacotes oficiais configurados em `/etc/pacman.conf` e as fontes fixadas nos PKGBUILDs. [ArchWiki sobre ambientes limpos](https://wiki.archlinux.org/title/DeveloperWiki:Building_in_a_clean_chroot)

O build da ISO tenta primeiro execução a partir da conta normal com namespaces de usuário e montagem e mapeamentos `subuid`/`subgid`. Se o executor não disponibilizar esses recursos, use `sudo scripts/build-iso` na VM Arch com `CAP_SYS_ADMIN`. O script cria um namespace de montagem privado também no caminho root. Um Docker rootless pode executar `makepkg` e `repo-add`. Antes de usá-lo para archiso, verifique as capacidades de montagem e as ferramentas de imagem. [Manual mkarchiso](https://man.archlinux.org/man/archiso/mkarchiso.1)

## Pacotes e repositório

```bash
scripts/check
scripts/build-packages
scripts/build-repo
```

Os PKGBUILDs próprios são gerados em diretórios temporários a partir de `packages/first-party/`, `configs/`, `installer/` e `crates/distroctl/`. Os `.SRCINFO` gerados e as fontes declaradas ficam em `work/packages/srcinfo/` e `work/packages/source-info.json`. Os pacotes ficam em `work/packages/`. O repositório assinado, com bancos `.db` e `.files`, assinaturas destacadas e chave pública, fica em `work/repo/x86_64`.

O modo padrão gera e reutiliza uma chave de desenvolvimento em `work/signing/development/gnupg`. Mantenha esse diretório privado e preserve-o entre builds usados na mesma VM de teste. Defina `DISTRO_REPO_URL` antes de empacotar para mudar a origem instalada. O padrão aponta para `http://10.0.2.2:8080/x86_64`, usando rede de usuário do QEMU. O modo `--mode production` usa chave e URL HTTPS explícitas. [RELEASE.md](RELEASE.md)

Para diagnosticar apenas o empacotamento próprio em Arch, `scripts/build-packages --own-only` pula as receitas externas e gera um repositório parcial depois de `scripts/build-repo`. Esse repositório serve ao teste do pacman e de `distroctl`. O metapacote de desktop ainda referencia Caelestia, por isso o ciclo da ISO usa o build completo.

## ISO UEFI

```bash
scripts/build-iso --profile-only
scripts/build-iso
```

O primeiro comando verifica a chave, as assinaturas do repositório e o arquivo-fonte fixado do archiso, depois gera o perfil em `work/iso/build.*/desktop/`. Pode ser executado fora do Arch com Bash, OpenSSL, GnuPG, curl, tar e Python. O segundo também resolve os pacotes oficiais, confere a versão do Archinstall e chama `mkarchiso`, emitindo a ISO e o manifesto `packages.txt` em `out/`. Use `DISTRO_ARCHISO_ARCHIVE` com uma cópia local do arquivo-fonte com o mesmo SHA-256 para executar o passo de perfil sem baixar novamente.

A configuração do instalador foi conferida com Archinstall 4.5 no commit
`78982a624824aa415f59bf88c515676a589e3c55`. O arquivo-fonte desse commit teve
SHA-256 `802a4d3065c1d05f005648a9a39389e12aad566cb04c66b3f57487a13420a3eb`.
O build da ISO seleciona o pacote oficial do Arch e registra a revisão do
pacote efetivamente resolvida. [Archinstall 4.5](https://github.com/archlinux/archinstall/releases/tag/4.5)

O build registra as versões observadas e os hashes das fontes fixadas. Os repositórios core e extra acompanham o Arch rolling, e imagens reconstruídas podem conter outros pacotes ou metadados de compilação. Para reproduzir uma imagem byte a byte ainda seria necessário fixar os pacotes oficiais, o ambiente de compilação e as datas e comprovar a igualdade dos artefatos.
