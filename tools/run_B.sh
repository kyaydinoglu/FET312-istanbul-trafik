#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
python -m src.train --stage pretrain --seeds 0 1 2 \
  --cfg '{"lr": 1e-3, "hidden": 64, "pretrain_epochs": 5, "patience": 5}'
python -m src.train --stage B --seeds 0 1 2 \
  --cfg '{"lr": 1e-3, "hidden": 64, "b1_epochs": 5, "b2_epochs": 15, "patience": 5, "b2_lr_body": 1e-4, "b2_lr_head": 1e-3}'
echo B_BITTI
python -m src.train --stage mlp --seeds 0 1 2 --cfg '{"lr": 1e-3, "epochs": 20, "patience": 5}'
python -m src.train --stage unet --seeds 0 1 2 --cfg '{"lr": 1e-3, "epochs": 20, "patience": 5}'
echo EK_MODELLER_BITTI
