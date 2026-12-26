"""Rapor ve defter için kayıtlı koşulardan ortak tablo."""
import pandas as pd
from .config import RESULTS

def comparison(folder=RESULTS):
    v = pd.read_csv(folder / "val_runs.csv").rename(columns={"tag":"model", "val_mae":"mae"})
    val = pd.concat([v, pd.read_csv(folder / "val_baselines_and_models.csv")])
    test = pd.read_csv(folder / "test_baselines_and_models.csv")
    labels = {"last_value":"Son değer", "seasonal_naive":"Mevsimsel naive",
              "linear_ridge":"Ridge", "mlp":"MLP", "unet":"U-Net", "A":"A",
              "B1":"B1", "Bpart":"B2", "B2":"B3"}
    fixed = {"linear_ridge":84, "last_value":0, "seasonal_naive":0}
    rows = []
    for tag, label in labels.items():
        a, b = [df[df.model == tag].sort_values("seed") for df in (val, test)]
        seeds = [0] if tag in fixed else [0,1,2]
        if any(df.seed.tolist()!=seeds for df in (a,b)):
            raise ValueError(f"{tag} için eksik veya tekrarlı kayıt")
        seconds = a.sec.mean()
        if tag == "Bpart":
            seconds += v[v.model=="B1"].sec.mean()
        rows.append([label, fixed[tag] if tag in fixed else int(a.trainable.iloc[0]),
                     {"B1":"gömme, cell1–2","Bpart":"gömme, cell1"}.get(tag,"—"),
                     "—" if tag in fixed else f"{seconds/60:.1f}",
                     a.mae,b.mae,b.rmse])
    out = pd.DataFrame(rows,columns=["Model","Eğitilebilir","Donuk","Dakika","Doğr. MAE","Test MAE","Test RMSE"])
    for col in out.columns[-3:]:
        best = min(x.mean() for x in out[col])
        out[col] = [f"{x.mean():.3f}" + (f" ± {x.std():.3f}" if len(x)>1 else "")
                    + (" ★" if x.mean()==best else "") for x in out[col]]
    return out.set_index("Model")

if __name__ == "__main__":
    print(comparison().to_string())
