{
  description = "Configuracao NixOS do PcDoPC (Acer Nitro V 15) com Umbriel e Noctalia";

  inputs = {
    nixpkgs.url = "https://github.com/NixOS/nixpkgs/archive/nixos-unstable.tar.gz";

    home-manager = {
      url = "https://github.com/nix-community/home-manager/archive/master.tar.gz";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    umbriel = {
      url = "https://github.com/noctalia-dev/umbriel/archive/cachix.tar.gz";
    };

    noctalia = {
      url = "https://github.com/noctalia-dev/noctalia-shell/archive/main.tar.gz";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs = { self, nixpkgs, home-manager, umbriel, noctalia, ... }@inputs:
    let
      system = "x86_64-linux";
      username = "pcnaoliga";
    in
    {
      nixosConfigurations.PcDoPC = nixpkgs.lib.nixosSystem {
        inherit system;
        specialArgs = { inherit inputs username; };
        modules = [
          ./hosts/pcdopc
          ./modules/nixos
          home-manager.nixosModules.home-manager
          {
            home-manager.useGlobalPkgs = true;
            home-manager.useUserPackages = true;
            home-manager.backupFileExtension = "hm-backup";
            home-manager.extraSpecialArgs = { inherit inputs username; };
            home-manager.users.${username} = import ./modules/home;
          }
        ];
      };
    };
}
