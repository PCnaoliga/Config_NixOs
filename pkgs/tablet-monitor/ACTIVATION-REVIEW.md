# Revisao de ativacao — 2026-12-11

## Conclusao da revisao inicial (antes do test)

**Dry-activate concluido pelo usuario e log revisado com sucesso.**
A configuracao nao foi ativada. `test` e `switch` continuam dependendo de nova
autorizacao explicita. Nao ha reinicio de Umbriel, Noctalia, SDDM ou
NetworkManager no plano obtido; risco zero nao pode ser garantido.

Nenhum servico do desktop, rede ou ferramenta foi iniciado, parado, reiniciado
ou recarregado por esta revisao; houve somente a unidade transitoria da simulacao.
Nao houve ativacao, renomeacao de interface, reconexao USB, alteracao de rota,
mudanca de firewall ativo ou manipulacao de monitores.

## Dry-activate: tentativa inicial e execucao concluida

Comando executado:

```bash
sudo -n nixos-rebuild dry-activate \
  --flake /home/pcnaoliga/nixos-config#PcDoPC --no-write-lock-file
```

Resultado: codigo 1, `sudo: uma senha e necessaria`. O sudo nao iniciou
`nixos-rebuild`: nao foi obtido plano nessa primeira tentativa.
Log da tentativa em `/tmp/opencode/tablet-monitor-dry-activate-attempt.log`.

Em seguida, o usuario executou o mesmo dry-activate com autenticacao local.
O log `/tmp/opencode/tablet-monitor-dry-activate.log` foi lido e confirmou:

```text
would stop the following units: polkit.service
would activate the configuration...
would reload the following units: dbus-broker.service, firewall.service
would start the following units: polkit.service
nixos-rebuild-switch-to-configuration.service: Deactivated successfully.
Done. The new configuration is ...i1n63bry8k2gh1pmbfmmlkil4hjskq39...
```

Essas linhas sao uma simulacao: nao houve parada, recarga ou inicio real desses
servicos. PIDs e InvocationIDs de Umbriel, Noctalia, NetworkManager, Polkit e
DBus permaneceram iguais depois do dry-activate; `/run/current-system` tambem.
Nao foram alterados sudoers, permissoes ou mecanismos de autenticacao.

Geracao ativa inspecionada:
`/nix/store/a720mmqb3jv4wmh7qp0czd6cpdpbcazy-nixos-system-PcDoPC-27.05.20261201.dirty`.

Build inspecionado:
`/nix/store/i1n63bry8k2gh1pmbfmmlkil4hjskq39-nixos-system-PcDoPC-27.05.20261201.dirty`.

## Servicos: previsao estatica, nao saida de dry-activate

O plano efetivo acima prevalece sobre esta previsao. A lista abaixo inclui
unidades novas e efeitos de usuario que nao apareceram no plano do sistema;
nao devem ser apresentados como acoes efetivamente listadas pelo dry-activate.

A comparacao inclui unidades base, drop-ins e ligacoes de targets, nao somente
o arquivo principal de cada servico.

| Unidade | Diferenca / acao esperada numa futura ativacao |
|---|---|
| `NetworkManager-ensure-profiles.service` | Nova unidade oneshot em `multi-user.target`, nao listada pelo dry-activate; confirmar seu carregamento/execucao apos futura ativacao para disponibilizar o perfil |
| `firewall.service` | Scripts novos, `X-ReloadIfChanged=true`: recarga das regras, nao desativacao global do firewall |
| `dbus-broker.service` do sistema | Gatilho alterado pelo novo `system.path`; `X-ReloadIfChanged=true`: recarga, nao reinicio do barramento |
| `dbus-broker.service` do usuario | Mesmo tipo de mudanca, com `X-ReloadIfChanged=true`; recarga esperada na aplicacao das unidades de usuario |
| `polkit.service` | Gatilho `config.system.path` alterado pelo modulo upstream; parada/inicio ou reinicio breve esperado |
| `mandb.service` | Script alterado para indexar manuais; nao listado pelo dry-activate, atualmente inativo |
| `NetworkManager.service` | Unidade e arquivo `NetworkManager.conf` identicos; sem reinicio identificado |
| `display-manager.service` / SDDM | Identico; sem parada ou reinicio identificado |
| `systemd-udevd.service` | Unidade e regras inalteradas; novo `.link` sera usado na proxima criacao da interface |
| `home-manager-pcnaoliga.service` | Unidade e geracao Home Manager identicas; sem nova ativacao identificada |
| Umbriel, Noctalia e workaround HDMI do usuario | Sem mudanca de unidade ou pacote identificada |
| `tablet-monitor.service` / WayVNC | Nenhuma unidade ou autostart adicionado; servidor permanece sob demanda |

O dry-activate nao indicou remocao permanente de servicos. Polkit e a unica
parada seguida de inicio listada. Nao foi modificado o comportamento global
do Polkit/DBus para ocultar gatilhos legitimos do NixOS.

### Impactos e riscos

- A recarga do DBus usa o suporte upstream `notify-reload`; nao substitui o
  processo do barramento. Ainda assim, nao se deve prometer risco zero.
- O reinicio esperado do Polkit pode indisponibilizar brevemente autorizacoes
  administrativas; aguardar antes de solicitar alteracoes de rede.
- A recarga do firewall migra a permissao de 5900 do nome antigo
  `enp0s20f0u3` para `tablet0`. Um VNC manual usando o nome antigo pode perder
  acesso ate reconectar e usar a nova rede. Nao havia escuta em 5900 na revisao.
- Carregar perfis do NetworkManager nao equivale a reativar o Wi-Fi ou a
  modificar automaticamente a conexao USB ja ativa.

## Rede e firewall

Avaliacao declarativa e script compilado confirmaram:

```text
firewall.enable = true
backend = iptables
allowedTCPPorts = []
allowedTCPPortRanges = []
trustedInterfaces = ["lo"]
interfaces.tablet0.allowedTCPPorts = [5900]

ip46tables -A nixos-fw -p tcp --dport 5900 -j nixos-fw-accept -i tablet0
```

O WayVNC recebe somente `IPv4-USB:5900`, nunca um endereco curinga ou IP Wi-Fi.
As regras **efetivas** do kernel nao puderam ser auditadas sem privilegios;
nao confundir a confirmacao do build com um teste de acesso remoto.

O perfil novo conserva DHCP, usa prioridade de autoconexao 999, bloqueia rota
padrao e DNS do Android, ignora rotas DHCP extras e desativa IPv6 somente no USB.
O comando verifica perfil/UUID, protecoes e ausencia de rota padrao USB.

**Risco preexistente observado inicialmente:** o perfil USB antigo preferia
`enp0s20f0u3` (metrica 100) ao Wi-Fi `wlp63s0` (metrica 600).
Na verificacao apos o log do usuario, o tablet estava em MTP `1782:4001`,
sem RNDIS, e as rotas padrao IPv4 e IPv6 estavam somente no Wi-Fi.
Essa mudanca ocorreu fora das acoes desta revisao; nao foi efeito do dry-activate.
Ao reativar a ancoragem, o perfil antigo ainda pode voltar a fornecer rota
padrao enquanto a configuracao nova nao estiver ativa. A futura ativacao por
si so nao garante remover uma rota de perfil USB antigo ja ativo: reconectar
e confirmar a selecao do perfil novo e necessario.

## Revisao do ciclo de vida

- VID/PID `1782:5d20` e driver `rndis_host`, interface detectada pelo parentesco
  fisico em sysfs, independentemente da porta USB.
- IPv4 consultado dinamicamente com `ip -j`; nenhum IP fixo configurado.
- Modo `1280x800@60`, transmissao limitada a 30 FPS, posicao calculada pela
  geometria/escala/transformacao do monitor principal.
- `--disable-input`, `--render-cursor` e `--disable-resizing` presentes.
- Saida manual `tablet` existente e preservada; o futuro start recusara adota-la.
- Stop sinaliza somente processos com identidade comprovada; nao ha `pkill`
  global. A destruicao exige propriedade registrada e mesma sessao.
- Queda de processo/rede/IP encerra a ferramenta; sem reinicio automatico em loop.
- Retorno de janelas depende do hot-unplug do Umbriel e ainda precisa de teste real.
- Sem autenticacao por padrao, restrito ao USB; TLS/RSA-AES opcional ainda
  depende de validacao no AVNC.
- O log manual enviado pelo usuario confirmou um cliente USB inicializado,
  captura iniciada e encerramento por Ctrl+C. O aviso sobre controle de energia
  nao encerrou o servidor nesse log, mas nao comprova por si so imagem visivel.
  Isso nao homologa o ciclo de vida do modulo.

## Validacoes nao destrutivas repetidas

- 15 verificacoes declarativas Nix: aprovadas.
- `nix build --rebuild --no-link --no-write-lock-file` do pacote: aprovado,
  incluindo 45 testes Python, parser real offline do NetworkManager e ShellCheck.
- `nix flake check --no-write-lock-file`: aprovado.
- `git diff --check`: aprovado.
- `nvd diff`: somente adicoes relacionadas a ferramenta, perfil e manuais;
  sem troca dos pacotes do desktop. Delta de closure observado: +2,2 MiB.
- Sem escuta em TCP 5900, sem unidade de autostart da ferramenta e sem alteracao
  na geracao ativa, nos processos graficos ou na saida manual.

Nao foi encontrada falha funcional nova que exigisse alterar o codigo.
As alteracoes preexistentes e o stage foram preservados. Esta etapa adiciona
somente este relatorio e sua referencia na documentacao do pacote.

## Atualizacao: ativacao temporaria pelo usuario

O erro `fish: Unknown command: tablet-monitor` apos o dry-activate e esperado:
o perfil de pacotes ativo ainda e o anterior. Para inspecionar o pacote construido
sem ativar a configuracao:

```bash
/home/pcnaoliga/nixos-config/result/sw/bin/tablet-monitor status
```

Posteriormente, o usuario autorizou a ativacao temporaria e executou
`nixos-rebuild test` no seu terminal. O log
`/tmp/opencode/tablet-monitor-test.log` confirmou sucesso, recarga de DBus e
firewall, parada/inicio de Polkit e reativacao de unidades auxiliares.
Os processos Umbriel e Noctalia permaneceram com os mesmos PIDs/InvocationIDs.

A geracao ativa passou a `i1n63bry...`; o perfil persistente de boot continuou
`a720mmqb...`. O comando ficou global, o perfil `tablet-monitor` foi selecionado
em `tablet0`, com DHCP `192.168.177.178` na medicao e rota padrao pelo Wi-Fi.
O usuario removeu a saida manual, executou start/stop e confirmou o funcionamento
inicial. A falha do start imediatamente seguinte foi reproduzida e corrigida
no build: ver [correcao TIME_WAIT](README.md#correcao-de-reinicio-imediato-apos-uso--2026-12-11).

O build corrigido `yzj0cl3q...` ainda nao foi ativado. Nenhum `test`, `switch`,
reinicio ou manipulacao de monitores foi executado pelo agente para aplicar
a correcao. A nova versao pode ser testada pelo executavel em `result/sw/bin/`.
