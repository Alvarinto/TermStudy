# ── TermStudy · fish ───────────────────────────────────────────────────
# Colores con nombres ANSI para que sigan a la paleta clara u oscura.

set -g fish_greeting
set -gx EDITOR nano
set -gx BAT_THEME ansi

# ts-shell arranca fish con las carpetas XDG de TermStudy (config, historial
# y variables quedan dentro del Estudio). Lo que se lance desde aquí recibe
# las del usuario, guardadas en TS_USUARIO_* («-» = no estaba definida).
for v in XDG_CACHE_HOME XDG_STATE_HOME XDG_CONFIG_HOME XDG_DATA_HOME
    set -l g TS_USUARIO_$v
    if set -q $g
        if test "$$g" = -
            set -e $v
        else
            set -gx $v $$g
        end
    end
end

# Los programas del Estudio primero; ~/.local/bin (claude…) al final.
fish_add_path -g -a ~/.local/bin
set -q TERMSTUDY; or set -gx TERMSTUDY ~/.local/share/termstudy
fish_add_path -g -m $TERMSTUDY/bin

if status is-interactive
    set -g fish_color_command yellow --bold
    set -g fish_color_keyword yellow
    set -g fish_color_param normal
    set -g fish_color_quote green
    set -g fish_color_redirection cyan
    set -g fish_color_operator cyan
    set -g fish_color_end magenta
    set -g fish_color_error red --bold
    set -g fish_color_comment brblack
    set -g fish_color_autosuggestion brblack
    set -g fish_color_valid_path --underline
    set -g fish_color_search_match --background=brblack
    set -g fish_pager_color_prefix yellow --bold
    set -g fish_pager_color_completion normal
    set -g fish_pager_color_description brblack
    set -g fish_pager_color_selected_background --background=brblack

    if command -q starship
        starship init fish | source
    end

    # Saludo (función bienvenida, del perfil), salvo en paneles que lo desactivan.
    if not set -q TS_SIN_BIENVENIDA
        bienvenida
    end
end
