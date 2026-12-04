# Validação local da pipeline de release

O ensaio de 4 de dezembro de 2026 cobre a revisão
`2041b583bcd209da354238ab8dbf654cdba4f700` em contêiner Debian 13,
x86_64, no Docker 29.9.2 rootless. A candidata `0.1.0` da LOS-009
tem SHA-256 `35c3eed85daaa4326d2c4acc295fd2e039bb2b39b6d16e05804cfcc945e41e47`.
O workspace atual não contém esse arquivo. A API do GitHub retornou
zero releases e zero execuções do workflow Release. Os artefatos de
Actions visíveis eram do painel. O ensaio de assinatura usou uma ISO
sintética com catálogo El Torito UEFI.
[LOS-024](https://github.com/Personed/Link-OS/issues/24) ·
[Relatório da LOS-009](ISO_BUILD_VALIDATION.md)

## Gatilhos e permissões

O [workflow Release](../../.github/workflows/release.yml) aceita o push
de tags `v*.*.*` e acionamento manual na referência da tag. O primeiro
job exige correspondência com `DISTRO_VERSION`, formato `vX.Y.Z`,
proteção da referência e presença das variáveis de produção. A ordem
é `check`, `packages`, `signed-repo`, `iso`, `release-bundle`,
`publish-repo` e `publish-release`.

| Jobs | Runner solicitado | Permissões e custódia |
| --- | --- | --- |
| `check`, `release-bundle` | GitHub Ubuntu 24.04 | `contents: read`. A chave de artefatos fica no passo de assinatura de `release-signing`. |
| `packages`, `signed-repo`, `iso` | Arch Linux x86_64 self-hosted | `contents: read`. A chave do pacman fica no passo de assinatura de `repository-signing`. |
| `publish-repo` | GitHub Ubuntu 24.04 | `contents: read` e `id-token: write` em `pacman-production`. |
| `publish-release` | GitHub Ubuntu 24.04 | `contents: write` em `github-release`. |

As ações externas usam SHAs completos, e o checkout descarta as
credenciais após a leitura. As duas chaves OpenPGP têm primárias
distintas. O pacman conserva sua chave, e a ISO e `SHA256SUMS` usam a
chave de artefatos. A verificação da release confere as duas chaves
públicas e vincula o bundle ao commit e à tag esperados. A publicação
do pacman também confere a chave arquivada e cada assinatura dos
pacotes e bancos antes de acessar S3. As assinaturas de Secure Boot
pertencem à cadeia UEFI. [Configuração de release](../RELEASE.md) ·
[Cadeia de boot](../EAC.md)

## Resultados observados

O `xorriso` 1.5.6 criou a ISO de ensaio de 8.890.368 bytes, com uma
imagem FAT e um executável x86_64 do systemd-boot. O ensaio reutilizou
os 20 arquivos de pacote e os dois bancos do tar da LOS-008. O GnuPG
2.4.7 assinou cada um com uma nova subchave de teste. Uma segunda
subchave, em outro `GNUPGHOME`, assinou a ISO e `SHA256SUMS`.
Os fingerprints abaixo são das chaves públicas descartáveis.

| Uso | Fingerprint primário |
| --- | --- |
| Pacman | `80DB97255B718EAF53B098DB762DEEF40888EC4C` |
| Artefatos | `063B339DCA69D076747ABE38CE5FAC6964EBDA16` |

O bundle passou em `scripts/prepare-release prepare` e
`scripts/prepare-release verify --internal`. Ele continha a ISO, sua
assinatura, `SHA256SUMS` e sua assinatura, `packages.txt`, `sources.json`,
`build-info.json`, `release-notes.md`, as duas chaves públicas e o tar
interno `pacman-repo.tar`. O log registra tamanho e SHA-256 de cada
arquivo. A ISO sintética teve SHA-256
`10585b6792111dd2177112cd2c7d03b701c14d2316477b2eed5b414fbce9dd7c`.

O código real de publicação verificou os 46 objetos por leituras
simuladas de S3 e HTTPS. A promoção escreveu `release.json` por último.
A repetição com o mesmo tar passou, e outro digest para a mesma tag
foi recusado antes de qualquer gravação. Um teste separado reassinou
o manifesto corretamente com a chave de artefatos e trocou a
assinatura de um pacote para essa mesma chave. A validação OpenPGP do
pacman no deploy recusou o pacote antes da primeira chamada ao S3.

Os trechos Bash extraídos do workflow aceitaram as entradas de teste
válidas. Os controles negativos cobriram referência de branch, tag
divergente ou desprotegida, endpoint ausente ou HTTP, chave pública
ausente, fingerprint inválido ou repetido e cada secret ausente.
`prepare-release` recusou a ISO ausente e o manifesto de pacotes
adulterado. O guard de assets aceitou 2.147.483.647 bytes e recusou
2.147.483.648 bytes.

`actionlint` 1.7.12 com ShellCheck 0.10.0 passou no workflow. `scripts/check`
passou com oito testes Python do repositório, sete testes Rust,
formatação, Clippy e build de release. A validação do catálogo, os 28
testes do painel, `node --check site/app.js` e o build offline também
passaram. O build offline foi identificado como prévia sem sincronização.

| Log local em `work/los-024/` | SHA-256 |
| --- | --- |
| `release-simulation.log` | `26ad8a8971c55fec24e04008e0785ac6dd380de2bab20be527f321c1c0ad00ef` |
| `scripts-check.log` | `0be0489ad5832687a8c6070cb0e2fe9a72d04625273a93e5f2079bc7c55265df` |

## Hospedagem e aceite pendente

O GitHub Releases permite até 1.000 assets por release, cada um com
menos de 2 GiB. O workflow prepara dez assets públicos. A ISO de
referência da LOS-009, com 1.957.957.632 bytes, ficou 189.526.016 bytes
abaixo do limite. Esse tamanho cabe no GitHub Releases. Uma ISO
futura acima do limite exigirá hospedagem HTTPS própria e uma
decisão sobre o requisito de asset `.iso` do G6.
[Limites do GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas) ·
[Critério G6](READINESS.md#g6--release-verificável)

O GitHub listou somente o ambiente `github-pages` e nenhuma tag
remota. A integração recebeu HTTP 403 ao consultar os runners e as
variáveis de Actions. A disponibilidade dos runners Arch e a
configuração das variáveis de produção permanecem sem confirmação.
O aceite da LOS-024 ainda exige uma execução real do workflow com
os ambientes protegidos, runners, chaves e endpoint documentados,
com URL da execução e verificação do bundle real. A LOS-010 ainda
depende de recuperar a ISO de referência, conferir o SHA-256 e
executar a matriz de boot UEFI. [LOS-010](https://github.com/Personed/Link-OS/issues/10)
