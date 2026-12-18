from fault_prediction import make_dataset, train_and_evaluate

def test_fault_pipeline_is_reproducible_and_trains():
    a, b = make_dataset(300, 5), make_dataset(300, 5)
    assert a.equals(b)
    result = train_and_evaluate(a)
    assert "1" in result["report"]
    assert set(result["feature_importance"]) == set(a.columns[:-1])
