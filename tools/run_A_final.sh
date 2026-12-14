#!/bin/bash
cd "$(dirname "$0")/.."
python -m src.train --stage A --seeds 0 --tag "Asearch_lr3e-4_h16" \
  --cfg '{"lr": 3e-4, "hidden": 16, "epochs": 12, "patience": 3}'
python -m src.train --stage A --seeds 0 1 2 --tag A \
  --cfg '{"lr": 1e-3, "hidden": 64, "epochs": 20, "patience": 5}'
echo A_BITTI
