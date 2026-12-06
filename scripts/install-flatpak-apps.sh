#!/usr/bin/env bash
set -euo pipefail

# Estado por usuario: nao gravar credenciais/perfis ou runtimes no repositorio.
flatpak --user remote-add --if-not-exists \
  flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak --user install --assumeyes --noninteractive flathub \
  org.vinegarhq.Sober \
  app.zen_browser.zen
