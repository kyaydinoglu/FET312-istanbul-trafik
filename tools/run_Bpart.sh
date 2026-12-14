#!/bin/bash
# B2 (kısmi ince ayar): B1'in ağırlıklarından başlar; stem + cell1 donuk, cell2 + başlık eğitilir.
# B3 (tam ince ayar, kodda "B2" etiketi) ile aynı başlangıç, aynı bütçe (15 epoch) ve öğrenme oranları.
cd "$(dirname "$0")/.."
python -m src.train --stage Bpart --seeds 0 1 2 \
  --cfg '{"lr": 1e-3, "hidden": 64, "b1_epochs": 5, "b2_epochs": 15, "patience": 5, "b2_lr_body": 1e-4, "b2_lr_head": 1e-3}'
echo BPART_BITTI
