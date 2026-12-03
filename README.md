# distro

MVP de uma distribuição Arch Linux x86_64 para UEFI, com linux-zen, Hyprland, Caelestia sobre Quickshell, PipeWire, Btrfs e zram com Zstd. O sistema usa pacman para instalar e atualizar a base Arch e os pacotes próprios. A identidade e as versões de integração ficam em [project.conf](project.conf).

## Estado

O empacotamento próprio, o repositório pacman assinado e a atualização de `distroctl` de `0.1.0-1` para `0.1.0-2` foram executados em um contêiner Arch descartável. O perfil UEFI, a integração com Archinstall e a automação de release estão no repositório. A geração da imagem completa, o boot live e o ciclo instalado dependem da validação em uma VM Arch com acesso aos espelhos oficiais. As evidências e limitações estão em [VALIDATION.md](docs/VALIDATION.md).

## Construir e testar

Em um builder Arch descartável, com os requisitos de [BUILD.md](docs/BUILD.md):

```bash
scripts/check
scripts/build-packages
scripts/build-repo
scripts/build-iso
```

Use [INSTALL.md](docs/INSTALL.md) para iniciar a VM UEFI, instalar em um `qcow2` vazio, conferir desktop, rede, áudio e zram, e atualizar um pacote próprio. No sistema instalado, execute `distroctl doctor` ou `distroctl doctor --json`.

| Documento | Conteúdo |
| --- | --- |
| [SDD](docs/SDD.md) | Arquitetura, sessão, memória, armazenamento e cadeia de confiança |
| [Roadmap](docs/ROADMAP.md) | Marcos e critérios de aceite |
| [Release](docs/RELEASE.md) | Runner Arch, assinatura, endpoint de atualização e GitHub Actions |
| [EAC](docs/EAC.md) | Investigação e proposta de perfil independente, com validação em hardware pendente |
