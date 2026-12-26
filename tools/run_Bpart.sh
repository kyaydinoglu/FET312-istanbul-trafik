#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
python -m src.train --stage Bpart --seeds 0 1 2 \
  --cfg '{"lr": 1e-3, "hidden": 64, "b1_epochs": 5, "b2_epochs": 15, "patience": 5, "b2_lr_body": 1e-4, "b2_lr_head": 1e-3}'
echo BPART_BITTI
