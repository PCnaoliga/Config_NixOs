{ config, lib, ... }:

let
  # Lista explicita: as imagens pessoais nao sao copiadas para o Nix Store.
  wallpapers = lib.importJSON ./floresta-wallpapers.json;
  directory = "${config.home.homeDirectory}/Imagens/Wallpapers/Vibrant/Floresta";
in
{
  xdg.configFile."noctalia/palettes/ForestHarmony.json".source =
    ./ForestHarmony.json;

  # As listas dos modulos de temas sao combinadas, preservando Dark Crimson.
  programs.noctalia.settings.wallpaper.favorite = map (name: {
    path = "${directory}/${name}";
    theme_mode = "dark";
    palette_source = "custom";
    custom_palette = "ForestHarmony-Alt";
  }) wallpapers;
}
