from datetime import date,timedelta
from fractions import Fraction
import random
import tempfile
from pathlib import Path
import unittest
from rainwater_balance import Day,Design,simulate,sweep,read_series

def series(pairs):
    return [Day(date(2026,1,1)+timedelta(days=i),rain,demand) for i,(rain,demand) in enumerate(pairs)]

class BalanceTests(unittest.TestCase):
    def test_one_mm_per_square_metre(self):
        self.assertEqual(Design(100,1,0).inflow(1),100)
        self.assertAlmostEqual(Design(100,.8,1).inflow(6),400)
    def test_known_sequence(self):
        d=series([(10,300),(0,400),(0,100)])
        r=simulate(d,Design(100,1),500,timeline=True)
        self.assertEqual([x["storage_l"] for x in r["timeline"]],[200,0,0])
        self.assertEqual(r["served_l"],500)
        self.assertEqual(r["overflow_l"],500)
        self.assertEqual(r["unmet_l"],300)
        self.assertEqual(r["longest_shortage_days"],2)
        self.assertEqual(r["total_balance_residual_l"],0)
    def test_demand_first(self):
        r=simulate(series([(10,300),(0,200)]),Design(100,1),500,order="demand-first",timeline=True)
        self.assertEqual([x["served_l"] for x in r["timeline"]],[0,200])
        self.assertEqual(r["final_storage_l"],300)
    def test_empty_demand_undefined(self):
        r=simulate(series([(2,0)]),Design(100),1000)
        self.assertIsNone(r["volume_coverage"]);self.assertIsNone(r["day_coverage"])
    def test_zero_capacity(self):
        r=simulate(series([(5,100)]),Design(100,1),0)
        self.assertEqual(r["served_l"],0);self.assertEqual(r["overflow_l"],500)
    def test_initial_storage(self):
        r=simulate(series([(0,40),(0,80)]),Design(100),100,1)
        self.assertEqual(r["served_l"],100);self.assertEqual(r["unmet_l"],20)
    def test_exact_integer_reference(self):
        rng=random.Random(16)
        for _ in range(100):
            pairs=[(rng.randrange(15),rng.randrange(40)) for i in range(40)]
            cap=rng.randrange(1,90)
            for order in ("rain-first","demand-first"):
                r=simulate(series(pairs),Design(3,1),cap,order=order,timeline=True)
                s=Fraction(0)
                for (rain,demand),row in zip(pairs,r["timeline"]):
                    events=(3*rain,-demand) if order=="rain-first" else (-demand,3*rain)
                    for event in events:s=max(0,min(cap,s+event))
                    self.assertEqual(row["storage_l"],float(s))
                self.assertEqual(r["total_balance_residual_l"],0)
                self.assertEqual(r["max_daily_balance_residual_l"],0)
    def test_sweep_monotonic_and_target(self):
        data=series([(10,0),(0,100),(0,100)])
        r=sweep(data,Design(100,1),[200,50,100],min_volume=1,min_days=1)
        self.assertEqual(r["smallest_evaluated_capacity_meeting_targets_l"],200)
        self.assertEqual([x["meets_targets"] for x in r["candidates"]],[False,False,True])
    def test_stress_not_satisfied(self):
        r=sweep(series([(10,0),(0,100)]),Design(100,1),[100,200],min_volume=1,min_days=1,stress_rain=0)
        self.assertIsNone(r["smallest_evaluated_capacity_meeting_targets_l"])
    def test_invalid(self):
        for args in [(Design(-1),10),(Design(1,2),10),(Design(1),-1)]:
            with self.assertRaises(ValueError):simulate(series([(1,1)]),*args)
        with self.assertRaises(ValueError):simulate([Day(date(2026,1,1),1,2),Day(date(2026,1,3),2,3)],Design(1),10)
    def test_read_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.csv";p.write_bytes(b"date,rain_mm,demand_l\n2026-01-01,3,4\n2026-01-02,0,5\n")
            days,sha=read_series(p);self.assertEqual(len(days),2);self.assertEqual(len(sha),64)
            p.write_bytes(b"date,rain_mm,demand_l\n2026-01-01,3,4\n2026-01-03,0,5\n")
            with self.assertRaises(ValueError):read_series(p)

    def test_shortage_episodes(self):
        r=simulate(series([(0,10),(0,20),(10,10),(0,40),(0,10)]),Design(1,1),10)
        self.assertEqual(r["shortage_episode_count"],2)
        self.assertEqual(r["worst_shortage_episode"],{"start_date":"2026-01-04","end_date":"2026-01-05","days":2,"unmet_l":50.0})
        self.assertIsNone(simulate(series([(10,1)]),Design(1,1),10)["worst_shortage_episode"])
