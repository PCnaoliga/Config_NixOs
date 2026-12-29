# Tablet Monitor — Umbriel / Positivo T810

## Analise da infraestrutura (Fase 0)

Repositorio: `/home/pcnaoliga/nixos-config`, branch `feature/tablet-monitor`.
Nao foram encontrados arquivos `AGENTS.md` no repositorio nem nos ancestrais.
O checkout ja continha alteracoes locais, inclusive arquivos staged. Elas nao
foram revertidas, commitadas ou usadas para gerar um commit da ferramenta.

- `flake.nix`: `nixosConfigurations.PcDoPC`, x86_64-linux, Home Manager integrado
  via modulo NixOS, usuario `pcnaoliga`; inputs fixados, sem atualizacao do lock.
- `hosts/pcdopc/`: hardware, usuario, NetworkManager e configuracao da maquina.
- `modules/nixos/default.nix`: Umbriel upstream, SDDM, servicos e pacotes globais.
- `modules/home/default.nix`: Umbriel/Noctalia upstream, Fish, atalhos e desktop.
- `modules/home/hdmi-resume.nix` + `pkgs/hdmi-resume/`: padrao local para pacote
  separado e servico de usuario associado a `umbriel-session.target`.
- Noctalia 5.6.0 fornece `org.freedesktop.Notifications`; `libnotify` pode enviar
  notificacoes sem novo daemon. Integracao grafica deliberadamente adiada.
- Firewall habilitado, backend NixOS `iptables` (nao nftables nativo).
- Nao ha SOPS/agenix ou outro mecanismo de segredos configurado no repositorio.
- Testes Python existem em `tests/` e junto a `pkgs/hdmi-resume/`.
- Documentacao operacional existente no README e fora do Git, no Obsidian.
  Esta documentacao fica junto ao pacote, com referencia no README principal;
  nao altera o cofre pessoal.

Versoes efetivamente avaliadas no input fixado:
WayVNC 0.10.2, wlr-randr 0.5.0, usbutils 019, iproute2 7.3.0,
NetworkManager 1.58.1, Python 3.14.10, libnotify 0.8.9.
WayVNC suporta `--disable-input`, `--render-cursor` e `--disable-resizing`.

Estado observado antes das alteracoes:

- USB `1782:5d20`, driver `rndis_host`, interface `enp0s20f0u3`.
- IPv4 DHCP `192.168.177.187/24` (nao e configuracao fixa).
- Rota padrao USB com metrica 100, preferida ao Wi-Fi com metrica 600.
- Saida manual `tablet` ja existente; nao deve ser apropriada pela ferramenta.
- Regra manual local liberando TCP 5900 somente em `enp0s20f0u3`.

## Plano de arquivos

1. `modules/nixos/tablet-monitor.nix`: opcoes, pacote, rede e firewall.
2. `pkgs/tablet-monitor/default.nix`: `writeShellApplication` com dependencias.
3. `pkgs/tablet-monitor/tablet_monitor.py`: supervisor/CLI com biblioteca padrao.
4. `pkgs/tablet-monitor/test_tablet_monitor.py`: testes sem alterar o desktop/rede.
5. Imports em `modules/nixos/default.nix`; habilitacao em `hosts/pcdopc/default.nix`.
6. Migrar apenas a regra manual de firewall relacionada ao tablet para o modulo.
7. Referencia no `README.md` e instrucoes operacionais neste arquivo.

O nucleo usa Python (ja usado em pacotes locais) para JSON, sysfs, locks,
identidade de processos e supervisao sem parsing fragil de saida humana.
Nao sao necessarios ADB, Termux, root no Android nem scripts dependentes de Fish.

As fases de servico systemd, atalhos/plugins Noctalia e inicializacao automatica
ficam adiadas ate validacao do MVP. Nenhuma ativacao de sistema, mudanca de rota,
renomeacao de interface ativa ou remocao da saida manual faz parte da analise.

## Arquitetura do MVP (fases 1–3)

```text
Android: ancoragem USB + AVNC
       │ RNDIS / DHCP (sem ADB)
       ▼
USB VID 1782 / PID 5d20, driver rndis_host
       │ .link especifico → tablet0
       │ NetworkManager: DHCP, sem rota padrao/DNS, IPv6 desativado
       │ firewall NixOS: TCP 5900 somente na interface tablet0
       ▼
WayVNC: IPv4 atual do USB:5900, sem entrada, cursor incluido, 30 FPS
       ▲
Umbriel: saida virtual tablet, 1280×800@60, a direita de eDP-1
```

O comando Bash gerado por `writeShellApplication` pode ser chamado normalmente
pelo Fish. Ele executa um nucleo Python, sem bibliotecas Python externas.
Dependencias diretas: Python, Umbriel, WayVNC, wlr-randr, usbutils, iproute2,
NetworkManager, systemd (udevadm/systemctl) e libnotify. Nao foram adicionados
android-tools, coreutils/util-linux/gawk/grep como dependencias diretas: as
operacoes de arquivos, locks, JSON e processos usam a biblioteca padrao Python.

Um supervisor sem privilegios existe **somente durante o uso**. Locks previnem
operacoes concorrentes. A identidade dos processos inclui UID, PID, instante
de criacao e comando; sinais usam pidfd, evitando reutilizacao acidental de PID.
O socket de controle WayVNC e exclusivo da ferramenta.

O supervisor observa interface, identidade fisica sysfs, IP, perfil, rotas,
sessao grafica e monitor a cada segundo durante a transmissao. Perda de rede/IP
ou encerramento do WayVNC encerra a ferramenta e limpa sua saida, sem restart em
loop. Nao e um detector permanente de conexao nem inicia automaticamente.

Uma saida preexistente e recusada, nao adotada. A limpeza confere a identidade
da sessao e a descricao da saida antes de destrui-la. A revisao fixada do
Umbriel implementa `reassignOutputViews` no hot-unplug: janelas sao realocadas
para outra saida habilitada, sem fechar aplicativos. Isso foi confirmado na
fonte; o resultado com janelas reais ainda precisa de teste visual.

## Opcoes declarativas

Habilitacao da maquina em `hosts/pcdopc/default.nix`:

```nix
programs.tablet-monitor = {
  enable = true;
  resolution = "1280x800";
  refreshRate = 60;
  maxFps = 30;
  port = 5900;
  position = "right";
  primaryOutput = "eDP-1";
  outputName = "tablet";
  remoteInput = false;
  renderCursor = true;
  disableResizing = true;
  interfaceName = "tablet0";
  usbVendor = "1782";
  usbProduct = "5d20";
  authenticationConfig = null;
};
```

Somente `enable = true` precisa ser escrito, pois os demais valores sao defaults.
`package` e uma opcao somente leitura, util para construir/testar o comando
sem ativar o sistema. `position` suporta apenas `right` no MVP.
`remoteInput = true` e rejeitado: a entrada WayVNC causou possivel conflito
com a tecla Super durante os testes anteriores. Nao enviar toques/teclas do AVNC.
`renderCursor` evita o cursor invisivel observado anteriormente;
`disableResizing` impede mudancas de resolucao pelo cliente.

A posicao usa o modo atual, transformacao, escala e origem logica do monitor
principal, sem assumir sempre 1920,0. Se outra saida ocupar esse espaco, procura
a primeira area livre mais a direita, mantendo a altura/origem vertical de
referencia e sem reposicionar monitores existentes. Monitores que nao cruzam
o retangulo do tablet e espacos livres suficientes sao respeitados.
O calculo ocorre no start; nao ha rearranjo automatico durante hotplug.

## Rede e seguranca

O arquivo `10-tablet-monitor.link` exige simultaneamente VID/PID e driver RNDIS.
As propriedades USB sao importadas pelas regras upstream antes da aplicacao
dos arquivos .link. A troca de porta USB nao exige alterar o firewall.
O nucleo tambem identifica a interface pelo parentesco real em `/sys/class/net`.
Mais de uma interface compativel e tratada como ambiguidade, nao escolhida ao acaso.

O perfil declarativo `tablet-monitor`, UUID
`11d12ed0-4670-4b7e-b17b-906e443c46e8`, usa `ipv4.method=auto`,
`never-default=true`, `ignore-auto-dns=true`, `ignore-auto-routes=true`.
Sua prioridade de autoconexao e 999, o maximo aceito pelo NetworkManager.
IPv6 fica desativado somente nessa conexao USB. Perfis Wi-Fi existentes nao
sao editados. O comando recusa perfil diferente, protecoes alteradas ou qualquer
rota padrao IPv4/IPv6 pela interface USB, mesmo com metrica alta.

O firewall permanece ativo. Nao ha porta global ou interface confiavel nova.
O servidor escuta **somente** no IPv4 recebido pela interface USB, nao em
0.0.0.0, ::, localhost ou no IP Wi-Fi. Nao ha compartilhamento de internet
ou encaminhamento de portas implementado pela ferramenta.

### IP dinamico

Nao foi configurado IP secundario/fixo: o Android pode mudar gateway e sub-rede,
e o AVNC no tablet nao teria rota garantida para um endereco arbitrario.
mDNS no Android/AVNC nao foi validado e adicionar multicast/Avahi apenas para
essa finalidade nao e necessario no MVP. Use o IP de `status` ou da notificacao.
Se o IP mudar durante o uso, o servidor para de forma segura; execute `start`
e atualize o endereco no AVNC. Alias estavel permanece melhoria futura.

### Autenticacao opcional

Por padrao, VNC nao tem autenticacao nem criptografia, **somente no enlace USB**.
Isso preserva o teste manual validado, mas nao autentica quem controla o Android.
VID/PID nao e identificacao criptografica. Use apenas cabo/tablet confiaveis;
um Android comprometido pode acessar a imagem. A notificacao e o status avisam
explicitamente quando a autenticacao esta desativada.

WayVNC 0.10.2 oferece TLS e RSA-AES; AVNC tem suporte a metodos criptografados,
mas a negociacao na versao instalada no T810 **ainda precisa de validacao**.
Nao habilitamos DES, `relax_encryption` ou `allow_broken_crypto`.

Para configurar depois de testar o MVP:

1. Crie `~/.config/tablet-monitor/` com modo 0700.
2. Gere uma chave RSA PEM de forma local, fora do Git/Store, por exemplo:

   ```bash
   ssh-keygen -t rsa -b 3072 -m PEM -N '' \
     -f ~/.config/tablet-monitor/rsa_key.pem
   chmod 600 ~/.config/tablet-monitor/rsa_key.pem
   ```

3. Usando um editor local, crie `~/.config/tablet-monitor/wayvnc.conf` com
   modo 0600. Nao coloque a senha na linha de comando, no Nix ou no historico.
   Conteudo ilustrativo (substituir localmente):

   ```ini
   enable_auth=true
   username=seu-usuario
   password=SENHA-LOCAL-NAO-VERSIONADA
   use_relative_paths=true
   rsa_private_key_file=rsa_key.pem
   ```

4. Configure somente a **string** do caminho no Nix:

   ```nix
   programs.tablet-monitor.authenticationConfig =
     "/home/pcnaoliga/.config/tablet-monitor/wayvnc.conf";
   ```

Nao usar literal Nix `./wayvnc.conf`: isso copiaria o arquivo ao Store.
A ferramenta rejeita configuracao/chave privada no Store (inclusive symlinks),
permissoes abertas e tentativas de mudar endereco/porta pela configuracao privada.
Somente chaves de autenticacao sao aceitas. Segredos sao lidos em runtime e
copiados apenas para `$XDG_RUNTIME_DIR/tablet-monitor/wayvnc.conf` com modo 0600,
removido no encerramento. Nenhuma senha vai ao argv, notificacao ou status.
O arquivo de configuracao do proprio `~/.config/wayvnc` nao e herdado.

TLS tambem pode usar `private_key_file` e `certificate_file`; sua geracao,
verificacao do certificado e compatibilidade AVNC devem ser validadas antes
de considerar a autenticacao homologada. Nao ha gerenciador de segredos no
repositorio atual; integrar um futuramente sem alterar essa fronteira runtime.

## Ativacao assistida

Revisao de 2026-12-11: [relatorio de impacto](ACTIVATION-REVIEW.md).
Depois do bloqueio inicial por sudo, o usuario concluiu o dry-activate e o log
foi revisado: parada/inicio de Polkit e recarga de DBus/firewall previstos.
Isso nao instala o comando no perfil ativo nem autoriza uma ativacao.

**Nao executar `test`, `switch`, reativacao de conexao ou reboot sem autorizacao
e sem salvar o trabalho.** O checkout contem mudancas locais anteriores;
o rebuild inclui essas mudancas tambem.

Construir sem ativar:

```bash
cd /home/pcnaoliga/nixos-config
nix flake check --no-write-lock-file
nixos-rebuild build --flake .#PcDoPC --no-write-lock-file
```

Revisar o diff e, se autorizado, consultar o plano de ativacao:

```bash
sudo nixos-rebuild dry-activate --flake .#PcDoPC --no-write-lock-file
```

Depois de autorizacao para alterar a configuracao ativa, experimentar:

```bash
sudo nixos-rebuild test --flake .#PcDoPC --no-write-lock-file
```

Isso pode recarregar firewall e servicos; nao foi executado automaticamente.
Reconecte fisicamente o USB e ative novamente a ancoragem no Android para
aplicar o nome `tablet0` e obter um novo lease DHCP. Nao forcar renomeacao da
interface ativa nem reiniciar o NetworkManager globalmente.

Confira:

```bash
ip -br addr
ip route
nmcli -g GENERAL.CONNECTION,GENERAL.CON-UUID device show tablet0
tablet-monitor doctor
```

Se um perfil local antigo ainda for selecionado, nao apaga-lo indiscriminadamente.
Depois de conferir a identidade USB e com autorizacao para interromper somente
essa conexao, ative o perfil especifico:

```bash
nmcli connection up uuid 11d12ed0-4670-4b7e-b17b-906e443c46e8 ifname tablet0
```

Antes do primeiro `start`, confira `umbriel outputs`. A saida manual `tablet`
encontrada na analise sera recusada. Mova/salve as janelas e somente entao,
com confirmacao de que essa e a saida de teste, remova-a manualmente:

```bash
umbriel output-destroy tablet
```

Nao e necessario reiniciar o Umbriel ou o Noctalia.

## Comandos e AVNC

```bash
tablet-monitor help
tablet-monitor status
tablet-monitor doctor
tablet-monitor start
tablet-monitor stop
tablet-monitor restart
tablet-monitor toggle
```

No AVNC, adicionar uma conexao com o IPv4 exibido pela ferramenta e porta 5900
(ou a porta configurada). No modo padrao, sem usuario/senha. Com autenticacao
configurada, usar as credenciais locais e conferir a identidade/chave do servidor
antes de aceitar o primeiro acesso. Nao usar 127.0.0.1: nao estamos usando ADB.

`start` e idempotente quando ja ativo. `stop` sem estado nao altera monitores
ou outros servidores. Desconectar/alterar IP encerra a sessao: reconectar e usar
`start` novamente. Nao ha reconexao automatica neste MVP.

Os atalhos existentes do Umbriel para mover janela entre saidas continuam
inalterados (`Super+Ctrl+Shift+setas`). Verificar manualmente a tecla Super
depois de conectar e desconectar o AVNC.

## Diagnostico e falhas

- Sem USB: conferir cabo de dados e estado de carga. `doctor` mostra o VID/PID.
- `1782:4001`: MTP nao e RNDIS. Ativar ancoragem USB no Android.
- Sem IPv4: aguardar DHCP e conferir `nmcli device show tablet0`; nao fixar IP.
- Nome antigo `enp...`: modulo/regras ainda nao aplicados; reconectar apos ativar.
- Rota padrao USB/perfil incorreto: `start` recusa; usar o perfil declarativo.
- Saida `tablet` ja existente: nao sera adotada/destruida pelo comando.
- Porta ocupada: outro servidor e preservado; escolher outra porta declarativa
  ou encerrar manualmente apenas o processo que o usuario reconheca.
- `Address already in use` logo apos `stop`, sem listener em `ss -ltnp`:
  a primeira versao da checagem confundia TCP em TIME_WAIT com porta ocupada.
  Corrigido com SO_REUSEADDR, sem SO_REUSEPORT: servidores ativos continuam
  sendo recusados. Nao reiniciar o computador, matar processos indiscriminadamente
  ou trocar a porta para contornar esse caso.
- `unknown output: tablet` depois de `stop`: esperado, pois a ferramenta remove
  sua propria saida. No uso normal, basta `start` e `stop`, sem `output-destroy`.
- Outra tela a direita: a versao inicial recusava iniciar para evitar sobreposicao.
  A versao corrigida avanca ate uma area livre; nao mover/desligar o HDMI apenas
  para iniciar o tablet. Ver validacao multimonitor abaixo.
- Falha do WayVNC: consultar `$XDG_RUNTIME_DIR/tablet-monitor/last.log`.
- Estado residual apos SIGKILL: `stop`/`start` recuperam somente processos com
  identidade comprovada e saida da mesma sessao. No instante entre criacao de
  saida e gravacao de sua identidade, SIGKILL pode exigir limpeza manual;
  nunca adotar uma saida apenas pelo nome.

Enquanto ativo, ha um supervisor e um WayVNC. Inativo, nenhum deles permanece.
`state.json`, configuracao privada runtime e socket de controle sao removidos.
Os pequenos arquivos de lock ficam para evitar a corrida causada por apagar
locks abertos. `last.log` privado e mantido para diagnostico e desaparece no logout.
Nao ha `tablet-monitor.service` ou logs dedicados no journal nesta fase.

`doctor` e somente leitura. Regras efetivas de firewall requerem leitura
privilegiada e nunca sao marcadas como aprovadas somente porque o servico esta
ativo. Depois de autorizar a ativacao, conferir manualmente:

```bash
sudo iptables-save
ss -ltnp 'sport = :5900'
ip route
ip -6 route
```

Esperado: regra de entrada TCP 5900 restrita a `tablet0`; uma escuta no IPv4
USB, nenhuma escuta VNC em 0.0.0.0/::/IP Wi-Fi e nenhuma rota padrao USB.
No backend nftables, usar `sudo nft list ruleset` em vez de `iptables-save`.
Uma tentativa real pela rede Wi-Fi e pela rede USB ainda e necessaria para
validar isolamento ponta a ponta.

## Testes reproduziveis

Os testes Python rodam dentro do build do pacote (hook postCheck), alem do
ShellCheck e verificacao de sintaxe do wrapper. Nao dependem do tablet fisico.

```bash
nix build --no-link --no-write-lock-file \
  .#nixosConfigurations.PcDoPC.config.programs.tablet-monitor.package

nix eval --impure --json --expr \
  'import ./tests/test_tablet_monitor_module.nix {
    flake = builtins.getFlake (toString ./.);
  }'
```

O `nix flake check` existente avalia a configuracao NixOS; nao substitui os
testes funcionais e visuais. O lockfile nao e atualizado por esses comandos.

### Resultados efetivamente executados

Validacao final em 2026-12-11:

| Verificacao | Resultado |
|---|---|
| Build do pacote, Bash/ShellCheck e 45 testes Python | Aprovado, sem testes pulados no build |
| 15 verificacoes declarativas Nix | Aprovado |
| `nix flake check --no-write-lock-file` | Aprovado |
| `nixos-rebuild build --flake .#PcDoPC --no-write-lock-file` | Aprovado |
| Perfil gerado lido/normalizado pelo `nmcli --offline` real | Aprovado, prioridade 999 e protecoes preservadas |
| Firewall gerado | Inspecionado: TCP 5900 com `-i tablet0`, sem porta global |
| .link gerado | Inspecionado: VID/PID + driver, nome `tablet0` |
| `status` / `doctor` no hardware conectado | Reconheceram USB, driver, interface, IP e sessao; doctor retorna falha esperada por rede nova ainda nao ativa |
| `start` com saida manual existente | Recusou de forma segura, sem alterar a saida |
| `stop` sem estado proprio | Nao alterou a saida manual nem outros recursos |
| Comando `help` chamado pelo Fish | Aprovado |
| `git diff --check` | Aprovado |
| Inspecao dos novos arquivos/configuracao | Nenhuma credencial real adicionada ao Git/Store |
| `dry-activate` | Concluido posteriormente pelo usuario, log revisado; ver relatorio de impacto |
| `test`, `switch`, alteracao de rota pelo agente | Nao executados |
| AVNC / isolamento de rede / cursor / tecla Super / janelas reais com o novo supervisor | Pendentes de ativacao autorizada |

Os testes Python cobrem deteccao por sysfs e IP dinamico, ausencia de USB,
MTP/RNDIS, multiplas interfaces, geometria/escala/rotacao, colisao de monitor,
porta ocupada, locks, identidade real de processos e pidfd, recuperacao de orfao
sem matar outro processo, autenticacao/permissoes, falhas e limpeza.
O ciclo supervisor/WayVNC e simulado nos testes, nao e uma transmissao real.

O primeiro ensaio offline tambem revelou que prioridade 1000 e descartada pelo
NetworkManager; foi corrigida para 999 e ganhou teste de regressao com o parser
real. A avaliacao Nix isoladamente nao detectava esse problema.

Sistema final construido:
`/nix/store/i1n63bry8k2gh1pmbfmmlkil4hjskq39-nixos-system-PcDoPC-27.05.20261201.dirty`.
Nao foi ativado; `/run/current-system` permaneceu na geracao anterior.
O build emitia apenas um aviso preexistente de deprecacao de `texlive.combine`;
nao foi alterado por nao pertencer ao escopo.

Nenhuma regra ativa, perfil de rede, rota ou sessao grafica foi substituida.
A rota USB preferencial foi observada inicialmente; na verificacao posterior
ao dry-activate, o tablet estava em MTP, sem RNDIS, e o Wi-Fi era a rota padrao.
Isso nao foi efeito da simulacao: a correcao declarativa continua aguardando
ativacao autorizada. O monitor manual foi preservado.
Nao considerar o teste manual anterior com WayVNC como homologacao do novo supervisor.

### Correcao de reinicio imediato apos uso — 2026-12-11

O usuario aplicou temporariamente a geracao `i1n63bry...` com
`nixos-rebuild test`, confirmou o start e stop da ferramenta e relatou erro 98
no start seguinte. A inspecao encontrou supervisor/WayVNC encerrados e monitor
removido; o estado TCP transitorio original ja havia expirado.

Um teste com TCP real em loopback reproduziu TIME_WAIT e o mesmo erro de bind
na implementacao anterior, sem listener. A checagem de disponibilidade passou
a usar SO_REUSEADDR, alinhada ao comportamento de reabertura de servidores,
sem permitir compartilhamento de porta com SO_REUSEPORT.

Validacoes da correcao:

- Teste novo falhou com erro 98 antes da correcao e passou depois.
- 46 testes Python passaram no build; o caso de porta realmente ocupada cobre
  listener local/curinga e SO_REUSEADDR ligado/desligado.
- 15 verificacoes declarativas e `nix flake check` passaram.
- Build completo concluido:
  `/nix/store/yzj0cl3qqnnxllf8b61qhifpip95b3i1-nixos-system-PcDoPC-27.05.20261201.dirty`.
- Nenhuma nova ativacao, partida de WayVNC ou alteracao de monitor foi executada
  pelo agente. A geracao ativa continuou `i1n63bry...`, com a versao anterior.

Para experimentar a correcao sem trocar a geracao ativa:

```bash
cd /home/pcnaoliga/nixos-config
./result/sw/bin/tablet-monitor start
# Conectar pelo AVNC; em seguida:
./result/sw/bin/tablet-monitor stop
./result/sw/bin/tablet-monitor start
```

Usar o executavel do build tambem para parar. O comando global permanece antigo
ate uma nova ativacao autorizada. Repeticao no AVNC e verificacao visual do
ciclo corrigido ainda dependem do usuario. Nao executar automaticamente uma
nova ativacao `test`/`switch` apenas para disponibilizar a correcao.

### Posicionamento com HDMI conectado — 2026-12-11

O usuario encontrou a recusa `A direita de eDP-1 ja esta ocupada por HDMI-A-2`.
A configuracao ativa mantinha eDP-1 em 1920x1080/165 Hz na origem 0,0 e
HDMI-A-2 em 2560x1440/144 Hz na origem 1920,0. A protecao anterior impedia
sobreposicao, mas nao procurava outro espaco para uma terceira tela.

O posicionamento agora percorre os retangulos logicos da esquerda para a
direita e pula somente os que colidem com a tela proposta. Mantem as saidas
existentes intactas e calcula escala/rotacao de maneira consistente.
Sem HDMI, conserva 1920,0; nesse layout com Odyssey G5, calcula **4480,0**.

Validacao executada:

- Novos cenarios reproduziram a recusa antes da correcao e passaram depois.
- 53 testes Python passaram no build, incluindo ordem dos monitores, cadeias
  de colisao, espacos livres, saidas acima/abaixo/desativadas, escala e rotacao.
- 15 verificacoes declarativas, `nix flake check` e build completo passaram.
- Calculo somente leitura sobre as saidas reais retornou 4480,0, sem modificar
  o inventario. Evidencia em `/tmp/opencode/tablet-monitor-layout-review.json`.
- Build: `/nix/store/kqzr0h9fvkzhyz4ackmbdb3cjwgad6nv-nixos-system-PcDoPC-27.05.20261201.dirty`.
- Geracao ativa continuou `yzj0cl3q...`; nenhum test/switch ou comando de
  criacao/remocao de tela foi executado pelo agente.

Conectar o tablet, ativar ancoragem USB e testar sem alterar a geracao ativa:

```bash
cd /home/pcnaoliga/nixos-config
./result/sw/bin/tablet-monitor start
# Depois de testar pelo AVNC:
./result/sw/bin/tablet-monitor stop
```

O comando global continua com a politica anterior ate uma ativacao autorizada.
Nao foi realizado teste visual com AVNC nesta etapa: o tablet estava
desconectado na inspecao. O HDMI e a tela interna permaneceram nas posicoes,
resolucoes e frequencias originais.

### Confirmacao de uso — 2026-12-28

O usuario confirmou que a feature do tablet, incluindo os ajustes pendentes
desta branch, foi testada e aprovada. Os registros anteriores de build e de
teste ainda pendente descrevem cada etapa historica, nao o estado atual.
Esta organizacao do Git nao executou start/stop, rebuild ou alteracoes de
monitores/rede no sistema em uso. Automacao, servico e atalhos adicionais
continuam fora do escopo aprovado.

### Checklist historico de validacao com tablet fisico

- Aplicacao de .link apos reconexao em outra porta USB.
- Selecao do perfil DHCP, internet Wi-Fi e ausencia de DNS/rotas USB.
- Conexao AVNC e transmissao pela implementacao nova, cursor, FPS e tecla Super.
- Movimento e realocacao de janelas reais ao encerrar a saida.
- Retirada do cabo durante transmissao e reconexao com outro IP.
- Isolamento efetivo pelo firewall, inclusive tentativa pela interface Wi-Fi.
- Negociacao TLS/RSA-AES com a versao AVNC instalada.
- Logout/reinicio sem processos residuais.

## Rollback

Pare a ferramenta antes de desabilitar/remover o modulo:

```bash
tablet-monitor stop
```

Defina `programs.tablet-monitor.enable = false;`, construa, revise e aplique
somente apos autorizacao. Isso retira pacote, regra de firewall, .link e
declaracao do perfil. **NetworkManager pode manter o perfil em /run ate reiniciar**;
se for necessario remove-lo imediatamente, depois de desabilitar o modulo e com
autorizacao para desconectar somente essa rede:

```bash
nmcli connection delete uuid 11d12ed0-4670-4b7e-b17b-906e443c46e8
```

Nao excluir perfis Wi-Fi ou conexoes cabeadas antigas. Reconectar/reiniciar
restaura a nomeacao convencional quando o .link nao existir mais.
Se foi usado apenas `nixos-rebuild test`, um reboot volta a geracao persistente
anterior (desde que nao tenha havido `switch`/`boot` depois).
Depois de um `switch`, o rollback NixOS habitual e
`sudo nixos-rebuild switch --rollback` ou selecionar a geracao anterior no boot.
Ambos exigem salvar trabalho e autorizacao. Nao usar reset/checkout destrutivo
para desfazer o codigo: o checkout ja possuia trabalho local do usuario.

## Limitacoes e proximas fases

- Sem IP estavel homologado, toque remoto ou modificacao do Android.
- Supervisao ativa por consultas a cada segundo; nao ha daemon quando inativo.
- Nome .link pode colidir com uma interface `tablet0` ja existente; erro exige
  inspecao, nunca renomear outra interface automaticamente.
- VID/PID/driver nao distinguem dois tablets identicos; deteccao multipla falha.
- Monitor externo com mesmo nome nao e adotado; alteracao externa concorrente
  dos monitores nao pode ser serializada pelos locks privados da ferramenta.
- Retorno de janelas depende do hot-unplug do Umbriel, nao de fechar aplicativos.
- Servico systemd associado a `umbriel-session.target`, journal, atalho livre,
  plugin/acao Noctalia e automacao opcional por eventos ficam para fases 4–6,
  somente depois de validar o nucleo no hardware.

Sugestoes de commits (nenhum commit, push ou merge realizado automaticamente):

1. `feat(tablet-monitor): add declarative module and USB-only network profile`
2. `feat(tablet-monitor): manage virtual display and owned WayVNC lifecycle`
3. `test(tablet-monitor): cover detection security and failure cleanup`
4. `docs(tablet-monitor): document activation AVNC and rollback`

Selecionar somente os hunks/arquivos da ferramenta; nao incluir alteracoes locais
preexistentes, em especial as que ja estavam staged antes desta branch.
