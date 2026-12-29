# dotfiles

My shell and editor setup, managed by [chezmoi](https://www.chezmoi.io/).
One source works on macOS (Intel and Apple Silicon), Linux hosts and VMs, and containers.

## Set up a new machine or container

```sh
sh -c "$(curl -fsLS get.chezmoi.io)" -- -b ~/.local/bin init --apply mindthump/dotfiles
```

This installs chezmoi into `~/.local/bin`, clones this repo to `~/.local/share/chezmoi`,
and writes the files into `$HOME`. It asks no questions, so it also runs unattended in
a Dockerfile or a pod. Antidote (the zsh plugin manager) is cloned on first apply; zsh
plugins download on the first shell start.

Needs `git` and `curl`. Everything else (starship, atuin, fzf, lf, mc, nvim) is optional:
a missing tool is skipped.

## What adapts per machine

Worked out at `chezmoi init` in `.chezmoi.toml.tmpl`:

| Flag | Default | Turns on |
|---|---|---|
| `container` | detected (`/.dockerenv`, `$container`, k8s env) | minimal setup |
| `k8s` | macOS (except the Air), or `kubectl` present; never in containers | docker/kubectl aliases, krew PATH |
| `gui` | macOS, not a container | neovide and gvim config |
| `byobu` | not a container | byobu config and auto-start |
| `nvim` | not a container, or `nvim` present | Neovim config |

Override any flag at init time, e.g. `DOTFILES_K8S=true chezmoi init --apply mindthump/dotfiles`.
OS and hostname differences live in templates (`dot_zshrc.tmpl`, `.chezmoiignore`).
The Macs are matched by hostname (`MacBook-Pro`, `MacBook-Air`), so set the name before `chezmoi init`:

```sh
for n in ComputerName LocalHostName HostName; do sudo scutil --set $n MacBook-Air; done
```

## Day to day

```sh
chezmoi edit ~/.zshrc     # edit the source, then apply
chezmoi apply             # write changes into $HOME
chezmoi diff              # what apply would change
chezmoi re-add            # pull edits made directly in $HOME back into the source
chezmoi update            # git pull + apply (on other machines)
chezmoi cd                # shell in the source repo; commit and push from there
```

## Copy and move between the Macs

`cp2pro`, `cp2air`, `mv2pro` and `mv2air` send files from this Mac to the one in the name,
with rsync over SSH. They take the same arguments as `cp` and `mv`:

```sh
cp2pro song.wav Music/Demos/       # into ~/Music/Demos on the Pro
mv2pro a.mov b.mov ~/Movies/       # several sources need an existing folder
cp2pro --same-path ~/Projects/*    # to the same places on the Pro
mv2pro --dry-run Song Music/       # preview
cp2pro --check                     # test the connection and setup
```

They differ from `cp` and `mv` in a few ways:

- Folders don't need `-R`.
- They ask before replacing a different version (`-f` replaces, `-n` skips).
- `mv2...` checks every copy, then puts the originals in the Trash.
- An interrupted copy resumes when you run the command again.

Each Mac needs [uv](https://docs.astral.sh/uv/) and rsync 3.2.4 or later (not Apple's), and
Remote Login turned on. If `~/.ssh/config` defines `pro` or `air`, they are used.
All four names are symlinks to one script, `send2mac`. To test it:
`python3 -m unittest discover tests` (needs Python 3.12 or later).

## License

[MIT](LICENSE), except for third-party files, which keep their own licenses:
`dot_vim/autoload/plug.vim` ([vim-plug](https://github.com/junegunn/vim-plug), MIT, Junegunn Choi)
and the files under `dot_byobu/` that come from [byobu](https://www.byobu.org/) (GPL-3.0).
