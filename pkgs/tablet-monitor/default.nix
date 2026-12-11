{ lib, writeShellApplication, python3, wayvnc, wlr-randr, usbutils
, iproute2, networkmanager, systemd, libnotify, umbriel, settings, networkProfile }:

writeShellApplication {
  name = "tablet-monitor";
  runtimeInputs = [
    python3 wayvnc wlr-randr usbutils iproute2 networkmanager systemd libnotify umbriel
  ];
  text = ''
    exec python3 ${./tablet_monitor.py} --config ${settings} "$@"
  '';
  derivationArgs.postCheck = ''
    TABLET_MONITOR_SOURCE=${./tablet_monitor.py} \
      TABLET_MONITOR_NETWORK_PROFILE=${networkProfile} \
      TABLET_MONITOR_NMCLI=${networkmanager}/bin/nmcli \
      ${python3}/bin/python3 ${./test_tablet_monitor.py}
  '';
  meta = {
    description = "Monitor Android por USB/RNDIS para Umbriel";
    platforms = lib.platforms.linux;
  };
}
