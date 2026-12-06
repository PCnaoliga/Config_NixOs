{ config, pkgs, ... }:

let
  hdmi-resume = pkgs.callPackage ../../pkgs/hdmi-resume {
    umbriel = config.programs.umbriel.package;
  };
in
{
  # Workaround validado no Odyssey G5 ligado a HDMI-A-2 deste notebook.
  # Escutar login1 na sessao do usuario, nao executar IPC grafico como root.
  systemd.user.services.umbriel-hdmi-resume = {
    Unit = {
      Description = "Recuperar sinal HDMI do Umbriel apos suspensao";
      After = [ "umbriel-session.target" ];
      PartOf = [ "umbriel-session.target" ];
      ConditionEnvironment = "UMBRIEL_SOCKET";
    };
    Service = {
      ExecStart = "${hdmi-resume}/bin/hdmi-resume";
      Restart = "on-failure";
      RestartSec = 3;
      TimeoutStopSec = 15;
      NoNewPrivileges = true;
    };
    Install.WantedBy = [ "umbriel-session.target" ];
  };
}
