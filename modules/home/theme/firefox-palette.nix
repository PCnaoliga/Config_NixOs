{ config, lib, pkgs, ... }:

let
  profile = "${config.xdg.configHome}/mozilla/firefox/tp4id15p.default";
in
{
  # A ponte Pywalfox continua responsavel pela atualizacao ao vivo das cores.
  # Nao habilitar tambem o template comunitario pywalfox: disputa colors.json.
  programs.noctalia.settings.theme.templates.user.firefox-pc = {
    input_path = "${./firefox/pywalfox.json}";
    output_path = "${config.xdg.cacheHome}/wal/colors.json";
    post_action = "firefox-theme";
    requires_path = "${profile}/prefs.js";
  };

  # CSS e user.js continuam editaveis. Nao gerenciar o perfil inteiro pelo Nix.
  home.activation.pcFirefoxStyles = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    run ${pkgs.python3}/bin/python3 ${./install-firefox-styles.py} \
      --profile ${lib.escapeShellArg profile} \
      --styles ${./firefox} \
      --images ${lib.escapeShellArg "${config.home.homeDirectory}/Imagens/fotosFireFox"} \
      --backups ${lib.escapeShellArg "${config.xdg.stateHome}/noctalia/backups"}
  '';
}
