{
  description = "Configuracao NixOS do PcDoPC (Acer Nitro V 15) com Umbriel e Noctalia";

  inputs = {
    # URLs imutaveis; mesmos conteudos e narHashes do lock anterior.
    nixpkgs.url = "https://github.com/NixOS/nixpkgs/archive/c555305170f8bdcc9d420912c04cdf3d6d61d08c.tar.gz";

    home-manager = {
      url = "https://github.com/nix-community/home-manager/archive/b477e688fdb29844e805cc87dd2417875fbdb853.tar.gz";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    umbriel = {
      # Mesmo conteudo do lock anterior; a URL da branch muda e quebra o narHash.
      url = "https://github.com/noctalia-dev/umbriel/archive/d8be2f4bf738a76b106488661d51af7b0291bde3.tar.gz";
    };

    noctalia = {
      url = "https://github.com/noctalia-dev/noctalia-shell/archive/6025fe656ae5252df03e668aa072f4f1b9a13b5c.tar.gz";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    # Revisao da branch cachix; manter nixpkgs proprio para aproveitar o cache oficial.
    luciole.url = "github:noctalia-dev/luciole/d664822f8de220b2b9262e0adf960dabed0460b1";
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
