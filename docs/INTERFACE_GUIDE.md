# Dashboard interface guide

## Workspace navigation

SAGE 1.4 provides six workspaces:

- **Overview:** current selected-scenario indicators, supply mix, battery state and 24-hour profile.
- **Dispatch studio:** adjustable demand and renewable availability for one-hour dispatch runs.
- **Forecast:** chronological 24-hour outputs, battery SOC trajectory and CSV export.
- **Generation fleet:** generator dispatch and utilization details for the selected scenario.
- **Sensitivity lab:** bounded demand or renewable availability sweeps over independent one-hour runs.
- **Scenario compare:** independent side-by-side evaluation of two or three built-in operating scenarios.

## Scenario comparison workflow

1. Open Scenario compare.
2. Select two or three of the built-in scenarios.
3. Choose Compare selected scenarios.
4. Review the four independent metric extremes, relative metric bars and detailed dispatch table.
5. Export the comparison as CSV when an offline copy is needed.

The relative bars are normalized within each metric across the selected scenarios. They show magnitude, not a weighted score. Lower modeled cost and emissions are displayed separately from reserve and renewable contribution.

## Session history

The workspace keeps up to five recent comparison snapshots in the current browser tab's `sessionStorage`. A history item reruns the same scenario selection against the currently loaded application. Clear removes all snapshots for the current tab session. The server does not receive or persist history until the user deliberately reruns an item.

## Connection indicator and clock

The header shows whether the browser can currently reach the local SAGE API. The clock is rendered using the browser's local time. Neither indicator represents a utility control-room connection or a synchronized grid telemetry source.

## Responsive and accessibility behavior

- Navigation, scenario selectors and actions remain keyboard operable.
- Focus rings are provided for interactive controls.
- Status and action feedback use live regions.
- Comparison data remains available as a semantic table in addition to the visual bars.
- Layouts collapse to single-column cards on smaller displays.
- The visual layer respects the operating system's reduced-motion preference.

## Simulation boundary

All dashboard values are produced by local deterministic simulation. They are not live asset readings, market data or operational instructions. Scenario comparison uses each scenario's configured default demand, renewable availability and initial battery SOC.
