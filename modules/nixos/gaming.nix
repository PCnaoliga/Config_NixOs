{ ... }:

{
  # O modulo oficial inclui runtime, bibliotecas 32-bit e regras de controles.
  programs.steam = {
    enable = true;
    remotePlay.openFirewall = false;
    dedicatedServer.openFirewall = false;
    localNetworkGameTransfers.openFirewall = false;
  };
}
