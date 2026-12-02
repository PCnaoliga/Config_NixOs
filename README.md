# NixOS — PcDoPC

Configuração do Acer Nitro V 15 com Umbriel, Noctalia e Home Manager integrado.

## Aplicar a configuração

```bash
nixos-rebuild build --flake /home/pcnaoliga/nixos-config#PcDoPC
sudo nixos-rebuild switch --flake /home/pcnaoliga/nixos-config#PcDoPC
```

O primeiro comando compila sem ativar. Para mudanças de kernel/driver, revisar o
diff e preferir `boot` em vez de `switch`. Não usar a configuração antiga de
`/etc/nixos/configuration.nix` como fonte deste sistema.

## Estrutura

- `hosts/pcdopc/`: hardware, discos, rede, NVIDIA e usuário.
- `modules/nixos/`: serviços e pacotes de sistema.
- `modules/home/`: aplicativos, editor e configuração do desktop.
- `pkgs/obsidian/`: workaround testado para o erro `frame.origin` do Obsidian 1.15.1.
- `pkgs/linuwu-sense/`: módulo Acer ainda não habilitado nem validado.
- `flake.lock`: versões fixadas dos inputs; não atualizar junto de mudanças não relacionadas.

## Neovim

O Home Manager aponta `~/.config/nvim` para um checkout **editável**, fora do Store:

```bash
git clone https://github.com/PCnaoliga/Config_nvimDoPC.git /home/pcnaoliga/Config_nvimDoPC
```

Esse diretório precisa existir ao restaurar a máquina. O rebuild não executa
`git clone`/`git pull`; plugins e `lazy-lock.json` pertencem ao repositório do editor.

## Atalhos

| Combinação | Ação |
|---|---|
| Super+Enter | Terminal |
| Super+Ctrl+Enter | Launcher |
| Super+setas | Focar janela vizinha |
| Super+Ctrl+esquerda/direita | Reposicionar janela no layout |
| Super+1…9 / Super+0 | Trocar para área 1–9 / 10 |
| Super+Ctrl+1…9 / Super+Ctrl+0 | Mover janela à área e acompanhá-la |
| Super+Ctrl+Shift+setas | Mover janela para o monitor vizinho |
| Super+M | Alternar tela cheia |
| Ctrl+P | Selecionar região para captura de tela |
| Super+L | Bloquear sessão |

`Ctrl+P` é global e substitui o atalho de impressão dos aplicativos.
Há dez áreas por monitor; a barra oculta as vazias inativas.

## Obsidian

A correção local aceita `frame` ausente sem lançar exceção e mantém essas
requisições bloqueadas. O build testa o callback real com sete casos, incluindo
origens permitidas e bloqueadas. O workaround deve ser revisado/removido ao
atualizar a versão do Obsidian.

Ele não altera o cofre, plugins, perfil ou o `settings.toml` do usuário.
Após ativar a configuração, fechar e reabrir o Obsidian para usar o novo pacote.

## Documentação e pendências

As notas operacionais ficam no projeto `NixOs` do CofreObsidian:
`Projeto_NixOs`, `Estado_Atual_Sistema`, `Arquitetura_Flake_PcDoPC` e
`Caderno_Troubleshooting_Sistema`.

Pendentes: teste interativo do workaround, captura e atalhos; validação completa
de GPU/HDMI/suspensão, controle Acer, rollback e ambientes por projeto.
Não versionar dados pessoais, perfis de aplicativos ou chaves neste repositório.
