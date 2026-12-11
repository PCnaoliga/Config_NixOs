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
    parsec-bin
    hydralauncher

    # LaTeX para PDFs, portugues/ABNT e bibliografia, sem scheme-full.
    (texlive.combine {
      inherit (texlive)
        scheme-small
        collection-latexrecommended
        collection-latexextra
        collection-fontsrecommended
        collection-langportuguese
        collection-xetex
        collection-luatex
        latexmk
        biber
        biblatex
        abntex2
        biblatex-abnt
        ;
    })
  ];

  # Captura de tela Wayland via PipeWire/portal ja configurados no desktop.
  programs.obs-studio.enable = true;
}
