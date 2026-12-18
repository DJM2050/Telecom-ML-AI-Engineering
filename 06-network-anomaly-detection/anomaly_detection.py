"""Leakage-safe telecom KPI anomaly detection benchmark."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score

FEATURES = ["cpu_pct", "memory_pct", "latency_ms", "packet_loss_pct", "throughput_mbps"]
REQUIRED = {"timestamp", "is_anomaly", *FEATURES}


def make_synthetic_telemetry(rows=2400, seed=53):
    """Generate autocorrelated KPI series with contiguous labeled events; train period stays clean."""
    if rows < 300:
        raise ValueError("rows must be at least 300")
    rng = np.random.default_rng(seed)
    t = np.arange(rows)
    daily, weekly = np.sin(2*np.pi*t/288), np.sin(2*np.pi*t/(288*7))
    latency = 34 + 5*daily + 1.5*weekly + rng.normal(0, 3, rows)
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01", periods=rows, freq="5min", tz="UTC"),
        "cpu_pct": np.clip(52 + 7*daily + 2.5*weekly + rng.normal(0,2.5,rows), 0, 100),
        "memory_pct": np.clip(61 + 3*daily + rng.normal(0,1.8,rows), 0, 100),
        "latency_ms": np.maximum(latency, 1),
        "packet_loss_pct": np.clip(.12 + rng.normal(0,.08,rows), 0, 100),
        "throughput_mbps": np.maximum(190-.75*latency+8*weekly+rng.normal(0,5,rows), 0),
        "is_anomaly": np.zeros(rows, dtype=int), "event_id": "", "event_type": "normal",
    })
    for no, (fraction, kind) in enumerate([(0.64,"latency_spike"),(0.73,"packet_loss"),(0.83,"cpu_contention"),(0.91,"throughput_drop")], 1):
        ix = np.arange(int(rows*fraction), min(rows, int(rows*fraction)+max(8,int(rows*.012))))
        frame.loc[ix, ["is_anomaly","event_id","event_type"]] = [1, f"EVT-{no:02d}", kind]
        if kind == "latency_spike":
            frame.loc[ix,"latency_ms"] += rng.uniform(45,70,len(ix)); frame.loc[ix,"throughput_mbps"] *= .55
        elif kind == "packet_loss":
            frame.loc[ix,"packet_loss_pct"] += rng.uniform(2,4.5,len(ix)); frame.loc[ix,"latency_ms"] += 18
        elif kind == "cpu_contention":
            frame.loc[ix,"cpu_pct"] += rng.uniform(25,38,len(ix)); frame.loc[ix,"memory_pct"] += 12
        else:
            frame.loc[ix,"throughput_mbps"] *= rng.uniform(.25,.42,len(ix)); frame.loc[ix,"latency_ms"] += 25
    return frame


def validate_telemetry(frame):
    missing = REQUIRED.difference(frame.columns)
    if missing: raise ValueError(f"Missing required columns: {sorted(missing)}")
    data = frame.copy()
    data["timestamp"] = pd.to_datetime(data.timestamp, utc=True, errors="coerce")
    if data.timestamp.isna().any(): raise ValueError("timestamp contains invalid values")
    if data.timestamp.duplicated().any(): raise ValueError("timestamp values must be unique")
    for col in FEATURES:
        data[col] = pd.to_numeric(data[col], errors="coerce")
        if data[col].isna().any() or not np.isfinite(data[col]).all(): raise ValueError(f"{col} must contain finite numeric values")
        if (data[col] < 0).any(): raise ValueError(f"{col} cannot contain negative values")
    labels = pd.to_numeric(data.is_anomaly, errors="coerce")
    if labels.isna().any() or not labels.isin([0,1]).all(): raise ValueError("is_anomaly must contain only binary 0/1 labels")
    data["is_anomaly"] = labels.astype(int)
    if "event_id" not in data: data["event_id"] = ""
    if "event_type" not in data: data["event_type"] = np.where(data.is_anomaly.eq(1), "anomaly", "normal")
    return data.sort_values("timestamp").reset_index(drop=True)


def load_labeled_csv(path, timestamp_col="timestamp", label_col="is_anomaly"):
    frame = pd.read_csv(path).rename(columns={timestamp_col:"timestamp", label_col:"is_anomaly"})
    return validate_telemetry(frame)


def chronological_split(frame, train_fraction=.60, validation_fraction=.20):
    if not 0 < train_fraction < 1 or not 0 < validation_fraction < 1 or train_fraction+validation_fraction >= 1:
        raise ValueError("invalid chronological split fractions")
    data = validate_telemetry(frame); n = len(data)
    a, b = int(n*train_fraction), int(n*(train_fraction+validation_fraction))
    train, val, test = data.iloc[:a].copy(), data.iloc[a:b].copy(), data.iloc[b:].copy()
    if min(len(train),len(val),len(test)) == 0: raise ValueError("empty chronological partition")
    if train.is_anomaly.any(): raise ValueError("training window must contain normal samples only")
    if val.is_anomaly.nunique()<2 or test.is_anomaly.nunique()<2:
        raise ValueError("validation and test windows must each contain normal and anomaly labels")
    return train,val,test


class RobustKPIModel:
    """Maximum absolute train-only robust z-score over canonical KPIs."""
    def fit(self, frame):
        x=frame[FEATURES].to_numpy(float); self.center_=np.median(x,axis=0)
        mad=np.median(np.abs(x-self.center_),axis=0)
        self.scale_=np.where(mad>1e-9,1.4826*mad,np.std(x,axis=0)+1e-9)
        return self
    def score_samples(self, frame):
        return np.max(np.abs((frame[FEATURES].to_numpy(float)-self.center_)/self.scale_),axis=1)


def _event_metrics(frame, pred):
    ids=frame.event_id.fillna("").astype(str).to_numpy(); y=frame.is_anomaly.to_numpy()
    events=sorted(set(ids[(y==1)&(ids!="")])); delays=[]; detected=0
    for event in events:
        pos=np.flatnonzero((ids==event)&(y==1)); hits=pos[pred[pos]==1]
        if len(hits): detected+=1; delays.append(int(hits[0]-pos[0]))
    return {"event_count":len(events),"events_detected":detected,
            "event_recall":detected/len(events) if events else 0.0,
            "mean_detection_delay_samples":float(np.mean(delays)) if delays else None}


def _score_metrics(frame, scores, threshold):
    y=frame.is_anomaly.to_numpy(); pred=(scores>=threshold).astype(int)
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    result={"threshold":float(threshold),"precision":float(precision_score(y,pred,zero_division=0)),
      "recall":float(recall_score(y,pred,zero_division=0)),"f1":float(f1_score(y,pred,zero_division=0)),
      "average_precision":float(average_precision_score(y,scores)),
      "roc_auc":float(roc_auc_score(y,scores)) if len(np.unique(y))==2 else None,
      "true_positives":int(tp),"false_positives":int(fp),"true_negatives":int(tn),"false_negatives":int(fn),
      "false_alerts_per_1000_normal_samples":float(fp/(y==0).sum()*1000) if (y==0).sum() else None}
    result.update(_event_metrics(frame,pred)); return result,pred


def run_benchmark(frame, target_fpr=.01, seed=53):
    if not 0 < target_fpr < .5: raise ValueError("target_fpr must be between 0 and 0.5")
    data=validate_telemetry(frame); train,val,test=chronological_split(data)
    models={"robust_mad":RobustKPIModel().fit(train),
      "isolation_forest":IsolationForest(n_estimators=250,contamination="auto",random_state=seed,n_jobs=-1).fit(train[FEATURES])}
    pred_frame=test[["timestamp","is_anomaly","event_id","event_type"]].copy(); results={}
    for name,model in models.items():
        val_scores=model.score_samples(val) if name=="robust_mad" else -model.score_samples(val[FEATURES])
        test_scores=model.score_samples(test) if name=="robust_mad" else -model.score_samples(test[FEATURES])
        normal_scores=np.asarray(val_scores)[val.is_anomaly.to_numpy()==0]
        if len(normal_scores)<20: raise ValueError("at least 20 normal validation samples are required")
        threshold=float(np.quantile(normal_scores,1-target_fpr,method="higher"))
        metrics,pred=_score_metrics(test,np.asarray(test_scores),threshold); results[name]=metrics
        pred_frame[f"{name}_score"]=test_scores; pred_frame[f"{name}_prediction"]=pred
    summary={"dataset_rows":len(data),"train_rows":len(train),"validation_rows":len(val),"test_rows":len(test),
      "train_anomalies":int(train.is_anomaly.sum()),"validation_anomalies":int(val.is_anomaly.sum()),
      "test_anomalies":int(test.is_anomaly.sum()),"target_validation_false_positive_rate":target_fpr,
      "models":results,"methodology":{"split":"chronological 60/20/20","fit_data":"normal-only training partition",
      "threshold_calibration":"normal validation scores only","test_usage":"final evaluation only"}}
    return summary,pred_frame


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--input")
    p.add_argument("--timestamp-col",default="timestamp"); p.add_argument("--label-col",default="is_anomaly")
    p.add_argument("--output-dir",default="reports/latest"); p.add_argument("--target-fpr",type=float,default=.01)
    a=p.parse_args(); frame=load_labeled_csv(a.input,a.timestamp_col,a.label_col) if a.input else make_synthetic_telemetry()
    summary,pred=run_benchmark(frame,a.target_fpr); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    (out/"benchmark_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    pred.to_csv(out/"test_predictions.csv",index=False)
    if not a.input: frame.to_csv(out/"synthetic_telemetry.csv",index=False)
    print(json.dumps(summary,indent=2))


if __name__=="__main__": main()
