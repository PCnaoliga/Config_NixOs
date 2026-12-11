{ flake }:

let
  base = flake.nixosConfigurations.PcDoPC;
  lib = flake.inputs.nixpkgs.lib;
  c = base.config;
  extend = module: (base.extendModules { modules = [ module ]; }).config;
  disabled = extend {
    programs.tablet-monitor.enable = lib.mkForce false;
  };
  nft = extend {
    networking.nftables.enable = true;
  };
  unsafe = extend {
    networking.firewall.allowedTCPPorts = [ 5900 ];
  };
  remoteInput = extend {
    programs.tablet-monitor.remoteInput = true;
  };
  failures = cfg: builtins.filter (a: !a.assertion) cfg.assertions;
  results = {
    enabled = c.programs.tablet-monitor.enable;
    validAssertions = failures c == [ ];
    firewallScoped = c.networking.firewall.allowedTCPPorts == [ ]
      && c.networking.firewall.interfaces.tablet0.allowedTCPPorts == [ 5900 ]
      && !(c.networking.firewall.interfaces ? enp0s20f0u3);
    dhcpPreserved = c.networking.networkmanager.ensureProfiles.profiles.tablet-monitor.ipv4.method == "auto";
    noDefaultRoute = c.networking.networkmanager.ensureProfiles.profiles.tablet-monitor.ipv4.never-default
      && c.networking.networkmanager.ensureProfiles.profiles.tablet-monitor.ipv6.never-default;
    noUsbDns = c.networking.networkmanager.ensureProfiles.profiles.tablet-monitor.ipv4.ignore-auto-dns;
    validProfilePriority =
      c.networking.networkmanager.ensureProfiles.profiles.tablet-monitor.connection.autoconnect-priority == 999;
    nftCompatible = nft.networking.firewall.backend == "nftables" && failures nft == [ ];
    disabledNotInstalled = !(builtins.any (p: (p.name or "") == "tablet-monitor")
      disabled.environment.systemPackages);
    disabledNoProfile = !(disabled.networking.networkmanager.ensureProfiles.profiles ? tablet-monitor);
    disabledNoLink = !(disabled.systemd.network.links ? "10-tablet-monitor");
    disabledNoFirewall = !(disabled.networking.firewall.interfaces ? tablet0);
    globalPortRejected = failures unsafe != [ ];
    remoteInputRejected = failures remoteInput != [ ];
    noAutostart = !(c.systemd.user.services ? tablet-monitor);
  };
in
assert lib.assertMsg (builtins.all (v: v) (builtins.attrValues results))
  "Falha nos testes declarativos de tablet-monitor";
results
