#!/usr/bin/env sh
set -eu

# User-local TinyTeX install (no root required)
cd "$(dirname "$0")"
cd .

# install script from tinytex
curl -fsSL https://yihui.org/tinytex/install-unx.sh -o /tmp/install-tinytex.sh
sh /tmp/install-tinytex.sh

# load TinyTeX into current shell
export PATH="$HOME/.TinyTeX/bin/x86_64-linux:$PATH"

# install commonly needed packages for Chinese thesis templates
# (idempotent; already-installed packages will be skipped)
tlmgr install latexmk biblatex biber xeCJK ctex fontspec xecjk cjk xunicode

# compile
cd /home/cxu/mmrag2/nju_thesis_template
latexmk -xelatex -interaction=nonstopmode -halt-on-error thesis.tex
