{ ... }:

let
  # Alternativas independentes: nao selecionar tema nem reassociar favoritos.
  palettes = [
    "Nord-PC-Alt"
    "DarkCrimson-Alt"
    "ForestHarmony-Alt"
    "MagicalNightSky-Alt"
    "BlueLagoon-Alt"
    "SunnyBeachDay-Alt"
    "MonochromeChic-Alt"
  ];
in
{
  xdg.configFile = builtins.listToAttrs (map (name: {
    name = "noctalia/palettes/${name}.json";
    value.source = ./. + "/${name}.json";
  }) palettes);
}
