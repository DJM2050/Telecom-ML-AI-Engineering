"""Synthetic QoS degradation classifier using aggregated network indicators."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score,average_precision_score
from sklearn.model_selection import train_test_split

FEATURES=["latency_ms","downlink_mbps","packet_loss_pct","jitter_ms","session_success_pct"]

def make_dataset(rows:int=1400,seed:int=67)->pd.DataFrame:
    rng=np.random.default_rng(seed); latency=rng.gamma(2,25,rows); speed=rng.gamma(3,18,rows)
    loss=rng.gamma(1.1,.5,rows).clip(0,10); jitter=rng.gamma(2,4,rows)
    success=(100-rng.gamma(1.5,1.1,rows)-loss*.5).clip(80,100)
    z=-4+latency*.035-speed*.035+loss*.8+jitter*.07+(98-success)*.3
    p=1/(1+np.exp(-z)); y=rng.binomial(1,p)
    return pd.DataFrame({"latency_ms":latency,"downlink_mbps":speed,"packet_loss_pct":loss,
      "jitter_ms":jitter,"session_success_pct":success,"qos_degraded":y})

def evaluate(frame:pd.DataFrame)->dict:
    X,y=frame[FEATURES],frame.qos_degraded
    a,b,c,d=train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
    model=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,random_state=42).fit(a,c)
    p=model.predict_proba(b)[:,1]
    return {"model":model,"roc_auc":float(roc_auc_score(d,p)),
            "average_precision":float(average_precision_score(d,p))}
if __name__=="__main__":
    print({k:v for k,v in evaluate(make_dataset()).items() if k!="model"})
