# Roadmap

| Marco | Estado | Critério de conclusão |
| --- | --- | --- |
| Pacotes próprios e pacman | Validado em contêiner Arch | Repositório rejeitado antes da confiança, pacote instalado e atualizado com assinatura |
| Build do desktop e ISO | ISO produzida e reconstruída em VM | [Relatório de construção e comparação](planning/ISO_BUILD_VALIDATION.md) |
| Instalação e atualização em VM | Boot live verificado em UEFI | Instalar em disco virtual vazio, reiniciar, validar desktop e serviços, e atualizar `distroctl` |
| Publicação | Workflows implementados, infraestrutura pendente | Runner Arch descartável, origem HTTPS, chave de produção e workflow executado na tag autorizada |
| Hardware | Pendente | Testar GPUs, escalas, monitores, suspensão e consumo |

O próximo passo é instalar a candidata em disco virtual vazio com acesso aos espelhos do Arch. [Guia de instalação](INSTALL.md) · [Relatório do boot live](planning/LIVE_BOOT_VALIDATION.md)

## Unify

| Entrega | Estado | Critério de conclusão |
| --- | --- | --- |
| CLI de inventário | Pacote experimental validado em contêiner Arch | Resolver a redistribuição e repetir a validação de inventário e do pacote no live e no sistema instalado antes de incluí-lo na ISO |
| Operações de aplicativos | Planejadas no Unify | Validar primeiro a atualização completa via Pacman, autorização, locks, recuperação e preservação de dados |
| Central gráfica padrão | Pendente | Validar versão, redistribuição, operações anunciadas, Wayland, Hyprland e Caelestia |

A integração evolui em paralelo ao ciclo prioritário da distro. Flatpak, AppImages gerenciadas e outras origens entram conforme cada provedor adquirir operações verificadas. Qualquer suporte a AUR terá escopo e critérios próprios. [Plano de integração](UNIFY.md)

## Evoluções

- Medir linux-zen e Liquorix com cargas e hardware equivalentes. Avaliar Linux LTS como opção de recuperação.
- Validar snapshots com recuperação de kernel, módulos, initramfs e ESP.
- Medir memória sob carga, testar `vm.swappiness=100` e comparar o custo do blur e dos serviços em segundo plano.
- Avaliar Calamares e um aplicativo de boas-vindas em Rust depois do ciclo inicial com Archinstall.
- Considerar Helix, Zed e WezTerm como opções conforme manutenção, integração e desempenho.
- Desenvolver o perfil EAC a partir da cadeia assinada do CachyOS e aceitar a integração em hardware independente do MVP. [EAC.md](EAC.md)
