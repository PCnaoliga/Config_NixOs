{ lib, obsidian, nodejs }:

# Workaround local para Obsidian 1.15.1: Electron pode omitir details.frame.
# Revisar/remover ao atualizar o aplicativo; nao enfraquecer o filtro de origem.
assert lib.assertMsg (obsidian.version == "1.15.1")
  "Revisar o workaround de frame.origin ao atualizar o Obsidian.";

obsidian.overrideAttrs (old: {
  nativeBuildInputs = (old.nativeBuildInputs or [ ]) ++ [ nodejs ];

  postPatch = (old.postPatch or "") + ''
    asar extract resources/obsidian.asar obsidian-src
    substituteInPlace obsidian-src/main.js \
      --replace-fail 'let{frame:d,url:g}=i,C=d.origin,T=!0;' \
                     'let{frame:d,url:g}=i,C=d?.origin,T=!0;'
    node --check obsidian-src/main.js
    node ${./check-origin-guard.cjs} obsidian-src/main.js
    asar pack obsidian-src resources/obsidian.asar
  '';
})
