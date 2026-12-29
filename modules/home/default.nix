{ config, inputs, lib, pkgs, username, ... }:

{
  imports = [
    inputs.umbriel.homeModules.default
    inputs.noctalia.homeModules.default
    ./apps.nix
    ./hdmi-resume.nix
    ./terminal.nix
    ./theme/window-borders.nix
    ./theme/obsidian-palette.nix
    ./theme/firefox-palette.nix
    ./theme/alternatives.nix
    ./theme/nord.nix
    ./theme/dark-crimson.nix
    ./theme/floresta.nix
    ./theme/lilas.nix
    ./theme/oceano.nix
    ./theme/por-do-sol.nix
    ./theme/outros.nix
  ];

  home.username = username;
  home.homeDirectory = "/home/${username}";
  home.stateVersion = "26.05";

  home.packages = [
    (pkgs.callPackage ../../pkgs/obsidian { })
    pkgs.opencode
  ];

  programs.home-manager.enable = true;

  programs.fish.enable = true;
  programs.kitty.enable = true;
  programs.git.enable = true;

  # Mantem o checkout editavel e o lazy-lock.json fora do Nix Store.
  xdg.configFile."nvim".source =
    config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/Config_nvimDoPC";

  programs.neovim = {
    enable = true;
    defaultEditor = true;
    viAlias = true;
    vimAlias = true;
    # O init.lua pertence ao checkout; carregue os ajustes do wrapper a parte.
    sideloadInitLua = true;
    # Dependencias do LazyVim, pesquisas e builds de plugins.
    extraPackages = with pkgs; [
      ripgrep
      fd
      gcc
      gnumake
      cmake
      curl
      unzip
      nodejs
      python3
      tree-sitter
    ];
  };

  # Um unico processo supervisionado durante a sessao do compositor.
  wayland.systemd.target = "umbriel-session.target";
  programs.noctalia = {
    enable = true;
    systemd.enable = true;
    settings.widget.workspaces.hide_when_empty = true;
    # O plugin precisa escrever fora do Nix Store; so controla as telas.
    settings.plugin_settings."muhammadessam/umbriel-monitor-control" = {
      config_path = "${config.xdg.configHome}/umbriel/monitors.toml";
      auto_reload = true;
    };
  };
  # O modulo upstream ordena antes de graphical-session.target; com o target
  # do Umbriel isso criaria um ciclo de ordenacao.
  systemd.user.services.noctalia.Unit.Before = lib.mkForce [ ];

  # Inicializar uma unica vez, sem sobrescrever escolhas feitas no painel.
  # O plugin 0.3.2 salva por conector; o HDMI pode mudar entre -1 e -2.
  home.activation.umbrielMonitorConfig = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    monitorConfig=${lib.escapeShellArg "${config.xdg.configHome}/umbriel/monitors.toml"}
    if [ ! -e "$monitorConfig" ] && [ ! -L "$monitorConfig" ]; then
      run ${pkgs.coreutils}/bin/install -d -m 700 ${lib.escapeShellArg "${config.xdg.configHome}/umbriel"}
      run ${pkgs.coreutils}/bin/install -m 600 ${pkgs.writeText "umbriel-monitors-default.toml" ''
        # Editado pelo Umbriel Monitor Control do Noctalia, nao pelo Nix.
        # As preferencias sao salvas separadamente para cada conector.
        [output.HDMI-A-1]
        mode = "1920x1080@143.981"

        [output.HDMI-A-2]
        mode = "1920x1080@143.981"
      ''} "$monitorConfig"
    fi
  '';

  programs.umbriel = {
    enable = true;
    settings = {
      general.autostart = [ ];
      include.optional.files = [
        "${config.xdg.configHome}/umbriel/monitors.toml"
      ];
      layout.gap = 6;
      input.keyboard = {
        layout = "us";
        variant = "intl";
      };
      # Inventario fixo nas saidas do notebook; o Noctalia oculta as vazias.
      output = lib.genAttrs [
        "eDP-1"
        "HDMI-A-1"
        "HDMI-A-2"
        "DP-1"
        "DP-2"
      ] (_: { workspaces = 10; });

      keybinds = {
        "Mod+Return" = "spawn kitty";
        "Mod+E" = "spawn kitty -e yazi";
        "Mod+B" = "spawn firefox";
        "Mod+O" = "spawn obsidian";
        "Mod+Q" = "window-close";
        "Mod+Shift+Q" = {
          action = "spawn noctalia msg panel-open session";
          repeat = false;
        };
        "Mod+M" = "window-toggle-maximize-to-edges";
        "Mod+Shift+M" = "window-toggle-fullscreen";
        "Mod+Ctrl+Return" = "spawn noctalia msg panel-toggle launcher";
        "Mod+P" = {
          action = "spawn noctalia msg panel-toggle wallpaper";
          repeat = false;
        };
        "Ctrl+P" = {
          action = "spawn noctalia msg screenshot-region";
          repeat = false;
        };

        # Navegar entre janelas, sem mudar suas posicoes.
        "Mod+Left" = "window-focus-left";
        "Mod+Right" = "window-focus-right";
        "Mod+Up" = "window-focus-up";
        "Mod+Down" = "window-focus-down";

        # Focar o monitor vizinho sem transferir ou reposicionar janelas.
        "Mod+Shift+Left" = "output-focus-left";
        "Mod+Shift+Right" = "output-focus-right";
        "Mod+Shift+Up" = "output-focus-up";
        "Mod+Shift+Down" = "output-focus-down";

        # Reposicionar a janela dentro do layout da area atual.
        "Mod+Ctrl+Left" = "window-move-left";
        "Mod+Ctrl+Right" = "window-move-right";

        # Trocar de area de trabalho (0 representa a area 10).
        "Mod+1" = "workspace-switch 1";
        "Mod+2" = "workspace-switch 2";
        "Mod+3" = "workspace-switch 3";
        "Mod+4" = "workspace-switch 4";
        "Mod+5" = "workspace-switch 5";
        "Mod+6" = "workspace-switch 6";
        "Mod+7" = "workspace-switch 7";
        "Mod+8" = "workspace-switch 8";
        "Mod+9" = "workspace-switch 9";
        "Mod+0" = "workspace-switch 10";

        # Enviar a janela atual para a area e acompanhar seu foco.
        "Mod+Ctrl+1" = "window-move-to-workspace 1";
        "Mod+Ctrl+2" = "window-move-to-workspace 2";
        "Mod+Ctrl+3" = "window-move-to-workspace 3";
        "Mod+Ctrl+4" = "window-move-to-workspace 4";
        "Mod+Ctrl+5" = "window-move-to-workspace 5";
        "Mod+Ctrl+6" = "window-move-to-workspace 6";
        "Mod+Ctrl+7" = "window-move-to-workspace 7";
        "Mod+Ctrl+8" = "window-move-to-workspace 8";
        "Mod+Ctrl+9" = "window-move-to-workspace 9";
        "Mod+Ctrl+0" = "window-move-to-workspace 10";

        # Enviar apenas a janela em foco para o monitor vizinho.
        "Mod+Ctrl+Shift+Left" = "window-move-to-output-left";
        "Mod+Ctrl+Shift+Right" = "window-move-to-output-right";
        "Mod+Ctrl+Shift+Up" = "window-move-to-output-up";
        "Mod+Ctrl+Shift+Down" = "window-move-to-output-down";

        # Demais atalhos do Noctalia preservados.
        "Mod+S" = "spawn noctalia msg panel-toggle control-center";
        "Mod+Shift+Comma" = "spawn noctalia msg settings-toggle";
        "Alt+Tab" = "spawn noctalia msg window-switcher hold";
        "Alt+Shift+Tab" = "spawn noctalia msg window-switcher hold reverse";
        "Mod+L" = "spawn noctalia msg session lock";
        "XF86AudioRaiseVolume" = "spawn noctalia msg volume-up";
        "XF86AudioLowerVolume" = "spawn noctalia msg volume-down";
        "XF86AudioMute" = "spawn noctalia msg volume-mute";
        "XF86MonBrightnessUp" = "spawn noctalia msg brightness-up";
        "XF86MonBrightnessDown" = "spawn noctalia msg brightness-down";
      };
    };
  };
}
