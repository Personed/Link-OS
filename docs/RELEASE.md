# Construção assinada e publicação

O workflow [Release](../.github/workflows/release.yml) roda em uma tag
`vX.Y.Z` que corresponda a `DISTRO_VERSION` em `project.conf`. A tag deve
existir no GitHub. O acionamento manual usa a mesma referência, por exemplo
`gh workflow run release.yml --ref v0.1.0`. A CI de pull requests executa
`scripts/check` no Ubuntu hospedado pelo GitHub.

## Infraestrutura

Os jobs de pacotes, assinatura do banco pacman e ISO solicitam runners
`[self-hosted, Linux, X64, archlinux, distro-build]`. Provisione uma VM Arch
Linux x86_64 limpa para cada job, com disco de pelo menos 80 GiB livres para
cache, pacotes e imagens. Restrinja o grupo dos runners a este projeto e ao
workflow de release. Use apenas referências protegidas nestas máquinas.

Em uma VM descartável, use o checkout da tag que será construída para
preparar o keyring oficial e o snapshot do Arch do build.

```bash
sudo pacman-key --init
sudo pacman-key --populate archlinux
mkdir -p work
scripts/arch-snapshot > work/pacman-build.conf
sudo install -m 0644 work/pacman-build.conf /etc/pacman.conf
sudo pacman -Syy
scripts/arch-snapshot --check-db "$(pacman-conf DBPath)"
sudo pacman -Suu --needed base-devel arch-install-scripts archlinux-keyring curl \
    dosfstools git gnupg icu krb5 libarchive libisoburn mtools openssl python rust \
    squashfs-tools sudo util-linux zlib
```

Execute o runner como um usuário comum com `sudo` sem senha dentro dessas VMs.
O `makepkg` precisa compilar sem privilégios e o build externo usa `sudo` para
instalar dependências. O `mkarchiso` precisa de montagem e
`CAP_SYS_ADMIN`. Valide `sudo -n unshare --mount --propagation private -- true`
dentro da VM. Baixe o runner Linux x64 indicado em **Settings → Actions →
Runners → New self-hosted runner** do repositório, acrescente
`--labels archlinux,distro-build --ephemeral` aos argumentos de `config.sh`,
inicie `run.sh` e descarte a VM depois do job. A capacidade dessa infraestrutura
precisa ser verificada com uma execução real do workflow.

Crie três ambientes no GitHub com implantação restrita às tags protegidas
`v*.*.*`, e revisores para cada etapa de produção.

- `release-signing` contém apenas o secret da chave privada e autoriza assinatura de pacman, ISO e checksums em jobs separados.
- `pacman-production` autoriza o deploy por OIDC na AWS.
- `github-release` autoriza a criação de release com permissão `contents: write` somente nesse job.

## Variáveis e chave

Cadastre as variáveis de repositório abaixo.

| Variável | Valor |
| --- | --- |
| `DISTRO_REPO_URL` | URL HTTPS pública do diretório final da arquitetura. Exemplo `https://packages.example.org/distro/x86_64`, sem barra final. |
| `DISTRO_SIGNING_FINGERPRINT` | Fingerprint primário OpenPGP de 40 dígitos hexadecimais maiúsculos, obtido por canal autenticado. |
| `DISTRO_SIGNING_KEY_PUBLIC_ASC` | Exportação ASCII da única chave pública que corresponde ao fingerprint. |
| `DISTRO_REPO_BUCKET` | Bucket AWS S3 de origem. |
| `DISTRO_REPO_PREFIX` | Prefixo sem barras nas pontas, como `distro/x86_64`. |
| `DISTRO_AWS_REGION` | Região do bucket. |
| `DISTRO_AWS_ROLE_ARN` | Role assumida via OIDC para publicar nesse prefixo. |

No ambiente `release-signing`, cadastre `DISTRO_SIGNING_KEY_B64` com a
exportação privada codificada em base64. Use uma subchave de assinatura
dedicada ao CI, sem prompt de senha, com a chave primária mantida offline.
Importe a exportação em um `GNUPGHOME` descartável e confirme antes do uso que
ela consegue assinar em modo `--batch`. O workflow importa o secret de forma
temporária, limita seu uso aos passos de assinatura e remove o diretório ao
terminar. Publique o fingerprint da chave por um canal independente.
Chaves geradas pelos scripts no modo desenvolvimento são locais e têm outro
fingerprint.

Configure a trust policy da role OIDC com audience `sts.amazonaws.com` e
subject `repo:OWNER/REPO:environment:pacman-production`. Limite a role a
`s3:GetObject` e `s3:PutObject` no prefixo escolhido e `s3:ListBucket`
suficiente para distinguir uma chave ausente de erro de autorização. Mantenha
a escrita do prefixo com um único workflow. Exponha leitura pública por HTTPS,
por exemplo com CloudFront e origem privada S3. Uma chave inexistente no
endpoint HTTPS deve responder HTTP 404, inclusive antes da primeira release.
Desabilite cache para `.db`, `.db.sig`, `.files`, `.files.sig`, a chave,
`release.json` e respostas negativas. Os objetos de pacote e suas assinaturas
têm nomes imutáveis e podem ser cacheados.

## Ordem e recuperação

O workflow valida fontes e parâmetros, constrói pacotes e reutiliza os
arquivos de versões já disponibilizadas depois de verificar suas assinaturas
com a chave fixada. Ao alterar o conteúdo de um pacote, incremente seu
`pkgver` ou `pkgrel`, como `DISTRO_CTL_PKGREL` para `distroctl`. Ao
trocar de snapshot, incremente a revisão dos pacotes que precisarem ser
recompilados contra as novas bibliotecas. A
assinatura do repositório ocorre antes da ISO e a mesma árvore assinada
segue para a mídia e a publicação.

A preparação confirma uma entrada UEFI no catálogo El Torito, verifica
cada pacote, banco e assinatura e cria o inventário da ISO, o registro
de fontes e o registro do ambiente. `sources.json` inclui o manifesto do
snapshot, as origens dos pacotes e os arquivos reaproveitados.
`build-info.json` registra o commit, as ferramentas, o fingerprint e o
hash do tar distribuído ao job de deploy. Uma reprodução byte a byte
exige também controlar o ambiente, os timestamps e o determinismo dos
builds.

O deploy publica pacotes e assinaturas antes de atualizar os aliases pacman
e confirma o conteúdo pela URL pública antes do job de GitHub Releases. A
atualização de um par banco/assinatura exige duas gravações no S3. Se um
cliente consultar o par durante essa janela, a verificação estrita falha
até a próxima sincronização. Pacotes de versões anteriores permanecem
no bucket para clientes que ainda tenham o banco anterior. O marcador
`release.json` registra a versão e impede que a automação faça downgrade.
Se a ativação falhar, o script tenta restaurar os aliases e o marcador
anteriores. Para retomar um deploy, reexecute o job com o mesmo
`release-bundle` ainda armazenado no Actions. Conflitos com um objeto
imutável exigem verificar a origem e restaurar o artefato correspondente,
ou construir uma nova versão. A publicação depende das checagens
automatizadas, e o aceite da experiência em VM e hardware segue
[VALIDATION.md](VALIDATION.md) e [INSTALL.md](INSTALL.md).

O GitHub suporta até 1.000 assets por release e exige que cada arquivo tenha
menos de 2 GiB. O workflow preserva o bundle no Actions por sete dias e para
antes do deploy se um asset atingir o limite. Para uma ISO maior, disponibilize
o arquivo e sua assinatura em armazenamento de objetos HTTPS com acesso
público, associe a URL estável às notas da release e mantenha no GitHub o
inventário, a chave pública e o arquivo de checksums assinado. Esse caminho
externo para a ISO requer configuração de hospedagem e publicação próprias.
[Limites do GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas)

## Verificar um bundle baixado

Baixe todos os assets da release no mesmo diretório e obtenha o fingerprint
esperado por um canal independente. Com este repositório e GnuPG instalados,
use o comando abaixo.

```bash
source ./project.conf
scripts/prepare-release --fingerprint FINGERPRINT_ESPERADO --key-file "$DISTRO_ID-signing.asc" \
  verify caminho/dos/assets
```

A chave, a ISO e os manifestos públicos são cobertos pelo `SHA256SUMS`
assinado. A assinatura destacada da ISO também é verificada. As assinaturas
pacman autenticam os arquivos de pacote e os bancos. As assinaturas de
Secure Boot pertencem à cadeia de boot e têm requisitos próprios descritos
em [EAC.md](EAC.md).
