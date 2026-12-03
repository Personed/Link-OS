# Fontes do desktop

Os seis PKGBUILDs em `packages/external/` registram as URLs, checksums SHA-256 e revisões consultadas do AUR. A ordem de compilação está em `external-packages.txt`. O build usa os arquivos do repositório e baixa as fontes versionadas dos projetos. [Espelho oficial do AUR](https://github.com/archlinux/aur)

O conjunto candidato do Arch Extra consultado em 3 de dezembro de 2026 inclui Hyprland Lua `0.57.2-2`, Quickshell `0.3.2-1` e Qt Base `6.12.1-1`. A tag do Quickshell contém a revisão que Caelestia Shell `2.5.0` fixou no próprio flake. Os pacotes oficiais variam com o Arch rolling. Guarde as versões exatas e o espelho em cada build e confira a ABI do Qt em execução após cada atualização. [Hyprland](https://archlinux.org/packages/extra/x86_64/hyprland/) · [Quickshell](https://archlinux.org/packages/extra/x86_64/quickshell/) · [Qt Base](https://archlinux.org/packages/extra/x86_64/qt6-base/) · [Pin do Caelestia](https://github.com/caelestia-dots/shell/blob/v2.5.0/flake.lock) · [Comparação do Quickshell](https://github.com/quickshell-mirror/quickshell/compare/2d3b3e9c70ef380dff751b61d334dc88df016c29...v0.3.2)

Quickshell usa APIs privadas do Qt. Na VM, compare o Qt de compilação com o Qt carregado em `qs --version` e procure avisos em `journalctl --user -b -u caelestia-shell.service`. Se houver divergência ou falhas de ABI, reconstrua o Quickshell oficial usando o mesmo snapshot de Qt da ISO e repita o teste do shell. [Registro de incompatibilidade de ABI](https://github.com/quickshell-mirror/quickshell/issues/208)

O M3Shapes usa o commit escolhido no flake de Caelestia `2.5.0`. O libcava é compilado como biblioteca de análise espectral com a captura feita pelo plugin PipeWire do Caelestia. O MaterialYouColor compila extensão nativa para a versão de Python do build. [M3Shapes](https://github.com/soramanew/m3shapes/tree/32ad9ce328bb77ed349b40a3be10ee9ea610b8ab) · [Caelestia Shell](https://github.com/caelestia-dots/shell/tree/v2.5.0) · [Caelestia CLI](https://github.com/caelestia-dots/cli/releases/tag/v1.1.3)

O Alacritty usa o compositor Wayland com o Überzug++ para o Yazi desenhar miniaturas. A lista do desktop inclui FFmpeg, Poppler, 7zip, jq, resvg e ImageMagick para vídeo, PDF, arquivos compactados, JSON, SVG e formatos de imagem adicionais. [Dependências de Yazi](https://yazi-rs.github.io/docs/installation/) · [Backend de imagens](https://yazi-rs.github.io/docs/image-preview/)

A lista de arquivos do Arch confirma o executável `cosmic-files` e o
`cosmic-edit` no pacote `cosmic-text-editor`, além dos IDs `com.system76.CosmicFiles.desktop`
e `com.system76.CosmicEdit.desktop` usados nas associações. [COSMIC Files](https://archlinux.org/packages/extra/x86_64/cosmic-files/files/) · [COSMIC Text Editor](https://archlinux.org/packages/extra/x86_64/cosmic-text-editor/files/)

O catálogo do Arch Extra também lista os outros aplicativos e utilitários
escolhidos para o MVP. [Alacritty](https://archlinux.org/packages/extra/x86_64/alacritty/) · [Yazi](https://archlinux.org/packages/extra/x86_64/yazi/) · [ripgrep](https://archlinux.org/packages/extra/x86_64/ripgrep/) · [fd](https://archlinux.org/packages/extra/x86_64/fd/) · [bat](https://archlinux.org/packages/extra/x86_64/bat/) · [eza](https://archlinux.org/packages/extra/x86_64/eza/) · [zoxide](https://security.archlinux.org/package/zoxide) · [bottom](https://archlinux.org/packages/extra/x86_64/bottom/)
