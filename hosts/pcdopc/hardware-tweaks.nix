{ config, pkgs, ... }:

let
  linuwu-sense = config.boot.kernelPackages.callPackage ../../pkgs/linuwu-sense { };
in
{
  boot.extraModulePackages = [ linuwu-sense ];
  boot.kernelModules = [ "linuwu_sense" ];
  boot.extraModprobeConfig = ''
    options linuwu_sense nitro_v4=1
  '';

  # Evita retencao excessiva de VRAM pelo compositor Wayland na RTX 3050
  environment.etc."nvidia/nvidia-application-profiles-rc.d/50-limit-free-buffer-pool.json".text = builtins.toJSON {
    rules = [
      {
        pattern = { feature = "procname"; matches = "umbriel"; };
        profile = "Limit Free Buffer Pool";
      }
      {
        pattern = { feature = "procname"; matches = "noctalia"; };
        profile = "Limit Free Buffer Pool";
      }
    ];
    profiles = [
      {
        name = "Limit Free Buffer Pool";
        settings = [
          { key = "GLVidHeapReuseRatio"; value = 0; }
        ];
      }
    ];
  };
}
