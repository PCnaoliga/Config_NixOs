{ inputs, pkgs, ... }:

{
  imports = [
    inputs.umbriel.nixosModules.default
    inputs.luciole.nixosModules.default
    ./gaming.nix
    ./tablet-monitor.nix
  ];

  # Flakes, permissoes e Cachix do Noctalia/Umbriel
  nixpkgs.config.allowUnfree = true;
  nix.settings = {
    experimental-features = [ "nix-command" "flakes" ];
    auto-optimise-store = true;
    trusted-users = [ "root" "pcnaoliga" ];
    extra-substituters = [ "https://noctalia.cachix.org" ];
    extra-trusted-public-keys = [
      "noctalia.cachix.org-1:pCOR47nnMEo5thcxNDtzWpOxNFQsBRglJzxWPp3dkU4="
    ];
  };

  # Ambiente Grafico: SDDM + Umbriel + Portais
  services.displayManager.sddm = {
    enable = true;
    wayland.enable = true;
  };
  programs.umbriel.enable = true;
  services.gnome.gnome-keyring.enable = true;

  # Audio e Energia
  security.rtkit.enable = true;
  security.polkit.enable = true;
  services.pipewire = {
    enable = true;
    alsa.enable = true;
    alsa.support32Bit = true;
    pulse.enable = true;
    wireplumber.enable = true;
  };
  services.power-profiles-daemon.enable = true;
  services.upower.enable = true;
  services.switcherooControl.enable = true;
  services.udisks2.enable = true;
  # Luciole: lixeira e pastas de rede via GIO/GVfs, sem trocar portais ou padroes.
  programs.luciole.enable = true;
  services.gvfs.enable = true;

  # Impressao local: Epson L3150 conectada por USB, sem compartilhar na rede.
  services.printing = {
    enable = true;
    drivers = [ pkgs.epson-escpr ];
  };
  hardware.printers = {
    ensurePrinters = [
      {
        name = "EPSON_L3150";
        description = "Epson L3150 (USB)";
        deviceUri = "usb://EPSON/L3150%20Series?serial=583545564235303614&interface=1";
        model = "epson-inkjet-printer-escpr/Epson-L3150_Series-epson-escpr-en.ppd";
        ppdOptions.PageSize = "A4";
      }
    ];
    ensureDefaultPrinter = "EPSON_L3150";
  };

  # Compatibilidade e Servicos Base
  programs.nix-ld.enable = true;
  programs.appimage = {
    enable = true;
    binfmt = true;
  };
  services.flatpak.enable = true;
  virtualisation.docker.enable = true;

  # Cliente Tailscale; login manual, sem anunciar rotas ou abrir portas extras.
  services.tailscale.enable = true;

  # Pacotes essenciais de sistema
  environment.systemPackages = with pkgs; [
    git
    kitty
    nautilus
    google-chrome
    wl-clipboard
    nh
    nix-output-monitor
    nvd
    spotify
  ];

  fonts.packages = with pkgs; [
    nerd-fonts.meslo-lg
    nerd-fonts.fantasque-sans-mono
    noto-fonts
    noto-fonts-cjk-sans
    noto-fonts-color-emoji
  ];

  services.ollama = {
    enable = true;
    package = pkgs.ollama-cuda;
    environmentVariables.OLLAMA_CONTEXT_LENGTH = "32768";
  };
}
