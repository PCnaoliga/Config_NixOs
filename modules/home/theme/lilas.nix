{ config, lib, ... }:

let
  # Lista explicita: as imagens pessoais continuam fora do Nix Store.
  wallpapers = lib.importJSON ./lilas-wallpapers.json;
  directory = "${config.home.homeDirectory}/Imagens/Wallpapers/Vibrant/Lilas";
in
{
  xdg.configFile."noctalia/palettes/MagicalNightSky.json".source =
    ./MagicalNightSky.json;

  # A lista e combinada com as dos outros perfis, sem selecionar tema ativo.
  programs.noctalia.settings.wallpaper.favorite = map (name: {
    path = "${directory}/${name}";
    theme_mode = "dark";
    palette_source = "custom";
    custom_palette = "MagicalNightSky-Alt";
  }) wallpapers;
}
