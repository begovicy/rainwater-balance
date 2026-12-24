# Daily storage balance

Rainfall depth P (mm), daily loss L (mm), catchment area A (m²) and runoff coefficient c produce inflow A c max(0,P-L) litres. Storage is clipped to capacity; excess is recorded as overflow. Demand is served only from available storage. Each day satisfies previous storage + inflow = new storage + delivered water + overflow, and demand = delivered water + unmet water.

Two conventions are offered: rainfall/overflow then demand; demand then rainfall/overflow. Real rainfall and consumption occur throughout the day, so neither convention is a site-specific guarantee. A constant daily loss is a simplification rather than an event-scale first-flush model.

Volume coverage is served volume divided by demand volume. Day coverage is fully served positive-demand days divided by positive-demand days. Zero-demand days do not inflate either metric; if demand is always zero the corresponding coverage is undefined. Shortage streaks count consecutive days with positive unmet demand.

The sweep compares only specified candidate capacities, both daily orders, and optional deterministic stress scenarios. It does not optimize cost, forecast weather, or prove reliability outside the supplied sequences. Numerical verification includes exact integer accounting and 100 seeded series in both order conventions.

Background: University of Warwick Development Technology Unit, [Sizing the DRWH system](https://warwick.ac.uk/fac/sci/eng/research/grouplist/structural/dtu/rwh/sizing/); [Reliability analysis of rainwater tanks using daily water balance model](https://doi.org/10.1016/j.resconrec.2013.05.006). These references motivate daily balance analysis; this implementation is not a reproduction or independent validation of those studies.
