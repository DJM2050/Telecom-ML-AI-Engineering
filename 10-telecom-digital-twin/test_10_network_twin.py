import pytest
from network_twin import Scenario,simulate,compare_scenarios
def test_outage_reduces_capacity_and_energy():
    normal=simulate(Scenario(unavailable_sites=0)); outage=simulate(Scenario(unavailable_sites=2))
    assert outage["available_capacity_mbps"]<normal["available_capacity_mbps"]
    assert outage["daily_energy_kwh"]<normal["daily_energy_kwh"]
def test_capacity_shortfall_is_explicit():
    r=simulate(Scenario(sites=2,capacity_per_site_mbps=100,demand_mbps=250,unavailable_sites=0))
    assert r["capacity_breach"] is True and r["capacity_shortfall_mbps"]==50
def test_invalid_scenario_rejected():
    with pytest.raises(ValueError): simulate(Scenario(sites=0))
def test_scenario_comparison():
    assert compare_scenarios(Scenario(),Scenario(unavailable_sites=0))["capacity_delta_mbps"]>0
