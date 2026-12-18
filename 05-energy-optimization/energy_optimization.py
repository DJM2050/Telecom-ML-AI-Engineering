"""Synthetic telecom site energy baseline and efficiency screening."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

FEATURES=["traffic_load_mbps","ambient_temp_c","active_carriers","battery_charge_pct"]

def make_dataset(rows:int=1000,seed:int=41)->pd.DataFrame:
    rng=np.random.default_rng(seed); load=rng.uniform(5,500,rows); temp=rng.uniform(10,42,rows)
    carriers=rng.integers(2,13,rows); battery=rng.uniform(20,100,rows)
    energy=1.8+0.012*load+0.11*carriers+0.035*(temp-25).clip(0)+0.004*(100-battery)+rng.normal(0,.35,rows)
    return pd.DataFrame({"traffic_load_mbps":load,"ambient_temp_c":temp,"active_carriers":carriers,
                         "battery_charge_pct":battery,"energy_kwh":energy.clip(.1)})

def evaluate(frame:pd.DataFrame)->dict:
    split=int(len(frame)*.8); train,test=frame.iloc[:split],frame.iloc[split:]
    model=LinearRegression().fit(train[FEATURES],train.energy_kwh)
    pred=model.predict(test[FEATURES])
    return {"model":model,"mae_kwh":float(mean_absolute_error(test.energy_kwh,pred)),
            "measured_mean_kwh":float(test.energy_kwh.mean()),"predicted_mean_kwh":float(pred.mean())}

if __name__=="__main__":
    print({k:v for k,v in evaluate(make_dataset()).items() if k!="model"})
