"""Synthetic multivariate telemetry anomaly detection with holdout evaluation."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score,recall_score
from sklearn.model_selection import train_test_split

FEATURES=["cpu_pct","memory_pct","latency_ms","packet_loss_pct","throughput_mbps"]

def make_dataset(rows:int=1200,seed:int=53)->pd.DataFrame:
    if rows<50: raise ValueError("rows must be at least 50")
    rng=np.random.default_rng(seed); n_normal=int(rows*.94); n_anom=rows-n_normal
    normal=np.column_stack([rng.normal(55,10,n_normal),rng.normal(60,9,n_normal),
      rng.normal(35,8,n_normal),rng.gamma(1.2,.25,n_normal),rng.normal(180,25,n_normal)])
    anomaly=np.column_stack([rng.normal(90,5,n_anom),rng.normal(92,4,n_anom),
      rng.normal(120,20,n_anom),rng.normal(4,1,n_anom),rng.normal(65,15,n_anom)])
    X=np.vstack([normal,anomaly]); y=np.r_[np.zeros(n_normal,dtype=int),np.ones(n_anom,dtype=int)]
    order=rng.permutation(rows)
    return pd.DataFrame(X[order],columns=FEATURES).assign(is_anomaly=y[order])

def evaluate(frame:pd.DataFrame)->dict:
    X_train,X_test,y_train,y_test=train_test_split(
        frame[FEATURES],frame.is_anomaly,test_size=.30,random_state=42,stratify=frame.is_anomaly)
    model=IsolationForest(n_estimators=150,contamination=.06,random_state=42)
    model.fit(X_train); pred=(model.predict(X_test)==-1).astype(int)
    return {"model":model,"precision":float(precision_score(y_test,pred)),
            "recall":float(recall_score(y_test,pred))}

if __name__=="__main__":
    print({k:v for k,v in evaluate(make_dataset()).items() if k!="model"})
