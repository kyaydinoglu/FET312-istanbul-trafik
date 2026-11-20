#!/bin/bash
# Veri miktarı deneyi: A ve B, hedef eğitim döneminin son %10 ve %25'iyle (3 tohum).
# Ayarlar ve bütçe tam veriyle aynı; B aynı ön eğitimli modelleri (pretrain_s*.pt) kullanır.
cd "$(dirname "$0")/.."
for f in 10 25; do
  fr=$(python -c "print($f/100)")
  python -m src.train --stage A --fraction "$fr" --tag "A_f$f" --seeds 0 1 2 \
    --cfg '{"lr": 1e-3, "hidden": 64, "epochs": 20, "patience": 5}'
  python -m src.train --stage B --fraction "$fr" --tag "B_f${f}_" --seeds 0 1 2 \
    --cfg '{"lr": 1e-3, "hidden": 64, "b1_epochs": 5, "b2_epochs": 15, "patience": 5, "b2_lr_body": 1e-4, "b2_lr_head": 1e-3}'
done
echo VERI_MIKTARI_BITTI
