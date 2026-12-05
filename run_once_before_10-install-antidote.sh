#!/bin/sh
# antidote (zsh plugin manager) as a plain git clone: no Homebrew/MacPorts needed.
set -eu
if [ ! -d "$HOME/.antidote" ]; then
  command -v git >/dev/null 2>&1 || { echo "antidote: git not found, skipping" >&2; exit 0; }
  git clone --depth=1 https://github.com/mattmc3/antidote.git "$HOME/.antidote"
fi
