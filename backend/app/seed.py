from .db import get_db
from datetime import datetime
import asyncio
import random

SAMPLE_NAMES = [
    "Widget", "Gadget", "Thingamajig", "Doohickey", "Contraption",
    "Gizmo", "Device", "Tool", "Instrument", "Apparatus"
]

def _make_item(n: int) -> dict:
    name = f"{random.choice(SAMPLE_NAMES)} {n:03d}"
    sku = f"SKU{n:03d}"
    barcode = f"000111{n:06d}"
    price = round(random.uniform(1.0, 99.0), 2)
    loc = f"A{(n % 9) + 1}"
    return {
        "sku": sku,
        "barcode": barcode,
        "name": name,
        "price": price,
        "location": loc,
        "description": "Demo",
        "status": "active",
        "image_url": None,
    }

async def seed_products(limit: int = 20) -> int:
    """Idempotently insert up to `limit` sample products if they don't already exist.
    Returns the count of inserted docs.
    """
    db = get_db()
    inserted = 0
    for n in range(1, limit + 1):
        it = _make_item(n)
        exists = await db.products.find_one({"$or": [{"sku": it["sku"]}, {"barcode": it["barcode"]}]})
        if exists:
            continue
        now = datetime.utcnow()
        it.update({"created_by": None, "created_at": now, "updated_by": None, "updated_at": now})
        await db.products.insert_one(it)
        inserted += 1
    return inserted

async def main():
    count = await seed_products(20)
    print(f"Seeded {count} sample products.")

if __name__ == "__main__":
    asyncio.run(main())
