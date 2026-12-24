"""Application services used by the HTTP API."""
from __future__ import annotations
import math
from .optimizer import optimize_dispatch
from .scenarios import get_scenario,scenario_catalog
def run_dispatch(scenario_key="balanced",demand_mw=None,renewable_mw=None):
 scenario=get_scenario(scenario_key)
 return {"scenario":{"key":scenario.key,"name":scenario.name,"description":scenario.description},
         "dispatch":optimize_dispatch(scenario,demand_mw,renewable_mw)}
def _forecast(key):
 scenario=get_scenario(key); rows=[]
 for hour in range(24):
  daylight=max(0.0,math.sin(math.pi*(hour-6)/12))
  demand_factor=.82+.13*math.cos((hour-19)*math.pi/12)+.07*math.cos((hour-8)*math.pi/12)
  wind_factor=.78+.16*math.sin((hour+2)*math.pi/8)
  renewable=scenario.solar_mw*daylight+scenario.wind_mw*max(.35,wind_factor)
  demand=scenario.demand_mw*max(.68,demand_factor)
  result=optimize_dispatch(scenario,demand,renewable)
  rows.append({"hour":f"{hour:02d}:00","demand_mw":round(demand,1),"renewable_mw":round(renewable,1),
               "reserve_margin_pct":result["metrics"]["reserve_margin_pct"],"status":result["status"]})
 return rows
def dashboard_data(key="balanced"):
 result=run_dispatch(key)
 return {**result,"forecast":_forecast(key),"scenario_catalog":scenario_catalog(),
  "meta":{"product":"SAGE Grid Intelligence","mode":"SIMULATION","interval":"1-hour dispatch","version":"1.0.0",
          "disclaimer":"Illustrative simulation only. Not connected to live grid assets or control systems."}}
