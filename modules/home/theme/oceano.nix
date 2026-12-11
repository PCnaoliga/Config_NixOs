{ config, lib, ... }:

let
  # Lista explicita: as imagens pessoais continuam fora do Nix Store.
  wallpapers = lib.importJSON ./oceano-wallpapers.json;
  directory = "${config.home.homeDirectory}/Imagens/Wallpapers/Vibrant/Oceano";
in
{
  xdg.configFile."noctalia/palettes/BlueLagoon.json".source =
    ./BlueLagoon.json;

  # A lista e combinada com as dos outros perfis, sem selecionar tema ativo.
  programs.noctalia.settings.wallpaper.favorite = map (name: {
    path = "${directory}/${name}";
    theme_mode = "dark";
    palette_source = "custom";
    custom_palette = "BlueLagoon-Alt";
  }) wallpapers;
}
