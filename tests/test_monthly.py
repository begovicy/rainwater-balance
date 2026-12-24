import unittest
from datetime import date
from rainwater_balance import Day,Design,simulate
class MonthlyTests(unittest.TestCase):
    def test_boundary_and_conservation(self):
        days=[Day(date(2026,1,31),10,4),Day(date(2026,2,1),0,8),Day(date(2026,2,2),0,0)]
        r=simulate(days,Design(1,1),10,timeline=True)
        a,b=r["monthly"]
        self.assertEqual((a["month"],b["month"]),("2026-01","2026-02"))
        self.assertEqual((a["initial_storage_l"],a["final_storage_l"],b["initial_storage_l"],b["final_storage_l"]),(0,6,6,0))
        self.assertEqual(b["unmet_l"],2)
        self.assertEqual(b["demand_days"],1)
        self.assertEqual(b["volume_coverage"],.75)
        self.assertAlmostEqual(sum(x["served_l"] for x in r["monthly"]),r["served_l"])
    def test_no_demand(self):
        r=simulate([Day(date(2026,1,1),0,0)],Design(1),0,timeline=True)
        self.assertIsNone(r["monthly"][0]["volume_coverage"])
