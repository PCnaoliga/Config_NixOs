{ config, lib, pkgs, ... }:

{
  # A fonte e instalada globalmente em modules/nixos/default.nix.
  # Kitty le a paleta mutavel; Noctalia nunca deve editar o kitty.conf do Store.
  programs.kitty.font.name = "OpenMono Nerd";
  programs.kitty.extraConfig = ''
    include themes/noctalia.conf
  '';

  programs.fastfetch.enable = true;
  # Configuracao inicial editavel: futuros templates nao devem editar o Store.
  # Preserva ajustes locais e nunca substitui um arquivo/link ja existente.
  home.activation.seedFastfetchConfig = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    if [ ! -e "${config.xdg.configHome}/fastfetch/config.jsonc" ] &&
       [ ! -L "${config.xdg.configHome}/fastfetch/config.jsonc" ]; then
      run ${pkgs.coreutils}/bin/mkdir -p "${config.xdg.configHome}/fastfetch"
      run ${pkgs.coreutils}/bin/cp --no-clobber --no-preserve=mode -- \
        ${./fastfetch.jsonc} "${config.xdg.configHome}/fastfetch/config.jsonc"
    fi
  '';
  programs.fish.interactiveShellInit =
    lib.mkAfter (builtins.readFile ./fastfetch-on-kitty.fish);
  programs.fish.functions.fastfetch = {
    description = "Fastfetch com imagem da paleta ativa do Noctalia";
    body = builtins.readFile ./fastfetch-profile.fish;
  };

  # Reutiliza o template oficial, mas substitui o hook que edita kitty.conf.
  # Nao habilitar tambem o template builtin "kitty" na interface do Noctalia.
  programs.noctalia.settings.theme.templates.user.kitty-home-manager = {
    input_path =
      "${config.programs.noctalia.package}/share/noctalia/assets/templates/kitty/kitty.conf";
    output_path = "$XDG_CONFIG_HOME/kitty/themes/noctalia.conf";
    # SIGUSR1 recarrega configuracao, sem remote control ou fechar terminais.
    # Instancias muito recentes leem a paleta ao abrir; evitar sinal no startup.
    post_hook =
      "${pkgs.procps}/bin/pkill -USR1 --euid ${config.home.username} --exact kitty --older 2 || true";
    hook_async = false;
  };
}
