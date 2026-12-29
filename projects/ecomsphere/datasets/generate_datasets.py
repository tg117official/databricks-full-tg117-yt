#!/usr/bin/env python3
"""Write the three synthetic EcomSphere source files. Same output on every run.

Each planted problem breaks exactly one rule, so the row counts reconcile.
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORMAT = "%Y-%m-%d %H:%M:%S"
rng = random.Random(117)

FIRST = ["Aarav", "Diya", "Kabir", "Meera", "Rohan", "Sara", "Vikram", "Anika", "Ishaan", "Nisha"]
LAST = ["Sharma", "Iyer", "Khan", "Patel", "Reddy", "Das", "Mehta", "Nair", "Singh", "Bose"]
CITIES = ["Bengaluru", "Mumbai", "Delhi", "Chennai", "Pune", "Hyderabad"]
CATEGORIES = {
    "Electronics": ["Keyboard", "Mouse", "Monitor", "Webcam", "Headset"],
    "Home": ["Kettle", "Lamp", "Mixer", "Clock", "Fan"],
    "Books": ["Notebook", "Planner", "Atlas", "Cookbook", "Novel"],
    "Sports": ["Racket", "Bottle", "Yoga Mat", "Dumbbell", "Football"],
    "Fashion": ["Backpack", "Watch", "Cap", "Wallet", "Sunglasses"],
}


def stamp(day, spread_days=0):
    moment = datetime(2026, 11, 1) + timedelta(days=day - 1 + spread_days, seconds=rng.randrange(86400))
    return moment.strftime(FORMAT)


def write(name, rows):
    with (HERE / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def customers():
    rows = []
    for i in range(1, 101):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        rows.append({
            "customer_id": f"C{i:03d}", "first_name": first, "last_name": last,
            "email": f"{first}.{last}{i}@example.com".lower(),
            "city": rng.choice(CITIES), "country": "India", "updated_at": stamp(1),
        })
    # Fixable: padding, upper case, and country spellings.
    for row in rows[0:8]:
        row["email"] = f"  {row['email'].upper()} "
    for row in rows[8:14]:
        row["country"] = rng.choice(["IN", "india", "INDIA "])
    # Older versions of three customers. The newer row wins.
    older = [dict(rows[i], city="Kochi", updated_at="2026-10-01 09:00:00") for i in (20, 40, 60)]
    # Invalid: no key, and an email without "@".
    base = dict(first_name="Test", last_name="Record", city="Pune", country="India", updated_at=stamp(1))
    invalid = [
        {"customer_id": "", "email": "test.record@example.com", **base},
        {"customer_id": "C901", "email": "test.record.example.com", **base},
    ]
    invalid = [{key: row[key] for key in rows[0]} for row in invalid]
    return rows + older + invalid


def products():
    rows = []
    names = [(category, item) for category, items in CATEGORIES.items() for item in items]
    for variant in ("Basic", "Pro"):
        for category, item in names:
            rows.append({
                "product_id": f"P{len(rows) + 1:03d}", "product_name": f"{item} {variant}",
                "category": category, "unit_price": f"{rng.randrange(20, 500) * 10}.00", "updated_at": stamp(1),
            })
    for row in rows[0:5]:
        row["category"] = f" {row['category'].upper()}"
    invalid = [
        {"product_id": "P901", "product_name": "Broken Price", "category": "Home", "unit_price": "-100.00", "updated_at": stamp(1)},
        {"product_id": "P902", "product_name": "", "category": "Home", "unit_price": "250.00", "updated_at": stamp(1)},
    ]
    return rows + invalid


def orders(product_rows):
    price = {row["product_id"]: row["unit_price"] for row in product_rows[:50]}
    rows = []
    order_number = 0
    while len(rows) < 1000:
        order_number += 1
        customer = f"C{rng.randrange(1, 101):03d}"
        when = stamp(1, rng.randrange(30))
        status = rng.choices(["completed", "shipped", "cancelled"], [75, 17, 8])[0]
        lines = min(rng.randrange(1, 4), 1000 - len(rows))
        for line, product in enumerate(rng.sample(sorted(price), lines), 1):
            rows.append({
                "order_id": f"O{order_number:05d}", "order_line": line, "order_ts": when,
                "customer_id": customer, "product_id": product,
                "quantity": rng.randrange(1, 5), "unit_price": price[product], "status": status,
            })
    for row in rng.sample(rows, 40):
        row["status"] = f"{row['status'].upper()} "
    duplicates = [dict(row) for row in rng.sample(rows, 10)]
    invalid = []
    changes = (
        [{"customer_id": "C999"}] * 5
        + [{"product_id": "P999"}] * 5
        + [{"quantity": q} for q in (0, -1, -2, 0, -1)]
        + [{"order_ts": "2026-13-45 10:00:00"}] * 5
    )
    for i, change in enumerate(changes, 1):
        invalid.append({**rng.choice(rows), "order_id": f"O9{i:04d}", "order_line": 1, **change})
    mixed = rows + duplicates + invalid
    rng.shuffle(mixed)
    return mixed


def main():
    write("customers.csv", customers())
    product_rows = products()
    write("products.csv", product_rows)
    write("orders.csv", orders(product_rows))


if __name__ == "__main__":
    main()
