{ config, lib, pkgs, ... }:

let
  vault = "${config.home.homeDirectory}/Documentos/Obsidian/CofreObsidian";
  tokens = "${config.xdg.stateHome}/noctalia/obsidian-pc/colors.json";
  snippet = "${vault}/.obsidian/snippets/pc-paletas.css";
in
{
  # Somente este cofre e atendido; nao procurar/alterar outros cofres em HOME.
  # appearance.json e o CSS gerado permanecem mutaveis, fora do Nix Store.
  programs.noctalia.settings.theme.templates.user.obsidian-cofre-pc = {
    input_path = "${./obsidian-colors.json}";
    output_path = tokens;
    requires_path = "${vault}/.obsidian/appearance.json";
    post_hook = "${pkgs.python3}/bin/python3 ${./render-obsidian-css.py}"
      + " --input ${lib.escapeShellArg tokens}"
      + " --output ${lib.escapeShellArg snippet}";
    hook_async = false;
  };
}
