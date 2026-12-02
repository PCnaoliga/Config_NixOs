{ config, ... }:

let
  linuwu-sense = config.boot.kernelPackages.callPackage ../../pkgs/linuwu-sense { };
in
{
  # Linuwu substitui o acer_wmi; nao carregar os dois drivers concorrentes.
  boot.blacklistedKernelModules = [ "acer_wmi" ];
  boot.extraModulePackages = [ linuwu-sense ];
  boot.kernelModules = [ "linuwu_sense" ];

  # O ANV15-51 ja consta na tabela DMI da revisao fixada.
  # Nao forcar nitro_v4=1: essa opcao ignora a deteccao especifica do modelo.
  # Primeiro boot validado; manter as ventoinhas no modo automatico.

  systemd.services.acer-battery-limit = {
    description = "Limitar carga da bateria Acer a 80%";
    wantedBy = [ "multi-user.target" ];
    after = [ "systemd-modules-load.service" ];
    serviceConfig = {
      Type = "oneshot";
      RemainAfterExit = true;
    };
    script = ''
      limiter=/sys/devices/platform/acer-wmi/nitro_sense/battery_limiter
      printf '1\n' > "$limiter"
      test "$(cat "$limiter")" = "1"
    '';
  };
}
