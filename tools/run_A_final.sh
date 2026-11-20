#!/bin/bash
# 1) Aramada kesilen yapılandırmayı tamamla (lr 3e-4, h16).
# 2) Doğrulamada seçilen ayarla (lr 1e-3, gizli 64) A modelini 3 tohumla eğit.
#    Bütçe: en fazla 20 epoch, sabır 5 (T4'te ~95 sn/epoch → ≤ ~32 dk/tohum).
cd "$(dirname "$0")/.."
python -m src.train --stage A --seeds 0 --tag "Asearch_lr3e-4_h16" \
  --cfg '{"lr": 3e-4, "hidden": 16, "epochs": 12, "patience": 3}'
python -m src.train --stage A --seeds 0 1 2 --tag A \
  --cfg '{"lr": 1e-3, "hidden": 64, "epochs": 20, "patience": 5}'
echo A_BITTI
