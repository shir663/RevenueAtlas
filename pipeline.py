"""Generate an auditable subscription ledger and publish the monthly operating report."""

import argparse
import csv
import json
import random
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = "account_id period region plan list_cents credit_cents billed_cents cost_cents".split()
CREATE = """CREATE TABLE invoices(
 account_id TEXT NOT NULL, period INTEGER NOT NULL CHECK(period BETWEEN 1 AND 24),
 region TEXT NOT NULL, plan TEXT NOT NULL, list_cents INTEGER NOT NULL,
 credit_cents INTEGER NOT NULL CHECK(credit_cents>=0), billed_cents INTEGER NOT NULL,
 cost_cents INTEGER NOT NULL CHECK(cost_cents>=0),
 CHECK(billed_cents BETWEEN 0 AND list_cents-credit_cents),
 PRIMARY KEY(account_id,period))"""


def simulate(seed=46):
    rng = random.Random(seed)
    for i in range(3100):
        start = 1 if i < 600 else rng.randint(1, 24)
        region = rng.choice(["West", "Central", "East"])
        plan = rng.choices(["Starter", "Team", "Scale"], [5, 4, 1])[0]
        price = {"Starter": 4900, "Team": 14900, "Scale": 42900}[plan] * rng.randint(
            1, 4
        )
        active = True
        for t in range(start, 25):
            if t > start:
                active = (
                    rng.random() > (0.048 if plan == "Starter" else 0.025)
                    if active
                    else rng.random() < 0.05
                )
            if not active:
                continue
            credit = price // 10 if rng.random() < 0.08 else 0
            # A configuration error underbills some renewals. Approved credits are separate.
            exposure = (
                0.11 if (t >= 15 and plan == "Team" and region == "West") else 0.014
            )
            gap = price // 8 if rng.random() < exposure and t > start else 0
            cost = round(price * rng.uniform(0.31, 0.56))
            yield (
                f"A{i:05}",
                t,
                region,
                plan,
                price,
                credit,
                price - credit - gap,
                cost,
            )


def load(conn, rows, pg=False):
    """Load into an empty database or a new PostgreSQL schema."""
    cur = conn.cursor()
    cur.execute(CREATE)
    param = "%s" if pg else "?"
    cur.executemany("INSERT INTO invoices VALUES (" + ",".join([param] * 8) + ")", rows)
    cur.execute("CREATE TABLE months (period INTEGER PRIMARY KEY)")
    cur.executemany(
        "INSERT INTO months VALUES (" + param + ")", [(t,) for t in range(1, 25)]
    )
    for statement in (ROOT / "analysis.sql").read_text().split(";"):
        if statement.strip():
            cur.execute(statement)
    conn.commit()


def query(conn, sql):
    cur = conn.cursor()
    cur.execute(sql)
    return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]


def export(name, rows):
    with (ROOT / "results" / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run():
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    with closing(sqlite3.connect(":memory:")) as conn:
        load(conn, simulate())
        facts = query(conn, "SELECT * FROM performance ORDER BY period,region,plan")
        exceptions = query(
            conn,
            "SELECT * FROM exceptions ORDER BY leakage_cents DESC,account_id,period",
        )
        assert all(
            r["active"] == r["retained"] + r["acquired"] + r["reactivated"]
            for r in facts
        )
        assert all(
            r["revenue"] + r["credits"] + r["leakage"] == r["list_cents"] for r in facts
        )
        assert sum(r["leakage"] for r in facts) == sum(
            e["leakage_cents"] for e in exceptions
        )
        export("performance.csv", facts)
        export("exceptions.csv", exceptions)
        export(
            "invoices_sample.csv",
            query(conn, "SELECT * FROM ledger ORDER BY account_id,period LIMIT 60"),
        )
        summary = query(
            conn,
            """SELECT period,SUM(revenue) AS revenue,SUM(costs) AS costs,
            SUM(leakage) AS leakage,SUM(active) AS active,SUM(acquired) AS acquired,
            SUM(retained) AS retained,SUM(prior_active) AS prior_active,SUM(profit) AS profit
            FROM performance GROUP BY period ORDER BY period""",
        )
        issue = query(
            conn,
            """SELECT region,plan,SUM(leakage) AS gap FROM performance WHERE period>12
            GROUP BY region,plan ORDER BY gap DESC LIMIT 1""",
        )[0]
        kpis = {
            "invoices": sum(x["active"] for x in facts),
            "exceptions": len(exceptions),
            "final_year_revenue": sum(r["revenue"] for r in summary[12:]) / 100,
            "final_year_gross_profit": sum(r["profit"] for r in summary[12:]) / 100,
            "final_year_leakage": sum(r["leakage"] for r in summary[12:]) / 100,
            "largest_gap": issue,
        }
        data = dict(metrics=kpis, months=summary, rows=facts, exceptions=exceptions)
        (out / "data.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        print(json.dumps(kpis))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--postgres",
        action="store_true",
        help="Also load a fresh PostgreSQL schema using DATABASE_URL",
    )
    args = p.parse_args()
    run()
    if args.postgres:
        import os

        import psycopg

        with psycopg.connect(os.environ["DATABASE_URL"]) as db:
            load(db, simulate(), True)
            assert len(query(db, "SELECT * FROM performance")) == 216
