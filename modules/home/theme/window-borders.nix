{ config, ... }:

{
  # O include e opcional para permitir o primeiro inicio antes da renderizacao.
  # O arquivo gerado permanece editavel, fora do Store; config.toml nao e tocado.
  programs.umbriel.settings.include.optional.files = [
    "${config.xdg.configHome}/umbriel/noctalia-borders.toml"
  ];

  programs.noctalia.settings.theme.templates.user.umbriel-borders-home-manager = {
    input_path = "${./umbriel-borders.toml}";
    output_path = "$XDG_CONFIG_HOME/umbriel/noctalia-borders.toml";
    post_hook = "${config.programs.umbriel.package}/bin/umbriel msg config-reload";
    hook_async = false;
  };
}
