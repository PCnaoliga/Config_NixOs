# NixOS — PcDoPC

Configuração do Acer Nitro V 15 com Umbriel, Noctalia e Home Manager integrado.

## Aplicar a configuração

```bash
nixos-rebuild build --flake /home/pcnaoliga/nixos-config#PcDoPC
sudo nixos-rebuild switch --flake /home/pcnaoliga/nixos-config#PcDoPC
```

O primeiro comando compila sem ativar. Para mudanças de kernel/driver, revisar o
diff e preferir `boot` em vez de `switch`. Não usar a configuração antiga de
`/etc/nixos/configuration.nix` como fonte deste sistema.

## Estrutura

- `hosts/pcdopc/`: hardware, discos, rede, NVIDIA e usuário.
- `modules/nixos/`: serviços e pacotes de sistema.
- `modules/home/`: aplicativos, editor e configuração do desktop.
- `pkgs/obsidian/`: workaround testado para o erro `frame.origin` do Obsidian 1.15.1.
- `hosts/pcdopc/acer.nix`: substituição do `acer_wmi` pelo `linuwu_sense` e serviço para limitar carga a 80%.
- `pkgs/linuwu-sense/`: revisão fixada e compilada para o kernel 6.18.65; primeiro boot e interfaces sysfs validados.
- `flake.lock`: versões fixadas dos inputs; não atualizar junto de mudanças não relacionadas.

## Neovim

O Home Manager aponta `~/.config/nvim` para um checkout **editável**, fora do Store:

```bash
git clone https://github.com/PCnaoliga/Config_nvimDoPC.git /home/pcnaoliga/Config_nvimDoPC
```

Esse diretório precisa existir ao restaurar a máquina. O rebuild não executa
`git clone`/`git pull`; plugins e `lazy-lock.json` pertencem ao repositório do editor.

## Atalhos

| Combinação | Ação |
|---|---|
| Super+Enter | Terminal |
| Super+Ctrl+Enter | Launcher |
| Super+setas | Focar janela vizinha |
| Super+Ctrl+esquerda/direita | Reposicionar janela no layout |
| Super+1…9 / Super+0 | Trocar para área 1–9 / 10 |
| Super+Ctrl+1…9 / Super+Ctrl+0 | Mover janela à área e acompanhá-la |
| Super+Ctrl+Shift+setas | Mover janela para o monitor vizinho |
| Super+M | Maximizar na area util, mantendo a barra |
| Super+Shift+M | Alternar tela cheia |
| Ctrl+P | Selecionar região para captura de tela |
| Super+L | Bloquear sessão |

`Ctrl+P` é global e substitui o atalho de impressão dos aplicativos.
Há dez áreas por monitor; a barra oculta as vazias inativas.

## Obsidian

A correção local aceita `frame` ausente sem lançar exceção e mantém essas
requisições bloqueadas. O build testa o callback real com sete casos, incluindo
origens permitidas e bloqueadas. O workaround deve ser revisado/removido ao
atualizar a versão do Obsidian.

Ele não altera o cofre, plugins, perfil ou o `settings.toml` do usuário.
Após ativar a configuração, fechar e reabrir o Obsidian para usar o novo pacote.

## Teste do controle Acer

O driver detecta o ANV15-51 pela tabela DMI; não forçar `nitro_v4=1`.
Não executar o instalador DKMS/`sudo make install` do upstream no NixOS.
Os ajustes NVIDIA em `hardware-tweaks.nix` continuam desativados.

Para preparar a nova geração sem substituir drivers na sessão atual:

```bash
sudo nixos-rebuild boot --flake /home/pcnaoliga/nixos-config#PcDoPC
```

Após concluir, salvar o trabalho e reiniciar manualmente. Conferir:

```bash
uname -r
lsmod | grep -E 'linuwu_sense|acer_wmi'
journalctl -b -k --grep='linuwu|acer-wmi' --no-pager
ls /sys/devices/platform/acer-wmi/
```

Esperado: `linuwu_sense` carregado e `acer_wmi` ausente. Compilar não comprova
funcionamento de ventoinhas, perfis ou bateria: validar antes de escrever em sysfs.
Se houver regressão, iniciar a geração anterior pelo systemd-boot.
Não remover gerações de recuperação durante o teste.

O primeiro boot foi validado: perfil `balanced`, ventoinhas automáticas (`0,0`)
e interface `nitro_sense/battery_limiter` disponível. O usuário escolheu limite
de carga de 80%, reaplicado pelo serviço `acer-battery-limit` após carregar módulos.
A implementação só grava `1` em `battery_limiter` e confere a leitura; não calibra
a bateria nem altera ventoinhas. Após aplicar essa mudança, conferir:

```bash
systemctl status acer-battery-limit.service --no-pager
cat /sys/devices/platform/acer-wmi/nitro_sense/battery_limiter
```

Resultado esperado: serviço `active (exited)` e valor `1`.

## Perfil de desempenho

O perfil `performance` foi selecionado pelo `power-profiles-daemon` e salvo no
estado do daemon:

```bash
powerprofilesctl get
# Para mudar a preferencia:
powerprofilesctl set performance
# Para voltar:
powerprofilesctl set balanced
```

No estado validado, o controle de desempenho é feito pelo `intel_pstate`:
`energy_performance_preference=performance`. O nome do governor pode continuar
`powersave` no modo ativo do intel_pstate; isso não é o mesmo que o perfil
`power-saver` do daemon.

O perfil térmico Acer permanece `balanced`; as opções expostas pelo controlador
são `low-power`, `quiet`, `balanced` e `balanced-performance`, sem uma opção
literal `performance`. Não foram forçados turbo, overclock ou ventoinhas manuais.
O modo de desempenho pode aumentar consumo, temperatura e ruído.

## Documentação e pendências

As notas operacionais ficam no projeto `NixOs` do CofreObsidian:
`Projeto_NixOs`, `Estado_Atual_Sistema`, `Arquitetura_Flake_PcDoPC` e
`Caderno_Troubleshooting_Sistema`.

Pendentes: completar testes de captura e atalhos; validação completa
de GPU/HDMI/suspensão, efeito do limite de carga, rollback e ambientes por projeto.
Não versionar dados pessoais, perfis de aplicativos ou chaves neste repositório.
