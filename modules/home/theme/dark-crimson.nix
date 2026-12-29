{ config, lib, ... }:

let
  # Apenas os nomes entram no Store; as imagens pessoais continuam fora dele.
  wallpapers = lib.importJSON ./dark-wallpapers.json;
  directory = "${config.home.homeDirectory}/Imagens/Wallpapers/Dark";
in
{
  # Dark Minimal com detalhes bordo; preserva o identificador dos favoritos.
  xdg.configFile."noctalia/palettes/DarkCrimson.json".source =
    ./DarkCrimson.json;

  # O painel nativo aplica a paleta salva ao selecionar o wallpaper favorito.
  # Nao altera o tema ativo nem restringe a navegacao as imagens Dark.
  programs.noctalia.settings.wallpaper.favorite = map (name: {
    path = "${directory}/${name}";
    theme_mode = "dark";
    palette_source = "custom";
    custom_palette = "DarkCrimson-Alt";
  }) wallpapers;
}
