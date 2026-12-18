from maintenance_risk import make_dataset,evaluate

def test_maintenance_model_returns_valid_metrics():
    frame=make_dataset(500,8); result=evaluate(frame)
    assert 0 <= result["roc_auc"] <= 1
    assert 0 <= result["average_precision"] <= 1
    assert len(result["model"].feature_importances_) == 5
