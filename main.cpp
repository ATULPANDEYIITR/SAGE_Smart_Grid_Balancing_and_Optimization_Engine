#include "sage/dispatch.hpp"
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
namespace {
double parse_number(const std::string& value, const std::string& flag) {
    std::size_t parsed = 0; double number = 0.0;
    try { number = std::stod(value, &parsed); }
    catch (const std::exception&) { throw std::invalid_argument("Invalid value for " + flag + ": " + value); }
    if (parsed != value.size()) throw std::invalid_argument("Invalid value for " + flag + ": " + value);
    return number;
}
}
int main(int argc, char* argv[]) {
    try {
        auto input = sage::default_input();
        for (int index = 1; index < argc; ++index) {
            const std::string flag = argv[index];
            if (index + 1 >= argc) throw std::invalid_argument("Missing value for " + flag);
            const double value = parse_number(argv[++index], flag);
            if (flag == "--demand") input.demand_mw = value;
            else if (flag == "--renewables") input.renewable_mw = value;
            else throw std::invalid_argument("Unknown option: " + flag);
        }
        const auto result = sage::optimize_dispatch(input);
        std::cout << "SAGE | SMART GRID DISPATCH SIMULATOR | C++17\nMode: SIMULATION ONLY\n" << std::fixed << std::setprecision(1);
        std::cout << "Demand: " << result.demand_mw << " MW | Served: " << result.served_load_mw
                  << " MW | Unserved: " << result.unserved_load_mw << " MW\n";
        std::cout << "Renewables: " << result.renewable_dispatched_mw << " MW | Battery charge: "
                  << result.battery_charge_mw << " MW | Battery discharge: " << result.battery_discharge_mw << " MW\n";
        std::cout << "Reserve margin: " << result.reserve_margin_pct << "% | Status: " << result.status << "\n\nGENERATOR DISPATCH\n";
        for (const auto& unit : result.generators)
            std::cout << "  " << std::left << std::setw(18) << unit.name << std::right << std::setw(8)
                      << unit.dispatched_mw << " MW  (" << unit.headroom_mw << " MW headroom)\n";
        std::cout << "\nOperating cost estimate: " << result.operating_cost_per_hour
                  << " currency units/hour\nEmissions estimate: " << result.estimated_emissions_tonnes_per_hour << " tonnes/hour\n";
        if (result.unserved_load_mw > 0.01) { std::cerr << "WARNING: modeled demand exceeds available supply.\n"; return 2; }
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "SAGE input error: " << error.what() << "\nUsage: sage-cli [--demand MW] [--renewables MW]\n"; return 1;
    }
}
