{ ... }:

{
  # Evita retencao excessiva de VRAM pelo compositor Wayland na RTX 3050
  environment.etc."nvidia/nvidia-application-profiles-rc.d/50-limit-free-buffer-pool.json".text = builtins.toJSON {
    rules = [
      {
        pattern = { feature = "procname"; matches = "umbriel"; };
        profile = "Limit Free Buffer Pool";
      }
      {
        pattern = { feature = "procname"; matches = "noctalia"; };
        profile = "Limit Free Buffer Pool";
      }
    ];
    profiles = [
      {
        name = "Limit Free Buffer Pool";
        settings = [
          { key = "GLVidHeapReuseRatio"; value = 0; }
        ];
      }
    ];
  };
}
