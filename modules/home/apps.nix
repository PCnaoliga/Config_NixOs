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
    # Discord 1.0.171 removeu o carregamento legado dos modulos.
    # Usar os modulos fixados pelo Nix, sem modificar o perfil do usuario.
    (assert lib.assertMsg (discord.version == "1.0.171")
      "Revisar o workaround de localModulesRoot ao atualizar o Discord.";
      discord.override {
        unwrappedDiscord = discord.unwrappedDiscord.overrideAttrs (old: {
          nativeBuildInputs = (old.nativeBuildInputs or [ ]) ++ [ jq ];
          postInstall = (old.postInstall or "") + ''
            buildInfo="$out/opt/Discord/resources/build_info.json"
            jq --arg root "$out/opt/Discord/modules" \
              '. + {disableUpdater: true, localModulesRoot: $root}' \
              "$buildInfo" > "$buildInfo.tmp"
            mv "$buildInfo.tmp" "$buildInfo"
          '';
        });
      })
    deadlock-mod-manager-cef
    yazi
    firefox
    zathura
    parsec-bin
    hydralauncher
    prismlauncher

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
