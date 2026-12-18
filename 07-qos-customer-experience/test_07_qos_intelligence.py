from qos_intelligence import make_dataset,evaluate

def test_qos_model_evaluates_aggregated_indicators():
    r=evaluate(make_dataset(500,6))
    assert 0<=r["roc_auc"]<=1
    assert 0<=r["average_precision"]<=1
