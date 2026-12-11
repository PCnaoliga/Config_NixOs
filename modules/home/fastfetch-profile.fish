# O Fish chama esta funcao tanto manualmente quanto pelo hook de abertura.
# Saidas redirecionadas, SSH e outros terminais preservam o Fastfetch original.
if not status is-interactive; or not test -t 1; or not set -q KITTY_PID KITTY_WINDOW_ID; or set -q SSH_CONNECTION; or set -q SSH_TTY
    command fastfetch $argv
    return $status
end

# Opcoes explicitas do usuario prevalecem sobre a selecao automatica.
for arg in $argv
    switch "$arg"
        case --logo '--logo=*' --logo-type '--logo-type=*' -l '-l?*' --config '--config=*' -c '-c?*' --format '--format=*' -j --json '--help*' -h --version -v '--list*' '--gen-config*'
            command fastfetch $argv
            return $status
    end
end

# Nao deixar a abertura do terminal presa se o Noctalia estiver indisponivel.
set -l scheme (command timeout --kill-after=0.2s 1s noctalia msg color-scheme-get 2>/dev/null)
if test $status -ne 0; or test (count $scheme) -ne 1
    command fastfetch $argv
    return $status
end

set -l image
switch "$scheme"
    case 'custom MonochromeChic' 'custom MonochromeChic-Alt'
        set image Finn_outros.jpeg
    case 'custom BlueLagoon' 'custom BlueLagoon-Alt'
        set image Linux_oceam
    case 'custom SunnyBeachDay' 'custom SunnyBeachDay-Alt'
        set image Okarum_sol
    case 'custom ForestHarmony' 'custom ForestHarmony-Alt'
        set image OTGW_florest
    case 'custom Nord-PC' 'custom Nord-PC-Alt' 'builtin Nord'
        set image Pinguin_nord.jpeg
    case 'custom MagicalNightSky' 'custom MagicalNightSky-Alt'
        set image 'Punpun Onodera_lilas.jpeg'
    case 'custom DarkCrimson' 'custom DarkCrimson-Alt'
        set image Snoopy_dark.jpeg
    case '*'
        command fastfetch $argv
        return $status
end

set -l source "$HOME/Imagens/fotosTerminal/$image"
if not test -f "$source"; or not test -r "$source"
    command fastfetch $argv
    return $status
end

# O protocolo Kitty do Fastfetch aceita os JPEGs, inclusive sem extensao.
# Dimensoes, espacamento, modulos e cores continuam no config.jsonc existente.
command fastfetch --logo-type kitty --logo "$source" $argv
return $status
