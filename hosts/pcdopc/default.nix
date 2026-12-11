{ config, pkgs, username, ... }:

{
  imports = [
    ./hardware-configuration.nix
    ./acer.nix
    # ./hardware-tweaks.nix
  ];

  # Bootloader (ESP de 2 GB)
  boot.loader.systemd-boot = {
    enable = true;
    configurationLimit = 12;
  };
  boot.loader.efi.canTouchEfiVariables = true;

  # Disco secundario de armazenamento/jogos (PRESERVADO)
  fileSystems."/media/armazenamento" = {
    device = "/dev/disk/by-uuid/79309a44-602e-43bd-a98e-159d9df13f8d";
    fsType = "ext4";
    options = [ "defaults" "noatime" "nofail" ];
  };

  # Zram (24 GB RAM, sem zswap)
  zramSwap = {
    enable = true;
    algorithm = "zstd";
    memoryPercent = 100;
  };
  services.btrfs.autoScrub.enable = true;
  services.fstrim.enable = true;

  # CPU Intel 13a geracao + Firmwares (Audio SOF + Wi-Fi/BT MT7921)
  hardware.cpu.intel.updateMicrocode = true;
  hardware.enableRedistributableFirmware = true;
  hardware.bluetooth.enable = true;

  # Rede e Fixes MediaTek MT7921
  networking.hostName = "PcDoPC";
  networking.networkmanager = {
    enable = true;
    wifi = {
      powersave = false;
      scanRandMacAddress = false;
    };
  };

  # Ferramenta sob demanda; nao inicia WayVNC no login.
  programs.tablet-monitor.enable = true;

  # GPUs Hibridas: Intel UHD (PCI:0:2:0) + NVIDIA RTX 3050 (PCI:1:0:0)
  hardware.graphics = {
    enable = true;
    enable32Bit = true;
    extraPackages = with pkgs; [
      intel-media-driver
      vpl-gpu-rt
    ];
  };

  services.xserver.videoDrivers = [ "nvidia" ];

  hardware.nvidia = {
    modesetting.enable = true;
    open = true;
    nvidiaSettings = true;
    powerManagement.enable = true;
    powerManagement.finegrained = true;
    prime = {
      offload = {
        enable = true;
        enableOffloadCmd = true;
      };
      intelBusId = "PCI:0:2:0";
      nvidiaBusId = "PCI:1:0:0";
    };
  };

  # Regras udev: Teclado Aula Win68HE e Mouse Pulsar X2H (Wired + 4K)
  services.udev.extraRules = ''
    SUBSYSTEM=="usb", ATTR{idVendor}=="2e3c", ATTR{idProduct}=="c365", MODE="0666", TAG+="uaccess"
    SUBSYSTEM=="hidraw", ATTRS{idVendor}=="2e3c", ATTRS{idProduct}=="c365", MODE="0666", TAG+="uaccess"
    KERNEL=="hidraw*", SUBSYSTEM=="hidraw", ATTRS{idVendor}=="3554", ATTRS{idProduct}=="f507", MODE="0666", TAG+="uaccess"
    KERNEL=="hidraw*", SUBSYSTEM=="hidraw", ATTRS{idVendor}=="3554", ATTRS{idProduct}=="f509", MODE="0666", TAG+="uaccess"
  '';

  # Localizacao e Usuario
  time.timeZone = "America/Fortaleza";
  i18n.defaultLocale = "pt_BR.UTF-8";
  console.keyMap = "us-acentos";

  programs.fish.enable = true;

  users.users.${username} = {
    isNormalUser = true;
    shell = pkgs.fish;
    extraGroups = [ "wheel" "networkmanager" "video" "audio" "docker" "lp" "storage" ];
  };

  system.stateVersion = "26.05";
}
