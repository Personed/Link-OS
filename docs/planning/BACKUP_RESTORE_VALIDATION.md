# Backup e restauração antes da migração

O procedimento da [LOS-022](https://github.com/Personed/Link-OS/issues/22) tem duas etapas. Primeiro, ensaie com dados descartáveis. Antes de substituir o sistema principal, faça a mesma verificação com uma cópia dos seus próprios arquivos em um disco independente.

## O que guardar

| Dados | Conteúdo |
| --- | --- |
| Arquivos do usuário | Documentos, fotos, projetos, saves locais e outros arquivos que você não consegue baixar novamente. |
| Configuração | Arquivos selecionados de `~/.config` e dados de aplicativos em `~/.local/share`. Use a exportação do próprio aplicativo para bancos, perfis e cofres. |
| Referência do sistema | Lista de pacotes explícitos (`pacman -Qqe` no Arch), configuração de repositórios e as alterações de `/etc` que você pretende reaplicar. |

Confirme que o destino está em outro disco ou em armazenamento remoto independente. Se usar um disco removível, confira o dispositivo montado com `findmnt -T /caminho/da/copia`. Um snapshot Btrfs no mesmo disco ajuda a desfazer alterações locais. A cópia externa continua necessária para recuperar os arquivos após perda do disco. Guarde credenciais e chaves apenas em uma cópia protegida. Feche os aplicativos que escrevem nos arquivos durante a cópia.

## Ensaio sem dados pessoais

Rode em uma VM ou diretório temporário de teste com GNU tar e GNU coreutils. O exemplo usa três diretórios novos. Na migração real, coloque o diretório `copia` no destino independente e restaure em um local vazio com espaço suficiente.

```bash
set -euo pipefail
ensaio=$(mktemp -d)
origem=$ensaio/origem
copia=$ensaio/copia
restaurado=$ensaio/restaurado
mkdir -p "$origem/Documentos" "$origem/.config/link-os" "$copia" "$restaurado"
printf 'Arquivo de teste\n' > "$origem/Documentos/Meu arquivo.txt"
printf 'tema=escuro\n' > "$origem/.config/link-os/perfil"
chmod 640 "$origem/.config/link-os/perfil"
ln -s 'Documentos/Meu arquivo.txt' "$origem/atalho"

inventario() (
    cd -- "$1"
    LC_ALL=C find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum
)
metadados() (
    cd -- "$1"
    LC_ALL=C find . -mindepth 1 -printf '%y %m %p %l\n' | LC_ALL=C sort
)

inventario "$origem" > "$copia/arquivos.sha256"
metadados "$origem" > "$copia/metadados.txt"
tar -C "$origem" -cf "$copia/dados.tar" .
(
    cd -- "$copia"
    sha256sum dados.tar > dados.tar.sha256
    sha256sum --check dados.tar.sha256
)

tar -C "$restaurado" -xpf "$copia/dados.tar"
inventario "$restaurado" > "$ensaio/restaurados.sha256"
metadados "$restaurado" > "$ensaio/restaurados.txt"
diff -u "$copia/arquivos.sha256" "$ensaio/restaurados.sha256"
diff -u "$copia/metadados.txt" "$ensaio/restaurados.txt"
stat -c '%a %n' "$restaurado/.config/link-os/perfil"
```

Os dois `diff` devem terminar sem saída. Abra uma amostra dos arquivos restaurados e confirme que os aplicativos conseguem ler seus próprios formatos. Para os dados reais, compare também as permissões exigidas por cada aplicativo e teste a carga da exportação. Se o hash, as permissões ou a leitura divergirem, corrija a cópia e repita a restauração antes de prosseguir.

## Registro do ensaio

Em 7 de dezembro de 2026, o ensaio local com arquivos sintéticos verificou o SHA-256 do tar, os hashes dos dois arquivos restaurados, os modos e o destino do link simbólico. O perfil foi restaurado com modo `640`. O aceite da migração depende da repetição com os dados reais do mantenedor e destino independente.
