from anomaly_detection import make_dataset,evaluate

def test_anomaly_detector_returns_bounded_metrics():
    result=evaluate(make_dataset(500,3))
    assert 0<=result["precision"]<=1
    assert 0<=result["recall"]<=1
