{ stdenv, lib, fetchFromGitHub, kernel }:

stdenv.mkDerivation {
  pname = "linuwu-sense";
  version = "unstable-2026";

  src = fetchFromGitHub {
    owner = "0x7375646F";
    repo = "Linuwu-Sense";
    rev = "main";
    hash = "sha256-DFPzdypTqUD4TkqEBH/+QPIyCIMojd5euMVaLVWE2Cc=";
  };

  nativeBuildInputs = kernel.moduleBuildDependencies;
  dontStrip = true;
  dontPatchELF = true;

  buildPhase = ''
    runHook preBuild
    make -C ${kernel.dev}/lib/modules/${kernel.modDirVersion}/build M=$(pwd) modules
    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall
    make -C ${kernel.dev}/lib/modules/${kernel.modDirVersion}/build M=$(pwd) INSTALL_MOD_PATH=$out modules_install
    runHook postInstall
  '';
}
