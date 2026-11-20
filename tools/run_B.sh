#!/bin/bash
# B modeli: Avrupa yakasında ön eğitim → Anadolu yakasında B1 (yalnızca başlık) → B2 (ince ayar).
# A ile aynı mimari (gizli 64) ve hedef veride aynı bütçe: B1 5 + B2 15 = 20 epoch.
# Ön eğitim kaynakta ~5,7 dk/epoch (T4) olduğundan 5 epoch (~30 dk/tohum).
# Ardından ek karşılaştırma modelleri (MLP, U-Net), A ile aynı 20 epoch bütçesiyle.
cd "$(dirname "$0")/.."
python -m src.train --stage pretrain --seeds 0 1 2 \
  --cfg '{"lr": 1e-3, "hidden": 64, "pretrain_epochs": 5, "patience": 5}'
python -m src.train --stage B --seeds 0 1 2 \
  --cfg '{"lr": 1e-3, "hidden": 64, "b1_epochs": 5, "b2_epochs": 15, "patience": 5, "b2_lr_body": 1e-4, "b2_lr_head": 1e-3}'
echo B_BITTI
python -m src.train --stage mlp --seeds 0 1 2 --cfg '{"lr": 1e-3, "epochs": 20, "patience": 5}'
python -m src.train --stage unet --seeds 0 1 2 --cfg '{"lr": 1e-3, "epochs": 20, "patience": 5}'
echo EK_MODELLER_BITTI
