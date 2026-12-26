"""Arşivdeki sonuçları yeniden eğitim veya yeni test yapmadan denetle."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .config import ROOT
from .comparison import comparison

def verify(folder=ROOT / "results"):
    from .data import make_splits
    assert make_splits(write=False) == json.loads((folder / "splits.json").read_text())
    runs = pd.read_csv(folder / "val_runs.csv")
    assert not runs.duplicated(["tag", "seed"]).any()
    for row in runs.itertuples():
        h = pd.read_csv(folder / "history" / f"{row.tag}_s{row.seed}.csv")
        assert np.isfinite(h[["train_loss","val_loss","val_mae"]]).all().all()
        assert abs(h.val_mae.min() - row.val_mae) <= 0.00011, row.tag
    raw = pd.read_csv(folder / "test_baselines_and_models.csv")
    summary = pd.read_csv(folder / "test_summary.csv",index_col=0)
    assert set(raw.model) == set(summary.index)
    for tag, group in raw.groupby("model"):
        expected = [0] if tag in ("linear_ridge","seasonal_naive","last_value") else [0,1,2]
        assert sorted(group.seed) == expected, tag
        for col in summary:
            mean, sd = map(float,summary.loc[tag,col].split("±"))
            assert abs(group[col].mean()-mean) <= .000501, (tag,col)
            assert abs((group[col].std() if len(group)>1 else 0)-sd) <= .000501, (tag,col)
    print(comparison(folder).to_string())
    print(f"{len(runs)} eğitim kaydı ve {len(raw)} değerlendirme satırı doğrulandı.")

if __name__ == "__main__":
    verify()
