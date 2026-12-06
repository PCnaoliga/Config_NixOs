# Uma vez por janela/aba Kitty; nao repetir em Fish aninhado ou via SSH.
if status is-interactive; and test -t 1; and set -q KITTY_PID KITTY_WINDOW_ID; and not set -q SSH_CONNECTION; and not set -q SSH_TTY
    set -l kitty_window "$KITTY_PID:$KITTY_WINDOW_ID"
    if not set -q __pc_fastfetch_kitty_window; or test "$__pc_fastfetch_kitty_window" != "$kitty_window"
        set -gx __pc_fastfetch_kitty_window "$kitty_window"
        fastfetch
    end
end
