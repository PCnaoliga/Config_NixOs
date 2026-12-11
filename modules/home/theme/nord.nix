{ config, lib, ... }:

let
  # Lista explicita: as imagens pessoais continuam fora do Nix Store.
  wallpapers = lib.importJSON ./nord-wallpapers.json;
  directory = "${config.home.homeDirectory}/Imagens/Wallpapers/Nord";
in
{
  # Preserva o nome ja usado na interface e a paleta Nord Polar Night existente.
  xdg.configFile."noctalia/palettes/Nord-PC.json".source =
    ./Nord-PC.json;

  # Selecionar um favorito Nord aplica a imagem e a paleta fixa, como nos demais.
  programs.noctalia.settings.wallpaper.favorite = map (name: {
    path = "${directory}/${name}";
    theme_mode = "dark";
    palette_source = "custom";
    custom_palette = "Nord-PC-Alt";
  }) wallpapers;
}
