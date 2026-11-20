#!/bin/bash
# Colab bağlantısı koptuğunda kalan işleri tamamlar: tamamlanmış çalıştırmaları
# (checkpoints/<etiket>_s<tohum>.pt mevcutsa) atlar, gerisini run_B.sh / run_fraction.sh
# ile aynı ayarlarla çalıştırır.
cd "$(dirname "$0")/.."
H='"lr": 1e-3, "hidden": 64'
BCFG="{$H, \"b1_epochs\": 5, \"b2_epochs\": 15, \"patience\": 5, \"b2_lr_body\": 1e-4, \"b2_lr_head\": 1e-3}"
run() {  # run <stage> <tag> <ckpt-etiketi> <cfg> [ek argümanlar]
  stage=$1; tag=$2; ck=$3; cfg=$4; shift 4
  for s in 0 1 2; do
    if [ -f "checkpoints/${ck}_s$s.pt" ]; then echo "atlandı: ${ck}_s$s"; continue; fi
    python -m src.train --stage "$stage" --tag "$tag" --seeds $s --cfg "$cfg" "$@"
  done
}
run pretrain pretrain pretrain "{$H, \"pretrain_epochs\": 5, \"patience\": 5}"
run B B B2 "$BCFG"
echo B_BITTI
run mlp mlp mlp '{"lr": 1e-3, "epochs": 20, "patience": 5}'
run unet unet unet '{"lr": 1e-3, "epochs": 20, "patience": 5}'
echo EK_MODELLER_BITTI
for f in 10 25; do
  fr=$(python -c "print($f/100)")
  run A "A_f$f" "A_f$f" "{$H, \"epochs\": 20, \"patience\": 5}" --fraction "$fr"
  run B "B_f${f}_" "B_f${f}_2" "$BCFG" --fraction "$fr"
done
echo VERI_MIKTARI_BITTI
