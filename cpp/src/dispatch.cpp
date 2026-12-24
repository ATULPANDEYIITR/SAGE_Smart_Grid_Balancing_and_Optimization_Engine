#include "sage/dispatch.hpp"
#include <algorithm>
#include <cmath>
#include <stdexcept>
namespace sage {
namespace {
void check(double value, const char* field, double low, double high) {
 if (!std::isfinite(value) || value < low || value > high) throw std::invalid_argument(std::string(field) + " is outside its supported range");
}
}
DispatchInput default_input() {
 DispatchInput input;
 input.generators = {{"Nuclear fleet","Nuclear",900,8,12},{"Hydro fleet","Hydro",650,18,24},
 {"Coal fleet","Coal",1300,47,820},{"Gas fleet","Gas",1100,96,490},{"Peaker fleet","Peaker",350,160,720}};
 return input;
}
DispatchResult optimize_dispatch(const DispatchInput& input) {
 check(input.demand_mw,"demand_mw",1,100000); check(input.renewable_mw,"renewable_mw",0,100000);
 check(input.battery_capacity_mwh,"battery capacity",0,1000000); check(input.battery_soc_mwh,"battery SOC",0,1000000);
 check(input.battery_min_soc_mwh,"minimum SOC",0,1000000); check(input.battery_max_charge_mw,"charge limit",0,100000);
 check(input.battery_max_discharge_mw,"discharge limit",0,100000); check(input.battery_round_trip_efficiency,"efficiency",0.01,1);
 if (input.battery_soc_mwh > input.battery_capacity_mwh || input.battery_min_soc_mwh > input.battery_soc_mwh || input.generators.empty())
  throw std::invalid_argument("battery state or generator collection is invalid");
 auto units=input.generators; double firm_capacity=0;
 for (const auto& unit:units) {
  if (unit.name.empty()) throw std::invalid_argument("generator name cannot be empty");
  check(unit.capacity_mw,"generator capacity",0,100000); check(unit.marginal_cost_per_mwh,"marginal cost",0,100000);
  check(unit.emissions_kg_per_mwh,"emissions factor",0,10000); firm_capacity+=unit.capacity_mw;
 }
 std::sort(units.begin(),units.end(),[](const auto& a,const auto& b){return a.marginal_cost_per_mwh==b.marginal_cost_per_mwh?a.name<b.name:a.marginal_cost_per_mwh<b.marginal_cost_per_mwh;});
 const double efficiency=std::sqrt(input.battery_round_trip_efficiency);
 const double renewable_to_load=std::min(input.renewable_mw,input.demand_mw);
 const double surplus=std::max(0.0,input.renewable_mw-renewable_to_load);
 const double charge=std::min({surplus,input.battery_max_charge_mw,std::max(0.0,input.battery_capacity_mwh-input.battery_soc_mwh)/efficiency});
 double discharge=0, next_soc=input.battery_soc_mwh, remaining=std::max(0.0,input.demand_mw-renewable_to_load);
 if (charge>0) next_soc+=charge*efficiency;
 else {
  const double target=std::max(0.0,remaining-0.72*firm_capacity);
  const double energy=std::max(0.0,input.battery_soc_mwh-input.battery_min_soc_mwh)*efficiency;
  discharge=std::min({target,input.battery_max_discharge_mw,energy}); next_soc-=discharge/efficiency; remaining=std::max(0.0,remaining-discharge);
 }
 DispatchResult result; result.demand_mw=input.demand_mw; result.renewable_dispatched_mw=renewable_to_load+charge;
 result.curtailed_mw=std::max(0.0,surplus-charge); result.battery_charge_mw=charge; result.battery_discharge_mw=discharge; result.battery_soc_after_mwh=next_soc;
 double headroom=0;
 for (const auto& unit:units) {
  const double output=std::min(unit.capacity_mw,remaining); remaining=std::max(0.0,remaining-output); headroom+=unit.capacity_mw-output;
  result.operating_cost_per_hour+=output*unit.marginal_cost_per_mwh;
  result.estimated_emissions_tonnes_per_hour+=output*unit.emissions_kg_per_mwh/1000.0;
  result.generators.push_back({unit.name,output,unit.capacity_mw-output});
 }
 result.unserved_load_mw=remaining; result.served_load_mw=input.demand_mw-remaining;
 const double battery_headroom=next_soc>input.battery_min_soc_mwh?std::min(input.battery_max_discharge_mw-discharge,std::max(0.0,next_soc-input.battery_min_soc_mwh)*efficiency):0.0;
 result.reserve_margin_pct=std::max(0.0,headroom+battery_headroom)/input.demand_mw*100.0;
 result.status=remaining>0.01?"critical":result.reserve_margin_pct<10.0?"constrained":"balanced";
 return result;
}
}
