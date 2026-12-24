#include "sage/dispatch.hpp"
#include <cassert>
#include <cmath>
#include <limits>
#include <stdexcept>
int main() {
 const auto base=sage::default_input(); const auto balanced=sage::optimize_dispatch(base);
 assert(balanced.status=="balanced"); assert(std::abs(balanced.served_load_mw-4200.0)<1e-9); assert(balanced.unserved_load_mw==0);
 auto surplus_input=base; surplus_input.demand_mw=2500; surplus_input.renewable_mw=3000; surplus_input.battery_soc_mwh=540;
 const auto surplus=sage::optimize_dispatch(surplus_input); assert(std::abs(surplus.battery_charge_mw-350)<1e-9); assert(surplus.curtailed_mw>0);
 auto peak_input=base; peak_input.demand_mw=5800; peak_input.renewable_mw=1450; const auto peak=sage::optimize_dispatch(peak_input);
 assert(peak.battery_discharge_mw>0); assert(peak.status=="constrained");
 auto shortage_input=base; shortage_input.demand_mw=10000; shortage_input.renewable_mw=0; const auto shortage=sage::optimize_dispatch(shortage_input);
 assert(shortage.status=="critical" && shortage.unserved_load_mw>0);
 auto invalid=base; invalid.demand_mw=std::numeric_limits<double>::quiet_NaN(); bool rejected=false;
 try {(void)sage::optimize_dispatch(invalid);} catch(const std::invalid_argument&) {rejected=true;} assert(rejected);
 return 0;
}
