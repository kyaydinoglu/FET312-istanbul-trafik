#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
python -m src.train --stage A --seeds 0 1 2 --tag A \
  --cfg '{"lr": 1e-3, "hidden": 64, "epochs": 20, "patience": 5}'
echo A_BITTI
