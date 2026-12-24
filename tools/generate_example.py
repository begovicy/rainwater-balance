"""Recreate the fabricated example, sweep report, and result figure."""
import csv
from datetime import date,timedelta
import json
import math
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from rainwater_balance import main as cli

def main():
    rng=random.Random(2801)
    folder=ROOT/"examples";folder.mkdir(exist_ok=True)
    data=folder/"synthetic.csv"
    with data.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow(["date","rain_mm","demand_l"])
        for i in range(365):
            season=(1+math.cos(2*math.pi*i/365))/2
            rain=round(rng.uniform(1,18),1) if rng.random()<(.15+.35*season) else 0
            writer.writerow([(date(2026,1,1)+timedelta(days=i)).isoformat(),rain,round(70+50*(1-season),1)])
    output=folder/"sweep.json"
    output.unlink(missing_ok=True)
    code=cli(["sweep",str(data),"--area","100","--runoff","0.85","--capacities","500","1000","2000","5000","10000","20000","--min-volume","0.8","--min-days","0.75","--stress-rain","0.8","--stress-demand","1.1","--output",str(output)])
    if code:raise RuntimeError("sweep failed")
    report=json.loads(output.read_text(encoding="utf-8"))["results"]
    candidates=report["candidates"]
    w,h=880,440
    x0,y0,x1,y1=85,65,835,333
    def x(i):return x0+(x1-x0)*i/(len(candidates)-1)
    def y(v):return y1-(y1-y0)*v
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="440" viewBox="0 0 880 440" role="img" aria-labelledby="title desc">',
         '<title id="title">Rainwater storage sensitivity</title><desc id="desc">Volume and day coverage from a synthetic rainfall and demand sequence, across both daily order conventions and stress assumptions.</desc>',
         '<rect width="880" height="440" fill="#fff"/>','<g font-family="Arial,sans-serif" fill="#24282b">',
         '<text x="24" y="28" font-size="19" font-weight="bold">Capacity sensitivity</text>',
         '<text x="24" y="49" font-size="12" fill="#555">Worst result across evaluated scenarios and daily orders; fabricated 365-day input.</text>']
    for i in range(6):
        v=i/5; yy=y(v)
        out.append(f'<path d="M{x0} {yy}H{x1}" stroke="#dbe0e3"/><text x="{x0-10}" y="{yy+4}" font-size="11" text-anchor="end">{int(v*100)}%</text>')
    for i,c in enumerate(candidates):
        xx=x(i);out.append(f'<path d="M{xx} {y0}V{y1}" stroke="#edf0f2"/><text x="{xx}" y="351" font-size="11" text-anchor="middle">{int(c["capacity_l"]):,}</text>')
    for metric,target,color,label,ly in [("volume_coverage",.8,"#216e9a","Volume coverage",395),("day_coverage",.75,"#ae6128","Days fully supplied",415)]:
        pts=[(x(i),y(min(r[metric] for r in c["runs"]))) for i,c in enumerate(candidates)]
        out.append(f'<path d="M{x0} {y(target)}H{x1}" stroke="{color}" stroke-opacity=".5" stroke-dasharray="5 4"/>')
        out.append('<polyline fill="none" stroke="'+color+'" stroke-width="2.4" points="'+' '.join(f"{xx:.2f},{yy:.2f}" for xx,yy in pts)+'"/>')
        for xx,yy in pts:out.append(f'<circle cx="{xx}" cy="{yy}" r="3.5" fill="{color}"/>')
        out.append(f'<path d="M85 {ly-4}h25" stroke="{color}" stroke-width="3"/><text x="118" y="{ly}" font-size="12">{label}; dashed target {target:.0%}</text>')
    out.append('<text x="460" y="371" text-anchor="middle" font-size="12">Candidate storage capacity (litres; discrete tested values)</text></g></svg>')
    (ROOT/"docs"/"capacity.svg").write_text("\n".join(out),encoding="utf-8")
    print("Example results:")
    for c in candidates:
        print(c["capacity_l"],min(r["volume_coverage"] for r in c["runs"]),min(r["day_coverage"] for r in c["runs"]),c["meets_targets"])
    print("Smallest tested capacity meeting targets:",report["smallest_evaluated_capacity_meeting_targets_l"])
if __name__=="__main__":main()
