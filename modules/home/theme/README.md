# Paletas e wallpapers

**Associacao atual dos favoritos:** os 280 wallpapers do Super+P usam as
paletas com sufixo `-Alt`. As sete originais continuam instaladas para
comparacao manual. As secoes de cores abaixo documentam tambem essas bases
originais; seus comandos manuais nao alteram a associacao salva nos favoritos.

## Nord-PC - Nord Polar Night

`Nord-PC.json` define o Nord fixo. Os fundos e superficies usam os quatro
tons oficiais Polar Night, ja presentes na paleta e preservados neste ajuste:

| Cor | Papel |
|---|---|
| `#2E3440` | Fundo do shell e terminal (nord0) |
| `#3B4252` | Cards e superficies (nord1) |
| `#434C5E` | Hover e selecao (nord2) |
| `#4C566A` | Bordas e divisores (nord3) |

Textos Snow Storm, destaques Frost e cores funcionais Aurora completam o
Nord; nao se usa extracao de cores da imagem. O nome `Nord-PC` e mantido para
nao quebrar selecoes existentes.

`nord.nix` disponibiliza a paleta e associa os 31 arquivos de
`nord-wallpapers.json` a favoritos com modo dark e paleta Nord-PC, no mesmo
padrao dos outros perfis. A lista inclui o arquivo oculto `.jpg`, preservado
com seu nome original; nao houve renomeacao ou alteracao de imagens.

Depois do rebuild, Super+P abre o seletor. Escolher um favorito de `Nord/`
aplica a imagem e a paleta Polar Night. Para selecionar somente as cores:

```bash
noctalia msg theme-mode-set dark
noctalia msg config-set theme.shell_mode follow
noctalia msg config-set theme.pure_black_dark false
noctalia msg color-scheme-set custom Nord-PC
```

## Dark Minimal - detalhes bordo (identificador DarkCrimson)

`DarkCrimson.json` agora define um dark minimal com fundos e superficies
neutros. O bordo original fica nos destaques, em vez de tingir toda a interface:

| Cor | Papel |
|---|---|
| `#720926` | Destaque principal bordo, preservado da referencia |
| `#5F0720` | Destaque secundario vinho |
| `#390413` | Selecao discreta do terminal |
| `#0A0A0A` | Fundo neutro quase preto do shell |
| `#141414` | Cards e superficies em cinza escuro |
| `#242424` | Hover neutro |
| `#2C2C2C` | Bordas inativas e divisores neutros |
| `#080808` | Fundo neutro do terminal |
| `#E6E6E6` | Texto principal e cursor sem tonalidade rosada |
| `#A0A0A0` | Texto secundario cinza |
| `#000000` | Sombras |

As cores ANSI continuam distintas, mas menos saturadas, para manter o
significado de erros, avisos e diffs. O cursor passa a cinza claro.
Os tons vinho sao deliberadamente escuros; links e icones que um widget
desenhe diretamente em `primary` sobre fundo escuro podem exigir ajuste
visual de contraste. Nao foi alterada globalmente a cor dos widgets nem
foram habilitados templates novos. Alguns papeis intermediarios e
containers de destaque sao derivados pelo Noctalia e podem manter tintas bordo.

O grupo da paleta passa a se chamar `Dark Minimal`, mas arquivo, identificador
`DarkCrimson` e associacoes de wallpapers continuam iguais por compatibilidade.

`dark-crimson.nix` disponibiliza a paleta e associa os arquivos listados em
`dark-wallpapers.json` a favoritos nativos com modo dark e paleta DarkCrimson.
As imagens permanecem em `~/Imagens/Wallpapers/Dark/`, fora do Nix Store.
Nao se faz varredura de diretorios pessoais durante a avaliacao do Flake.
Ao adicionar ou remover imagens, atualizar a lista e reaplicar a configuracao.

Depois do rebuild, Super+P abre o painel de wallpapers. Selecionar um dos
favoritos Dark aplica a imagem e a paleta; isso nao muda a geometria da barra
nem habilita templates novos. O Kitty usa a integracao ja existente.

O modulo nao seleciona automaticamente uma imagem nem muda o tema ativo.
Para selecionar somente a paleta manualmente:

```bash
noctalia msg theme-mode-set dark
noctalia msg config-set theme.shell_mode follow
noctalia msg config-set theme.pure_black_dark false
noctalia msg color-scheme-set custom DarkCrimson
```

Manter `pure_black_dark = false` preserva a rampa de fundos em vez de
substitui-la por preto absoluto.

Para retornar a paleta Nord-PC sem alterar o wallpaper:

```bash
noctalia msg color-scheme-set custom Nord-PC
```

## Floresta - Forest Harmony

`ForestHarmony.json` define uma paleta fixa para `Vibrant/Floresta/`.
A imagem de referencia nao contem codigos hexadecimais; as cinco cores
abaixo sao aproximacoes visuais, nao valores medidos do arquivo original.

| Cor | Papel |
|---|---|
| `#0D1F21` | Fundo verde quase preto do shell e terminal |
| `#253F28` | Superficies e cards em verde floresta |
| `#3E5335` | Bordas, hover e selecao verde musgo |
| `#72752F` | Destaque secundario oliva |
| `#B58B59` | Destaque principal ocre/areia |

Texto claro quente, verde claro complementar e cores funcionais de erro/ANSI
completam a paleta. A paleta permanece fixa ao trocar de imagem; nao usa
extracao automatica nem altera as outras pastas de Vibrant.

`floresta.nix` associa os 38 arquivos de `floresta-wallpapers.json` a
favoritos com modo dark e paleta ForestHarmony. A lista declarativa e
combinada com os favoritos Dark Crimson.

Depois de aplicar o rebuild, usar Super+P e selecionar um favorito dentro
de `Vibrant/Floresta/`. Para selecionar apenas a paleta:

```bash
noctalia msg theme-mode-set dark
noctalia msg config-set theme.shell_mode follow
noctalia msg config-set theme.pure_black_dark false
noctalia msg color-scheme-set custom ForestHarmony
```

## Lilas - Magical Night Sky

`MagicalNightSky.json` define uma paleta fixa para `Vibrant/Lilas/`.
Os quatro tons da imagem de referencia nao trazem codigos hexadecimais;
os valores abaixo sao aproximacoes visuais, nao cores medidas do original.

| Cor | Papel |
|---|---|
| `#CBA6F5` | Destaque principal lavanda claro |
| `#9B86D1` | Destaque secundario lilas |
| `#5A2C80` | Bordas, hover e selecao violeta |
| `#230D32` | Fundo ameixa escuro do shell e terminal |

Cards usam `#321546`, um tom intermediario complementar, para manter a
hierarquia das superficies sem clarear demais os menus. Texto claro, rosa
complementar e cores funcionais de erro/ANSI completam a paleta.

`lilas.nix` associa os 25 arquivos de `lilas-wallpapers.json` a favoritos
com modo dark e paleta MagicalNightSky. Nord, Dark Crimson e Floresta nao
sao modificados; a paleta permanece fixa ao trocar de imagem na pasta Lilas.

Depois do rebuild, Super+P abre o seletor. Escolher um favorito de
`Vibrant/Lilas/` aplica a imagem e a paleta. Para selecionar so as cores:

```bash
noctalia msg theme-mode-set dark
noctalia msg config-set theme.shell_mode follow
noctalia msg config-set theme.pure_black_dark false
noctalia msg color-scheme-set custom MagicalNightSky
```

## Oceano - Blue Lagoon

`BlueLagoon.json` define uma paleta fixa para `Vibrant/Oceano/`.
A referencia nao informa codigos hexadecimais; os cinco tons abaixo
sao aproximacoes visuais, nao valores medidos do arquivo original.

| Cor | Papel |
|---|---|
| `#00A6F5` | Destaque principal azul vivo |
| `#0783C4` | Destaque secundario azul |
| `#00658F` | Bordas, hover e selecao azul petroleo |
| `#03354E` | Cards e superficies azul profundo |
| `#061A23` | Fundo azul quase preto do shell e terminal |

Texto claro frio, ciano complementar e cores funcionais de erro/ANSI
completam a paleta. O texto sobre o destaque secundario e preto para
manter contraste; usar texto branco nessa cor nao atingiria 4.5:1.

`oceano.nix` associa os 74 arquivos de `oceano-wallpapers.json` a favoritos
com modo dark e paleta BlueLagoon. A lista e combinada com os outros perfis.
Nao ha extracao automatica de cores: a identidade azul permanece fixa.

Depois do rebuild, Super+P abre o seletor. Escolher um favorito de
`Vibrant/Oceano/` aplica a imagem e a paleta. Para selecionar so as cores:

```bash
noctalia msg theme-mode-set dark
noctalia msg config-set theme.shell_mode follow
noctalia msg config-set theme.pure_black_dark false
noctalia msg color-scheme-set custom BlueLagoon
```

## Por do sol - Sunny Beach Day

`SunnyBeachDay.json` define uma paleta fixa para `Vibrant/Por-do-sol/`.
Como a imagem nao informa codigos hexadecimais, os cinco tons abaixo
sao uma aproximacao da referencia Sunny Beach Day.

| Cor | Papel |
|---|---|
| `#264653` | Cards e superficies em azul petroleo |
| `#2A9D8F` | Destaque complementar turquesa e selecao do terminal |
| `#E9C46A` | Destaque secundario amarelo areia |
| `#F4A261` | Destaque principal laranja |
| `#E76F51` | Coral para erros e vermelho ANSI |

O fundo `#142B33` e um derivado mais escuro do petroleo da referencia,
preservando o modo dark. Bordas e hover usam `#37606D`. Texto claro quente
e cores funcionais ANSI completam a paleta. Sobre os destaques coloridos
usa-se texto escuro para manter contraste.

`por-do-sol.nix` associa os 38 arquivos de `por-do-sol-wallpapers.json`
a favoritos com modo dark e paleta SunnyBeachDay. A lista e combinada
com os outros perfis, sem extracao automatica de cores ou alteracao de imagens.

Depois do rebuild, Super+P abre o seletor. Escolher um favorito de
`Vibrant/Por-do-sol/` aplica a imagem e a paleta. Para selecionar so as cores:

```bash
noctalia msg theme-mode-set dark
noctalia msg config-set theme.shell_mode follow
noctalia msg config-set theme.pure_black_dark false
noctalia msg color-scheme-set custom SunnyBeachDay
```

## Outros - Monochrome Chic

`MonochromeChic.json` define uma paleta fixa para `Vibrant/Outros/`.
A referencia nao informa codigos hexadecimais; os cinco tons abaixo
sao aproximacoes visuais, nao valores medidos do arquivo original.

| Cor | Papel |
|---|---|
| `#484548` | Cards e superficies cinza carvao |
| `#2D242F` | Fundo ameixa quase preto do shell e terminal |
| `#E1DFD0` | Destaque principal creme e selecao do terminal |
| `#544D55` | Bordas e hover em cinza violeta |
| `#F2F1EB` | Texto claro e destaque secundario marfim |

A interface usa tons neutros. Erros e cores ANSI recebem complementos
suaves para preservar diferencas de significado em avisos, diffs e comandos.
Nao se reduz toda a paleta do terminal a cinza.

`outros.nix` associa os 19 arquivos de `outros-wallpapers.json` a favoritos
com modo dark e paleta MonochromeChic. A lista e combinada com os outros
perfis, sem extracao automatica de cores nem alteracao das imagens.

Depois do rebuild, Super+P abre o seletor. Escolher um favorito de
`Vibrant/Outros/` aplica a imagem e a paleta. Para selecionar so as cores:

```bash
noctalia msg theme-mode-set dark
noctalia msg config-set theme.shell_mode follow
noctalia msg config-set theme.pure_black_dark false
noctalia msg color-scheme-set custom MonochromeChic
```

## Alternativas inspiradas em temas de editor

`alternatives.nix` registra sete paletas adicionais com sufixo `-Alt`.
Os JSONs originais sao preservados. Por solicitacao do usuario, os sete
modulos de wallpapers associam agora os mesmos 280 favoritos as alternativas,
sem duplicar ou trocar os caminhos das imagens. `alternatives.nix` apenas
registra as paletas; nao seleciona uma paleta ativa durante o rebuild.

| Alternativa | Referencia e identidade preservada | Fundo | Destaque |
|---|---|---|---|
| `Nord-PC-Alt` | Nord suave, cinza-azulado e gelo | `#29313D` | `#8FBFCB` |
| `DarkCrimson-Alt` | Noirbuddy, neutros e bordo mais visivel | `#101012` | `#A34862` |
| `ForestHarmony-Alt` | Everforest, verde musgo com areia | `#1C2B27` | `#B7A16C` |
| `MagicalNightSky-Alt` | Mocha/lavanda, preservando fundo ameixa | `#241B35` | `#C7A6E8` |
| `BlueLagoon-Alt` | Nightfox, azul petroleo e ciano suave | `#102635` | `#65B7DE` |
| `SunnyBeachDay-Alt` | Gruvbox Material, laranja/areia sobre petroleo | `#1C3032` | `#DFA16A` |
| `MonochromeChic-Alt` | Zenwritten, carvao e creme quase neutros | `#29272D` | `#D5D0BB` |

Sao adaptacoes locais, nao copias exatas dos temas. As alternativas mantem
as familias cromaticas anteriores, reduzem saturacao de alguns destaques
e suavizam textos. Cor de erro, verde de adicoes e amarelo de avisos continuam
distinguiveis. Texto principal tem contraste de pelo menos 7:1 no fundo;
pares texto/fundo declarados e cores ANSI de texto, pelo menos 4.5:1.
O destaque bordo tem pelo menos 3:1 no fundo para controles/icones; para
texto pequeno, os renderers do Obsidian/Neovim ajustam o contraste.

Depois de ativar a geracao atual, escolher uma alternativa nas paletas
personalizadas do Noctalia, ou testar so as cores sem trocar o wallpaper:

```bash
noctalia msg color-scheme-set custom ForestHarmony-Alt
```

Para comparar com a versao original:

```bash
noctalia msg color-scheme-set custom ForestHarmony
```

Escolher novamente um wallpaper favorito no Super+P aplica a alternativa
da sua familia. As preferencias locais foram conciliadas com a configuracao
declarativa, preservando todos os caminhos e demais atributos dos favoritos.
As originais continuam selecionaveis manualmente para comparar; escolher
outro favorito volta a aplicar a alternativa salva nele.

Kitty e bordas consomem os tokens normalmente. O Obsidian recebe os tokens
alternativos no renderer existente. Firefox e Fastfetch usam as mesmas fotos
da familia original; os mapeamentos foram estendidos aos novos identificadores.
O acabamento do Neovim tambem reconhece os sete fundos alternativos.
Reabrir Firefox e Neovim uma vez depois de ativar esta versao para carregar
os novos seletores e mapeamentos; trocas posteriores continuam ao vivo.

## Borda da janela em foco

`window-borders.nix` integra o Umbriel por um modelo proprio chamado
`umbriel-borders-home-manager`. O arquivo `umbriel-borders.toml` gera somente
`colors.border.focused`, usando a cor `primary` da paleta ativa com opacidade
total (`#RRGGBBAA`), com uma excecao: no `DarkCrimson-Alt`, a borda usa
o bordo original `#720926FF` em vez do destaque suavizado `#A34862`.
O filtro do template reconhece esse destaque, sem alterar o JSON da paleta,
as bordas inativas, a espessura ou as outras treze paletas.

| Perfil | Borda em foco |
|---|---|
| Nord-PC | `#88C0D0` |
| Dark Minimal / DarkCrimson | `#720926` |
| Dark Minimal alternativo / DarkCrimson-Alt | `#720926` (excecao) |
| Floresta / ForestHarmony | `#B58B59` |
| Lilas / MagicalNightSky | `#CBA6F5` |
| Oceano / BlueLagoon | `#00A6F5` |
| Por do sol / SunnyBeachDay | `#F4A261` |
| Outros / MonochromeChic | `#E1DFD0` |

O Noctalia escreve `~/.config/umbriel/noctalia-borders.toml`, fora do Store.
O Home Manager declara apenas o include opcional no `config.toml`. Arquivos
opcionais ausentes sao permitidos e o Umbriel observa sua criacao.
O post-hook recarrega a configuracao, sem reiniciar o compositor ou fechar
janelas. Espessura das bordas, cores inativas/externas, sombras, titulos,
layouts e atalhos nao sao alterados.

Nao habilitar tambem o template builtin `umbriel`: ele altera outros
elementos e seu hook tenta editar `config.toml`, gerenciado pelo Home Manager.
Overrides manuais de `colors.border.focused` feitos com `umbriel config set`
prevalecem sobre os arquivos, inclusive apos reloads; nao sao apagados pela
integracao. Se voce criou um override e quer voltar ao tema, pode remove-lo
explicitamente com `umbriel config unset colors.border.focused`.

`tests/test_window_border_theme.py` renderiza as sete paletas com o Noctalia,
confere que apenas a borda em foco e definida e valida os includes com o
Umbriel, inclusive quando o arquivo opcional ainda nao existe.

## Obsidian - CSS proprio e discreto

`obsidian-palette.nix` registra o modelo de usuario `obsidian-cofre-pc`.
Ele nao reutiliza o CSS comunitario do Noctalia: `obsidian-colors.json`
recebe as cores e `render-obsidian-css.py` gera um snippet proprio para
`~/Documentos/Obsidian/CofreObsidian/.obsidian/snippets/pc-paletas.css`.
Nenhum outro cofre e procurado ou modificado.

O desenho e comum aos sete perfis: fundos levemente neutralizados,
paineis discretos, titulos na cor do texto, selecao suave e detalhes da
paleta. O destaque principal original e preservado nos controles, mas
links, icones e textos recebem clareamento quando necessario para
contraste minimo de 4.5:1; texto principal usa pelo menos 7:1 nos fundos
gerados. Cores de codigo e avisos continuam distinguiveis.

O snippet so define variaveis de cor em `body.theme-dark`, incluindo
compatibilidade com as variaveis do Another Nord. Nao modifica fontes,
tamanho de texto, espacamentos, plugins, tema base ou conteudo das notas.
No modo claro, o tema base continua responsavel pelas cores.

Os tokens intermediarios ficam em
`~/.local/state/noctalia/obsidian-pc/colors.json`. O hook escreve o CSS de
forma atomica e idempotente, sem reescrever `appearance.json` em cada troca.
Esse arquivo e o snippet permanecem fora do Store. O renderer recusa
sobrescrever CSS que nao tenha sua marca de geracao e recusa links simbolicos.

Ativar `pc-paletas` em Aparencia / Fragmentos CSS do cofre. Manter o snippet
`noctalia` e o modelo comunitario `obsidian` desativados para evitar
sobreposicoes e reativacao automatica do CSS antigo. O arquivo antigo nao
precisa ser apagado. Preferencias anteriores ficam em backups locais fora
do cofre, em `~/.local/state/noctalia/backups/`.

Depois de aplicar o rebuild e recarregar a configuracao do Noctalia,
selecionar outro wallpaper favorito atualiza o snippet. Obsidian normalmente
recarrega snippets automaticamente; conferir o resultado na interface.
Se nao aparecer, alternar o snippet pc-paletas nas configuracoes do Obsidian.
O snippet nao recolore imagens ou desenhos existentes do Excalidraw.

`tests/test_obsidian_colors.py` verifica as sete paletas, contraste,
ausencia de alteracoes de tipografia/layout, pipeline nativo de templates,
idempotencia e protecao de arquivos existentes.

## Firefox - cores visiveis e pagina inicial

`firefox-palette.nix` registra `firefox-pc`, uma alternativa ao modelo
comunitario `pywalfox`. Os dois escrevem `~/.cache/wal/colors.json`; habilitar
somente `firefox-pc`. A extensao Pywalfox e o host nativo do Noctalia continuam
responsaveis pela atualizacao ao vivo. Nao instalar outro daemon Pywalfox.

O modelo usa `surface_container` como base, para evidenciar a familia de
cores. O CSS escurece essa base, destaca a aba selecionada com uma faixa
colorida, colore barras/bordas e aplica gradientes na pagina inicial e nova
aba. Os destaques sao suavemente clareados para tornar visivel inclusive o
bordo do Dark Minimal. Textos continuam claros, sem mudar fontes ou layout.

O CSS nao grava cores fixas por perfil: consome as variaveis nativas
atualizadas por `browser.theme.update` do Pywalfox. A pagina inicial usa
as variaveis `--newtab-*` e `--lwt-sidebar-highlight-background-color`
expostas pelo `contentTheme.js` do Firefox. Assim, depois de carregar o CSS
na primeira reinicializacao, trocar a paleta nao exige reiniciar o Firefox.

O instalador atende somente ao perfil existente
`~/.config/mozilla/firefox/tp4id15p.default`. Copia dois arquivos CSS editaveis,
acrescenta imports a `chrome/userChrome.css` e `chrome/userContent.css` e
habilita `toolkit.legacyUserProfileCustomizations.stylesheets` em `user.js`.
Preserva o restante desses arquivos e nao altera `prefs.js`, extensoes,
contas, favoritos, pagina inicial configurada ou notas. Backups e lista de
arquivos criados ficam em `~/.local/state/noctalia/backups/firefox-css-*`.

Desativar manualmente **Adaptive Tab Bar Colour** no Firefox: essa extensao
tambem chama a API de temas e pode substituir as cores do Pywalfox. Manter o
Pywalfox no modo **Dark** para os sete perfis; usar **Fetch** se necessario.
Nao habilitar os geradores CSS opcionais do proprio Pywalfox, pois esta
integracao ja fornece o CSS.

`userContent.css` so atua em `about:home` e `about:newtab`; nao recolore
sites, nao substitui uma pagina inicial externa e nao altera o Dark Reader.
Mudancas futuras no desenho do CSS precisam de reinicio; trocas de cores,
nao. Testes cobrem as sete paletas, contraste dos fundos principais,
escopo, imports, backups, preservacao e pipeline nativo do Noctalia.

### Fotos por paleta

As fotos originais ficam em `~/Imagens/fotosFireFox`, sem renomear ou
copiar para o Nix Store:

| Paleta | Foto |
|---|---|
| Nord-PC | `Nordjpg` |
| DarkCrimson / Dark Minimal | `Dark.jpeg` |
| ForestHarmony | `Florestjpg` |
| MagicalNightSky | `lilasjpg` |
| BlueLagoon | `Oceam.jpg` |
| SunnyBeachDay | `PorDoSol.jpg` |
| MonochromeChic | `outrosjpg` |

Todos os sete arquivos sao JPEG, inclusive os sem extensao. O instalador
cria apenas `chrome/pc-fotos`, um link para essa pasta pessoal, e acrescenta
o import de `pc-paleta-photos.css` a `userContent.css`. Recusa substituir
links/pastas pessoais que ja ocupem esse nome.

O `contentTheme.js` do Firefox escreve `--newtab-background-color` no
atributo `style` da raiz como `rgb(r, g, b)`. O CSS identifica os sete
valores originais e suas alternativas de `surface_container` recebidos pelo Pywalfox e seleciona uma URL
distinta para cada foto. Isso troca a imagem junto com o tema, inclusive
em uma nova aba ja aberta, sem reescrever CSS ou substituir o mesmo
arquivo de imagem em cache. Se um `surface_container` mudar nas paletas,
atualizar o seletor correspondente; o teste de mapeamento detecta desvios.

A foto preenche a pagina com `cover` e posicao `center 40%`, podendo cortar
as bordas conforme a proporcao da janela. Uma camada preta de 40%, os
gradientes da paleta, campos/cartoes opacos e sombra dos textos mantem a
interface utilizavel. Para ajustar o enquadramento ou a intensidade, editar
`--pc-photo-position` e `--pc-photo-shade` em `pc-paleta-photos.css`; desenho
e CSS novo requerem reiniciar uma vez.

Selecionar um favorito pelo Super+P atualiza cores/foto; trocar so o wallpaper
fora do painel nao garante a aplicacao da paleta. A selecao ao vivo das sete
fotos foi conferida em um perfil temporario isolado do Firefox, sem alterar
o perfil pessoal durante esse teste.

**Persistencia apos reiniciar:** o servico do Home Manager executa o
instalador da geracao NixOS ativa em cada boot. Instalar CSS manualmente ou
executar somente `nix build` nao atualiza essa geracao. Se ela for anterior
ao suporte a fotos, restaurara o CSS antigo (so gradientes), embora os
originais e o link `pc-fotos` continuem presentes. Ativar a configuracao atual:

```bash
sudo nixos-rebuild switch --flake /home/pcnaoliga/nixos-config#PcDoPC
```

Em seguida, fechar completamente e reabrir o Firefox para carregar o CSS.
No diagnostico de 2026-12-06, o log de `home-manager-pcnaoliga.service`
confirmou essa restauracao no boot; o CSS atualizado foi reposto com backup.
Nao e necessario reinstalar extensoes, recriar perfis ou modificar as fotos.

## Favoritos locais e precedencia

Favoritos criados/editados pela interface podem gravar uma lista em
`~/.local/state/noctalia/settings.toml`, que tem precedencia sobre a lista
declarativa. Nao apagar essa lista automaticamente: conciliar os favoritos
locais ao adicionar um perfil, preservando entradas e preferencias existentes
e salvando antes uma copia em `~/.local/state/noctalia/backups/`.
Uma selecao via CLI `wallpaper-set`
ou por rotacao nao equivale a clicar num favorito e nao deve ser usada como
garantia de troca de perfil.
