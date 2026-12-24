# Model safety and limitations

SAGE provides illustrative planning and educational simulations. It is not a safety-certified power-system analysis package, real-time balancing authority application, EMS/SCADA system or protection tool.

## Important limitations

- Static scenario values are synthetic and do not represent telemetry or a specific utility.
- Dispatch covers one one-hour interval; the 24-hour chart is deterministic and is not a probabilistic forecast.
- Generator ramp rates, minimum up/down times, startup costs, transmission constraints, voltage, frequency, inertia, reactive power, contingencies, protection coordination and network topology are not modeled.
- Battery energy balance uses a simplified symmetric split of round-trip efficiency.
- Reserve margin is a simplified headroom ratio. The 10% alert threshold is advisory, not a grid-code or regulatory requirement.
- Costs and emissions are estimates from scenario marginal-cost and emissions factors.

## Safe use

Use SAGE to understand dispatch trade-offs and test software behavior. Validate research results against suitable engineering models and authoritative data. Do not use SAGE outputs to issue operating instructions, switch assets, set protection parameters or make safety-critical grid decisions.
