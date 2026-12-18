from energy_optimization import make_dataset,evaluate

def test_energy_baseline_runs_and_reports_error():
    result=evaluate(make_dataset(300,4))
    assert result["mae_kwh"]>=0
    assert result["measured_mean_kwh"]>0
    assert result["predicted_mean_kwh"]>0
