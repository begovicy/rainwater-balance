# Rainwater Balance

Compare rainwater storage options against a daily rainfall and **non-potable** water demand record. Designed for early-stage planning, education and sensitivity studies, including schools, gardens and community facilities.

The model accounts for catchment area, runoff, daily rainfall loss, finite storage, overflow, unmet demand and consecutive shortage days. It evaluates both rain-first and demand-first daily operating conventions, with optional rainfall and demand stress factors. It identifies the smallest of the supplied candidate capacities meeting user-defined coverage targets across the evaluated scenarios, or reports that none do.

## Run locally

Python 3.10+. No third-party dependencies.

```sh
python rainwater_balance.py sweep examples/synthetic.csv --area 100 --runoff 0.85 --capacities 500 1000 2000 5000 10000 20000 --min-volume 0.8 --min-days 0.75 --stress-rain 0.8 --stress-demand 1.1
python rainwater_balance.py simulate examples/synthetic.csv --area 100 --capacity 5000 --output daily.json
python -m unittest discover -s tests -v
```

Input: consecutive ISO dates and columns `date,rain_mm,demand_l`. A millimetre of rainfall over a square metre corresponds to one litre before losses. Missing days are rejected rather than treated as zero rainfall. Start storage is zero unless specified; using a different initial fraction changes the result. Output includes a digest of the exact input CSV, parameters, balance residuals and scenario results.

![Computed capacity sensitivity for the fabricated example](docs/capacity.svg)

[Example report](examples/sweep.json) · [Model assumptions](docs/method.md)

## Computed analysis walkthrough

![Animated computed example](docs/analysis.gif)

The simulation now reports the number of consecutive unmet-demand episodes and the episode with the largest total unmet volume, including inclusive start/end dates and duration (earliest on ties). The animation replays the fabricated 365-day series for a 1,000 L tank; it is a scenario, not a recommendation.

[MP4 video](docs/analysis.mp4) | [Full-resolution result](docs/analysis.png)

Reproduce the media with Pillow and FFmpeg installed (and the solver dependencies):

    python tools/render_demo.py

## Limits

This is a daily accounting model, not a site-specific design or drinking-water safety assessment. Daily ordering conventions illustrate sensitivity, not guaranteed physical upper/lower bounds. The sample rainfall is fabricated, not Turkish or other measured climate data. Stress factors are scenarios, not forecasts. Local building codes, structural loads, treatment, overflow drainage, seasonal variability, water quality and site engineering are outside this model. Do not size or install critical water infrastructure solely from the results.

MIT licensed. See [security](SECURITY.md).

### Additional diagnostics

Simulation timeline now includes monthly water accounting, carried storage, partial-month date ranges, unmet demand and volume coverage (null without demand). It uses the same daily model, not a potable-water or site design recommendation.

![Computed diagnostic walkthrough](docs/diagnostics.gif)

[MP4](docs/diagnostics.mp4) | [Result still](docs/diagnostics.png)

Reproduce with Python, Pillow and FFmpeg and the project runtime: python tools/render_diagnostics.py. All numbers are generated from the implementation and bundled or temporary synthetic example data.
