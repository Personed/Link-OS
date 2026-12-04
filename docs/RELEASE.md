# Construção assinada e publicação

O workflow [Release](../.github/workflows/release.yml) roda em uma tag
`vX.Y.Z` que corresponda a `DISTRO_VERSION` em `project.conf`. Crie uma
regra ativa do repositório que proteja essas tags. O workflow exige que
o GitHub reconheça a proteção da referência. O acionamento manual usa a mesma referência, por exemplo
`gh workflow run release.yml --ref v0.1.0`. A CI de pull requests executa
`scripts/check` no Ubuntu hospedado pelo GitHub.

## Infraestrutura

Os jobs de pacotes, assinatura do banco pacman e ISO solicitam runners
`[self-hosted, Linux, X64, archlinux, distro-build]`. Provisione uma VM Arch
Linux x86_64 limpa para cada job, seguindo a
[preparação da VM e do snapshot](BUILD.md#preparar-a-vm-arch) no checkout
da tag que será construída. Restrinja o grupo dos runners a este projeto
e ao workflow de release. Use apenas referências protegidas nestas máquinas.

```bash
sudo pacman -S --needed icu krb5 zlib
```

Execute o runner como um usuário comum com `sudo` sem senha dentro dessas VMs.
O `makepkg` precisa compilar sem privilégios e o build externo usa `sudo` para
instalar dependências. Valide `scripts/build-preflight packages` no job
de pacotes, `scripts/build-preflight repo` no de assinatura e
`sudo -n scripts/build-preflight iso` no de imagem. Os scripts de build
executam as mesmas verificações e registram as versões no log do job.
Baixe o runner Linux x64 indicado em **Settings → Actions →
Runners → New self-hosted runner** do repositório, acrescente
`--labels archlinux,distro-build --ephemeral` aos argumentos de `config.sh`,
inicie `run.sh` e descarte a VM depois do job. A capacidade dessa infraestrutura
precisa ser verificada com uma execução real do workflow.

Crie quatro ambientes no GitHub com implantação restrita às tags protegidas
`v*.*.*`, e revisores para cada etapa de produção.

- `repository-signing` contém apenas o secret do pacman e autoriza a assinatura dos pacotes e bancos.
- `release-signing` contém apenas o secret dos artefatos e autoriza a assinatura da ISO e do arquivo de checksums.
- `pacman-production` autoriza o deploy por OIDC na AWS.
- `github-release` autoriza a criação de release com permissão `contents: write` somente nesse job.

## Variáveis e chaves

Cadastre as variáveis de repositório abaixo.

| Variável | Valor |
| --- | --- |
| `DISTRO_REPO_URL` | URL HTTPS pública do diretório final da arquitetura. Exemplo `https://packages.example.org/distro/x86_64`, sem barra final. |
| `DISTRO_SIGNING_FINGERPRINT` | Fingerprint primário OpenPGP do pacman, com 40 dígitos hexadecimais maiúsculos. |
| `DISTRO_SIGNING_KEY_PUBLIC_ASC` | Exportação pública ASCII da chave do pacman, distribuída como `distro-signing.asc`. |
| `DISTRO_ARTIFACT_SIGNING_FINGERPRINT` | Fingerprint primário OpenPGP distinto, usado pela ISO e pelo arquivo de checksums, no mesmo formato. |
| `DISTRO_ARTIFACT_SIGNING_KEY_PUBLIC_ASC` | Exportação pública ASCII da chave dos artefatos, distribuída como `distro-release-signing.asc`. |
| `DISTRO_REPO_BUCKET` | Bucket AWS S3 de origem. |
| `DISTRO_REPO_PREFIX` | Prefixo sem barras nas pontas, como `distro/x86_64`. |
| `DISTRO_AWS_REGION` | Região do bucket. |
| `DISTRO_AWS_ROLE_ARN` | Role assumida via OIDC para publicar nesse prefixo. |

Gere cada valor público com `gpg --armor --export FINGERPRINT_PUBLICO`.
O empacotamento do keyring e a preparação da release recusam arquivos
públicos que contenham material privado.

Cadastre `DISTRO_SIGNING_KEY_B64` em `repository-signing` e
`DISTRO_ARTIFACT_SIGNING_KEY_B64` em `release-signing`. Cada secret
contém a exportação privada em base64 da sua subchave de assinatura
dedicada ao CI. Mantenha as primárias offline e confira que as
subchaves assinam em modo `--batch` em `GNUPGHOME` descartável.
O workflow importa cada secret apenas no passo correspondente e
remove o diretório temporário ao terminar. Divulgue os fingerprints
públicos por um canal independente. O modo de desenvolvimento ainda
permite verificar bundles locais com a mesma chave para ambos os usos.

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
`build-info.json` registra o commit, as ferramentas, os fingerprints e o
hash do tar distribuído ao job de deploy. Uma reprodução byte a byte
exige também controlar o ambiente, os timestamps e o determinismo dos
builds.

Antes de acessar o bucket, o deploy confere a tag e o commit assinados,
a chave pacman e as assinaturas de todos os pacotes e bancos. O deploy
publica pacotes e assinaturas antes de atualizar os aliases pacman
e confirma o conteúdo pela URL pública antes do job de GitHub Releases. A
atualização de um par banco/assinatura exige duas gravações no S3. Se um
cliente consultar o par durante essa janela, a verificação estrita falha
até a próxima sincronização. Pacotes de versões anteriores permanecem
no bucket para clientes que ainda tenham o banco anterior. O marcador
`release.json` registra a versão, impede downgrade e exige o mesmo
arquivo pacman para repetir a publicação da mesma tag.
Se a ativação falhar, o script tenta restaurar os aliases e o marcador
anteriores que estavam presentes no início do deploy. Na primeira
publicação, aliases criados antes da falha podem continuar acessíveis.
Para retomar o deploy, reexecute o job com o mesmo `release-bundle`
ainda armazenado no Actions e confira a leitura dos pares pelo endpoint.
Pacman exige `SigLevel = Required TrustedOnly` na mídia e no destino.
Conflitos com um objeto imutável exigem verificar a origem e restaurar
o artefato correspondente, ou construir uma nova versão. A publicação
depende das checagens automatizadas. O aceite da experiência em VM e hardware segue
[VALIDATION.md](VALIDATION.md) e [INSTALL.md](INSTALL.md).

O GitHub suporta até 1.000 assets por release e exige que cada arquivo tenha
menos de 2 GiB. O workflow preserva o bundle no Actions por sete dias e para
antes do deploy se um asset atingir o limite. Para uma ISO maior, disponibilize
o arquivo e sua assinatura em armazenamento de objetos HTTPS com acesso
público, associe a URL estável às notas da release e mantenha no GitHub o
inventário, a chave pública e o arquivo de checksums assinado. Esse caminho
externo para a ISO requer configuração de hospedagem e publicação próprias.
O critério G6 atual também exige um asset `.iso` na release do GitHub.
[Limites do GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas)

## Verificar um bundle baixado

Baixe todos os assets da release no mesmo diretório e obtenha os fingerprints
esperados por um canal independente. Com este repositório e GnuPG instalados,
use o comando abaixo.

```bash
source ./project.conf
scripts/prepare-release --fingerprint FINGERPRINT_ARTEFATOS \
  --key-file "$DISTRO_ID-release-signing.asc" verify caminho/dos/assets \
  --repository-fingerprint FINGERPRINT_PACMAN --repository-key-file "$DISTRO_ID-signing.asc"
```

As duas chaves públicas, a ISO e os manifestos são cobertos pelo `SHA256SUMS`
assinado. A assinatura destacada da ISO também é verificada. As assinaturas
pacman autenticam os arquivos de pacote e os bancos. As assinaturas de
Secure Boot pertencem à cadeia de boot e têm requisitos próprios descritos
em [EAC.md](EAC.md).
