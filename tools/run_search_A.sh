#!/bin/bash
# A modeli için hiperparametre araması: öğrenme oranı × gizli kanal, tohum 0.
# Bütçe: en fazla 12 epoch, doğrulama MAE'sinde sabır 3 (T4'te ~70 sn/epoch, h=32).
# Seçilen ayar sonra 30 epoch ve 3 tohumla yeniden eğitilir.
cd "$(dirname "$0")/.."
for lr in 3e-4 1e-3 3e-3; do
  for h in 16 32 64; do
    python -m src.train --stage A --seeds 0 --tag "Asearch_lr${lr}_h${h}" \
      --cfg "{\"lr\": $lr, \"hidden\": $h, \"epochs\": 12, \"patience\": 3}"
  done
done
echo ARAMA_BITTI
