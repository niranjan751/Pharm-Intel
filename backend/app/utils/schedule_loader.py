"""
Pre-loads Schedule H / H1 / X drug data from the bundled CSV.
Called at application startup to seed the products collection if it's empty.
"""
import csv
import os
from app.models.product import Product, DrugSchedule

SCHEDULE_CSV = os.path.join(os.path.dirname(__file__), "../../data/schedule_drugs.csv")


async def load_schedule_drugs() -> int:
    """Insert scheduled drugs from CSV if not already present. Returns count inserted."""
    if not os.path.exists(SCHEDULE_CSV):
        return 0

    inserted = 0
    with open(SCHEDULE_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("name", "").strip()
            if not name:
                continue
            existing = await Product.find_one(Product.name == name)
            if existing:
                continue
            schedule_str = row.get("schedule", "NONE").strip().upper()
            try:
                schedule = DrugSchedule(schedule_str)
            except ValueError:
                schedule = DrugSchedule.NONE

            product = Product(
                name=name,
                generic_name=row.get("generic_name", "").strip() or None,
                salt_composition=row.get("salt_composition", "").strip() or None,
                manufacturer=row.get("manufacturer", "").strip() or None,
                category=row.get("category", "").strip() or None,
                schedule=schedule,
                requires_prescription=schedule in (DrugSchedule.H, DrugSchedule.H1, DrugSchedule.X),
                is_otc=schedule == DrugSchedule.NONE,
            )
            await product.insert()
            inserted += 1

    return inserted
