"""Validated domain models for one-hour grid dispatch."""
from __future__ import annotations
from dataclasses import dataclass
import math

class ValidationError(ValueError):
    """Raised when a model input is invalid."""

def finite_number(value: object, field: str, *, minimum: float=0.0, maximum: float=100_000.0) -> float:
    if isinstance(value,bool) or not isinstance(value,(int,float)):
        raise ValidationError(f"{field} must be a number")
    number=float(value)
    if not math.isfinite(number): raise ValidationError(f"{field} must be finite")
    if not minimum <= number <= maximum: raise ValidationError(f"{field} must be between {minimum:g} and {maximum:g}")
    return number

@dataclass(frozen=True,slots=True)
class Generator:
    name: str
    technology: str
    capacity_mw: float
    marginal_cost_per_mwh: float
    emissions_kg_per_mwh: float
    def __post_init__(self):
        if not self.name.strip() or len(self.name)>48: raise ValidationError("generator name must contain 1 to 48 characters")
        if not self.technology.strip() or len(self.technology)>32: raise ValidationError("generator technology must contain 1 to 32 characters")
        finite_number(self.capacity_mw,"generator capacity",maximum=100_000)
        finite_number(self.marginal_cost_per_mwh,"marginal cost",maximum=100_000)
        finite_number(self.emissions_kg_per_mwh,"emissions factor",maximum=10_000)

@dataclass(frozen=True,slots=True)
class GridScenario:
    key: str; name: str; description: str
    demand_mw: float; renewable_mw: float; solar_mw: float; wind_mw: float
    battery_capacity_mwh: float; battery_soc_mwh: float; battery_min_soc_mwh: float
    battery_max_charge_mw: float; battery_max_discharge_mw: float; battery_round_trip_efficiency: float
    generators: tuple[Generator,...]
    def __post_init__(self):
        if not self.key or not self.key.replace("_","").isalnum(): raise ValidationError("invalid scenario key")
        if not self.name or len(self.name)>64: raise ValidationError("invalid scenario name")
        finite_number(self.demand_mw,"demand",minimum=1,maximum=100_000)
        for name,value in (("renewable",self.renewable_mw),("solar",self.solar_mw),("wind",self.wind_mw)):
            finite_number(value,name,maximum=100_000)
        for name,value in (("battery capacity",self.battery_capacity_mwh),("battery SOC",self.battery_soc_mwh),("minimum SOC",self.battery_min_soc_mwh)):
            finite_number(value,name,maximum=1_000_000)
        finite_number(self.battery_max_charge_mw,"charge limit",maximum=100_000)
        finite_number(self.battery_max_discharge_mw,"discharge limit",maximum=100_000)
        finite_number(self.battery_round_trip_efficiency,"efficiency",minimum=.01,maximum=1)
        if self.battery_soc_mwh>self.battery_capacity_mwh or self.battery_min_soc_mwh>self.battery_soc_mwh:
            raise ValidationError("battery SOC must be within minimum and capacity bounds")
        names=[unit.name.casefold() for unit in self.generators]
        if not names or len(names)!=len(set(names)): raise ValidationError("scenario needs uniquely named generators")

def validate_dispatch_inputs(scenario: GridScenario,demand_mw: object|None,renewable_mw: object|None):
    demand=scenario.demand_mw if demand_mw is None else finite_number(demand_mw,"demand_mw",minimum=1,maximum=100_000)
    renewable=scenario.renewable_mw if renewable_mw is None else finite_number(renewable_mw,"renewable_mw",maximum=100_000)
    return demand,renewable
