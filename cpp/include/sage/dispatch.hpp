#pragma once
#include <string>
#include <vector>
namespace sage {
struct GeneratorUnit { std::string name; std::string technology; double capacity_mw; double marginal_cost_per_mwh; double emissions_kg_per_mwh; };
struct DispatchInput {
 double demand_mw{4200.0}, renewable_mw{1700.0}, battery_capacity_mwh{1200.0}, battery_soc_mwh{800.0};
 double battery_min_soc_mwh{120.0}, battery_max_charge_mw{350.0}, battery_max_discharge_mw{450.0}, battery_round_trip_efficiency{0.90};
 std::vector<GeneratorUnit> generators;
};
struct GeneratorDispatch { std::string name; double dispatched_mw{0.0}; double headroom_mw{0.0}; };
struct DispatchResult {
 std::string status; double demand_mw{0.0}, served_load_mw{0.0}, unserved_load_mw{0.0}, renewable_dispatched_mw{0.0}, curtailed_mw{0.0};
 double battery_charge_mw{0.0}, battery_discharge_mw{0.0}, battery_soc_after_mwh{0.0}, reserve_margin_pct{0.0};
 double operating_cost_per_hour{0.0}, estimated_emissions_tonnes_per_hour{0.0};
 std::vector<GeneratorDispatch> generators;
};
DispatchInput default_input();
DispatchResult optimize_dispatch(const DispatchInput& input);
}
