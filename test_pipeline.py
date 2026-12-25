import json
import sqlite3
import unittest
from contextlib import closing

from pipeline import ROOT, load, query, simulate


class Accounting(unittest.TestCase):
    def test_lifecycle(self):
        with closing(sqlite3.connect(":memory:")) as db:
            load(db, [("A", t, "East", "Team", 1000, 100, 850, 300) for t in (1, 2, 4)])
            rows = query(db, "SELECT * FROM performance ORDER BY period")
            self.assertEqual([r["active"] for r in rows[:4]], [1, 1, 0, 1])
            self.assertEqual(rows[1]["retained"], 1)
            self.assertEqual(rows[3]["reactivated"], 1)
            self.assertEqual(rows[3]["prior_active"], 0)
            self.assertEqual(rows[0]["leakage"], 50)
            self.assertIsNone(rows[0]["prior_active"])

    def test_duplicate_invoice(self):
        with (
            closing(sqlite3.connect(":memory:")) as db,
            self.assertRaises(sqlite3.IntegrityError),
        ):
            load(db, [next(simulate())] * 2)

    def test_reconcile(self):
        raw = list(simulate())
        data = json.loads((ROOT / "results/data.json").read_text())
        self.assertEqual(
            sum(r[6] - r[7] for r in raw), sum(r["profit"] for r in data["months"])
        )
        self.assertEqual(
            sum(r[4] - r[5] - r[6] for r in raw),
            sum(r["leakage_cents"] for r in data["exceptions"]),
        )
