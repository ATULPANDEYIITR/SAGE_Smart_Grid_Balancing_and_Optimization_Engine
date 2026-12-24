"""Deterministic illustrative operating scenarios."""
from .models import Generator,GridScenario
def _units():
 return (Generator("Nuclear fleet","Nuclear",900,8,12),Generator("Hydro fleet","Hydro",650,18,24),
  Generator("Coal fleet","Coal",1300,47,820),Generator("Gas fleet","Gas",1100,96,490),Generator("Peaker fleet","Peaker",350,160,720))
_UNITS=_units()
SCENARIOS={
 "balanced":GridScenario("balanced","Balanced operating day","Moderate demand with renewable contribution and reserve headroom.",4200,1700,650,1050,1200,800,120,350,450,.90,_UNITS),
 "peak":GridScenario("peak","Evening peak stress","High demand and lower renewable availability test storage flexibility.",5800,1450,180,1270,1200,780,120,350,450,.90,_UNITS),
 "surplus":GridScenario("surplus","Renewable surplus window","Low demand and strong renewable output create a storage opportunity.",2500,3000,1800,1200,1200,540,120,350,450,.90,_UNITS)}
def get_scenario(key:str)->GridScenario:
 try: return SCENARIOS[key]
 except KeyError as exc: raise ValueError(f"unknown scenario: {key}") from exc
def scenario_catalog():
 return [{"key":x.key,"name":x.name,"description":x.description} for x in SCENARIOS.values()]
