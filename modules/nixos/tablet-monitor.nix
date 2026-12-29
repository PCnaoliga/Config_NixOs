{ config, lib, pkgs, ... }:

let
  cfg = config.programs.tablet-monitor;
  profileUuid = "11d12ed0-4670-4b7e-b17b-906e443c46e8";
  profile = {
    connection = {
      id = "tablet-monitor";
      uuid = profileUuid;
      type = "ethernet";
      interface-name = cfg.interfaceName;
      autoconnect = true;
      autoconnect-priority = 999;
    };
    ipv4 = {
      method = "auto";
      never-default = true;
      ignore-auto-dns = true;
      ignore-auto-routes = true;
    };
    ipv6 = {
      method = "disabled";
      never-default = true;
      ignore-auto-dns = true;
    };
  };
  settings = pkgs.writeText "tablet-monitor.json" (builtins.toJSON {
    inherit profileUuid;
    inherit (cfg)
      resolution refreshRate maxFps port position primaryOutput outputName
      remoteInput renderCursor disableResizing authenticationConfig interfaceName
      usbVendor usbProduct;
  });
  package = pkgs.callPackage ../../pkgs/tablet-monitor {
    inherit settings;
    networkProfile = (pkgs.formats.ini { }).generate "tablet-monitor.nmconnection" profile;
    umbriel = config.programs.umbriel.package;
  };
in
{
  options.programs.tablet-monitor = {
    enable = lib.mkEnableOption "segundo monitor Android exclusivamente por USB/RNDIS";
    package = lib.mkOption {
      type = lib.types.package;
      readOnly = true;
      default = package;
      description = "Comando empacotado com dependencias e configuracao declarativa.";
    };
    resolution = lib.mkOption {
      type = lib.types.strMatching "[1-9][0-9]*x[1-9][0-9]*";
      default = "1280x800";
      description = "Resolucao inicial do monitor virtual.";
    };
    refreshRate = lib.mkOption {
      type = lib.types.ints.between 1 240;
      default = 60;
      description = "Frequencia do monitor virtual, em Hz.";
    };
    maxFps = lib.mkOption {
      type = lib.types.ints.between 1 240;
      default = 30;
      description = "Limite de quadros transmitidos pelo WayVNC.";
    };
    port = lib.mkOption {
      type = lib.types.ints.between 1024 65535;
      default = 5900;
      description = "Porta TCP nao privilegiada, restrita a interface USB.";
    };
    position = lib.mkOption {
      type = lib.types.enum [ "right" ];
      default = "right";
      description = "Primeira area livre a direita do monitor principal, sem mover outras saidas.";
    };
    primaryOutput = lib.mkOption {
      type = lib.types.strMatching "[a-zA-Z0-9_.-]+";
      default = "eDP-1";
      description = "Saida usada como referencia de posicao e escala logica.";
    };
    outputName = lib.mkOption {
      type = lib.types.strMatching "[a-zA-Z0-9_.-]+";
      default = "tablet";
      description = "Nome reservado; uma saida preexistente nunca e adotada.";
    };
    remoteInput = lib.mkOption {
      type = lib.types.bool;
      default = false;
      description = "Entrada remota; deve permanecer desativada neste MVP.";
    };
    renderCursor = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "Desenhar o cursor na imagem transmitida.";
    };
    disableResizing = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "Impedir que o cliente VNC altere a resolucao.";
    };
    authenticationConfig = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      example = "/home/pcnaoliga/.config/tablet-monitor/wayvnc.conf";
      description = ''
        Caminho absoluto, fora do Nix Store, de configuracao privada do WayVNC.
        Somente autenticacao/TLS; endereco e porta sao controlados pela ferramenta.
        null permite VNC sem autenticacao somente no enlace USB, com aviso.
        Nao usar um literal de caminho Nix nem incluir credenciais no repositorio.
      '';
    };
    interfaceName = lib.mkOption {
      type = lib.types.strMatching "[a-zA-Z][a-zA-Z0-9_-]{0,14}";
      default = "tablet0";
      description = "Nome estavel atribuido somente ao dispositivo USB selecionado.";
    };
    usbVendor = lib.mkOption {
      type = lib.types.strMatching "[0-9a-f]{4}";
      default = "1782";
      description = "VID USB do tablet.";
    };
    usbProduct = lib.mkOption {
      type = lib.types.strMatching "[0-9a-f]{4}";
      default = "5d20";
      description = "PID USB em modo RNDIS (nao MTP).";
    };
  };

  config = lib.mkIf cfg.enable {
    assertions = [
      {
        assertion = config.programs.umbriel.enable;
        message = "tablet-monitor requer o compositor Umbriel.";
      }
      {
        assertion = config.networking.networkmanager.enable;
        message = "tablet-monitor requer NetworkManager para o perfil USB sem rota padrao.";
      }
      {
        assertion = config.networking.firewall.enable
          && lib.elem config.networking.firewall.backend [ "iptables" "nftables" ];
        message = "tablet-monitor requer firewall NixOS ativo (iptables ou nftables).";
      }
      {
        assertion = !(lib.elem cfg.port config.networking.firewall.allowedTCPPorts)
          && !(lib.any (r: r.from <= cfg.port && r.to >= cfg.port)
            config.networking.firewall.allowedTCPPortRanges);
        message = "tablet-monitor: a porta VNC nao pode ser liberada globalmente.";
      }
      {
        assertion = !cfg.remoteInput;
        message = "tablet-monitor: entrada remota bloqueada no MVP devido ao conflito da tecla Super.";
      }
      {
        assertion = cfg.outputName != cfg.primaryOutput;
        message = "tablet-monitor: outputName deve diferir do monitor principal.";
      }
      {
        assertion = cfg.authenticationConfig == null || (
          lib.hasPrefix "/" cfg.authenticationConfig
          && !(lib.hasPrefix "/nix/store/" cfg.authenticationConfig)
        );
        message = "tablet-monitor: authenticationConfig deve ser string absoluta fora do Nix Store.";
      }
    ];

    environment.systemPackages = [ package ];

    # 75-net-description.rules importa USB IDs antes de 80-net-setup-link.rules.
    # Nao depende de porta USB, MAC RNDIS aleatorio nem nome enpXsYuZ.
    # So produz efeito na proxima criacao da interface; nao renomear uma rede ativa.
    systemd.network.links."10-tablet-monitor" = {
      matchConfig = {
        Driver = "rndis_host";
        Property = "ID_VENDOR_ID=${cfg.usbVendor} ID_MODEL_ID=${cfg.usbProduct}";
      };
      linkConfig = {
        Name = cfg.interfaceName;
        MACAddressPolicy = "none";
      };
    };

    networking.networkmanager.ensureProfiles.profiles.tablet-monitor = profile;

    # Nao usar allowedTCPPorts global, trustedInterfaces nem 0.0.0.0 no WayVNC.
    networking.firewall.interfaces.${cfg.interfaceName}.allowedTCPPorts = [ cfg.port ];
  };
}
