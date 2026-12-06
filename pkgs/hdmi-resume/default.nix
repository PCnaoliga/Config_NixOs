{ lib, stdenvNoCC, makeWrapper, python3, umbriel }:

let
  python = python3.withPackages (ps: [ ps.dbus-next ]);
in
stdenvNoCC.mkDerivation {
  pname = "umbriel-hdmi-resume";
  version = "1";
  src = ./.;
  nativeBuildInputs = [ makeWrapper ];
  dontBuild = true;
  doCheck = true;
  checkPhase = ''
    runHook preCheck
    ${python}/bin/python3 -m unittest -v
    runHook postCheck
  '';
  installPhase = ''
    runHook preInstall
    install -Dm644 hdmi_resume.py "$out/share/hdmi-resume/hdmi_resume.py"
    makeWrapper ${python}/bin/python3 "$out/bin/hdmi-resume" \
      --add-flags "$out/share/hdmi-resume/hdmi_resume.py" \
      --prefix PATH : ${lib.makeBinPath [ umbriel ]}
    runHook postInstall
  '';
}
