{ stdenv, fetchFromGitHub, kernel, kernelModuleMakeFlags }:

stdenv.mkDerivation {
  pname = "linuwu-sense";
  version = "unstable-4483b6c";

  src = fetchFromGitHub {
    owner = "0x7375646F";
    repo = "Linuwu-Sense";
    rev = "4483b6c38b9bb963ac9ada9ca476578e0c63cc08";
    hash = "sha256-DFPzdypTqUD4TkqEBH/+QPIyCIMojd5euMVaLVWE2Cc=";
  };

  nativeBuildInputs = kernel.moduleBuildDependencies;
  enableParallelBuilding = true;
  dontStrip = true;
  dontPatchELF = true;

  # As flags oficiais tambem geram o certificado .ko.cer usado pelo NixOS.
  makeFlags = kernelModuleMakeFlags ++ [
    "-C"
    "${kernel.dev}/lib/modules/${kernel.modDirVersion}/build"
    "M=$(PWD)"
    "INSTALL_MOD_PATH=${placeholder "out"}"
    "DEPMOD=true"
  ];

  buildFlags = [ "modules" ];
  installTargets = [ "modules_install" ];
}
