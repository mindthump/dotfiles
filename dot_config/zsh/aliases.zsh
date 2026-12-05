# Personal aliases and functions, portable (macOS, Linux, containers).
# Sourced by ~/.zshrc after vi mode is set up. OS- and machine-specific ones
# stay in the ~/.zshrc template; docker/kubectl ones live in k8s.zsh.

# --- ls / grep / help shortcuts
alias l='ls -lFh'
alias la='ls -lAFh'
alias ll='ls -l'
alias grep='grep --color'
alias help=man

# --- Esc Esc: toggle `sudo ` at the start of the line (empty line: previous command).

sudo-command-line() {
  [[ -z $BUFFER ]] && zle up-history
  if [[ $BUFFER == sudo\ * ]]; then
    BUFFER=${BUFFER#sudo }
    (( CURSOR = CURSOR > 5 ? CURSOR - 5 : 0 ))
  else
    BUFFER="sudo $BUFFER"
    (( CURSOR += 5 ))
  fi
}
zle -N sudo-command-line
bindkey -M viins '\e\e' sudo-command-line
bindkey -M vicmd '\e\e' sudo-command-line
bindkey -M emacs '\e\e' sudo-command-line

# --- Mine
alias lll="eza -l --icons --no-user --tree --level 2 --color always | less"
alias lal="eza -al --icons --no-user --tree --level 2 --color always | less"
alias ydl="youtube-dl --no-check-certificate --ignore-errors"
alias now="date -u +%Y%m%d_%H%M%SZ"
alias -g B='| bat'
alias -g Bj='| bat -l json'
alias -g By='| bat -l yaml'
alias h=history
# Add datetimestamp to history, for reference
alias dts='history -s $(echo -n "### "; date)'

agc ()
{
  command ag --color "$@" | less -S
}

# lazygit that cd's to the repo you were in when you quit
lg()
{
    export LAZYGIT_NEW_DIR_FILE="${HOME}/.lazygit/newdir"

    lazygit "$@"

    if [ -f "$LAZYGIT_NEW_DIR_FILE" ]; then
            cd "$(cat "$LAZYGIT_NEW_DIR_FILE")"
            rm -f "$LAZYGIT_NEW_DIR_FILE" > /dev/null
    fi
}
alias lgdot='tmux new-window -n DOT lazygit -p "$(chezmoi source-path)"'

# File managers that cd to the last directory on exit
# lf: same as lf's own lfcd.sh (/opt/local/share/lf/lfcd.sh on MacPorts)
lfcd () {
    # `command` is needed in case `lfcd` is aliased to `lf`
    cd "$(command lf -print-last-dir "$@")"
}
(( $+commands[lf] )) && alias lf=lfcd
# mc: mc's own wrapper; its path differs per OS / package manager
for _w in /opt/local/libexec/mc/mc-wrapper.sh /opt/homebrew/opt/midnight-commander/libexec/mc/mc-wrapper.sh \
          /usr/local/opt/midnight-commander/libexec/mc/mc-wrapper.sh \
          /usr/lib/mc/mc-wrapper.sh /usr/libexec/mc/mc-wrapper.sh /usr/share/mc/bin/mc-wrapper.sh; do
  [[ -r $_w ]] && { alias mc=". $_w"; break; }
done
unset _w
