"""Deterministic capacity and site-energy scenario simulator."""
from dataclasses import dataclass,asdict

@dataclass(frozen=True)
class Scenario:
    sites:int=20
    capacity_per_site_mbps:float=500.0
    demand_mbps:float=7200.0
    unavailable_sites:int=1
    energy_kwh_per_site_day:float=42.0

def simulate(s):
    if s.sites<=0 or s.capacity_per_site_mbps<=0 or s.demand_mbps<0 or s.energy_kwh_per_site_day<0:
        raise ValueError("Sites and capacity must be positive; demand and energy cannot be negative")
    if not 0<=s.unavailable_sites<=s.sites: raise ValueError("unavailable_sites must be between zero and sites")
    online=s.sites-s.unavailable_sites; capacity=online*s.capacity_per_site_mbps
    utilization=demand_util(s.demand_mbps,capacity)
    return {"scenario":asdict(s),"online_sites":online,"available_capacity_mbps":capacity,
      "utilization_pct":utilization,"capacity_shortfall_mbps":max(0.0,s.demand_mbps-capacity),
      "daily_energy_kwh":online*s.energy_kwh_per_site_day,"capacity_breach":s.demand_mbps>capacity}
def demand_util(demand,capacity):
    return demand/capacity*100 if capacity else float("inf")
def compare_scenarios(base,alternative):
    a,b=simulate(base),simulate(alternative)
    return {"baseline":a,"alternative":b,"capacity_delta_mbps":b["available_capacity_mbps"]-a["available_capacity_mbps"],
      "energy_delta_kwh":b["daily_energy_kwh"]-a["daily_energy_kwh"]}
if __name__=="__main__":
    from pprint import pprint
    pprint(compare_scenarios(Scenario(),Scenario(unavailable_sites=0)))
