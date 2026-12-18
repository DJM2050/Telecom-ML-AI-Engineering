"""Synthetic equipment failure-risk baseline."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.model_selection import train_test_split

FEATURES=["temperature_c","battery_cycles","runtime_hours","vibration_mm_s","alarm_count_7d"]

def make_dataset(rows:int=1500,seed:int=31)->pd.DataFrame:
    rng=np.random.default_rng(seed)
    temp=rng.normal(35,8,rows).clip(10,75); cycles=rng.integers(0,1800,rows)
    runtime=rng.uniform(0,30000,rows); vibration=rng.gamma(2,1,rows).clip(0,15); alarms=rng.poisson(2,rows)
    z=-5+(temp-35)*.045+cycles/700*.8+runtime/30000*.8+vibration*.22+alarms*.25
    p=1/(1+np.exp(-z)); y=rng.binomial(1,p)
    return pd.DataFrame({"temperature_c":temp,"battery_cycles":cycles,"runtime_hours":runtime,
                         "vibration_mm_s":vibration,"alarm_count_7d":alarms,"failure_in_30d":y})

def evaluate(frame:pd.DataFrame)->dict:
    X,y=frame[FEATURES],frame.failure_in_30d
    a,b,c,d=train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
    model=RandomForestClassifier(n_estimators=140,max_depth=8,class_weight="balanced",random_state=42).fit(a,c)
    prob=model.predict_proba(b)[:,1]
    return {"model":model,"roc_auc":float(roc_auc_score(d,prob)),
            "average_precision":float(average_precision_score(d,prob))}

if __name__=="__main__":
    r=evaluate(make_dataset()); print({k:v for k,v in r.items() if k!="model"})
