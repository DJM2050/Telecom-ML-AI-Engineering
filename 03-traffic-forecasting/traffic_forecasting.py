"""Seasonal synthetic traffic forecasting with chronological holdout."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error

def make_series(days: int = 240, seed: int = 23) -> pd.DataFrame:
    if days < 40: raise ValueError("days must be at least 40")
    rng=np.random.default_rng(seed); t=np.arange(days)
    traffic=120+0.18*t+18*np.sin(2*np.pi*t/7)+9*np.sin(2*np.pi*t/30)+rng.normal(0,5,days)
    return pd.DataFrame({"day":pd.date_range("2026-01-01",periods=days,freq="D"),"traffic_gb":traffic.clip(1)})

def make_features(frame: pd.DataFrame) -> pd.DataFrame:
    d=frame.copy()
    for lag in (1,7,14,28): d[f"lag_{lag}"]=d.traffic_gb.shift(lag)
    d["dow"]=d.day.dt.dayofweek
    d["trend"]=np.arange(len(d))
    return d.dropna().reset_index(drop=True)

def evaluate_forecast(frame: pd.DataFrame) -> dict:
    d=make_features(frame); split=int(len(d)*0.8)
    train,test=d.iloc[:split],d.iloc[split:]
    cols=[c for c in d.columns if c.startswith("lag_")]+["dow","trend"]
    model=Ridge(alpha=2.0).fit(train[cols],train.traffic_gb)
    pred=model.predict(test[cols])
    return {"model":model,"mae":float(mean_absolute_error(test.traffic_gb,pred)),
            "rmse":float(np.sqrt(mean_squared_error(test.traffic_gb,pred))),
            "predictions":pd.DataFrame({"day":test.day,"actual":test.traffic_gb,"forecast":pred})}

if __name__=="__main__":
    r=evaluate_forecast(make_series()); print(f"MAE={r['mae']:.2f} GB; RMSE={r['rmse']:.2f} GB"); print(r["predictions"].tail())
