"""Daily rainwater storage and non-potable demand scenario analysis."""
import argparse
import csv
from dataclasses import dataclass
from datetime import date
import hashlib
import io
import json
import math
from pathlib import Path
import sys

VERSION = "0.1.1"
MAX_DAYS = 40000
MAX_BYTES = 16_000_000
ORDERS = ("rain-first", "demand-first")


def bounded(value, minimum, maximum, name):
    if type(value) not in (int, float) or not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"invalid {name}")
    return float(value)


@dataclass(frozen=True)
class Day:
    date: date
    rain_mm: float
    demand_l: float


@dataclass(frozen=True)
class Design:
    area_m2: float
    runoff: float = 0.85
    daily_loss_mm: float = 0.0

    def validate(self):
        bounded(self.area_m2, 0, 1e7, "area")
        bounded(self.runoff, 0, 1, "runoff coefficient")
        bounded(self.daily_loss_mm, 0, 10000, "daily loss")

    def inflow(self, rain_mm):
        return self.area_m2 * self.runoff * max(0.0, rain_mm - self.daily_loss_mm)


def validated_days(days):
    out = []
    for day in days:
        if len(out) >= MAX_DAYS:
            raise ValueError("day limit exceeded")
        if not isinstance(day, Day) or type(day.date) is not date:
            raise ValueError("invalid daily record")
        if out and (day.date - out[-1].date).days != 1:
            raise ValueError("dates must be consecutive; missing days cannot be assumed dry")
        bounded(day.rain_mm, 0, 10000, "rainfall")
        bounded(day.demand_l, 0, 1e9, "demand")
        out.append(day)
    if not out:
        raise ValueError("empty daily series")
    return out


def read_series(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("CSV exceeds 16 MB")
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if rows.fieldnames != ["date","rain_mm","demand_l"]:
        raise ValueError("expected date,rain_mm,demand_l")
    def parse():
        for row in rows:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("invalid row width")
            yield Day(date.fromisoformat(row["date"]), float(row["rain_mm"]), float(row["demand_l"]))
    return validated_days(parse()), hashlib.sha256(raw).hexdigest()


def simulate(days, design, capacity_l, initial_fraction=0.0, order="rain-first",
             rain_scale=1.0, demand_scale=1.0, timeline=False):
    days = validated_days(days)
    design.validate()
    cap = bounded(capacity_l, 0, 1e12, "capacity")
    start = cap * bounded(initial_fraction, 0, 1, "initial fraction")
    rain_scale = bounded(rain_scale, 0, 10, "rain scale")
    demand_scale = bounded(demand_scale, 0, 10, "demand scale")
    if order not in ORDERS:
        raise ValueError("invalid daily order")
    stored = start
    inflows, delivered, deficits, spills, demands = [], [], [], [], []
    full = active = longest = streak = 0
    max_residual = 0.0
    history = []
    episodes = 0
    worst = None
    start_date = None
    episode_deficits = []
    def finish(end_date):
        nonlocal worst
        candidate={"start_date":start_date.isoformat(),"end_date":end_date.isoformat(),
                   "days":len(episode_deficits),"unmet_l":math.fsum(episode_deficits)}
        if worst is None or candidate["unmet_l"]>worst["unmet_l"]:
            worst=candidate
        episode_deficits.clear()
    for day in days:
        before = stored
        inflow = design.inflow(day.rain_mm * rain_scale)
        demand = day.demand_l * demand_scale
        if order == "rain-first":
            total = stored + inflow
            spill = max(0.0, total-cap)
            stored = min(cap,total)
            served = min(stored,demand)
            stored -= served
        else:
            served = min(stored,demand)
            total = stored-served+inflow
            spill = max(0.0,total-cap)
            stored = min(cap,total)
        short = demand-served
        residual = math.fsum([before,inflow,-served,-spill,-stored])
        max_residual = max(max_residual,abs(residual))
        if demand > 0:
            active += 1
            if short == 0:
                full += 1
        if short > 0:
            if streak==0:
                episodes+=1
                start_date=day.date
            episode_deficits.append(short)
            last_shortage_date=day.date
            streak += 1
            longest = max(streak,longest)
        else:
            if streak:finish(last_shortage_date)
            streak = 0
        inflows.append(inflow); delivered.append(served); deficits.append(short)
        spills.append(spill); demands.append(demand)
        if timeline:
            history.append({"date":day.date.isoformat(),"inflow_l":inflow,"demand_l":demand,
                            "served_l":served,"unmet_l":short,"overflow_l":spill,"storage_l":stored})
    if streak:finish(last_shortage_date)
    demand_sum = math.fsum(demands)
    received = math.fsum(inflows)
    supplied = math.fsum(delivered)
    spilled = math.fsum(spills)
    result = {"capacity_l":cap,"order":order,"rain_scale":rain_scale,"demand_scale":demand_scale,
              "days":len(days),"demand_days":active,"fully_served_days":full,
              "initial_storage_l":start,"final_storage_l":stored,"inflow_l":received,
              "demand_l":demand_sum,"served_l":supplied,"unmet_l":math.fsum(deficits),"overflow_l":spilled,
              "volume_coverage":supplied/demand_sum if demand_sum else None,
              "day_coverage":full/active if active else None,
              "shortage_episode_count":episodes,"worst_shortage_episode":worst,
              "longest_shortage_days":longest,"max_daily_balance_residual_l":max_residual,
              "total_balance_residual_l":math.fsum([start,received,-supplied,-spilled,-stored])}
    if timeline:
        result["timeline"]=history
        result["monthly"]=monthly_summary(history,start)
    return result


def monthly_summary(history,initial):
    """Calendar-month accounting, preserving partial months and carryover."""
    from itertools import groupby
    result=[]
    for month,rows in groupby(history,key=lambda r:r["date"][:7]):
        rows=list(rows)
        totals={key:math.fsum(r[key] for r in rows) for key in ("inflow_l","demand_l","served_l","unmet_l","overflow_l")}
        end=rows[-1]["storage_l"]
        active=sum(r["demand_l"]>0 for r in rows)
        result.append({"month":month,"first_date":rows[0]["date"],"last_date":rows[-1]["date"],
            "days":len(rows),"demand_days":active,"initial_storage_l":initial,"final_storage_l":end,
            **totals,"volume_coverage":totals["served_l"]/totals["demand_l"] if totals["demand_l"] else None,
            "balance_residual_l":math.fsum((initial,totals["inflow_l"],-totals["served_l"],-totals["overflow_l"],-end))})
        initial=end
    return result


def sweep(days, design, capacities, initial_fraction=0, min_volume=.9, min_days=.9,
          stress_rain=None, stress_demand=None):
    days=validated_days(days)
    min_volume=bounded(min_volume,0,1,"minimum volume coverage")
    min_days=bounded(min_days,0,1,"minimum day coverage")
    values=sorted(set(bounded(c,0,1e12,"capacity") for c in capacities))
    if not 1<=len(values)<=128:
        raise ValueError("expected 1-128 candidate capacities")
    scenarios=[("baseline",1.0,1.0)]
    if stress_rain is not None or stress_demand is not None:
        scenarios.append(("stress",1.0 if stress_rain is None else bounded(stress_rain,0,10,"stress rain"),
                          1.0 if stress_demand is None else bounded(stress_demand,0,10,"stress demand")))
    if len(values)*len(days)*len(scenarios)*2>2_000_000:
        raise ValueError("scenario evaluation limit exceeded")
    results=[]
    feasible=[]
    for cap in values:
        runs=[{"scenario":name,**simulate(days,design,cap,initial_fraction,order,r,d)}
              for name,r,d in scenarios for order in ORDERS]
        eligible=all(x["volume_coverage"] is not None and x["day_coverage"] is not None
                     and x["volume_coverage"]>=min_volume and x["day_coverage"]>=min_days for x in runs)
        results.append({"capacity_l":cap,"meets_targets":eligible,"runs":runs})
        if eligible:feasible.append(cap)
    return {"minimum_volume_coverage":min_volume,"minimum_day_coverage":min_days,
            "smallest_evaluated_capacity_meeting_targets_l":min(feasible) if feasible else None,
            "candidates":results}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("simulate")
    a.add_argument("--capacity",type=float,required=True)
    a.add_argument("--order",choices=ORDERS,default="rain-first")
    a.add_argument("--rain-scale",type=float,default=1)
    a.add_argument("--demand-scale",type=float,default=1)
    b=sub.add_parser("sweep")
    b.add_argument("--capacities",type=float,nargs="+",required=True)
    b.add_argument("--min-volume",type=float,default=.9)
    b.add_argument("--min-days",type=float,default=.9)
    b.add_argument("--stress-rain",type=float)
    b.add_argument("--stress-demand",type=float)
    for c in (a,b):
        c.add_argument("csv",type=Path)
        c.add_argument("--area",type=float,required=True,help="catchment area, square metres")
        c.add_argument("--runoff",type=float,default=.85)
        c.add_argument("--loss-mm",type=float,default=0)
        c.add_argument("--initial-fraction",type=float,default=0)
        c.add_argument("--output",type=Path)
    args=p.parse_args(argv)
    try:
        days,sha=read_series(args.csv)
        design=Design(args.area,args.runoff,args.loss_mm)
        if args.command=="simulate":
            results=simulate(days,design,args.capacity,args.initial_fraction,args.order,args.rain_scale,args.demand_scale,True)
        else:
            results=sweep(days,design,args.capacities,args.initial_fraction,args.min_volume,args.min_days,args.stress_rain,args.stress_demand)
        report={"schema":1,"version":VERSION,"input_sha256":sha,
                "first_date":days[0].date.isoformat(),"last_date":days[-1].date.isoformat(),
                "design":{"area_m2":design.area_m2,"runoff":design.runoff,"daily_loss_mm":design.daily_loss_mm},
                "initial_fraction":args.initial_fraction,"results":results}
        raw=json.dumps(report,indent=2,allow_nan=False)+"\n"
        if args.output:
            with args.output.open("x",encoding="utf-8",newline="\n") as f:f.write(raw)
        else:print(raw,end="")
        return 0
    except (ValueError,TypeError,OSError,csv.Error,OverflowError) as exc:
        print(f"rainwater-balance: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":sys.exit(main())
