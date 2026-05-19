#!/usr/bin/env sh
set -eu

# Compile the LaTeX thesis (XeLaTeX + biber) via latexmk.
# Output: nju_thesis_template/thesis.pdf

cd "$(dirname "$0")/nju_thesis_template"

latexmk -xelatex -interaction=nonstopmode -halt-on-error thesis.tex

