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

### Fonte reproduzível do Umbriel

O input do Umbriel aponta para o commit
`d8be2f4bf738a76b106488661d51af7b0291bde3`, preservando o `narHash` já
registrado no lockfile. Evitar substituir a URL por `archive/cachix.tar.gz`:
esse endereço acompanha uma branch e seu conteúdo pode mudar, causando
divergência de hash ao reconstruir ou baixar novamente.

A correção não desabilita a verificação de integridade nem atualiza as outras
dependências. Para atualizar o Umbriel futuramente, escolher uma nova revisão
e atualizar somente esse input, revisando o diff do lockfile.

### Fontes reproduzíveis de Nixpkgs, Home Manager e Noctalia

As URLs desses inputs também apontam para commits imutáveis, recuperados em
2026-12-09 e verificados contra os `narHash` já registrados:

- Nixpkgs: `c555305170f8bdcc9d420912c04cdf3d6d61d08c`.
- Home Manager: `b477e688fdb29844e805cc87dd2417875fbdb853`.
- Noctalia: `6025fe656ae5252df03e668aa072f4f1b9a13b5c`.

A correção troca apenas as URLs no Flake/lock, sem atualizar versões ou hashes.
Não retornar às URLs de branches (`nixos-unstable`, `master` ou `main`): elas
podem entregar conteúdo diferente do registrado ao expirar o cache.
Para atualizar futuramente, escolher novas revisões, alterar as URLs e gerar
o lock com Nix, revisando os hashes e validando o sistema antes de ativar.

### TeX Live

`modules/home/apps.nix` inclui uma combinação sem `scheme-full`, com pdfLaTeX,
XeLaTeX, LuaLaTeX, `latexmk`, português, ABNT e BibTeX/Biber.
O conjunto construído tem closure de aproximadamente 1,3 GiB, incluindo
dependências compartilhadas. Depois de ativar a configuração:

```bash
latexmk -pdf documento.tex
# Se o modelo exigir outro motor, usar uma destas alternativas:
latexmk -xelatex documento.tex
latexmk -lualatex documento.tex
```

Editar no Neovim e abrir o PDF no Zathura; nenhum novo editor é necessário.
Pacotes adicionais devem entrar na combinação Nix, não via `sudo tlmgr`.

## Estrutura

- `hosts/pcdopc/`: hardware, discos, rede, NVIDIA e usuário.
- `modules/nixos/`: serviços e pacotes de sistema.
- `modules/home/`: aplicativos, editor e configuração do desktop.
- `pkgs/obsidian/`: workaround testado para o erro `frame.origin` do Obsidian 1.15.1.
- `hosts/pcdopc/acer.nix`: substituição do `acer_wmi` pelo `linuwu_sense` e serviço para limitar carga a 80%.
- `pkgs/linuwu-sense/`: revisão fixada e compilada para o kernel 6.18.65; primeiro boot e interfaces sysfs validados.
- `flake.lock`: versões fixadas dos inputs; não atualizar junto de mudanças não relacionadas.

## Ajustes cotidianos aprovados — 2026-12-28

O usuario confirmou testes e aprovacao de Discord, Prism Launcher, Luciole,
Tailscale e configuracao dos monitores. Esta integracao organiza o codigo
existente, sem atualizar os inputs anteriores nem aplicar rebuild.

- Discord: workaround restrito a 1.0.171 para carregar os modulos locais do Nix.
  Uma atualizacao exige revisar a assercao e remover/adaptar o workaround.
- Prism Launcher: instalado em `modules/home/apps.nix`; contas e instancias
  continuam fora do repositorio.
- Monitores: plugin Umbriel Monitor Control escreve em
  `~/.config/umbriel/monitors.toml`, incluido opcionalmente pelo compositor.
  O Home Manager inicializa o arquivo somente se ausente e preserva as
  preferencias alteradas no painel. A base HDMI e 1920x1080/143.981 Hz por
  conector; isso nao redefine um arquivo local ja existente.

## Luciole

Gerenciador de arquivos Wayland do Noctalia, instalado pelo modulo NixOS oficial.
`flake.nix` fixa `luciole` em `d664822f8de220b2b9262e0adf960dabed0460b1`
(1.3.0), revisao encontrada na branch `cachix` em 2026-12-28. O input usa seu
proprio nixpkgs para manter compatibilidade com o cache binario oficial;
os inputs existentes do host nao foram atualizados.

`modules/nixos/default.nix` importa o modulo, habilita `programs.luciole`
e `services.gvfs` (lixeira e pastas remotas). Comandos:

```bash
luciole
luciole ~/Downloads
luciole --version
```

Yazi, Nautilus e atalhos existentes continuam configurados. Nenhuma associacao
MIME, portal/seletor de arquivos, paleta ou configuracao pessoal foi redefinida.
Preferencias pela interface ficam em `~/.config/luciole/settings.toml`; a base
opcional e `~/.config/luciole/config.toml`. Se GVfs nao for reconhecido apos
rebuild/reabrir o app, encerrar e iniciar novamente a sessao.
Uso confirmado pelo usuario em 2026-12-28.

Documentacao: https://docs.noctalia.dev/luciole/installation/.

## Tailscale

`modules/nixos/default.nix` habilita `services.tailscale.enable`, incluindo a CLI
e o servico `tailscaled` no boot. Login e ingresso na rede permanecem manuais.

```bash
sudo tailscale up
tailscale status
tailscale ip -4
```

Abrir o link de autenticacao exibido no proprio computador. Nao compartilhar
esse link, chaves ou o estado de `/var/lib/tailscale`.
Nao foram habilitados Tailscale SSH, exit node, anuncio/aceitacao de rotas
de sub-rede, interface confiavel adicional ou abertura declarativa de porta UDP.
Para desconectar sem desinstalar: `sudo tailscale down`.
Uso confirmado pelo usuario em 2026-12-28.

## Tablet como segundo monitor USB

O modulo `modules/nixos/tablet-monitor.nix` disponibiliza `tablet-monitor`
sob demanda para o Positivo T810, por RNDIS/DHCP e WayVNC, sem ADB ou Wi-Fi.
Entrada remota bloqueada, cursor renderizado, firewall somente em `tablet0`
e perfil USB sem rota padrao/DNS. Nao inicia servidor no login.

Configuracao, preparacao do AVNC, autenticacao opcional fora do Nix Store,
testes, ativacao assistida, rollback e limitacoes:
[`pkgs/tablet-monitor/README.md`](pkgs/tablet-monitor/README.md).

**Estado: feature testada e aprovada pelo usuario em 2026-12-28.**
Inclui reabertura apos TIME_WAIT e posicionamento na primeira area livre
a direita, preservando os demais monitores. Servico systemd, atalhos e
automacao continuam como fases futuras.

## Impressora Epson L3150 (USB)

`modules/nixos/default.nix` habilita CUPS e `epson-escpr`, cadastra a impressora
USB detectada como `EPSON_L3150` e define A4 e essa fila como padrao. Sem
compartilhamento pela rede ou abertura de portas do firewall.

Depois de aplicar o rebuild com a impressora ligada/conectada, conferir:

```bash
lpstat -t
```

No documento, usar o menu **Imprimir** e selecionar `EPSON_L3150`.
`Ctrl+P` esta reservado globalmente para captura de tela. Para PDF pelo terminal:

```bash
lp -d EPSON_L3150 -n 1 -o page-ranges=1 "/caminho/documento.pdf"
```

Esse comando imprime apenas a primeira pagina, uma copia. Administracao local:
http://localhost:631. Build aprovado em 2026-12-03; ativacao e impressao fisica
ainda precisam de confirmacao.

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
| Super+Shift+Q | Abrir menu de energia do Noctalia (sem desligar diretamente) |
| Super+Ctrl+Enter | Launcher |
| Super+setas | Focar janela vizinha |
| Super+Shift+setas | Focar o monitor vizinho sem mover janelas |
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

## Recuperação HDMI após suspensão

O Odyssey G5 em `HDMI-A-2` apresentou tela sem imagem ao retornar da suspensão,
com falhas de atomic commit no Umbriel. A recuperação manual via DPMS foi
confirmada pelo usuário; isso é um workaround, não uma correção da causa original.

O serviço de usuário `umbriel-hdmi-resume` acompanha a sessão Umbriel e escuta
`PrepareForSleep` do login1 no D-Bus do sistema. Somente após observar
entrada/saída de suspensão, espera dois segundos e, se o conector HDMI estiver
conectado e habilitado, executa `dpms-off HDMI-A-2`, espera dois segundos e
executa `dpms-on HDMI-A-2`. Não faz alterações ao iniciar o serviço, não remove
o monitor do desktop e não reinicia o compositor. Pode causar um breve apagão
do HDMI mesmo quando ele já tiver retomado normalmente.

Após aplicar com `nixos-rebuild switch`, conferir:

```bash
systemctl --user status umbriel-hdmi-resume.service --no-pager
journalctl --user -b -u umbriel-hdmi-resume.service --no-pager
```

Salvar o trabalho e testar manualmente com
`noctalia msg session lock-and-suspend`. A imagem deve voltar sem reconectar
o cabo; testes automatizados não comprovam esse resultado no hardware.
Para interromper o workaround na sessão atual:

```bash
systemctl --user stop umbriel-hdmi-resume.service
```

Para removê-lo de forma persistente, retirar o import `./hdmi-resume.nix` de
`modules/home/default.nix` e reaplicar a configuração.

## Wi-Fi: fixar uma rede em 5 GHz

O perfil Wi-Fi pessoal é mantido pelo NetworkManager fora do Flake; senhas e
arquivos de conexão não são versionados. O sistema já desativa economia de
energia do Wi-Fi em `hosts/pcdopc/default.nix`.

Para impedir alternância 2,4/5 GHz em uma rede específica, identificar o UUID
com `nmcli connection show --active` e executar, substituindo `<UUID>`:

```bash
nmcli connection modify uuid <UUID> 802-11-wireless.band a 802-11-wireless.powersave 2
nmcli connection up uuid <UUID>
```

A reativação interrompe brevemente a conexão. `band=a` restringe a 5 GHz;
`powersave=2` desativa economia de energia no perfil (`0` significa padrão,
não desativado). A configuração persiste no perfil local, sem rebuild,
e deve ser repetida se o perfil for apagado/recriado ou a máquina reinstalada.
Não há BSSID/canal fixo nem aumento de potência de transmissão.

5 GHz geralmente oferece maior velocidade perto do roteador, mas menor alcance.
Se essa banda sumir, esse perfil não usará 2,4 GHz. Para voltar à seleção
automática de banda, preservando a economia de energia desativada:

```bash
nmcli connection modify uuid <UUID> 802-11-wireless.band ""
nmcli connection up uuid <UUID>
```

## Aplicativos pessoais e jogos

- `modules/nixos/gaming.nix`: Steam pelo módulo oficial NixOS, com bibliotecas
  32-bit e regras de controles, sem portas extras de Remote Play/servidor.
- `modules/home/apps.nix`: Heroic, ProtonPlus, Clone Hero, VLC, Antigravity CLI
  (comando `agy`) e OBS Studio. A lista não instala jogos, músicas/charts,
  versões extras de Proton ou plugins adicionais do OBS.
- Sober (`org.vinegarhq.Sober`) e Zen (`app.zen_browser.zen`): Flatpaks de usuário.
  Os sites dos projetos indicam o Flathub; Sober é experimental e não oficial
  do Roblox. O Zen não substitui automaticamente o navegador padrão.
- Deadlock Mod Manager: pacote nativo `deadlock-mod-manager-cef` em
  `modules/home/apps.nix`, variante Chromium recomendada pelo projeto no Linux.
  Abrir pelo launcher ou `deadlock-mod-manager` após aplicar o rebuild.
  A instalação do gerenciador não instala mods nem altera os arquivos do jogo.

Aplicar os pacotes Nix com o rebuild habitual:

```bash
sudo nixos-rebuild switch --flake /home/pcnaoliga/nixos-config#PcDoPC
```

Para instalar/restaurar os dois Flatpaks, executar como usuário, **sem sudo**:

```bash
bash /home/pcnaoliga/nixos-config/scripts/install-flatpak-apps.sh
flatpak --user list --app
```

O script adiciona Flathub apenas no escopo do usuário. Apps/runtimes Flatpak têm
atualização independente de `flake.lock`; manter com `flatpak --user update`.
Após reinstalar a máquina, reaplicar o script: esses Flatpaks não são instalados
automaticamente pelo rebuild.

Primeiros testes:

1. Abrir Steam, fazer login e deixar o cliente concluir sua atualização.
2. Para jogos Windows, conferir Steam Play/Compatibilidade; usar Proton oficial
   primeiro e baixar outra versão no ProtonPlus apenas quando necessário.
   Fechar/reabrir Steam após instalar ferramentas de compatibilidade.
3. Para executar um jogo Steam na RTX 3050, usar nas opções de inicialização:
   `nvidia-offload %command%`. Não forçar a NVIDIA globalmente no desktop.
4. Heroic: adicionar contas apenas pela interface; não copiar credenciais para o
   repositório. Verificar bibliotecas/saves antes de reutilizar caminhos.
5. OBS: testar captura de tela via PipeWire/portal, áudio e microfone; conferir
   disponibilidade de NVENC no próprio aplicativo. Nenhuma chave de transmissão
   foi configurada. VLC: testar um arquivo de áudio e vídeo.
6. Sober: iniciar pelo launcher ou `flatpak run org.vinegarhq.Sober` e seguir o
   assistente do aplicativo. Zen: `flatpak run app.zen_browser.zen`.
7. Antigravity CLI: `agy --version` e depois `agy` para configuração/login pelo
   usuário; não executar o instalador shell upstream em paralelo ao pacote Nix.

Instalação/build não comprova login, compatibilidade de jogos/anti-cheat,
captura do OBS ou funcionamento dos controles. Não mover bibliotecas nem
alterar permissões recursivamente no disco de armazenamento sem necessidade.

## Terminal: OpenMono Nerd e Fastfetch

`pkgs/openmono-nerd/` fixa OpenMono Nerd 1.001, baixada do release oficial
`anomalyco/openmono`, com hash SHA-256 verificado. O pacote instala quatro TTFs
(Regular, Bold, Italic e Bold Italic), preserva as licenças e testa nome da
família/monoespaçamento. `fonts.packages` disponibiliza a fonte globalmente,
inclusive para o Noctalia. As fontes anteriores permanecem instaladas.

`modules/home/terminal.nix` seleciona `OpenMono Nerd` no Kitty, sem mudar tamanho,
e instala Fastfetch. O hook `modules/home/fastfetch-on-kitty.fish` o executa uma
vez por janela/aba Kitty, apenas em Fish interativo com saída no terminal.
Um marcador exportado combina PID do Kitty e ID da janela, evitando repetição
em Fish aninhado sem suprimir janelas novas. Não executa em SSH, outros terminais
sem ambiente Kitty, shells não interativos ou saída redirecionada. O prompt não
foi alterado.

### Layout inicial do Fastfetch

`modules/home/fastfetch.jsonc` guarda a base enviada pelo usuario: logo builtin,
secoes Hardware e Software, icones Nerd Font e cores ANSI.
O arquivo ativo fica em `~/.config/fastfetch/config.jsonc`, editavel e fora do
Nix Store para permitir os proximos ajustes e futuros templates do Noctalia.

A ativacao Home Manager copia essa base **somente se o arquivo ativo nao
existir**, sem sobrescrever ajustes ou links existentes. Alterar a base no
repositorio nao substitui uma configuracao local ja criada.
O layout continua unico; a imagem e escolhida pela funcao Fish descrita abaixo.
O template comunitario `fastfetch` nao foi habilitado automaticamente.

O Fastfetch 2.71.0 aceitou os 23 modulos do layout. Na sessao Umbriel,
`de` retorna "No DE found" e `wmtheme` retorna "Unknown WM: umbriel";
essas informacoes podem ficar ausentes, sem invalidar o restante do layout.
A secao Uptime / Age / DT foi removida, incluindo o comando externo que
calculava a idade do sistema a partir da data de criacao da raiz `/`.

Para conferir imediatamente, executar `fastfetch` ou abrir uma nova janela
Kitty. O resultado ja impresso em terminais abertos nao e redesenhado.

### Imagens do Fastfetch por paleta

`modules/home/fastfetch-profile.fish` e o corpo da funcao Fish `fastfetch`,
instalada pelo Home Manager. A funcao consulta `noctalia msg color-scheme-get`
com limite de tempo e passa somente o tipo e o caminho do logo para o
Fastfetch real. Modulos, cores ANSI, espacamento e dimensoes continuam em
`~/.config/fastfetch/config.jsonc` (33 colunas por 17 linhas; aumento de
aproximadamente 10%, com a altura arredondada para linhas inteiras).
O padding superior e de 3 linhas, centralizando a imagem de 17 linhas
no bloco atual de 23 linhas de informacoes. O padding esquerdo continua 3.

As imagens permanecem em `~/Imagens/fotosTerminal/`, com os nomes originais:

| Paleta | Imagem |
|---|---|
| MonochromeChic / Outros | `Finn_outros.jpeg` |
| BlueLagoon / Oceano | `Linux_oceam` |
| SunnyBeachDay / Por do sol | `Okarum_sol` |
| ForestHarmony / Floresta | `OTGW_florest` |
| Nord-PC / Nord Polar Night | `Pinguin_nord.jpeg` |
| MagicalNightSky / Lilas | `Punpun Onodera_lilas.jpeg` |
| DarkCrimson / Dark Minimal | `Snoopy_dark.jpeg` |

O seletor nao copia as imagens para o Nix Store, nao as renomeia e nao
recolore os arquivos. Todos os sete arquivos foram identificados como JPEG,
inclusive os que nao possuem extensao. O Fastfetch instalado oferece suporte
ImageMagick 7 e ao protocolo grafico Kitty usado para exibi-los.

A selecao so funciona em Fish interativo, com stdout em terminal Kitty e
fora de SSH. Imagem ausente, paleta desconhecida ou Noctalia indisponivel
mantem a chamada original e o logo builtin. Opcoes explicitas de logo ou
configuracao, saida JSON, ajuda e versao tambem passam direto ao programa.
`command fastfetch` permite ignorar o seletor manualmente.

Ao trocar o wallpaper favorito, a proxima chamada `fastfetch` ou a abertura
de outra janela/aba usa a nova imagem; a imagem ja impressa nao e substituida.
O hook de abertura continua executando uma vez por janela, sem repeticao
em Fish aninhado. `tests/test_fastfetch_profiles.py` testa os sete perfis
(mais o alias builtin Nord), argumentos e cenarios de fallback, sem GUI.

### Paleta do Noctalia no Kitty

O Home Manager gera `kitty.conf` com `include themes/noctalia.conf`. O Noctalia
gera **apenas** `~/.config/kitty/themes/noctalia.conf`, usando o template oficial
da revisão fixada, por `theme.templates.user.kitty-home-manager`. Ao mudar
paleta, modo ou papel de parede com geração de cores, o arquivo é atualizado;
um hook envia SIGUSR1 somente aos processos Kitty deste usuário com mais de
dois segundos de vida, para recarregar sem fechar janelas. Instâncias novas
leem o arquivo ao abrir. Não foi habilitado remote control.

**Não habilitar também o template integrado/builtin `kitty` no Noctalia.**
O hook upstream tenta editar/tocar `kitty.conf`, que é somente leitura no
Home Manager. Na migração, só esse ID foi retirado da seleção local; demais
templates e a paleta escolhida foram preservados. O arquivo gerado de cores
fica fora do Nix Store e não deve ser gerenciado como `xdg.configFile`.

Após aplicar o rebuild, renderizar a paleta atual:

```bash
noctalia msg templates-apply
```

Abrir uma nova janela Kitty para ver Fastfetch e as cores. Mudanças futuras
de paleta são acompanhadas pelo Noctalia; não precisam de novo rebuild.
`tests/test_terminal_integration.py` cobre nove cenários do hook Fish em PTY;
presença de configuração/build não substitui conferência visual.

Após o rebuild, abrir um novo terminal e conferir:

```bash
fc-list : family | grep -F 'OpenMono Nerd'
fc-match 'OpenMono Nerd'
fastfetch
```

O seletor de fontes do Noctalia consulta `fc-list : family` e mantém cache no
processo. Para atualizar a lista, após o rebuild e fora de bloqueio/suspensão:

```bash
systemctl --user restart noctalia.service
```

A barra pode desaparecer brevemente. Escolher **OpenMono Nerd** nas configurações
do Noctalia se desejar usá-la na interface; a fonte da interface não foi forçada.
Não é necessário reiniciar o computador nem instalar cópias manuais da fonte.

## Documentação e pendências

As notas operacionais ficam no projeto `NixOs` do CofreObsidian:
`Projeto_NixOs`, `Estado_Atual_Sistema`, `Arquitetura_Flake_PcDoPC` e
`Caderno_Troubleshooting_Sistema`.

Pendentes: completar testes de captura e atalhos; validação completa
de GPU/HDMI/suspensão, efeito do limite de carga, rollback e ambientes por projeto.
Não versionar dados pessoais, perfis de aplicativos ou chaves neste repositório.
