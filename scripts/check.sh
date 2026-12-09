#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
for file in setup.sh update.sh scripts/*.sh config/bin/*.sh; do bash -n "$file"; done
if command -v shellcheck >/dev/null 2>&1; then
    shellcheck -x setup.sh update.sh scripts/*.sh config/bin/*.sh
fi
python3 -m unittest discover -s tests -v
if command -v nvim >/dev/null 2>&1; then
    nvim --headless -u NONE -i NONE \
        '+lua local ok, err = pcall(dofile, "tests/nvim-smoke.lua"); if not ok then print(err); vim.cmd("cquit 1") end' '+qa!'
fi
