{ lib, stdenvNoCC, fetchurl, unzip, fontconfig }:

stdenvNoCC.mkDerivation {
  pname = "openmono-nerd";
  version = "1.001";

  src = fetchurl {
    url = "https://github.com/anomalyco/openmono/releases/download/v1.001/OpenMonoNerd-1.001.zip";
    hash = "sha256-HOQfwJ7BgCROzBwV0B2it1X+SRKMR5ZLiiPnYx3A5mc=";
  };

  nativeBuildInputs = [ unzip fontconfig ];
  dontBuild = true;
  doCheck = true;
  checkPhase = ''
    runHook preCheck
    test "$(find ttf -name '*.ttf' | wc -l)" -eq 4
    for font in ttf/*.ttf; do
      test "$(fc-scan --format '%{family}' "$font")" = "OpenMono Nerd"
      test "$(fc-scan --format '%{spacing}' "$font")" = "100"
    done
    runHook postCheck
  '';

  installPhase = ''
    runHook preInstall
    install -Dm644 ttf/*.ttf -t "$out/share/fonts/truetype"
    mkdir -p "$out/share/doc/openmono-nerd"
    cp -r OFL.txt NERD-FONTS.md licenses "$out/share/doc/openmono-nerd/"
    runHook postInstall
  '';

  meta = {
    description = "OpenMono com icones Nerd Fonts e glifos de uma celula";
    homepage = "https://github.com/anomalyco/openmono";
    license = lib.licenses.ofl;
    platforms = lib.platforms.all;
  };
}
