"""Transparent merit-order dispatch algorithm for a one-hour interval."""
from __future__ import annotations
import math
from .models import GridScenario,validate_dispatch_inputs

def optimize_dispatch(scenario:GridScenario,demand_mw:object|None=None,renewable_mw:object|None=None)->dict[str,object]:
    demand,renewable=validate_dispatch_inputs(scenario,demand_mw,renewable_mw)
    firm_capacity=sum(g.capacity_mw for g in scenario.generators)
    efficiency=math.sqrt(scenario.battery_round_trip_efficiency)
    renewable_to_load=min(renewable,demand); surplus=max(0.0,renewable-renewable_to_load)
    charge=min(surplus,scenario.battery_max_charge_mw,max(0.0,scenario.battery_capacity_mwh-scenario.battery_soc_mwh)/efficiency)
    discharge=0.0; next_soc=scenario.battery_soc_mwh
    if charge>0:
        next_soc+=charge*efficiency; remaining_load=max(0.0,demand-renewable_to_load); mode="charging"
        renewable_dispatched=renewable_to_load+charge
    else:
        net=max(0.0,demand-renewable_to_load)
        discharge=min(max(0.0,net-.72*firm_capacity),scenario.battery_max_discharge_mw,
                      max(0.0,scenario.battery_soc_mwh-scenario.battery_min_soc_mwh)*efficiency)
        next_soc-=discharge/efficiency; remaining_load=max(0.0,net-discharge); mode="discharging" if discharge>.01 else "standby"
        renewable_dispatched=renewable_to_load
    rows=[]; cost=0.0; emissions=0.0; remaining=remaining_load
    for unit in sorted(scenario.generators,key=lambda item:(item.marginal_cost_per_mwh,item.name)):
        output=min(unit.capacity_mw,remaining); remaining=max(0.0,remaining-output)
        cost+=output*unit.marginal_cost_per_mwh; emissions+=output*unit.emissions_kg_per_mwh/1000
        rows.append({"name":unit.name,"technology":unit.technology,"capacity_mw":round(unit.capacity_mw,2),
          "dispatched_mw":round(output,2),"headroom_mw":round(unit.capacity_mw-output,2),
          "marginal_cost_per_mwh":round(unit.marginal_cost_per_mwh,2),"emissions_kg_per_mwh":round(unit.emissions_kg_per_mwh,2)})
    unserved=max(0.0,remaining); served=demand-unserved
    headroom=sum(float(row["headroom_mw"]) for row in rows)
    battery_headroom=min(scenario.battery_max_discharge_mw-discharge,max(0.0,next_soc-scenario.battery_min_soc_mwh)*efficiency) if next_soc>scenario.battery_min_soc_mwh else 0.0
    reserve=max(0.0,headroom+battery_headroom); margin=reserve/demand*100
    curtailed=max(0.0,surplus-charge); renewable_share=renewable_to_load/served*100 if served else 0.0
    soc_pct=next_soc/scenario.battery_capacity_mwh*100 if scenario.battery_capacity_mwh else 0.0
    warnings=[]
    if unserved>.01: warnings.append("Available generation and storage cannot serve the full modeled demand.")
    if margin<10: warnings.append("Modeled operating reserve is below the 10% advisory threshold.")
    if curtailed>.01: warnings.append("Renewable energy is curtailed after available storage charging is exhausted.")
    status="critical" if unserved>.01 else "constrained" if margin<10 else "balanced"
    return {"interval_hours":1,"status":status,"demand_mw":round(demand,2),"served_load_mw":round(served,2),"unserved_load_mw":round(unserved,2),
      "renewable":{"available_mw":round(renewable,2),"dispatched_mw":round(renewable_dispatched,2),"to_load_mw":round(renewable_to_load,2),
        "to_storage_mw":round(charge,2),"solar_available_mw":round(renewable*scenario.solar_mw/scenario.renewable_mw,2) if scenario.renewable_mw else 0,
        "wind_available_mw":round(renewable*scenario.wind_mw/scenario.renewable_mw,2) if scenario.renewable_mw else 0,
        "curtailed_mw":round(curtailed,2),"share_pct":round(renewable_share,2)},
      "battery":{"mode":mode,"power_mw":round(charge if charge else discharge,2),"charge_mw":round(charge,2),"discharge_mw":round(discharge,2),
        "capacity_mwh":round(scenario.battery_capacity_mwh,2),"soc_before_mwh":round(scenario.battery_soc_mwh,2),
        "soc_after_mwh":round(next_soc,2),"soc_pct":round(soc_pct,2),"minimum_soc_mwh":round(scenario.battery_min_soc_mwh,2)},
      "generators":rows,"metrics":{"reserve_capacity_mw":round(reserve,2),"reserve_margin_pct":round(margin,2),"renewable_share_pct":round(renewable_share,2),
        "operating_cost_per_hour":round(cost,2),"estimated_emissions_tonnes_per_hour":round(emissions,3),"curtailed_energy_mwh":round(curtailed,2)},
      "warnings":warnings,"assumptions":["One-hour dispatch interval; MW values correspond to MWh over the interval.",
        "Illustrative generator capacities, costs and emissions factors are not live telemetry.","Battery round-trip efficiency is split evenly between charge and discharge."]}
