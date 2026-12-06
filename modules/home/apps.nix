{ pkgs, ... }:

{
  # Aplicativos pedidos pelo usuario; contas, bibliotecas e perfis ficam mutaveis.
  home.packages = with pkgs; [
    heroic
    protonplus
    clonehero
    vlc
    antigravity-cli
    epic-games-launcher
    discord
    deadlock-mod-manager-cef
    yazi
    firefox
    zathura
  ];

  # Captura de tela Wayland via PipeWire/portal ja configurados no desktop.
  programs.obs-studio.enable = true;
}
