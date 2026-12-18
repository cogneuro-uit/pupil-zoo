#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export ZOO_REVISION=39f4ac9bab21a10b30d66ea8c2eddd53eed5ba3e
source_dir="dev/sources/$ZOO_REVISION"
pypil_python="${PYPIL_PYTHON:-$HOME/miniconda3/envs/pypil/bin/python}"
if [[ ! -x "$pypil_python" ]]; then pypil_python=python; fi
if [[ "${1:-}" != --web-only ]]; then
    mkdir -p "$source_dir"
    git -C "${PYPIL_REPO:-../pypillometry}" archive "$ZOO_REVISION" pypillometry VERSION |
        tar -x -C "$source_dir"
    PYTHONPATH="$source_dir" "$pypil_python" export.py
fi
test -s _site/data/catalog.js
python -c 'from plotly.offline import get_plotlyjs; from pathlib import Path; Path("_site/plotly.js").write_text(get_plotlyjs())'
XDG_CACHE_HOME="$PWD/dev/cache" quarto render web/index.qmd --quiet
cp web/index.html web/*.css web/*.svg web/*.js _site/
